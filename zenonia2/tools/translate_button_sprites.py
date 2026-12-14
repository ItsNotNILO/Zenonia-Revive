#!/usr/bin/env python3
"""Traduz o texto embutido nos sprites de botão do Zenonia 2 (button.pzx):
BACK -> VOLTAR, SKIP -> PULAR, RESET -> ZERAR.

ORDEM DE EXECUÇÃO (importante): rode DEPOIS de tools/prepare-assets.sh,
porque o prepare-assets sobrescreve build/assets/ inteiro a partir do APK
original (inclusive ui/button.pzx em inglês). Fluxo:
    tools/prepare-assets.sh
    python3 tools/translate_button_sprites.py
    tools/build-apk.sh ...

O script é idempotente o bastante para rodar de novo sobre o arquivo já
traduzido (redesenha os mesmos módulos), mas o caminho suportado é sempre
a partir do button.pzx original extraído pelo prepare-assets.

Formato .pzx (docs/controles-originais.md §4, conferido byte a byte):
  header 22 bytes (magic PZX\\x01, u32 offset da seção de módulos,
  u32 19, u32 16, u8 tipo=1, u16 0, u8 '1', u16 nº de frames),
  tabela de frames+1 u32 (offsets na seção de frames descomprimida),
  u32 tamanho comprimido + zlib da seção de frames,
  cabeçalho da seção de módulos: u32 desconhecido (preservado; talvez
  tamanho de buffer — dimensões dos módulos não mudam), u32 tamanho
  descomprimido, u32 tamanho comprimido, zlib da seção de módulos.
Seção de módulos: tabela de u32 offsets (1º valor = tamanho da tabela),
cada módulo = u8 palCount + paleta RGB565 LE + cabeçalho de 16 bytes
(u16 w, u16 h, u8 2, 'CD CD CD', u32 tamanho do RLE, u32 0) + RLE por
linha ([len][kind]: 0x00 pula transparentes, 0x80 literais de paleta,
FE FF fim de linha, FF FF fim do módulo).

Módulos alterados (dimensões e paletas preservadas):
  2 texto BACK (33x9)   -> VOLTAR
  3 placa BACK (39x15)  -> VOLTAR sobre o fundo dourado original
  11 texto SKIP (29x9)  -> PULAR
  12 placa SKIP (35x15) -> PULAR
  21 texto RESET (40x9) -> ZERAR  (RESETAR, 7 letras, não cabe legível)
  22 placa RESET (46x15)-> ZERAR

Largura: as letras originais têm ~7px de largura com pitch ~8px
(BACK=33px p/ 4 letras). VOLTAR (6) e PULAR (5) não cabem nesse tamanho
nas placas originais, então o texto é redesenhado com uma fonte bitmap
4x7 desenhada por código (branco com sombra cinza-escura deslocada,
como o original: núcleo branco, sombra embaixo/à direita), sem
espaçamento extra entre letras: VOLTAR=29px em 33, PULAR=24px em 29,
ZERAR=24px centralizado em 40. Altura 7px + sombra = 8, igual ao
original (letras nas linhas 0-6, sombra na 7).

Nas placas, o texto antigo é apagado detectando pixels dessaturados
(cinza/branco do texto) no interior — o fundo é dourado saturado e a
borda é preta — e preenchendo com a cor dourada mediana da linha;
depois o texto novo é desenhado no mesmo deslocamento (3,3).

Validação: reparseia o arquivo gravado, confere estrutura/RLE de todos
os módulos e renderiza PNGs de conferência em build/ui-sprites/check-*.png
(módulos alterados ampliados 8x sobre fundo escuro e sobre placa vazia).
"""
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PZX = ROOT / "build/assets/game/ui/button.pzx"
CHECK_DIR = ROOT / "build/ui-sprites"

# Fonte bitmap 5x7 (linhas de 5 bits). Só as letras necessárias.
GLYPHS = {
    "A": ["0110", "1001", "1001", "1111", "1001", "1001", "1001"],
    "E": ["1111", "1000", "1000", "1110", "1000", "1000", "1111"],
    "L": ["1000", "1000", "1000", "1000", "1000", "1000", "1111"],
    "O": ["0110", "1001", "1001", "1001", "1001", "1001", "0110"],
    "P": ["1110", "1001", "1001", "1110", "1000", "1000", "1000"],
    "R": ["1110", "1001", "1001", "1110", "1010", "1001", "1001"],
    "T": ["1111", "0110", "0110", "0110", "0110", "0110", "0110"],
    "U": ["1001", "1001", "1001", "1001", "1001", "1001", "0110"],
    "V": ["1001", "1001", "1001", "1001", "1001", "0110", "0110"],
    "Z": ["1111", "0001", "0010", "0110", "0100", "1000", "1111"],
}
GLYPH_W, GLYPH_H, TRACKING = 4, 7, 1

# módulo -> (palavra, é placa?)
TARGETS = {
    2: ("VOLTAR", False),
    3: ("VOLTAR", True),
    11: ("PULAR", False),
    12: ("PULAR", True),
    21: ("ZERAR", False),
    22: ("ZERAR", True),
}


def rgb565(c):
    return ((c >> 11 & 31) * 255 // 31, (c >> 5 & 63) * 255 // 63,
            (c & 31) * 255 // 31)


def nearest(palette, target):
    """Índice da cor da paleta mais perto de target (ignora o 0=transparente)."""
    best, best_d = 1, None
    for i in range(1, len(palette)):
        r, g, b = rgb565(palette[i])
        d = (r - target[0]) ** 2 + (g - target[1]) ** 2 + (b - target[2]) ** 2
        if best_d is None or d < best_d:
            best, best_d = i, d
    return best


class Module:
    def __init__(self, raw):
        self.pal_count = raw[0]
        self.palette = [struct.unpack_from("<H", raw, 1 + 2 * k)[0]
                        for k in range(self.pal_count)]
        hdr = 1 + 2 * self.pal_count
        self.w, self.h = struct.unpack_from("<HH", raw, hdr)
        self.hdr_tail = raw[hdr + 4:hdr + 8]  # u8 2 + CD CD CD
        self.grid = [[0] * self.w for _ in range(self.h)]
        p, x, y = hdr + 16, 0, 0
        while True:
            ln, kind = raw[p], raw[p + 1]
            p += 2
            if ln == 0xFF and kind == 0xFF:
                break
            if ln == 0xFE and kind == 0xFF:
                y += 1
                x = 0
            elif kind == 0x00:
                x += ln
            elif kind == 0x80:
                for k in range(ln):
                    self.grid[y][x] = raw[p + k]
                    x += 1
                p += ln
            else:
                raise ValueError(f"RLE kind desconhecido {kind:#x}")
        assert y in (self.h - 1, self.h) and x in (0, self.w), "RLE não fecha o módulo"

    def encode(self):
        out = bytearray()
        out.append(self.pal_count)
        for c in self.palette:
            out += struct.pack("<H", c)
        rle = bytearray()
        for y, row in enumerate(self.grid):
            x = 0
            while x < self.w:
                if row[x] == 0:
                    run = 0
                    while x + run < self.w and row[x + run] == 0 and run < 255:
                        run += 1
                    rle += bytes([run, 0x00])
                    x += run
                else:
                    run = 0
                    while x + run < self.w and row[x + run] != 0 and run < 255:
                        run += 1
                    rle += bytes([run, 0x80]) + bytes(row[x:x + run])
                    x += run
            rle += b"\xfe\xff"  # fim de linha (inclusive a última, como o original)
        rle += b"\xff\xff"  # fim do módulo
        out += struct.pack("<HH", self.w, self.h) + self.hdr_tail
        out += struct.pack("<II", len(rle), 0) + rle
        return bytes(out)


def parse_pzx(data):
    assert data[:4] == b"PZX\x01", "magic inválido"
    mod_section_off = struct.unpack_from("<I", data, 4)[0]
    n_frames = struct.unpack_from("<H", data, 20)[0]
    pos = 22 + 4 * (n_frames + 1)
    frames_clen = struct.unpack_from("<I", data, pos)[0]
    frames = zlib.decompress(data[pos + 4:pos + 4 + frames_clen])
    mpos = pos + 4 + frames_clen
    assert mpos == mod_section_off, (mpos, mod_section_off)
    unknown, mods_dlen, mods_clen = struct.unpack_from("<III", data, mpos)
    mods_raw = zlib.decompress(data[mpos + 12:mpos + 12 + mods_clen])
    assert len(mods_raw) == mods_dlen
    assert mpos + 12 + mods_clen == len(data)
    table_len = struct.unpack_from("<I", mods_raw, 0)[0]
    n = table_len // 4
    offsets = struct.unpack_from("<%dI" % n, mods_raw, 0)
    modules = []
    for i, o in enumerate(offsets):
        end = offsets[i + 1] if i + 1 < n else len(mods_raw)
        modules.append(Module(mods_raw[o:end]))
    return {
        "header": data[:22],
        "frame_offsets": data[22:pos],
        "frames": frames,
        "unknown": unknown,
        "modules": modules,
    }


def build_pzx(parsed):
    mods_raw = bytearray()
    offsets = []
    body = bytearray()
    table_len = 4 * len(parsed["modules"])
    for m in parsed["modules"]:
        offsets.append(table_len + len(body))
        body += m.encode()
    for o in offsets:
        mods_raw += struct.pack("<I", o)
    mods_raw += body
    frames_c = zlib.compress(parsed["frames"], 9)
    mods_c = zlib.compress(bytes(mods_raw), 9)
    head = bytearray(parsed["header"] + parsed["frame_offsets"])
    head += struct.pack("<I", len(frames_c)) + frames_c
    # offset da seção de módulos no header
    struct.pack_into("<I", head, 4, len(head))
    head += struct.pack("<III", parsed["unknown"], len(mods_raw), len(mods_c))
    return bytes(head) + mods_c


def draw_word(module, word, ox, oy):
    """Desenha a palavra com sombra; devolve a largura usada."""
    white = nearest(module.palette, (255, 255, 255))
    shadow = nearest(module.palette, (49, 48, 49))
    width = len(word) * (GLYPH_W + TRACKING) - TRACKING
    # sombra primeiro (deslocada +1,+1), depois o núcleo branco
    for dx, dy, idx in ((1, 1, shadow), (0, 0, white)):
        for n, ch in enumerate(word):
            gx = ox + n * (GLYPH_W + TRACKING) + dx
            for row_i, row in enumerate(GLYPHS[ch]):
                for col_i, bit in enumerate(row):
                    if bit == "1":
                        x, y = gx + col_i, oy + row_i + dy
                        if 0 <= x < module.w and 0 <= y < module.h:
                            module.grid[y][x] = idx
    return width


def erase_plate_text(module):
    """Apaga o texto antigo da placa interpolando o dourado da linha."""
    def is_gold(idx):
        if not idx:
            return False
        r, g, b = rgb565(module.palette[idx])
        return max(r, g, b) - min(r, g, b) > 25
    for y in range(2, module.h - 2):
        row = module.grid[y]
        gold_at = [x for x in range(module.w) if is_gold(row[x])]
        if not gold_at:
            continue
        for x in range(3, module.w - 3):
            if is_gold(row[x]):
                continue
            left = max([g for g in gold_at if g < x], default=None)
            right = min([g for g in gold_at if g > x], default=None)
            if left is not None and right is not None:
                lc = rgb565(module.palette[row[left]])
                rc = rgb565(module.palette[row[right]])
                t = (x - left) / (right - left)
                target = tuple(lc[i] + (rc[i] - lc[i]) * t for i in range(3))
            elif left is not None:
                target = rgb565(module.palette[row[left]])
            elif right is not None:
                target = rgb565(module.palette[row[right]])
            else:
                continue
            row[x] = nearest(module.palette, target)


def translate(module, word, is_plate):
    width = len(word) * (GLYPH_W + TRACKING) - TRACKING
    if is_plate:
        erase_plate_text(module)
        ox = max(2, (module.w - width) // 2)
        draw_word(module, word, ox, 3)
    else:
        module.grid = [[0] * module.w for _ in range(module.h)]
        ox = max(0, (module.w - width) // 2)
        draw_word(module, word, ox, 0)


def render_png(module, scale=8, bg=(40, 40, 60)):
    from PIL import Image
    img = Image.new("RGBA", (module.w, module.h), bg + (255,))
    px = img.load()
    for y in range(module.h):
        for x in range(module.w):
            idx = module.grid[y][x]
            if idx:
                px[x, y] = rgb565(module.palette[idx]) + (255,)
    return img.resize((module.w * scale, module.h * scale), Image.NEAREST)


def main():
    if not PZX.exists():
        sys.exit(f"{PZX} não existe — rode tools/prepare-assets.sh antes.")
    parsed = parse_pzx(PZX.read_bytes())
    print(f"{PZX}: {len(parsed['modules'])} módulos")
    for idx, (word, is_plate) in sorted(TARGETS.items()):
        m = parsed["modules"][idx]
        translate(m, word, is_plate)
        print(f"  módulo {idx}: {word} ({m.w}x{m.h}"
              f"{', placa' if is_plate else ''})")
    data = build_pzx(parsed)
    PZX.write_bytes(data)
    print(f"gravado {PZX} ({len(data)} bytes)")

    # Validação: reparseia o que foi gravado e confere todos os módulos.
    check = parse_pzx(PZX.read_bytes())
    assert len(check["modules"]) == len(parsed["modules"])
    assert check["frames"] == parsed["frames"]
    for i, (a, b) in enumerate(zip(parsed["modules"], check["modules"])):
        assert (a.w, a.h, a.palette, a.grid) == (b.w, b.h, b.palette, b.grid), i
    print("reparse OK: estrutura, frames e RLE de todos os módulos conferem")

    CHECK_DIR.mkdir(parents=True, exist_ok=True)
    from PIL import Image
    imgs = [(idx, render_png(check["modules"][idx])) for idx in sorted(TARGETS)]
    sheet = Image.new("RGBA",
                      (max(i.width for _, i in imgs),
                       sum(i.height for _, i in imgs) + 8 * len(imgs)),
                      (40, 40, 60, 255))
    y = 0
    for idx, img in imgs:
        img.save(CHECK_DIR / f"check-button-{idx:02d}.png")
        sheet.paste(img, (0, y))
        y += img.height + 8
    sheet.save(CHECK_DIR / "check-buttons.png")
    print(f"PNGs de conferência em {CHECK_DIR}/check-*.png")


if __name__ == "__main__":
    main()
