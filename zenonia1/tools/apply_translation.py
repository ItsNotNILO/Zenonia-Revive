#!/usr/bin/env python3
"""Extrai, reaplica e valida a tradução PT-BR do Zenonia 1.

Uso:
  python3 apply_translation.py extract <apk> [--out translation/]
      Lê as tabelas do APK final e gera catalog-gst.json,
      catalog-script.json e catalog-xls.json (texto legível em UTF-8,
      acentos decodificados da codificação substituta).
  python3 apply_translation.py apply <apk> [--catalogs translation/] --out <dir>
      Reaplica os catálogos e grava as tabelas reconstruídas em
      <dir>/assets/... (só as tabelas de texto, nenhum outro asset).
  python3 apply_translation.py validate <apk> [--catalogs translation/]
      Round-trip: reaplicar os catálogos tem que reproduzir os payloads
      do APK byte a byte (GST, output.dlg e Xls).

Só textos traduzidos entram nos catálogos; nenhum asset do jogo é
copiado para o repositório.
"""
from __future__ import annotations

import argparse
import json
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import xls  # noqa: E402
from zt1 import (  # noqa: E402
    build_dlg, build_gst, decode_text, encode_text, pack_zt1,
    parse_dlg, parse_gst, unpack_zt1,
)

GST_PREFIX = "assets/data/Str"
DLG_NAME = "assets/script/output.dlg"


def gst_names(z: zipfile.ZipFile) -> list[str]:
    return sorted(n for n in z.namelist()
                  if n.startswith(GST_PREFIX) and n.endswith(".zt1"))


def extract(apk: Path, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(apk) as z:
        catalog_gst = {}
        for name in gst_names(z):
            strings = parse_gst(unpack_zt1(z.read(name)))
            catalog_gst[name] = [
                {"index": i, "pt": decode_text(raw), "bytes": len(raw)}
                for i, raw in enumerate(strings)
            ]
        strings = parse_dlg(z.read(DLG_NAME))
        catalog_script = [
            {"index": i, "pt": decode_text(raw), "bytes": len(raw)}
            for i, raw in enumerate(strings)
        ]
        catalog_xls = xls.extract_catalog(xls.payloads_from_apk(z))
    for filename, catalog in [("catalog-gst.json", catalog_gst),
                              ("catalog-script.json", catalog_script),
                              ("catalog-xls.json", catalog_xls)]:
        (out / filename).write_text(
            json.dumps(catalog, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{filename}: gravado em {out}")
    gst_total = sum(len(v) for v in catalog_gst.values())
    gst_filled = sum(1 for v in catalog_gst.values() for e in v if e["pt"])
    xls_total = sum(len(v) for v in catalog_xls.values())
    print(f"GST: {len(catalog_gst)} arquivos, {gst_total} slots ({gst_filled} preenchidos)")
    print(f"script: {len(catalog_script)} strings "
          f"({sum(1 for e in catalog_script if e['pt'])} preenchidas)")
    print(f"Xls: {xls_total} campos de texto")


def load_catalogs(catalogs: Path):
    gst = json.loads((catalogs / "catalog-gst.json").read_text(encoding="utf-8"))
    script = json.loads((catalogs / "catalog-script.json").read_text(encoding="utf-8"))
    xls_catalog = json.loads((catalogs / "catalog-xls.json").read_text(encoding="utf-8"))
    return gst, script, xls_catalog


def rebuilt_tables(apk: Path, catalogs: Path) -> dict[str, bytes]:
    """Nome no APK -> bytes reconstruídos a partir dos catálogos."""
    catalog_gst, catalog_script, catalog_xls = load_catalogs(catalogs)
    out: dict[str, bytes] = {}
    for name, rows in catalog_gst.items():
        strings = [encode_text(e["pt"]) for e in sorted(rows, key=lambda e: e["index"])]
        out[name] = pack_zt1(build_gst(strings))
    strings = [encode_text(e["pt"]) for e in sorted(catalog_script, key=lambda e: e["index"])]
    out[DLG_NAME] = build_dlg(strings)
    with zipfile.ZipFile(apk) as z:
        payloads = xls.apply_catalog(xls.payloads_from_apk(z), catalog_xls)
    for name, data in xls.pack_tables(payloads).items():
        out[f"assets/data/{name}"] = data
    return out


def apply(apk: Path, catalogs: Path, out: Path) -> None:
    for name, data in rebuilt_tables(apk, catalogs).items():
        dest = out / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        print(f"{name}: {len(data)} bytes")


def validate(apk: Path, catalogs: Path) -> int:
    rebuilt = rebuilt_tables(apk, catalogs)
    failures = 0
    with zipfile.ZipFile(apk) as z:
        for name, data in sorted(rebuilt.items()):
            original = z.read(name)
            if name.endswith(".zt1"):
                same = unpack_zt1(data) == unpack_zt1(original)
                kind = "payload"
            else:
                same = data == original
                kind = "arquivo"
            print(f"{'OK ' if same else 'FALHOU'} {name} ({kind} idêntico: {same})")
            failures += 0 if same else 1
    print("round-trip completo" if not failures else f"{failures} tabela(s) divergiram")
    return 1 if failures else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("command", choices=["extract", "apply", "validate"])
    ap.add_argument("apk")
    ap.add_argument("--out", default=None)
    ap.add_argument("--catalogs", default=str(Path(__file__).parent.parent / "translation"))
    args = ap.parse_args()
    apk = Path(args.apk)
    if args.command == "extract":
        extract(apk, Path(args.out or args.catalogs))
        return 0
    if args.command == "apply":
        if not args.out:
            ap.error("apply precisa de --out <dir>")
        apply(apk, Path(args.catalogs), Path(args.out))
        return 0
    return validate(apk, Path(args.catalogs))


if __name__ == "__main__":
    raise SystemExit(main())
