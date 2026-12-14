#!/usr/bin/env python3
"""Traduz os PNGs de menu/UI do Zenonia 3 para PT-BR.

Entrada : build/original/assets/ui/*.png  (APK extraído, não é alterado)
Saída   : build/assets-traduzidos/assets/ui/*.png (mesmos nomes e dimensões)
Fonte   : build/original/assets/z3/font.ttf (DejaVu Sans do próprio jogo)

Método (PIL): o ícone/fundo original é preservado; só a faixa do texto é
apagada por interpolação horizontal linha a linha (amostrando o fundo nas
bordas da faixa — a placa prateada do menu e o botão laranja têm gradiente
vertical, quase uniforme na horizontal) e o texto PT é redesenhado por cima,
em itálico sintetizado (cisalhamento) nos itens de menu, como o original
(serifa itálica preta sobre placa prateada; vermelho negrito no botão de
avaliação). Na tela de avaliação (reply_page_back_e.png) o interior é
branco: apaga-se o retângulo do texto com branco e redesenham-se as linhas
em azul-escuro, sem tocar logo nem personagem.

Itens:
  ui_menu_continue.png   CONTINUE   -> CONTINUAR
  ui_menu_newgame.png    NEWGAME    -> NOVO JOGO
  ui_menu_options.png    OPTIONS    -> OPÇÕES
  ui_menu_help.png       HELP       -> AJUDA
  ui_menu_community.png  COMMUNITY  -> COMUNIDADE
  ui_menu_about.png      ABOUT      -> SOBRE
  button_later_01_global.png  LATER       -> DEPOIS
  button_write_01_global.png  WRITE REVIEW-> AVALIAR
  reply_page_back_e.png  tela "thank you for playing / 5 star rating"
                         -> texto PT equivalente (5 linhas)
  ui_about_bg.png        ABOUT (cabeçalho) -> SOBRE
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "build/original/assets/ui"
DST = ROOT / "build/assets-traduzidos/assets/ui"
FONT = ROOT / "build/original/assets/z3/font.ttf"
CHECK = ROOT / "build/ui-sprites-check"


def text_mask(text, max_w, max_h, italic=True, stroke=0):
    """Máscara do texto ajustada a max_w x max_h (superamostragem 4x)."""
    ss = 4
    size = 6
    probe = ImageDraw.Draw(Image.new("L", (10, 10)))
    while size < 200:
        f = ImageFont.truetype(str(FONT), (size + 1) * ss)
        bb = probe.textbbox((0, 0), text, font=f, stroke_width=stroke * ss)
        w, h = (bb[2] - bb[0]) / ss, (bb[3] - bb[1]) / ss
        if italic:
            w += h * 0.18
        if w > max_w or h > max_h:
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
    return mask.resize((max(1, round(mask.width / ss)),
                        max(1, round(mask.height / ss))), Image.LANCZOS)


def draw_text(img, rect, text, color, italic=True, stroke=0, align="center"):
    x0, y0, x1, y1 = rect
    mask = text_mask(text, x1 - x0, y1 - y0, italic=italic, stroke=stroke)
    tx = x0 + ((x1 - x0 - mask.width) // 2 if align == "center" else 0)
    ty = y0 + ((y1 - y0) - mask.height) // 2
    layer = Image.new("RGBA", img.size, color + (0,))
    alpha = Image.new("L", img.size, 0)
    alpha.paste(mask, (tx, ty))
    layer.putalpha(alpha)
    img.alpha_composite(layer)


def erase_row_inpaint(img, rect):
    """Apaga o retângulo interpolando, por linha, o fundo das bordas."""
    x0, y0, x1, y1 = rect
    px = img.load()
    for y in range(max(0, y0), min(img.height, y1)):
        lc = rc = None
        for x in range(x0 - 1, -1, -1):
            if px[x, y][3] > 0:
                lc = px[x, y]
                break
        for x in range(x1, img.width):
            if px[x, y][3] > 0:
                rc = px[x, y]
                break
        if lc is None and rc is None:
            continue
        lc = lc or rc
        rc = rc or lc
        for x in range(max(0, x0), min(img.width, x1)):
            if px[x, y][3] == 0:
                continue
            t = (x - x0) / max(1, x1 - x0)
            px[x, y] = tuple(int(lc[i] + (rc[i] - lc[i]) * t)
                             for i in range(3)) + (255,)


# nome -> (texto PT, retângulo a apagar, retângulo do texto, cor, itálico, stroke)
MENU = {
    "ui_menu_continue.png": "CONTINUAR",
    "ui_menu_newgame.png": "NOVO JOGO",
    "ui_menu_options.png": "OPÇÕES",
    "ui_menu_help.png": "AJUDA",
    "ui_menu_community.png": "COMUNIDADE",
    "ui_menu_about.png": "SOBRE",
}

REPLY_LINES = [
    "OBRIGADO POR JOGAR ZENONIA 3",
    "SUA AVALIAÇÃO 5 ESTRELAS",
    "NOS MOTIVA A PRODUZIR",
    "ATUALIZAÇÕES PARA DEIXAR",
    "ZENONIA 3 AINDA MELHOR!",
]


def main():
    DST.mkdir(parents=True, exist_ok=True)
    CHECK.mkdir(parents=True, exist_ok=True)
    done = []

    # Menu principal 82x61: ícone em cima, placa prateada y=47..60 embaixo.
    for name, text in MENU.items():
        img = Image.open(SRC / name).convert("RGBA")
        assert img.size == (82, 61), (name, img.size)
        erase_row_inpaint(img, (4, 48, 78, 60))
        draw_text(img, (3, 48, 79, 60), text, (10, 10, 10),
                  italic=True, stroke=0)
        # o texto original tem ~8px de altura; o ajuste acima usa a placa
        # inteira, então redesenha menor se ficar grande demais é evitado
        # pelo limite de largura (palavras longas) — ver PNG de conferência.
        img.save(DST / name)
        done.append(name)

    # Botões laranja da tela de avaliação.
    img = Image.open(SRC / "button_later_01_global.png").convert("RGBA")
    erase_row_inpaint(img, (28, 21, 82, 39))          # "LATER" vermelho
    draw_text(img, (24, 20, 86, 40), "DEPOIS", (215, 0, 0),
              italic=False, stroke=1)
    img.save(DST / "button_later_01_global.png")
    done.append("button_later_01_global.png")

    img = Image.open(SRC / "button_write_01_global.png").convert("RGBA")
    erase_row_inpaint(img, (38, 19, 102, 51))         # "WRITE REVIEW"
    draw_text(img, (30, 22, 110, 48), "AVALIAR", (215, 0, 0),
              italic=False, stroke=1)
    img.save(DST / "button_write_01_global.png")
    done.append("button_write_01_global.png")

    # Tela de avaliação 400x240: interior branco, texto à esquerda.
    img = Image.open(SRC / "reply_page_back_e.png").convert("RGBA")
    px = img.load()
    # Interior branco até x=252; à direita o texto original invade a área
    # da fita laranja/cabelo, então ali apagam-se só os pixels escuros/
    # azulados do texto (preserva fita e cabelo, que são quentes).
    for y in range(88, 193):
        for x in range(32, 252):
            px[x, y] = (255, 255, 255, 255)
    for y in range(85, 196):
        for x in range(252, 292):
            r, g, b, a = px[x, y]
            if a > 0 and r < 200 and g < 200 and b < 225 and r <= g + 25:
                px[x, y] = (255, 255, 255, 255)
    for i, line in enumerate(REPLY_LINES):
        draw_text(img, (36, 90 + i * 20, 252, 90 + i * 20 + 16), line,
                  (18, 48, 78), italic=False, stroke=0, align="left")
    img.save(DST / "reply_page_back_e.png")
    done.append("reply_page_back_e.png")

    # Cabeçalho ABOUT do fundo da tela "sobre" (480x320, placa y~28..52).
    img = Image.open(SRC / "ui_about_bg.png").convert("RGBA")
    erase_row_inpaint(img, (185, 30, 295, 52))
    draw_text(img, (195, 34, 285, 50), "SOBRE", (140, 225, 240),
              italic=False, stroke=0)
    img.save(DST / "ui_about_bg.png")
    done.append("ui_about_bg.png")

    # Conferência: folha com todos os PNGs gerados ampliados.
    cells = []
    for name in done:
        im = Image.open(DST / name).convert("RGBA")
        s = 3 if im.width <= 130 else 1
        cells.append((name, im.resize((im.width * s, im.height * s),
                                       Image.NEAREST)))
    sheet = Image.new("RGBA", (max(c[1].width for c in cells) + 8,
                               sum(c[1].height + 16 for c in cells)),
                      (30, 30, 50, 255))
    d = ImageDraw.Draw(sheet)
    y = 0
    for name, im in cells:
        d.text((2, y), name, fill=(255, 255, 0, 255))
        sheet.alpha_composite(im, (2, y + 13))
        y += im.height + 16
    sheet.save(CHECK / "menu-pngs-pt.png")

    for name in done:
        a = Image.open(SRC / name)
        b = Image.open(DST / name)
        assert a.size == b.size, name
        print(f"{name}: {b.size[0]}x{b.size[1]} OK")
    print(f"{len(done)} PNGs em {DST}")


if __name__ == "__main__":
    main()
