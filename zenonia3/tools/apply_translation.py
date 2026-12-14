#!/usr/bin/env python3
"""Aplica catálogos PT-BR do Zenonia 3 e gera build/assets-traduzidos/.

Entrada: build/original/assets (APK extraído) + translation/catalog-*.json
Saída: build/assets-traduzidos/assets/... espelhando caminhos do APK,
somente arquivos alterados. Não monta APK.
"""
import json, pathlib, re, shutil, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from zt1 import unpack_zt1, pack_zt1, parse_script, build_script, parse_gxl, TEXT_FIELDS

ROOT = pathlib.Path(__file__).resolve().parent.parent
ORIG = ROOT / "build/original/assets"
OUT = ROOT / "build/assets-traduzidos/assets"
TR = ROOT / "translation"

CODE_RE = re.compile(r"!c[0-9A-Fa-f]{6}|![NCL]|%[ds%]")

def check_codes(en, current, pt, where):
    # current pode ter revisões de código vs en; pt deve seguir um dos dois
    if CODE_RE.findall(pt) not in (CODE_RE.findall(en), CODE_RE.findall(current)):
        raise ValueError(f"códigos divergem em {where}: {en!r} vs {pt!r}")

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    # diálogos
    catalog = json.loads((TR / "catalog-dialogos.json").read_text())
    strings = parse_script(unpack_zt1((ORIG / "script/output_dlg.zt1").read_bytes()))
    changed = 0
    for e in catalog:
        if not e["pt"]:
            raise ValueError(f"diálogo {e['index']} sem tradução")
        check_codes(e["en"], e["current"], e["pt"], f"diálogo {e['index']}")
        strings[e["index"]] = e["pt"].encode("utf-8")
        changed += 1
    payload = build_script(strings)
    assert parse_script(payload) == strings
    dest = OUT / "script/output_dlg.zt1"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(pack_zt1(payload))
    print(f"diálogos aplicados: {changed}")

    # Xls
    xls = json.loads((TR / "catalog-xls.json").read_text())
    total = 0
    for name, entries in xls.items():
        payload = bytearray(unpack_zt1((ORIG / "data" / name).read_bytes()))
        stride, cols, rows, header = parse_gxl(bytes(payload))
        changed = 0
        for e in entries:
            if not e["pt"]:
                raise ValueError(f"{name} linha {e['row']} sem tradução")
            encoded = e["pt"].encode("utf-8")
            width = TEXT_FIELDS[name][e["field"]][1]
            if len(encoded) > width - 1:
                raise ValueError(f"{name} linha {e['row']}: {e['pt']!r} {len(encoded)}B > {width-1}B")
            if encoded == e["en"].encode("utf-8"):
                continue
            start = header + e["row"] * stride + e["offset"]
            payload[start:start + width] = encoded + b"\0" * (width - len(encoded))
            changed += 1
        if changed:
            dest = OUT / "data" / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(pack_zt1(bytes(payload)))
            print(f"{name}: {changed}")
            total += changed
    print(f"Xls aplicados: {total}")

    # termos HTML
    for name in ("auth_terms.html", "live_auth_terms.html"):
        src = TR / name
        if src.exists():
            dest = OUT / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)
            print(f"termos: {name}")


def apply_hardcoded():
    catalog = json.loads((TR / "catalog-hardcoded.json").read_text())
    lib = bytearray((ORIG / "z3/libgameDSO.arm32").read_bytes())
    changed = 0
    for e in catalog:
        if e["pt"] == e["en"]:
            continue
        vaddr = int(e["vaddr"], 16)
        en = e["en"].encode("utf-8")
        assert lib[vaddr:vaddr + len(en)] == en, e
        pt = e["pt"].encode("utf-8")
        assert len(pt) <= e["max_bytes"], e
        lib[vaddr:vaddr + e["max_bytes"] + 1] = pt + b"\0" * (e["max_bytes"] + 1 - len(pt))
        changed += 1
    dest = OUT / "z3/libgameDSO.arm32"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(bytes(lib))
    print(f"textos fixos aplicados: {changed}")

if __name__ == "__main__":
    main()
    apply_hardcoded()
