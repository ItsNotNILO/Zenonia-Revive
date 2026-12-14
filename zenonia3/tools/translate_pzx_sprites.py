#!/usr/bin/env python3
"""Traduz os sprites de botão/aba EN do Zenonia 3 (.pzx) para PT-BR.

Entrada : build/original/assets/{menu/Title,com/MainUI,com/GameUI,
          dynamic/PvpUI,dynamic/TrainingUI}.pzx   (não são alterados)
Saída   : build/assets-traduzidos/assets/<mesmo caminho>
Conferência: build/ui-sprites-check/<arquivo>-pt.png (módulos alterados)
Fonte   : build/original/assets/z3/font.ttf (DejaVu Sans do próprio jogo)

FORMATO .pzx DO ZENONIA 3 (difere do Zenonia 2; decodificado aqui):
  header 16 bytes: magic PZX\\x01, u32 LE offset da seção de módulos,
    u32 LE offset da 2ª seção (animações), u32 16.
  Depois vêm duas seções (frames e animações) que este script PRESERVA
  byte a byte: tudo antes do offset de módulos é copiado verbatim.
  Seção de módulos: u32 desconhecido (preservado), u32 tamanho
    descomprimido, u32 tamanho comprimido, zlib. Descomprimida: tabela de
    u32 LE offsets (1º valor = tamanho da tabela) + módulos.
  Módulo: u8 nº de cores da paleta + paleta RGB565 LE (índice 0 =
    transparente) + cabeçalho de 16 bytes (u16 w, u16 h, u8 2, 'CD CD CD',
    u32 tamanho do RLE, u32 0) + RLE por linha:
      [len][kind] kind<0x80  -> pula len+256*kind pixels transparentes
                  kind>=0x80 -> len+256*(kind-0x80) pixels literais
                                (índices de paleta em seguida)
                  FE FF fim de linha, FF FF fim do módulo
    (No Zenonia 2 os runs eram <=255 e kind era só 0x00/0x80; aqui módulos
    largos, ex. 480px, usam o byte kind como parte alta do comprimento.
    Com essa leitura TODOS os módulos dos 5 arquivos parseiam e fecham
    exatamente no fim do módulo.)
  Módulos não alterados são copiados com os bytes originais; os alterados
  mantêm dimensões e paleta, só a grade de pixels muda (re-encodada com o
  mesmo RLE). O texto novo é desenhado em RGB e quantizado para a cor mais
  próxima da paleta existente do módulo.

MÉTODO DE DESENHO (por tipo de módulo):
  plate    botão/aba (azul, cinza ou laranja): apaga o interior por
           interpolação horizontal linha a linha (gradiente é vertical),
           redesenha texto branco itálico com sombra.
  glow     palavra com brilho ciano sobre preto (NEW GAME etc.): preenche
           a silhueta de preto, redesenha com halo ciano desfocado.
  gradient palavra em degradê amarelo->vermelho (FIGHT/START/WIN).
  tiny     rótulo pixel de 5-7px, 1 cor (paleta de 2): limpa e redesenha
           na mesma cor (sem acento, não cabe em 5px).
  label    texto dentro de painel/barra: apaga o retângulo indicado por
           interpolação e redesenha (branco itálico, salvo cor indicada).
Conjuntos JP/ZH/KO (módulos equivalentes nos outros idiomas) NÃO são
tocados; só os módulos EN listados em EDITS. OK, VS, KO, PVP, EXP, HP/SP,
LV, AUTO, MANUAL, ENG (opção de idioma) e bandeiras ficam como estão.
"""
import struct
import zlib
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "build/original/assets"
DST = ROOT / "build/assets-traduzidos/assets"
CHECK = ROOT / "build/ui-sprites-check"
FONT = SRC / "z3/font.ttf"


def rgb565(c):
    return ((c >> 11 & 31) * 255 // 31, (c >> 5 & 63) * 255 // 63,
            (c & 31) * 255 // 31)


class Module:
    def __init__(self, raw):
        self.raw = raw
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
                y, x = y + 1, 0
                continue
            if kind < 0x80:
                x += ln + 256 * kind
            else:
                run = ln + 256 * (kind - 0x80)
                for k in range(run):
                    self.grid[y][x] = raw[p + k]
                    x += 1
                p += run
        assert p == len(raw) and y in (self.h - 1, self.h), "RLE não fecha"

    def encode(self):
        out = bytearray([self.pal_count])
        for c in self.palette:
            out += struct.pack("<H", c)
        rle = bytearray()
        for row in self.grid:
            x = 0
            while x < self.w:
                if row[x] == 0:
                    run = 0
                    while x + run < self.w and row[x + run] == 0:
                        run += 1
                    rle += bytes([run & 0xFF, run >> 8])
                    x += run
                else:
                    run = 0
                    while x + run < self.w and row[x + run] != 0:
                        run += 1
                    rle += bytes([run & 0xFF, 0x80 + (run >> 8)])
                    rle += bytes(row[x:x + run])
                    x += run
            rle += b"\xfe\xff"
        rle += b"\xff\xff"
        out += struct.pack("<HH", self.w, self.h) + self.hdr_tail
        out += struct.pack("<II", len(rle), 0) + rle
        return bytes(out)

    def to_rgba(self):
        img = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        px = img.load()
        for y in range(self.h):
            for x in range(self.w):
                idx = self.grid[y][x]
                if idx:
                    px[x, y] = rgb565(
                        self.palette[min(idx, self.pal_count - 1)]) + (255,)
        return img

    def from_rgba(self, img):
        pal = [rgb565(c) for c in self.palette]
        cache = {}
        px = img.load()
        grid = [[0] * self.w for _ in range(self.h)]
        for y in range(self.h):
            for x in range(self.w):
                r, g, b, a = px[x, y]
                if a < 128:
                    continue
                if (r, g, b) not in cache:
                    cache[(r, g, b)] = min(
                        range(1, self.pal_count),
                        key=lambda i: (pal[i][0] - r) ** 2
                        + (pal[i][1] - g) ** 2 + (pal[i][2] - b) ** 2)
                grid[y][x] = cache[(r, g, b)]
        self.grid = grid


def parse_pzx(data):
    assert data[:4] == b"PZX\x01", "magic inválido"
    mod_off = struct.unpack_from("<I", data, 4)[0]
    unknown, dlen, clen = struct.unpack_from("<III", data, mod_off)
    raw = zlib.decompress(data[mod_off + 12:mod_off + 12 + clen])
    assert len(raw) == dlen and mod_off + 12 + clen == len(data)
    n = struct.unpack_from("<I", raw, 0)[0] // 4
    offsets = struct.unpack_from("<%dI" % n, raw, 0)
    modules = [Module(raw[o:(offsets[i + 1] if i + 1 < n else len(raw))])
               for i, o in enumerate(offsets)]
    return data[:mod_off], unknown, modules


def build_pzx(prefix, unknown, modules, edited):
    body = bytearray()
    offsets = []
    table_len = 4 * len(modules)
    for i, m in enumerate(modules):
        offsets.append(table_len + len(body))
        body += m.encode() if i in edited else m.raw
    raw = bytearray()
    for o in offsets:
        raw += struct.pack("<I", o)
    raw += body
    comp = zlib.compress(bytes(raw), 9)
    return (prefix + struct.pack("<III", unknown, len(raw), len(comp))
            + comp)


# ---------- desenho de texto ----------
def text_mask(text, max_w, max_h, italic=True, stroke=0):
    ss = 4
    size = 5
    probe = ImageDraw.Draw(Image.new("L", (10, 10)))
    while size < 200:
        f = ImageFont.truetype(str(FONT), (size + 1) * ss)
        bb = probe.textbbox((0, 0), text, font=f, stroke_width=stroke * ss)
        cap = probe.textbbox((0, 0), "H", font=f, stroke_width=stroke * ss)
        w, h = (bb[2] - bb[0]) / ss, (bb[3] - bb[1]) / ss
        cap_h = (cap[3] - cap[1]) / ss
        if italic:
            w += h * 0.18
        # altura pela caixa-alta: acento/cedilha podem passar um pouco
        if w > max_w or cap_h > max_h or h > max_h + 5:
            break
        size += 1
    f = ImageFont.truetype(str(FONT), size * ss)
    bb = probe.textbbox((0, 0), text, font=f, stroke_width=stroke * ss)
    pad = 2 * ss
    mask = Image.new("L", (bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad), 0)
    ImageDraw.Draw(mask).text((pad - bb[0], pad - bb[1]), text, font=f,
                              fill=255, stroke_width=stroke * ss,
                              stroke_fill=255)
    if italic:
        shear = 0.18
        mask = mask.transform(
            (mask.width + int(mask.height * shear), mask.height),
            Image.AFFINE, (1, shear, -shear * mask.height, 0, 1, 0),
            resample=Image.BILINEAR)
    mask = mask.resize((max(1, round(mask.width / ss)),
                        max(1, round(mask.height / ss))), Image.LANCZOS)
    # recorta pelo conteúdo (o AA fraco espalha pixels >0 pela máscara toda)
    bbox = mask.point(lambda v: 255 if v > 30 else 0).getbbox()
    return mask.crop(bbox) if bbox else mask


def paste_mask(img, mask, pos, color):
    layer = Image.new("RGBA", img.size, color + (0,))
    alpha = Image.new("L", img.size, 0)
    alpha.paste(mask, pos)
    layer.putalpha(alpha)
    img.alpha_composite(layer)


def draw_text(img, rect, text, style="plate", align="center",
              color=(255, 255, 255), italic=True, max_h=None):
    x0, y0, x1, y1 = rect
    max_w = x1 - x0
    mh = max_h or (y1 - y0)
    mask = text_mask(text, max_w, mh, italic=italic)
    tx = x0 + ((max_w - mask.width) // 2 if align == "center"
               else 0 if align == "left" else max_w - mask.width)
    ty = y0 + ((y1 - y0) - mask.height) // 2
    if style == "glow":
        glow = mask.filter(ImageFilter.GaussianBlur(2))
        paste_mask(img, glow, (tx, ty), (0, 200, 230))
        paste_mask(img, glow, (tx, ty), (0, 160, 200))
        paste_mask(img, mask, (tx, ty), (255, 255, 255))
    elif style == "gradient":
        outline = text_mask(text, max_w, mh, italic=italic, stroke=2)
        paste_mask(img, outline,
                   (x0 + (max_w - outline.width) // 2,
                    y0 + ((y1 - y0) - outline.height) // 2), (0, 0, 0))
        grad = Image.new("RGBA", mask.size)
        gp = grad.load()
        for yy in range(mask.height):
            t = yy / max(1, mask.height - 1)
            c = (255, int(230 - 170 * t), 0) if t < 0.6 else \
                (255, int(128 - 100 * (t - 0.6) / 0.4), 0)
            for xx in range(mask.width):
                gp[xx, yy] = c + (255,)
        grad.putalpha(mask)
        img.alpha_composite(grad, (tx, ty))
    elif style == "plain":
        paste_mask(img, mask, (tx, ty), color)
    else:  # plate / label: sombra + núcleo
        paste_mask(img, mask, (tx + 1, ty + 1), (20, 20, 30))
        paste_mask(img, mask, (tx, ty), color)


def erase_inpaint(img, rect, noise=0):
    x0, y0, x1, y1 = rect
    px = img.load()
    seed = 42
    for y in range(max(0, y0), min(img.height, y1)):
        lc = rc = None
        for x in range(x0 - 1, -1, -1):
            if px[x, y][3] > 0:
                lc = px[x, y][:3]
                break
        for x in range(x1, img.width):
            if px[x, y][3] > 0:
                rc = px[x, y][:3]
                break
        if lc is None and rc is None:
            continue
        lc, rc = lc or rc, rc or lc
        for x in range(max(0, x0), min(img.width, x1)):
            if px[x, y][3] == 0:
                continue
            t = (x - x0) / max(1, x1 - x0)
            seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
            n = (seed % (2 * noise + 1) - noise) if noise else 0
            px[x, y] = tuple(max(0, min(255, int(lc[i] + (rc[i] - lc[i]) * t)
                                         + n)) for i in range(3)) + (255,)


def erase_row_median(img, rect, lo, hi):
    """Preenche o retângulo com a cor mediana de cada linha (gradiente
    vertical da placa/barra), ignorando texto claro e borda escura."""
    x0, y0, x1, y1 = rect
    px = img.load()
    for y in range(max(0, y0), min(img.height, y1)):
        cols = [px[x, y][:3] for x in range(max(0, x0), min(img.width, x1))
                if px[x, y][3] > 0 and lo < sum(px[x, y][:3]) < hi]
        if not cols:
            continue
        med = tuple(sorted(c[i] for c in cols)[len(cols) // 2]
                    for i in range(3))
        for x in range(max(0, x0), min(img.width, x1)):
            if px[x, y][3] > 0:
                px[x, y] = med + (255,)


def erase_rect(img, rect, mode):
    x0, y0, x1, y1 = rect
    px = img.load()
    for y in range(max(0, y0), min(img.height, y1)):
        for x in range(max(0, x0), min(img.width, x1)):
            if mode == "transparent":
                px[x, y] = (0, 0, 0, 0)
            elif px[x, y][3] > 0:  # black / white / dark fill
                px[x, y] = mode + (255,)


# ---------- operações ----------
# Cada edição é uma lista de ops aplicada ao módulo:
#   ("plate", texto)                 botão/aba inteiro
#   ("glow", texto)                  palavra com brilho ciano
#   ("gradient", texto)              palavra em degradê
#   ("tiny", texto)                  rótulo 1 cor (índice 1), fundo transparente
#   ("tiny_bg", texto, bg, fg)       rótulo com fundo sólido de índice bg
#   ("label", rect, texto[, cor[, align[, erase]]])
#       erase: "inpaint" (padrão), "transparent", "noise" ou cor RGB
#   ("button", rect, texto)          botão dentro de painel
#   ("banner", rect, texto, estilo)  faixa WIN/LOSE
# Fonte bitmap 3x5 para rótulos pixel (5-7px de altura): a DejaVu
# redimensionada fica ilegível nessa altura; o original usa letras ~4x5.
GLYPHS_3X5 = {
    "A": ["010", "101", "111", "101", "101"],
    "B": ["110", "101", "110", "101", "110"],
    "C": ["011", "100", "100", "100", "011"],
    "D": ["110", "101", "101", "101", "110"],
    "E": ["111", "100", "110", "100", "111"],
    "F": ["111", "100", "110", "100", "100"],
    "G": ["011", "100", "101", "101", "011"],
    "H": ["101", "101", "111", "101", "101"],
    "I": ["111", "010", "010", "010", "111"],
    "J": ["001", "001", "001", "101", "010"],
    "K": ["101", "110", "100", "110", "101"],
    "L": ["100", "100", "100", "100", "111"],
    "M": ["101", "111", "111", "101", "101"],
    "N": ["101", "111", "111", "111", "101"],
    "O": ["010", "101", "101", "101", "010"],
    "P": ["110", "101", "110", "100", "100"],
    "Q": ["010", "101", "101", "110", "011"],
    "R": ["110", "101", "110", "101", "101"],
    "S": ["011", "100", "010", "001", "110"],
    "T": ["111", "010", "010", "010", "010"],
    "U": ["101", "101", "101", "101", "111"],
    "V": ["101", "101", "101", "101", "010"],
    "W": ["101", "101", "111", "111", "101"],
    "X": ["101", "101", "010", "101", "101"],
    "Y": ["101", "101", "010", "010", "010"],
    "Z": ["111", "001", "010", "100", "111"],
    "0": ["111", "101", "101", "101", "111"],
    "1": ["010", "110", "010", "010", "111"],
    "2": ["110", "001", "010", "100", "111"],
    "3": ["110", "001", "010", "001", "110"],
    "4": ["101", "101", "111", "001", "001"],
    "5": ["111", "100", "110", "001", "110"],
    "6": ["011", "100", "110", "101", "010"],
    "7": ["111", "001", "010", "010", "010"],
    "8": ["010", "101", "010", "101", "010"],
    "9": ["010", "101", "011", "001", "110"],
    ":": ["000", "010", "000", "010", "000"],
    "#": ["101", "111", "101", "111", "101"],
    "*": ["101", "010", "101", "000", "000"],
    ".": ["000", "000", "000", "000", "010"],
    "-": ["000", "000", "111", "000", "000"],
    " ": ["000", "000", "000", "000", "000"],
}


def apply_ops(mod, ops):
    # tiny trabalha direto na grade (paleta de 2-3 cores)
    if len(ops) == 1 and ops[0][0] in ("tiny", "tiny_bg"):
        op = ops[0]
        bg, fg = (0, 1) if op[0] == "tiny" else (op[2], op[3])
        orig = Module(mod.raw)
        mod.grid = [[bg if bg and orig.grid[y][x] else 0
                     for x in range(mod.w)] for y in range(mod.h)]
        text = op[1]
        tw = len(text) * 4 - 1
        ox, oy = max(0, (mod.w - tw) // 2), max(0, (mod.h - 5) // 2)
        for n, ch in enumerate(text):
            glyph = GLYPHS_3X5[ch]
            for gy, row in enumerate(glyph):
                for gx, bit in enumerate(row):
                    x, y = ox + n * 4 + gx, oy + gy
                    if bit == "1" and x < mod.w and y < mod.h:
                        mod.grid[y][x] = fg
        return

    img = mod.to_rgba()
    # 1) apagar tudo, 2) desenhar tudo (ops vizinhas não se apagam)
    draws = []
    for op in ops:
        kind = op[0]
        if kind == "plate":
            erase_row_median(img, (7, 2, mod.w - 7, mod.h - 2), 90, 620)
            draws.append(((3, 0, mod.w - 3, mod.h), op[1], "plate",
                          "center", (255, 255, 255), int(mod.h * 0.62)))
        elif kind == "glow":
            erase_rect(img, (0, 0, mod.w, mod.h), (0, 0, 0))
            draws.append(((3, 0, mod.w - 3, mod.h), op[1], "glow",
                          "center", (255, 255, 255), int(mod.h * 0.68)))
        elif kind == "gradient":
            erase_rect(img, (0, 0, mod.w, mod.h), "transparent")
            draws.append(((2, 0, mod.w - 2, mod.h), op[1], "gradient",
                          "center", (255, 255, 255), int(mod.h * 0.92)))
        elif kind == "button":
            _, (x0, y0, x1, y1), text = op
            erase_row_median(img, (x0 + 3, y0 + 2, x1 - 3, y1 - 2), 90, 620)
            draws.append(((x0 + 3, y0, x1 - 3, y1), text, "plate",
                          "center", (255, 255, 255), min(14, int((y1 - y0) * 0.62))))
        elif kind == "banner":
            _, rect, text, style = op
            erase_rect(img, (rect[0], rect[1], rect[2], rect[1] + 11),
                       "transparent")
            erase_inpaint(img, (rect[0], rect[1] + 11, rect[2], rect[3]))
            draws.append((rect, text, style, "center",
                          (185, 235, 255), rect[3] - rect[1] - 4))
        elif kind == "label":
            rect, text = op[1], op[2]
            color = op[3] if len(op) > 3 else (255, 255, 255)
            align = op[4] if len(op) > 4 else "center"
            erase = op[5] if len(op) > 5 else "inpaint"
            if erase == "inpaint":
                erase_inpaint(img, rect)
            elif erase == "plate":
                erase_row_median(img, rect, 90, 620)
            elif erase == "bar":
                erase_row_median(img, (rect[0] - 6, rect[1] - 4,
                                       rect[2], rect[3] + 2), 0, 380)
            elif erase == "noise":
                erase_inpaint(img, rect, noise=7)
            else:
                erase_rect(img, rect, erase)
            mh = op[6] if len(op) > 6 else int((rect[3] - rect[1]) * 0.78)
            draws.append((rect, text, "plate", align, color, mh))
        else:
            raise ValueError(op)
    for rect, text, style, align, color, mh in draws:
        draw_text(img, rect, text, style=style, align=align, color=color,
                  max_h=mh)
    mod.from_rgba(img)


def panel_msg(lines, buttons=(), h=160):
    """Painel 301xH 'Please insert...' + botões OK/CANCELAR embaixo."""
    ops = []
    if len(lines) == 1:
        ops.append(("label", (30, 24, 271, 52), lines[0],
                    (255, 255, 255), "center", "noise", 15))
    else:
        ops.append(("label", (30, 20, 271, 44), lines[0],
                    (255, 255, 255), "center", "noise", 15))
        ops.append(("label", (18, 44, 283, 68), lines[1],
                    (255, 255, 255), "center", "noise", 13))
    for rect, text in buttons:
        ops.append(("button", rect, text))
    return ops


BTN_R = (177, 128, 270, 146)   # botão direito do painel 301x160
BTN_R140 = (177, 118, 270, 136)

EDITS = {
    "menu/Title.pzx": {
        49: [("label", (18, 47, 100, 65), "RANKING", (255, 255, 255), "left", "bar"),
             ("label", (198, 47, 290, 65), "RECORDES", (255, 255, 255), "left", "bar")],
        56: [("glow", "NOVO JOGO")],
        57: [("glow", "COMUNIDADE")],
        58: [("glow", "RANKING")],
        69: [("plate", "NÃO")],
        70: [("plate", "SIM")],
        74: [("plate", "SIM")],
        75: [("plate", "NÃO")],
        79: [("glow", "CONTINUAR")],
        80: [("glow", "OPÇÕES")],
        81: [("glow", "AJUDA")],
        84: [("plate", "CANCELAR")],
        89: panel_msg(["Digite o ID do grupo"],
                      [(BTN_R, "CANCELAR")]),  # OK da esquerda fica
    },
    "com/GameUI.pzx": {
        16: [("tiny", "PULAR:#")],          # SKIP:# laranja
        23: [("tiny_bg", "HABIL", 1, 2)],   # SKILL azul
        24: [("tiny", "STATUS")],           # STATS
        25: [("tiny_bg", "FADA", 1, 2)],    # FAIRY roxo
        73: [("label", (0, 0, 37, 11), "PULAR", (255, 255, 255),
              "center", "transparent", 9)],  # SKIP
    },
    "dynamic/PvpUI.pzx": {
        15: [("gradient", "LUTAR")],        # FIGHT
        32: [("plate", "INICIAR")],         # START
        36: panel_msg(["Digite seu ID.",
                       "O nome registrado não pode ser alterado."],
                      [(BTN_R, "CANCELAR")]),
        37: panel_msg(["Digite o ID para buscar"],
                      [(BTN_R140, "CANCELAR")], h=140),
        38: [("button", (43, 134, 136, 152), "SIM"),
             ("button", (167, 134, 260, 152), "NÃO")],
        46: [("banner", (55, 0, 208, 28), "VITÓRIA", "gradient")],  # WIN
        47: [("banner", (55, 0, 208, 28), "DERROTA", "plate")],     # LOSE
    },
    "dynamic/TrainingUI.pzx": {
        1: [("tiny_bg", "PARCEIRO", 1, 2)],  # PARTNER (branco/cinza)
        52: [("tiny", "FASE")],             # STAGE
        53: [("tiny", "FEITO")],            # CLEAR
        54: [("tiny", "ABATE")],            # KILL
        55: [("tiny", "TEMPO")],            # TIME
        56: [("tiny", "ALEAT.")],           # RANDOM
        57: [("tiny", "BUSCAR")],           # SEARCH
        63: [("tiny", "0:EXCLUIR")],        # 0:DELETE
        64: [("tiny", "*ATUALIZ.")],        # *REFRESH
        68: [("gradient", "INICIAR")],      # START
        70: [("tiny", "ULT.")],           # LAST
        71: [("tiny", "JOGO")],             # PLAY
        72: panel_msg(["Digite o ID para buscar"],
                      [((179, 118, 272, 136), "CANCELAR")]),
        75: [("button", (104, 56, 194, 74), "ATUALIZAR")],   # UPDATE
        77: [("button", (10, 58, 103, 76), "ALEATÓRIO"),     # RANDOM
             ("button", (124, 58, 217, 76), "EXCLUIR"),      # DELETE
             ("button", (238, 58, 331, 76), "BUSCAR")],      # SEARCH
        81: [("label", (8, 1, 155, 17), "FASE CONCLUÍDA",
              (255, 255, 255), "left", "bar"),
             ("label", (8, 21, 110, 37), "ABATES", (255, 255, 255), "left", "bar"),
             ("label", (8, 41, 110, 57), "TEMPO", (255, 255, 255), "left", "bar")],
        88: [("plate", "ATUALIZAR")],       # UPDATE azul
        89: [("plate", "ATUALIZAR")],       # UPDATE cinza
        91: [("button", (238, 58, 328, 76), "ATUALIZAR")],   # REFRESH
    },
    "com/MainUI.pzx": {
        # elementos / rótulos pixel
        11: [("tiny", "FOGO")], 12: [("tiny", "AGUA")],
        13: [("tiny", "LUZ")], 14: [("tiny", "TREVA")],
        24: [("plate", "MOVER")],           # MOVE
        25: [("plate", "EQUIPAR")],         # EQUIP ON
        26: [("plate", "DESEQUIPAR")],      # EQUIP OFF
        27: [("plate", "USAR")],            # USE
        28: [("plate", "DESTRUIR")],        # DESTROY
        29: [("plate", "ATALHO")],          # QUICK ON
        30: [("plate", "SEM ATALHO")],      # QUICK OFF
        31: [("plate", "IDENTIFICAR")],     # IDENTIFY
        32: [("plate", "CONSERTAR")],       # REPAIR
        # barra superior de abas (360x49 e 400x53)
        264: [
              ("label", (16, 0, 41, 21), "LOJA", (255, 255, 255),
               "center", "plate", 8),
              ("label", (41, 0, 82, 21), "STATUS", (255, 255, 255),
               "center", "plate", 9),
              ("label", (82, 0, 124, 21), "EQUIP", (255, 255, 255),
               "center", "plate", 9),
              ("label", (124, 0, 165, 21), "INVEN", (255, 255, 255),
               "center", "plate", 9),
              ("label", (165, 0, 206, 21), "HABIL", (255, 255, 255),
               "center", "plate", 9),
              ("label", (206, 0, 247, 21), "FADA", (255, 255, 255),
               "center", "plate", 9),
              ("label", (247, 0, 289, 21), "MISSÃO", (255, 255, 255),
               "center", "plate", 9),
              ("label", (289, 0, 324, 21), "SIST.", (255, 255, 255),
               "center", "plate", 9)],
        367: [
              ("label", (22, 0, 50, 23), "LOJA", (255, 255, 255),
               "center", "plate", 9),
              ("label", (50, 0, 96, 23), "STATUS", (255, 255, 255),
               "center", "plate", 10),
              ("label", (96, 0, 142, 23), "EQUIP", (255, 255, 255),
               "center", "plate", 10),
              ("label", (142, 0, 188, 23), "INVEN", (255, 255, 255),
               "center", "plate", 10),
              ("label", (188, 0, 234, 23), "HABIL", (255, 255, 255),
               "center", "plate", 10),
              ("label", (234, 0, 280, 23), "FADA", (255, 255, 255),
               "center", "plate", 10),
              ("label", (280, 0, 326, 23), "MISSÃO", (255, 255, 255),
               "center", "plate", 10),
              ("label", (326, 0, 361, 23), "SIST.", (255, 255, 255),
               "center", "plate", 10)],
        # abas laranja 56x19 / 48x15 (STATUS/EQUIP/INVEN já servem)
        273: [("plate", "HABIL")], 275: [("plate", "FADA")],
        277: [("plate", "MISSÃO")], 279: [("plate", "SIST.")],
        274: [("plate", "HABIL")], 276: [("plate", "FADA")],
        278: [("plate", "MISSÃO")], 280: [("plate", "SIST.")],
        # rótulos pixel de status
        184: [("tiny", "ATA")], 185: [("tiny", "QUE")],   # ATT/ACK
        186: [("tiny", "ACE")],                           # HIT
        188: [("tiny", "DEF")], 189: [("tiny", "ESA")],   # DEF/ENCE
        190: [("tiny", "ESQ")],                           # AVO
        191: [("tiny", "E.CRI")],                         # C.AV
        192: [("tiny", "ESTADO")],                        # STATE
        196: [("tiny", "ITEM BUFF")],                     # BUFF ITEM
        199: [("tiny", "FOR")], 200: [("tiny", "DES")],   # STR/DEX
        204: [("tiny", "PONTO")],                         # POINT
        208: [("tiny", "VIT")], 209: [("tiny", "DER")],   # WIN/LOSE
        232: [("tiny", "COMUNHAO")],                      # COMUNION
        236: [("tiny", "E.ATQ")], 237: [("tiny", "E.TIPO")],
        240: [("tiny", "PRIN.")],                         # MAIN
        248: [("tiny", "FASE")], 249: [("tiny", "FEITO")],
        250: [("tiny", "ABATE")], 251: [("tiny", "TEMPO")],
        253: [("tiny", "ATIVO")], 254: [("tiny", "PASSIVO")],
        258: [("tiny", "LOJA")], 259: [("tiny", "BOLSA")],
        261: [("tiny", "E.RUNA")],
        # aviso de vibração
        72: [("label", (6, 3, 95, 19), "VIBRAÇÃO", (200, 200, 200), "left", "bar"),
             ("label", (100, 3, 292, 19), "INDISPONÍVEL NESTE APARELHO",
              (200, 200, 200), "left", "bar")],
        447: [("label", (6, 3, 95, 19), "VIBRAÇÃO", (200, 200, 200), "left", "bar"),
              ("label", (100, 3, 292, 19), "INDISPONÍVEL NESTE APARELHO",
               (200, 200, 200), "left", "bar")],
        # barras de status / recompensa / ouro / taxa
        289: [("label", (0, 0, 58, 9), "PRÊMIO", (255, 255, 255),
               "center", (0, 0, 0), 8)],                  # REWARD
        292: [("label", (1, 0, 36, 9), "PRINC.", (255, 255, 255),
               "center", "transparent", 8)],              # MAIN
        295: [("label", (10, 6, 135, 28), "RECOMPENSA",
               (255, 255, 255), "left", "bar")],                 # REWARD
        301: [("label", (16, 0, 100, 13), "ATQ", (255, 255, 255), "left", "bar"),
              ("label", (16, 14, 100, 27), "ACERTO", (255, 255, 255), "left", "bar"),
              ("label", (16, 28, 100, 41), "CRI", (255, 255, 255), "left", "bar")],
        302: [("label", (16, 0, 100, 13), "DEF", (255, 255, 255), "left", "bar"),
              ("label", (16, 14, 105, 27), "ESQUIVA", (255, 255, 255), "left", "bar"),
              ("label", (16, 28, 110, 41), "ESQ. CRÍT.",
               (255, 255, 255), "left", "bar")],
        303: [("label", (16, 0, 110, 13), "VITÓRIAS", (255, 40, 40), "left", "bar"),
              ("label", (16, 14, 110, 27), "DERROTAS", (60, 200, 255), "left", "bar"),
              ("label", (16, 28, 110, 41), "PONTOS", (40, 255, 80), "left", "bar")],
        304: [("label", (28, 8, 72, 24), "FOR", (255, 255, 255), "center", "bar"),
              ("label", (78, 8, 122, 24), "DES", (255, 255, 255), "center", "bar"),
              ("label", (128, 8, 172, 24), "CON", (255, 255, 255), "center", "bar"),
              ("label", (176, 8, 204, 24), "INT", (255, 255, 255), "center", "bar"),
              ("label", (78, 50, 152, 68), "PONTOS", (255, 255, 255),
               "center", "bar")],
        306: [("label", (0, 0, 52, 9), "ATAQUE", (255, 255, 255),
               "center", "transparent", 8)],              # ATTACK
        308: [("label", (0, 0, 61, 9), "DEFESA", (255, 255, 255),
               "center", "transparent", 8)],              # DEFENSE
        341: [("label", (14, 2, 110, 14), "OURO", (255, 255, 255), "left", "bar")],
        343: [("label", (16, 2, 195, 12), "PTS. DE HABILIDADE",
               (60, 200, 255), "left", "bar")],                  # SKILL POINT
        353: [("label", (0, 0, 38, 9), "E.ATQ", (255, 255, 255),
               "center", "transparent", 8)],              # E.ATT
        356: [("label", (11, 0, 45, 8), "LUZ", (0, 220, 0),
               "left", "transparent", 7)],                # HOLY
        357: [("label", (11, 0, 40, 10), "FOGO", (255, 40, 40),
               "left", "transparent", 8)],                # FIRE
        358: [("label", (11, 0, 53, 8), "ÁGUA", (60, 200, 255),
               "left", "transparent", 7)],                # WATER
        359: [("label", (11, 0, 45, 8), "LUZ", (0, 220, 0),
               "left", "transparent", 7)],
        360: [("label", (11, 0, 45, 8), "TREVAS", (200, 80, 255),
               "left", "transparent", 7)],                # DARK
        364: [("label", (0, 0, 28, 9), "E.RUNA", (0, 0, 0),
               "center", (255, 255, 255), 8)],            # E.RUNE
        393: [("label", (14, 2, 85, 11), "TAXA", (40, 255, 80), "left", "bar")],
        398: [("label", (0, 0, 35, 11), "SINC", (255, 255, 255),
               "center", "transparent", 9)],              # SYNC
        400: [("label", (0, 0, 43, 10), "MISSÃO", (255, 255, 255),
               "center", "transparent", 9)],              # QUEST
        # botões azuis/cinza variados
        382: [("plate", "APRENDER")],       # LEARN
        384: [("label", (34, 1, 132, 16), "PÓ MÁGICO", (255, 255, 255), "center", "plate")],   # MAGIC POWDER
        385: [("plate", "COMBINAR")], 387: [("plate", "COMBINAR")],
        388: [("label", (34, 1, 132, 16), "PÓ MÁGICO", (255, 255, 255), "center", "plate")],
        389: [("plate", "REFINAR")], 390: [("plate", "REFINAR")],
        391: [("plate", "FUSÃO")], 392: [("plate", "FUSÃO")],
        396: [("label", (30, 1, 132, 15), "PÓ MÁGICO", (255, 255, 255), "center", "plate")],
        403: [("plate", "LIMPAR")],         # CLEAR
        406: [("plate", "COMPRAR")], 407: [("plate", "VENDER")],
        408: [("plate", "ENVIAR")],         # SEND
        409: [("plate", "RESPONDER")],      # REPLY
        410: [("plate", "EXCLUIR")],        # DELETE
        418: [("plate", "ENVIAR E-MAIL")],  # SEND MAIL
        419: [("plate", "LER E-MAIL")],     # READ MAIL
        420: [("glow", "REDE")],            # NETWORK
        421: [("plate", "LOJA DA REDE")],   # NETWORK SHOP
        422: [("plate", "SIM")], 423: [("plate", "NÃO")],
        425: [("plate", "CANCELAR")],
        426: [("plate", "MAPA MUNDI")],     # WORLD MAP
        427: [("plate", "EXCLUIR")],
        431: [("plate", "LIGADO")], 432: [("plate", "LIGADO")],
        433: [("plate", "DESLIGADO")], 434: [("plate", "DESLIGADO")],
        439: [("plate", "ALTA")], 440: [("plate", "ALTA")],      # HIGH
        441: [("plate", "PADRÃO")], 442: [("plate", "PADRÃO")],  # STANDARD
        452: [("label", (4, 1, 54, 14), "PRÓX. NV", (255, 255, 255), "center", "plate")],   # NEXT LV
        453: [("label", (4, 1, 54, 14), "NV ANT.", (255, 255, 255), "center", "plate")],    # PRE LV
        465: [("plate", "SALVAR")],         # SAVE
        466: [("plate", "OPÇÕES")],         # OPTION
        467: [("plate", "AJUDA")],          # HELP
        468: [("plate", "PERSONALIZAR UI")],  # UI CUSTOMIZING
        469: [("plate", "MENU PRINCIPAL")],   # MAIN MENU
        475: [("label", (19, 0, 52, 19), "LOJA", (255, 255, 255),
               "center", "plate", 11)],   # Z SHOP
        476: [("label", (16, 0, 43, 15), "LOJA", (255, 255, 255),
               "center", "plate", 9)],
        483: [("plate", "COMPRAR ZEN")],    # BUY ZEN
        489: [("plate", "EXTRAIR")], 490: [("plate", "EXTRAIR")],
        492: [("plate", "ADIC. PONTO")],    # ADD POINT
        494: [("plate", "ADIC. PONTO")],
        # MY ZEN / efeitos (ícone ao lado do texto)
        164: [("label", (16, 2, 135, 19), "MEU ZEN", (255, 255, 255),
               "left", "plate", 12)],
        458: [("label", (16, 2, 135, 19), "MEU ZEN", (255, 255, 255),
               "left", "plate", 12)],
        472: [("label", (20, 0, 101, 19), "EFEITO DO ITEM",
               (205, 220, 225), "left", "transparent", 12)],
        473: [("label", (0, 0, 72, 19), "EFEITO DO SET",
               (205, 220, 225), "left", "transparent", 12)],
        600: [("label", (20, 0, 101, 19), "EFEITO DO ITEM",
               (205, 220, 225), "left", "transparent", 12)],
        601: [("label", (0, 0, 72, 19), "EFEITO DO SET",
               (205, 220, 225), "left", "transparent", 12)],
        # painéis
        371: panel_msg(["Digite seu ID.",
                        "O nome registrado não pode ser alterado."]),
        372: panel_msg(["Digite o ID para buscar"]),
        377: [("button", (8, 2, 88, 27), "ATIVO"),
              ("button", (2, 46, 72, 69), "PASSIVO")],
        378: [("button", (2, 2, 72, 27), "ATIVO"),
              ("button", (8, 46, 88, 69), "PASSIVO")],
        380: [("label", (6, 1, 75, 17), "LOJA", (255, 255, 255),
               "left", "bar", 12)],
        381: [("label", (6, 1, 92, 17), "MINHA BOLSA",
               (255, 255, 255), "left", "bar", 11),
              ("label", (94, 1, 178, 17), "DINHEIRO",
               (255, 255, 255), "left", "bar", 11)],
        413: [("label", (14, 6, 155, 28), "Caixa de Correio",
               (255, 255, 255), "left", "noise", 14),
              ("button", (55, 181, 140, 200), "RESPONDER"),
              ("button", (170, 181, 255, 200), "EXCLUIR")],
        414: [("label", (22, 16, 62, 36), "Para:", (255, 255, 255),
               "left", "noise", 13),
              ("label", (22, 76, 62, 96), "Ouro:", (255, 255, 255),
               "left", "noise", 13),
              ("label", (55, 132, 276, 156), "Digite sua mensagem.",
               (155, 155, 155), "center", "noise", 13),
              ("button", (128, 186, 204, 205), "ENVIAR")],
        456: [("label", (4, 3 + 27 * i, 100, 28 + 27 * i), text,
               (255, 255, 255), "left", "bar", 11)
              for i, text in enumerate(
                  ["VELOC. DO JOGO", "MÚSICA", "EFEITOS", "VIBRAÇÃO",
                   "IDIOMA", "SALVAR AUTO.", "ROTA DO ITEM"])],
    },
}


def render_module(mod, scale):
    img = Image.new("RGBA", (mod.w, mod.h), (35, 35, 55, 255))
    px = img.load()
    for y in range(mod.h):
        for x in range(mod.w):
            idx = mod.grid[y][x]
            if idx:
                px[x, y] = rgb565(
                    mod.palette[min(idx, mod.pal_count - 1)]) + (255,)
    return img.resize((mod.w * scale, mod.h * scale), Image.NEAREST)


def main():
    CHECK.mkdir(parents=True, exist_ok=True)
    total = 0
    for rel, edits in EDITS.items():
        data = (SRC / rel).read_bytes()
        prefix, unknown, modules = parse_pzx(data)
        orig_dims = [(m.w, m.h, m.pal_count) for m in modules]
        orig_raw = [m.raw for m in modules]
        for idx, ops in sorted(edits.items()):
            apply_ops(modules[idx], ops)
        out = build_pzx(prefix, unknown, modules, set(edits))
        dst = DST / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(out)

        # Validação: reparseia o gravado e confere tudo.
        prefix2, unknown2, check = parse_pzx(dst.read_bytes())
        assert prefix2 == prefix and unknown2 == unknown, rel
        assert len(check) == len(modules), rel
        for i, m in enumerate(check):
            assert (m.w, m.h, m.pal_count) == orig_dims[i], (rel, i)
            assert m.grid == modules[i].grid, (rel, i)
            if i not in edits:
                assert m.raw == orig_raw[i], (rel, i, "módulo intocado mudou")
        print(f"{rel}: {len(modules)} módulos, {len(edits)} traduzidos, "
              f"reparse OK ({len(data)} -> {len(out)} bytes)")
        total += len(edits)

        # Folha de conferência dos módulos alterados.
        cells = []
        for idx in sorted(edits):
            m = check[idx]
            scale = 3 if m.w <= 170 else 2 if m.w <= 260 else 1
            cells.append((idx, render_module(m, scale)))
        cols = 2
        col_w = max(c[1].width for c in cells) + 60
        rows = []
        for r in range(0, len(cells), cols):
            rows.append(max(c[1].height for c in cells[r:r + cols]) + 6)
        sheet = Image.new("RGBA", (col_w * cols, sum(rows)), (20, 20, 35, 255))
        d = ImageDraw.Draw(sheet)
        y = 0
        for r in range(0, len(cells), cols):
            x = 0
            for idx, im in cells[r:r + cols]:
                d.text((x + 2, y + 2), str(idx), fill=(255, 255, 0, 255))
                sheet.alpha_composite(im, (x + 42, y))
                x += col_w
            y += rows[r // cols]
        name = rel.replace("/", "-").replace(".pzx", "-pt.png")
        sheet.save(CHECK / name)
        print(f"  conferência: build/ui-sprites-check/{name} {sheet.size}")
    print(f"total: {total} módulos traduzidos")


if __name__ == "__main__":
    main()
