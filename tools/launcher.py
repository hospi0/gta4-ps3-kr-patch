# -*- coding: utf-8 -*-
r"""시작 화면(본편·에피소드 고르기) 안내문 — EBOOT.BIN 안 DXT1 그림 두 장(select_np 512x128 · select_np_sd 256x64)

  python tools/launcher.py      # work/eboot/EBOOT.elf(원본 복호본) → work/eboot/EBOOT_kr.elf + 미리보기
암호화된 EBOOT.BIN 은 CTR 방식이라 같은 자리만 바꾸면 된다(selfbin). 서명은 맞지 않으므로 RPCS3 용.
글자 칸의 4x4 블록만 다시 쓴다. 화살표·단추·나머지 바이트는 그대로.
"""
import os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); E = os.path.join(ROOT, 'work', 'eboot')
FONT = r'C:\Windows\Fonts\NotoSansKR-VF.ttf'


def face(size):
    f = ImageFont.truetype(FONT, size); f.set_variation_by_axes([620]); return f

#        그림 자리, (지울 칸 x0,y0,x1,y1 — 4의 배수), 글
JOB = [(0x3E6AA8, 512, 128, [((268, 40, 312, 64), '선택'), ((368, 40, 444, 64), '시작')]),
       (0x3EEB28, 256, 64, [((112, 4, 144, 20), '선택'), ((172, 4, 224, 20), '시작')])]


def dec(d, o, w, h): return np.array(Image.frombytes('RGBA', (w, h), bytes(d[o + 128:o + 128 + w * h // 2]), 'bcn', 1))[..., :3]


def block(g):
    """회색 4x4 → DXT1 (네 단계)"""
    p5 = lambda v: (int(v * 31 / 255 + .5) << 11) | (int(v * 63 / 255 + .5) << 5) | int(v * 31 / 255 + .5)
    a, b = p5(float(g.max())), p5(float(g.min()))
    if a == b: return struct.pack('<HHI', 1, 0, 0x55555555) if a == 0 else struct.pack('<HHI', a, 0, 0)
    hi, lo = float(g.max()), float(g.min()); pal = [hi, lo, (2 * hi + lo) / 3, (hi + 2 * lo) / 3]; bits = 0
    for i, v in enumerate(g.reshape(-1)): bits |= min(range(4), key=lambda k: abs(pal[k] - v)) << (2 * i)
    return struct.pack('<HHI', a, b, bits)


def selfbin(a, b):
    """원본 EBOOT.BIN 의 암호문에 (원본 ELF ^ 한글 ELF) 를 그대로 겹쳐 EBOOT_kr.BIN 을 만든다. 구역 0x980 뒤 = ELF 앞에서부터, 압축 없음"""
    s = bytearray(open(os.path.join(E, 'EBOOT_orig.BIN'), 'rb').read()); o = 0x980; assert struct.unpack_from('>Q', s, 16)[0] == o
    for i in range(0xE0000, 0xE0000 + 0x314A80):
        if a[i] != b[i]: s[o + i] ^= a[i] ^ b[i]
    open(os.path.join(E, 'EBOOT_kr.BIN'), 'wb').write(s)


def main():
    src = open(os.path.join(E, 'EBOOT.elf'), 'rb').read(); d = bytearray(src); shots = []
    for o, w, h, items in JOB:
        old = dec(src, o, w, h); same = None      # 한 줄의 두 낱말은 같은 크기·같은 높이
        for (x0, y0, x1, y1), t in items:
            box = old[y0:y1, x0:x1].max(axis=2).astype(int); ys, xs = np.where(box > 40); top, bot, left, ink = ys.min(), ys.max() + 1, xs.min(), int(np.percentile(box[box > 100], 75))
            S = 8; want = (bot - top) * S; size = 10
            if same: size, top = same
            while not same:
                bb = face(size + 1).getbbox(t)
                if bb[3] - bb[1] > want: break
                size += 1
            same = (size, top)
            f = face(size); bb = f.getbbox(t); L = Image.new('L', ((x1 - x0) * S, (y1 - y0) * S), 0)
            ImageDraw.Draw(L).text((left * S - bb[0], top * S - bb[1]), t, font=f, fill=255); assert left * S + bb[2] - bb[0] <= L.width
            g = np.array(L.resize((x1 - x0, y1 - y0), Image.BOX)).astype(float) * ink / 255
            print('%dx%d «%s» 글자 %.1fpx 밝기 %d 높이 %d' % (w, h, t, size / S, ink, bot - top))
            for by in range(y0, y1, 4):
                for bx in range(x0, x1, 4):
                    k = o + 128 + (by // 4 * (w // 4) + bx // 4) * 8; d[k:k + 8] = block(g[by - y0:by - y0 + 4, bx - x0:bx - x0 + 4])
        new = dec(d, o, w, h); m = np.ones((h, w), bool)
        for (x0, y0, x1, y1), _ in items: m[y0:y1, x0:x1] = False
        assert (new[m] == old[m]).all() and len(d) == len(src); shots += [old, new]
    ok = {i for o, w, h, _ in JOB for i in range(o + 128, o + 128 + w * h // 2)}; assert all(i in ok for i in range(len(d)) if d[i] != src[i])
    open(os.path.join(E, 'EBOOT_kr.elf'), 'wb').write(d); selfbin(src, d)
    im = Image.new('RGB', (1240, 440), (70, 0, 70))
    for i, (s, y) in enumerate(zip(shots, (8, 116, 224, 332))): c = s[36:68, 210:512] if i < 2 else s[0:24, 90:256]; q = Image.fromarray(c); k = 4 if i < 2 else 4; im.paste(q.resize((q.width * k, q.height * k), 0).crop((0, 0, 1224, 100)), (8, y))
    os.makedirs(os.path.join(ROOT, '미리보기'), exist_ok=True); im.save(os.path.join(ROOT, '미리보기', '시작화면_안내문_위원본_아래한글.png'))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); main()
