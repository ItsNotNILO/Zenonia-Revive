#!/usr/bin/env python3
"""Corrige as setas do seletor do Zenonia 1 - Rebuild (ã/ê no lugar de </>).

Causa: a tradução PT-BR usa codificação substituta na fonte editada
(`<` = ã, `>` = ê, ver docs/traducao-status.md). As setas do seletor são
strings hardcoded no ELF32 embutido usando justamente `<` e `>`, então
elas desenham ã e ê (prints do Danilo em 2026-12-14: "ã Paladino ê",
"Sound ã 4 ê").

Correção em duas partes, sem tocar nos acentos:

1. Lib: troca `<`/`>` por `[`/`]` só nas 6 strings de seletor/seta do
   .rodata do guest (offsets na lib arm64, ELF embutido em 0x427d0):
   as strings soltas ">" e "<", os formatos "<   %s   >",
   "<          >", "<       >" e as duas setas "->(... UP)".
   Nenhuma outra string é tocada — os `<`/`>` que são ã/ê nos textos
   hardcoded ("Miss<o", "Voc>") ficam como estão.

2. Fontes (--fontes): redesenha os glifos de `[` e `]` como setas
   (chevrons) nas duas fontes 5x11 (tahoma_5_11.ft2 e
   synGulimAsc5_11.ft2, 660 bytes, glifos de 7 bytes p/ códigos 33-126).
   Efeito colateral conhecido: os 14 textos dos catálogos que usam
   colchetes de verdade ("[lv16] Desafiante", "[bip...]", "[%s] Obtido")
   passam a mostrar <lv16>, <bip...>, <%s> — legível e sem precisar
   reconstruir tabelas.

Sem --fontes, o resultado é o seletor com colchetes: "[ Paladino ]".

Uso:
  patch_setas.py libgameDSO.so libgameDSO-setas.so
  patch_setas.py libgameDSO.so libgameDSO-setas.so --fontes pasta_fontes_extraidas

Com --fontes, as fontes patchadas são escritas na mesma pasta com
sufixo "-setas" (ex.: tahoma_5_11-setas.ft2). Não monta APK.
"""
import argparse
import pathlib
import sys

# (offset na lib, bytes esperados, bytes novos)
PATCHES_LIB = [
    (0x1731E2, b">\x00<\x00", b"]\x00[\x00"),                      # strings soltas
    (0x170D09, b"!C!cFFFF00<   %s   >", b"!C!cFFFF00[   %s   ]"),
    (0x173347, b"<          >", b"[          ]"),
    (0x17335F, b"<       >", b"[       ]"),
    (0x17320A, b"->(attack", b"-](attack"),
    (0x173236, b"->(%s UP)", b"-](%s UP)"),
]

FONTES = ["tahoma_5_11.ft2", "synGulimAsc5_11.ft2"]

# Chevrons 5x11 (linhas de cima p/ baixo), traço de 2 px.
SETA_ESQ = [
    ".....",
    "...##",
    "..##.",
    ".##..",
    "##...",
    "#....",
    "##...",
    ".##..",
    "..##.",
    "...##",
    ".....",
]
SETA_DIR = [linha[::-1] for linha in SETA_ESQ]


def pack_glyph(rows, w=5, h=11):
    bits = 0
    for linha in rows:
        assert len(linha) == w
        for px in linha:
            bits = (bits << 1) | (px == "#")
    return (bits << (56 - w * h)).to_bytes(7, "big")


def patch_lib(entrada, saida):
    data = bytearray(open(entrada, "rb").read())
    for off, esperado, novo in PATCHES_LIB:
        atual = bytes(data[off:off + len(esperado)])
        if atual != esperado:
            print(f"ERRO: offset {off:#x}: esperado {esperado!r}, achei {atual!r}")
            return 1
        data[off:off + len(novo)] = novo
        print(f"patch lib {off:#x}: {esperado!r} -> {novo!r}")
    open(saida, "wb").write(data)
    print(f"ok: {saida} ({len(data)} bytes)")
    return 0


def patch_fonte(caminho):
    data = bytearray(caminho.read_bytes())
    if len(data) != 660 or (data[0], data[1]) != (5, 11):
        print(f"ERRO: {caminho.name}: formato inesperado ({len(data)} bytes)")
        return 1
    for codigo, rows in ((ord("["), SETA_ESQ), (ord("]"), SETA_DIR)):
        off = 2 + (codigo - 33) * 7
        data[off:off + 7] = pack_glyph(rows)
    saida = caminho.with_name(caminho.stem + "-setas" + caminho.suffix)
    saida.write_bytes(data)
    print(f"ok: {saida} (glifos [ e ] viraram setas)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("entrada", help="libgameDSO.so extraída do APK")
    ap.add_argument("saida", help="lib patchada")
    ap.add_argument("--fontes", type=pathlib.Path, default=None,
                    help="pasta com as fontes .ft2 extraídas; redesenha [ e ] como setas")
    args = ap.parse_args()

    rc = patch_lib(args.entrada, args.saida)
    if rc:
        return rc
    if args.fontes:
        for nome in FONTES:
            rc = patch_fonte(args.fontes / nome)
            if rc:
                return rc
    return 0


if __name__ == "__main__":
    sys.exit(main())
