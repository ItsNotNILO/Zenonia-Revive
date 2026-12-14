#!/usr/bin/env python3
"""Ferramentas para os .zt1 do Zenonia 2 1.0.5.

Formato externo confirmado:
  u32 tamanho do arquivo comprimido
  u32 tamanho descomprimido
  zlib(payload)

Payload GST (assets/data/eng/Str*.zt1):
  char[4] "GST\\x01"
  u16 count
  u16 offsets[count + 1]   # último offset é sentinela = len(payload)
  strings NUL-terminadas nos offsets
"""
from __future__ import annotations

import argparse
import json
import struct
import zipfile
import zlib
from pathlib import Path


def unpack_zt1(data: bytes) -> bytes:
    if len(data) < 8:
        raise ValueError("zt1 curto demais")
    comp_size, raw_size = struct.unpack_from("<II", data, 0)
    if comp_size != len(data):
        raise ValueError(f"tamanho comprimido {comp_size} != arquivo {len(data)}")
    payload = zlib.decompress(data[8:])
    if len(payload) != raw_size:
        raise ValueError(f"tamanho raw {raw_size} != descomprimido {len(payload)}")
    return payload


def pack_zt1(payload: bytes, level: int = 9) -> bytes:
    comp = zlib.compress(payload, level)
    return struct.pack("<II", len(comp) + 8, len(payload)) + comp


def parse_gst(payload: bytes) -> list[bytes]:
    if payload[:4] != b"GST\x01":
        raise ValueError(f"magic GST inesperado: {payload[:4]!r}")
    count = struct.unpack_from("<H", payload, 4)[0]
    offsets = struct.unpack_from(f"<{count + 1}H", payload, 6)
    if offsets[0] != 6 + 2 * (count + 1):
        raise ValueError(f"primeiro offset {offsets[0]} inesperado")
    if offsets[-1] != len(payload):
        raise ValueError(f"sentinela {offsets[-1]} != len {len(payload)}")
    out: list[bytes] = []
    for start, end in zip(offsets, offsets[1:]):
        chunk = payload[start:end]
        if not chunk.endswith(b"\x00"):
            raise ValueError(f"string sem NUL em {start}")
        out.append(chunk[:-1])
    return out


def build_gst(strings: list[bytes]) -> bytes:
    count = len(strings)
    pos = 6 + 2 * (count + 1)
    offsets: list[int] = []
    body = bytearray()
    for s in strings:
        offsets.append(pos)
        body += s + b"\x00"
        pos += len(s) + 1
    offsets.append(pos)
    if pos > 0xFFFF:
        raise ValueError(f"payload GST grande demais para offsets u16: {pos}")
    return b"GST\x01" + struct.pack("<H", count) + struct.pack(f"<{count + 1}H", *offsets) + bytes(body)


def parse_script_output(payload: bytes) -> list[bytes]:
    """assets/script/eng/output.zt1: u32 count, u32 offsets[count], strings."""
    count = struct.unpack_from("<I", payload, 0)[0]
    offsets = struct.unpack_from(f"<{count}I", payload, 4)
    if offsets[0] != 4 + 4 * count:
        raise ValueError(f"primeiro offset de script {offsets[0]} inesperado")
    out: list[bytes] = []
    for start in offsets:
        end = payload.find(b"\x00", start)
        if end < 0:
            raise ValueError(f"string de script sem NUL em {start}")
        out.append(payload[start:end])
    return out


def build_script_output(strings: list[bytes]) -> bytes:
    pos = 4 + 4 * len(strings)
    offsets: list[int] = []
    body = bytearray()
    for s in strings:
        offsets.append(pos)
        body += s + b"\x00"
        pos += len(s) + 1
    return struct.pack("<I", len(strings)) + struct.pack(f"<{len(strings)}I", *offsets) + bytes(body)


def decode_best(raw: bytes) -> str:
    for enc in ("utf-8", "euc-kr", "cp1252"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("latin1")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("apk")
    ap.add_argument("--out", default="translation/catalog-gst.json")
    args = ap.parse_args()

    apk = Path(args.apk)
    catalog: dict[str, list[dict[str, object]]] = {}
    checked = 0
    total_strings = 0
    nonempty = 0
    total_chars = 0

    with zipfile.ZipFile(apk) as z:
        names = sorted(
            n for n in z.namelist()
            if n.startswith("assets/data/eng/Str") and n.endswith(".zt1")
        )
        for name in names:
            payload = unpack_zt1(z.read(name))
            strings = parse_gst(payload)
            rebuilt = build_gst(strings)
            if rebuilt != payload:
                raise SystemExit(f"ida-e-volta GST falhou: {name}")
            # O zlib pode diferir do original; o payload tem que ser idêntico.
            if unpack_zt1(pack_zt1(payload)) != payload:
                raise SystemExit(f"ida-e-volta zt1 falhou: {name}")
            checked += 1
            rows = []
            for i, raw in enumerate(strings):
                text = decode_best(raw)
                rows.append({"index": i, "en": text, "pt": "", "bytes": len(raw)})
                total_strings += 1
                if raw:
                    nonempty += 1
                    total_chars += len(text)
            catalog[name] = rows

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(catalog, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"arquivos GST: {checked}")
    print(f"strings: {total_strings} ({nonempty} não vazias, {total_chars} caracteres)")
    print(f"catálogo: {out}")

    with zipfile.ZipFile(apk) as z:
        payload = unpack_zt1(z.read("assets/script/eng/output.zt1"))
    strings = parse_script_output(payload)
    if build_script_output(strings) != payload:
        raise SystemExit("ida-e-volta output.zt1 falhou")
    rows = [
        {"index": i, "en": decode_best(raw), "pt": "", "bytes": len(raw)}
        for i, raw in enumerate(strings)
    ]
    script_out = out.with_name("catalog-script.json")
    script_out.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"script output.zt1: {len(strings)} strings "
        f"({sum(bool(s) for s in strings)} não vazias, {sum(len(s) for s in strings)} bytes)"
    )
    print(f"catálogo script: {script_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
