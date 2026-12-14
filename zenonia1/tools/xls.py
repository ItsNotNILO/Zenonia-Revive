#!/usr/bin/env python3
"""Tabelas Xls (GXL) do Zenonia 1 (versão final PT-BR).

Formato (validado contra as 10 tabelas assets/data/Xls*.zt1 do APK final):
  'GXL\\x01' + u16 record_size + u16 cols + u16 rows + cols bytes de tipos
  de coluna, depois rows * record_size bytes de registros fixos.
Nos tipos, 0/1/2/4 são campos numéricos desse tamanho (0 = 1 byte) e um
valor >= 10 marca coluna de texto; a largura do texto é o que sobra do
registro depois dos campos numéricos. Texto vive em campo fixo com
preenchimento NUL, então a tradução precisa caber na largura em bytes
(na codificação substituta, 1 byte por caractere acentuado).
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from zt1 import decode_text, encode_text, pack_zt1, unpack_zt1  # noqa: E402

# arquivo -> [(offset no registro, largura do campo)] campos de texto
TEXT_FIELDS = {
    "XlsChar.zt1": [(0, 17)],
    "XlsChargeItem.zt1": [(7, 49)],
    "XlsItem.zt1": [(1, 27)],
    "XlsMap.zt1": [(0, 30)],
    "XlsNPC.zt1": [(1, 18)],
    "XlsQUEST.zt1": [(1, 22)],
    "XlsSetItem.zt1": [(0, 8), (11, 71)],
    "XlsSkill.zt1": [(0, 22)],
}
# XlsBalance.zt1 e XlsPCAction.zt1 não têm campo de texto.


def parse_gxl(payload: bytes) -> tuple[int, int, int, int]:
    if payload[:4] != b"GXL\x01":
        raise ValueError(f"magic GXL inesperado: {payload[:4]!r}")
    stride, cols, rows = struct.unpack_from("<3H", payload, 4)
    header = 10 + cols
    if header + stride * rows != len(payload):
        raise ValueError(f"GXL não fecha: header {header} + {stride}*{rows} != {len(payload)}")
    return stride, cols, rows, header


def field_raw(record: bytes, offset: int, width: int) -> bytes:
    raw = record[offset:offset + width]
    end = raw.find(b"\x00")
    return raw[:end] if end >= 0 else raw


def extract_catalog(payloads: dict[str, bytes]) -> dict[str, list[dict]]:
    catalog: dict[str, list[dict]] = {}
    for name, fields in TEXT_FIELDS.items():
        payload = payloads[name]
        stride, _cols, rows, header = parse_gxl(payload)
        entries = []
        for row in range(rows):
            record = payload[header + row * stride:header + (row + 1) * stride]
            for fi, (offset, width) in enumerate(fields):
                raw = field_raw(record, offset, width)
                if raw.strip():
                    entries.append({
                        "row": row, "field": fi, "offset": offset,
                        "max_bytes": width - 1, "pt": decode_text(raw),
                    })
        catalog[name] = entries
    return catalog


def apply_catalog(payloads: dict[str, bytes], catalog: dict[str, list[dict]]) -> dict[str, bytes]:
    """Reescreve as tabelas com o texto do catálogo; valida larguras."""
    out: dict[str, bytes] = {}
    for name, fields in TEXT_FIELDS.items():
        payload = bytearray(payloads[name])
        stride, _cols, _rows, header = parse_gxl(bytes(payload))
        for entry in catalog.get(name, []):
            encoded = encode_text(entry["pt"])
            width = fields[entry["field"]][1]
            if len(encoded) > width - 1:
                raise ValueError(
                    f"{name} linha {entry['row']}: {entry['pt']!r} tem "
                    f"{len(encoded)} bytes, campo comporta {width - 1}")
            start = header + entry["row"] * stride + entry["offset"]
            payload[start:start + width] = encoded + b"\x00" * (width - len(encoded))
        out[name] = bytes(payload)
    return out


def payloads_from_apk(z) -> dict[str, bytes]:
    return {name: unpack_zt1(z.read(f"assets/data/{name}")) for name in TEXT_FIELDS}


def pack_tables(payloads: dict[str, bytes]) -> dict[str, bytes]:
    return {name: pack_zt1(payload) for name, payload in payloads.items()}
