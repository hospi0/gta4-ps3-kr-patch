# -*- coding: utf-8 -*-
r"""새 한글 글꼴 — 일본판 글꼴 그림의 가나·한자 칸(160~)을 한글로 다시 그린다

글꼴 = Noto Sans KR(SIL OFL) 굵기 700. 칸 38px·53열·2048² DXT5(알파), 색은 원본처럼 흰색.
칸 0~159(라틴·기호)와 작은 글꼴 두 장, 시스템 구간은 원본 바이트 그대로 둔다.
"""
import os, sys, zlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import atlas, regrid, rpf2, paths
FONT, WGHT, SIZE, SS = r'C:\Windows\Fonts\NotoSansKR-VF.ttf', 700, 36.5, 8
P, C, SIDE, SYS = 38, 53, 2048, 0x1000
SRC = {'IV': ('IV/ps3.rpf', 'textures/fonts.ctd'), 'ELC': ('ELC/ps3.rpf', 'textures/fonts_japan.ctd'),
       'TLAD': ('ELC/DLC1/DLC.rpf', 'ps3/textures/fonts_japan.ctd'), 'TBOGT': ('ELC/DLC2/DLC.rpf', 'ps3/textures/fonts_japan.ctd')}


def unz(d):
    i = d.find(b'\x78\xda'); return d[:i], zlib.decompressobj().decompress(d[i:])


def glyphs(m):
    f = ImageFont.truetype(FONT, int(SIZE * SS)); f.set_variation_by_axes([WGHT])
    asc = f.getbbox('한', anchor='ls'); top, bot = -asc[1], asc[3]
    base = (P * SS + top - bot) / 2 + .5 * SS          # «한»의 세로 가운데를 칸 가운데(19.5)로
    for ch, n in m.items():
        im = Image.new('L', (P * SS, P * SS), 0); d = ImageDraw.Draw(im)
        w = f.getlength(ch); d.text(((P * SS - w) / 2, base), ch, 255, font=f, anchor='ls')
        g = np.asarray(im.resize((P, P), Image.BOX))
        yield ch, n, g


def make(tag, m, cache={}):
    """→ 새 .ctd 바이트"""
    r, n = SRC[tag]; raw = rpf2.read_file(paths.src(r), n)[2]; head, a = unz(raw)
    g = bytearray(a[SYS:]); big = bytes(g[:SIDE * SIDE]); al = atlas.dxt5_alpha(big, SIDE, SIDE).copy()
    first = min(m.values())
    for c in range(first, C * (SIDE // P)):
        y, x = c // C * P, c % C * P; al[y:y + P, x:x + P] = 0
    if not cache:
        cache.update({c: g_ for _, c, g_ in glyphs(m)})
    for c, gl in cache.items():
        y, x = c // C * P, c % C * P; al[y:y + P, x:x + P] = gl
    new = regrid.encode_dxt5(al)
    keep = first // C * P // 4 * (SIDE // 4) * 16      # 한글이 시작하는 줄 위는 원본 바이트 그대로
    out = bytearray(big[:keep] + new[keep:])
    # 한글이 시작하는 줄의 앞쪽 칸(라틴·기호)도 원본 블록 그대로
    bx = (first % C) * P // 4
    for by in range(first // C * P // 4, (first // C + 1) * P // 4):
        o = (by * (SIDE // 4)) * 16; out[o:o + bx * 16] = big[o:o + bx * 16]
    g[:SIDE * SIDE] = out
    co = zlib.compressobj(9); z = head + co.compress(a[:SYS] + bytes(g)) + co.flush()
    return z, len(raw), al


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); import charmap
    m = charmap.load(); cnt = 0
    for t in SRC:
        z, n, al = make(t, m); print(t, '원본 자리', n, '새', len(z), '여유', n - len(z))
        chk = atlas.dxt5_alpha(unz(z)[1][SYS:][:SIDE * SIDE], SIDE, SIDE); print('  되풀이 오차 최대', int(np.abs(chk.astype(int) - al)[114:].max()))
        os.makedirs('미리보기', exist_ok=True)
        if t in ('IV', 'ELC'): Image.fromarray(chk).save('미리보기/글꼴_%s.png' % t)
