#!/usr/bin/env python3
"""Generate ISO-8859-1 5x11 font (95 glyphs, 0xA1-0xFF) from tahoma_5_11.ft2.
Lowercase base rows 2-8, accents rows 0-1; uppercase shifted down 2 rows.
Written over build/assets/game/font/exB9_11.ft2 (patch a2, docs/fonte-acentos.md).
"""
import pathlib, unicodedata
ROOT = pathlib.Path(__file__).resolve().parent.parent
FONT = ROOT / "build/assets/game/font"
data = (FONT / "tahoma_5_11.ft2").read_bytes()
W, H = data[0], data[1]
assert (W, H) == (5, 11) and len(data) == 2 + 94 * 7, (W, H, len(data))

def glyph(code):
    off = 2 + (code - 33) * 7
    bits = int.from_bytes(data[off:off+7], "big") >> (56 - W * H)
    return [[(bits >> (W * H - 1 - (r * W + c))) & 1 for c in range(W)] for r in range(H)]

def pack(rows):
    bits = 0
    for r in rows:
        for px in r: bits = (bits << 1) | px
    return (bits << (56 - W * H)).to_bytes(7, "big")

ACCENTS = {  # 2 rows x 5
    "\u0301": ["...##", "..##."],   # acute
    "\u0300": ["##...", ".##.."],   # grave
    "\u0302": [".#.#.", "#...#"],   # circumflex (approx)
    "\u0303": [".##.#", "#.##."],   # tilde
    "\u0308": [".#.#.", "....."],   # diaeresis
    "\u030a": [".###.", ".#.#."],   # ring
}
CEDILLA = [".##..", "..#.."]  # rows 9-10

def compose(ch):
    decomp = unicodedata.normalize("NFD", ch)
    base, marks = decomp[0], decomp[1:]
    special = {"æ":"a","Æ":"A","ø":"o","Ø":"O","ß":"B","ð":"d","Ð":"D","þ":"p","Þ":"P",
               "ª":"a","º":"o","µ":"u","×":"x","÷":"/","¡":"!","¿":"?","«":"<","»":">",
               "¢":"c","£":"L","¥":"Y","§":"S","©":"c","®":"R","°":"o","±":"+","¼":"1","½":"1","¾":"3","¹":"1","²":"2","³":"3","¬":"-","¯":"-","´":"'","¸":"," ,"¨":'"',"·":".","¦":"|","¤":"o","¥":"Y"}
    if ch in special: base, marks = special[ch], []
    if not (33 <= ord(base) <= 126):
        return [[0]*W for _ in range(H)]
    rows = [r[:] for r in glyph(ord(base))]
    if marks and base.isupper():
        rows = [[0]*W, [0]*W] + rows[:9]
    for m in marks:
        if m == "\u0327":
            for i, pat in enumerate(CEDILLA):
                for c, px in enumerate(pat):
                    if px == "#": rows[9+i][c] = 1
        elif m in ACCENTS:
            for i, pat in enumerate(ACCENTS[m]):
                for c, px in enumerate(pat):
                    if px == "#": rows[i][c] = 1
    return rows

out = bytearray([W, H])
for code in range(0xA1, 0x100):
    out += pack(compose(chr(code)))
assert len(out) == 2 + 95 * 7, len(out)
(FONT / "exB9_11.ft2").write_bytes(bytes(out))
print(f"iso font written: {len(out)} bytes")
