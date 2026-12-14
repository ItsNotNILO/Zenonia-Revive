#!/usr/bin/env python3
"""Formatos .zt1/.dlg/GXL do Zenonia 3 (mesma família do Zenonia 2)."""
import struct, zlib

def unpack_zt1(data: bytes) -> bytes:
    # Alguns arquivos retraduzidos têm comp_size sem os 8 do cabeçalho.
    return zlib.decompress(data[8:])

def pack_zt1(payload: bytes) -> bytes:
    comp = zlib.compress(payload, 9)
    return struct.pack("<II", len(comp) + 8, len(payload)) + comp

def parse_script(payload: bytes):
    count = struct.unpack_from("<I", payload, 0)[0]
    offsets = struct.unpack_from(f"<{count}I", payload, 4)
    out = []
    for start in offsets:
        end = payload.find(b"\0", start)
        out.append(payload[start:end])
    return out

def build_script(strings):
    pos = 4 + 4 * len(strings)
    offsets, body = [], bytearray()
    for s in strings:
        offsets.append(pos)
        body += s + b"\0"
        pos += len(s) + 1
    return struct.pack("<I", len(strings)) + struct.pack(f"<{len(strings)}I", *offsets) + bytes(body)

def parse_gxl(payload):
    assert payload[:4] == b"GXL\x01"
    stride, cols, rows = struct.unpack("<3H", payload[4:10])
    header = 10 + cols
    assert header + stride * rows == len(payload)
    return stride, cols, rows, header

# arquivo -> [(offset, largura)] campos de texto (inferidos da densidade
# de bytes não-zero por coluna; próximo campo numérico marca o fim)
TEXT_FIELDS = {
    "XlsItem.zt1": [(2, 50)],
    "XlsSkill.zt1": [(0, 43)],
    "XlsMap.zt1": [(0, 58)],
    "XlsPCNew.zt1": [(0, 36)],
    "XlsSetItem.zt1": [(4, 22)],
    "XlsChargeItem.zt1": [(7, 80)],
    "XlsNPC.zt1": [(1, 47)],
    "XlsChar.zt1": [(0, 38)],
    "XlsQUEST.zt1": [(0, 60)],
}
