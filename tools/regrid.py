# -*- coding: utf-8 -*-
"""PC 한글 글꼴 아틀라스의 «칸 격자»를 PS3 격자로 다시 짠다

  python tools/regrid.py            # 시험: work/regrid_check.png

## 왜 필요한가 (실측)
글꼴 2(일본어·한글)의 큰 아틀라스 `font4` 2048² 는 **칸 격자가 기종마다 다르다**.

| | 칸 크기 | 한 줄 칸 수 | 총 칸 |
|---|---|---|---|
| PC 한글패치 | **41 px** | 49 | 2,401 |
| PS3 원본 | **38 px** | 53 | 2,809 |

`data/fonts*.dat` 의 `[JAPANESE_SUBFONT_1_WIDTH]` 도 PC 36 · PS3 38 로 다르다.
칸 번호(=글자 코드-32)는 두 쪽이 «똑같으므로», 그림만 38 격자로 옮겨 실으면 된다.
PC 쪽 41 px 칸은 38 px 로 줄여 넣는다(글자가 칸을 꽉 채우고 있어 잘라낼 수 없다).

⚠️작은 아틀라스 `font1`(0x400000) · `font3`(0x440000) 는 **두 쪽 격자가 같다**
  (16칸 x 32 px · 줄 40 px) — 그래서 건드리지 않는다.
  화면의 저작권 글이 `G M S X h k m` 만 멀쩡했던 것이 그 증거다
  (PC 한글패치가 `font1` 의 나머지 라틴 칸을 한글로 덮어썼다).
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import atlas

PC_P, PC_C = 41, 49          # PC 한글패치 격자
PS_P, PS_C = 38, 53          # PS3 원본 격자
SIDE = 2048
NCELL = PC_C * PC_C


def encode_dxt5(a):
    """알파 채널(uint8 h x w) → DXT5. 색은 PS3 원본과 같게 «전부 흰색»으로 굽는다."""
    h, w = a.shape
    bh, bw = h // 4, w // 4
    blk = a.reshape(bh, 4, bw, 4).transpose(0, 2, 1, 3).reshape(-1, 16).astype(np.int32)
    a0 = blk.max(1)
    a1 = blk.min(1)
    pal = np.zeros((len(blk), 8), np.int32)
    pal[:, 0], pal[:, 1] = a0, a1
    for k in range(1, 7):
        pal[:, 1 + k] = ((7 - k) * a0 + k * a1) // 7
    d = np.abs(blk[:, :, None] - pal[:, None, :])
    idx = d.argmin(2).astype(np.uint64)                 # (n,16)
    flat = np.zeros(len(blk), np.uint64)
    for p in range(16):
        flat |= idx[:, p] << np.uint64(3 * p)
    out = np.zeros((len(blk), 16), np.uint8)
    out[:, 0] = a0.astype(np.uint8)
    out[:, 1] = a1.astype(np.uint8)
    for k in range(6):
        out[:, 2 + k] = (flat >> np.uint64(8 * k)) & np.uint64(0xFF)
    out[:, 8] = 0xFF; out[:, 9] = 0xFF                  # c0 = 흰색 · c1 = 검정 · 색인 0
    return out.tobytes()


def regrid(alpha):
    """41 격자 그림 → 38 격자 그림"""
    out = np.zeros((SIDE, SIDE), np.uint8)
    for i in range(NCELL):
        sy, sx = (i // PC_C) * PC_P, (i % PC_C) * PC_P
        cell = alpha[sy:sy + PC_P, sx:sx + PC_P]
        if not cell.any():
            continue
        small = np.array(Image.fromarray(cell).resize((PS_P, PS_P), Image.LANCZOS))
        dy, dx = (i // PS_C) * PS_P, (i % PS_C) * PS_P
        out[dy:dy + PS_P, dx:dx + PS_P] = small
    return out


NEWFONT = os.path.join(os.environ.get('WINDIR', r'C:\Windows'),
                       'Fonts', 'HanSantteutDotum-Bold.ttf')
INK_H = 34          # 다시 짠 칸의 «잉크 높이» (PC 41칸의 37 을 38/41 로 줄인 값)
INK_Y = 1


def draw_new(img, new):
    """PC 아틀라스에 없는 글자를 «빈 칸»에 직접 그려 넣는다

    한글패치가 쓴 글꼴과 같은 계통(굵은 돋움)으로, 이미 있는 글자와 같은
    잉크 높이·자리로 맞춘다. 빈 칸은 2401번 뒤 — PS3 격자(53x53=2809)가
    PC 아틀라스(49x49=2401)보다 408칸 넓어서 생기는 자리다."""
    from PIL import ImageFont
    if not new:
        return img
    size = 30
    for size in range(24, 48):                       # 잉크 높이가 INK_H 가 되는 크기
        f = ImageFont.truetype(NEWFONT, size)
        im = Image.new('L', (size * 2, size * 2), 0)
        ImageDraw.Draw(im).text((size // 2, size // 4), '한', 255, font=f)
        ys = np.where(np.asarray(im) > 8)[0]
        if len(ys) and ys.max() - ys.min() + 1 >= INK_H:
            break
    f = ImageFont.truetype(NEWFONT, size)
    for ch, cell in sorted(new.items(), key=lambda x: x[1]):
        im = Image.new('L', (size * 3, size * 3), 0)
        ImageDraw.Draw(im).text((size, size), ch, 255, font=f)
        a = np.asarray(im)
        ys, xs = np.where(a > 8)
        if not len(ys):
            continue
        g = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        h, w = g.shape
        if h > PS_P - INK_Y or w > PS_P:
            g = np.asarray(Image.fromarray(g).resize(
                (min(w, PS_P), min(h, PS_P - INK_Y)), Image.LANCZOS))
            h, w = g.shape
        y0 = (cell // PS_C) * PS_P + INK_Y
        x0 = (cell % PS_C) * PS_P + (PS_P - w) // 2
        img[y0:y0 + h, x0:x0 + w] = np.maximum(img[y0:y0 + h, x0:x0 + w], g)
    return img


def convert_graphics(pc_graphics, new=None):
    """PC 그래픽 구간(푼 것) 에서 font4 만 38 격자로 다시 구워 돌려준다"""
    a = atlas.dxt5_alpha(pc_graphics[:SIDE * SIDE], SIDE, SIDE)
    return encode_dxt5(draw_new(regrid(a), new)) + pc_graphics[SIDE * SIDE:]


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    raw = open(os.path.join(HERE, '..', 'work', 'jp', 'PC_fonts_j.wtd.raw'), 'rb').read()[0x1000:]
    new = convert_graphics(raw)
    print('그래픽 구간 %d → %d 바이트' % (len(raw), len(new)))
    chk = atlas.dxt5_alpha(new[:SIDE * SIDE], SIDE, SIDE)
    Image.fromarray(chk).save(os.path.join(HERE, '..', 'work', 'regrid_font4.png'))
    Image.fromarray(chk[:PS_P * 3]).save(os.path.join(HERE, '..', 'work', 'regrid_rows.png'))
    print('-> work/regrid_font4.png')
