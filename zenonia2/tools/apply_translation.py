#!/usr/bin/env python3
"""Apply PT-BR catalogs into build/assets/game (local test APKs only).
GST + script dialogues + Xls tables, encoded latin1 (native ISO-8859-1
font path, docs/fonte-acentos.md). Run prepare-assets.sh first to reset
assets to the originals, then this, then make_iso_font.py.
"""
import json, pathlib, sys, unicodedata
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from zt1 import unpack_zt1, pack_zt1, parse_gst, build_gst, parse_script_output, build_script_output
from xls import TEXT_FIELDS, parse_gxl

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = ROOT / "build/assets/game"
TR = ROOT / "translation"

def enc(s):
    # Accent glyphs render broken on device (ISO font path not activating);
    # strip accents until font is fixed.
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return s.encode("ascii", "replace")

def main():
    total = 0
    catalog = json.loads((TR / "catalog-gst.json").read_text())
    for rel, entries in catalog.items():
        target = ASSETS / rel.removeprefix("assets/")
        if not target.exists(): continue
        strings = parse_gst(unpack_zt1(target.read_bytes()))
        changed = 0
        for e in entries:
            if e["pt"] and e["index"] < len(strings):
                strings[e["index"]] = enc(e["pt"]); changed += 1
        if changed:
            payload = build_gst(strings)
            assert parse_gst(payload) == strings
            target.write_bytes(pack_zt1(payload)); total += changed
    print(f"GST: {total}")

    script = json.loads((TR / "catalog-script.json").read_text())
    target = ASSETS / "script/eng/output.zt1"
    strings = parse_script_output(unpack_zt1(target.read_bytes()))
    changed = 0
    for e in script:
        if e["pt"] and e["index"] < len(strings):
            strings[e["index"]] = enc(e["pt"]); changed += 1
    payload = build_script_output(strings)
    assert parse_script_output(payload) == strings
    target.write_bytes(pack_zt1(payload))
    print(f"script: {changed}")

    xls = json.loads((TR / "catalog-xls.json").read_text())
    changed = 0
    for name, entries in xls.items():
        target = ASSETS / "data/eng" / name
        payload = bytearray(unpack_zt1(target.read_bytes()))
        stride, cols, rows, header = parse_gxl(bytes(payload))
        for e in entries:
            if not e["pt"]: continue
            encoded = enc(e["pt"])
            width = TEXT_FIELDS[name][e["field"]][1]
            assert len(encoded) <= width - 1, (name, e)
            start = header + e["row"] * stride + e["offset"]
            payload[start:start+width] = encoded + b"\0" * (width - len(encoded))
            changed += 1
        target.write_bytes(pack_zt1(bytes(payload)))
    print(f"Xls: {changed}")

if __name__ == "__main__":
    main()
