#!/usr/bin/env python3
"""Ferramentas para os .zt1/.dlg do Zenonia 1 (versão final PT-BR).

Formatos confirmados contra o APK final (Zenonia1_0_p0k1.apk):
  .zt1: u32 tamanho comprimido + u32 tamanho descomprimido + zlib(payload)
  GST (assets/data/Str*.zt1): "GST\\x01" + u16 count + u16 offsets[count+1]
       + strings NUL-terminadas
  output.dlg (assets/script/output.dlg, sem compressão):
       u32 count + u32 offsets[count] + strings NUL-terminadas

Acentos: a tradução PT-BR usa codificação substituta — a fonte editada do
jogo desenha o glifo acentuado no código ASCII correspondente:

  < = ã    & = á    > = ê    = = é    | = ç    ^ = ó
  \\ = í    + = à    { = ú    _ = ô    ` = õ

Nos catálogos JSON o texto fica legível em UTF-8 (decode_text); ao
reaplicar, encode_text volta para a codificação substituta. Textos que
ficaram em coreano (bytes altos) são decodificados como EUC-KR nos
catálogos e recodificados como EUC-KR ao reaplicar.
"""
from __future__ import annotations

import struct
import zlib

SUBSTITUTE = {
    "<": "ã",
    "&": "á",
    ">": "ê",
    "=": "é",
    "|": "ç",
    "^": "ó",
    "\\": "í",
    "+": "à",
    "{": "ú",
    "_": "ô",
    "`": "õ",
}
REVERSE = {v: k for k, v in SUBSTITUTE.items()}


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


def parse_dlg(data: bytes) -> list[bytes]:
    """assets/script/output.dlg: u32 count, u32 offsets[count], strings."""
    count = struct.unpack_from("<I", data, 0)[0]
    offsets = struct.unpack_from(f"<{count}I", data, 4)
    if offsets[0] != 4 + 4 * count:
        raise ValueError(f"primeiro offset de dlg {offsets[0]} inesperado")
    out: list[bytes] = []
    for start in offsets:
        end = data.find(b"\x00", start)
        if end < 0:
            raise ValueError(f"string de dlg sem NUL em {start}")
        out.append(data[start:end])
    return out


def build_dlg(strings: list[bytes]) -> bytes:
    pos = 4 + 4 * len(strings)
    offsets: list[int] = []
    body = bytearray()
    for s in strings:
        offsets.append(pos)
        body += s + b"\x00"
        pos += len(s) + 1
    return struct.pack("<I", len(strings)) + struct.pack(f"<{len(strings)}I", *offsets) + bytes(body)


def decode_text(raw: bytes) -> str:
    """Bytes do jogo -> texto legível (UTF-8 nos catálogos)."""
    if any(b >= 0x80 for b in raw):
        # Sobras em coreano: EUC-KR, sem codificação substituta.
        return raw.decode("euc-kr", errors="replace")
    return "".join(SUBSTITUTE.get(ch, ch) for ch in raw.decode("latin1"))


def encode_text(text: str) -> bytes:
    """Texto legível -> bytes do jogo (codificação substituta / EUC-KR)."""
    if any("\uac00" <= ch <= "\ud7a3" for ch in text):
        return text.encode("euc-kr")
    return "".join(REVERSE.get(ch, ch) for ch in text).encode("latin1")
