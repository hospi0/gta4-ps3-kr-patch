# -*- coding: utf-8 -*-
"""북미판 ISO(읽기만)에서 영어 글이 든 rpf 네 개만 work/us 로 뽑는다 — python tools/us_src.py"""
import os, struct, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ISO = r"F:\hospi\roms\ps3 roms\Grand Theft Auto IV & Episodes from Liberty City (USA, Asia) (En,Fr,De,Es,It).dec.iso"
OUT = os.path.join(ROOT, 'work', 'us')
NEED = ['IV/common.rpf', 'ELC/common.rpf', 'ELC/DLC1/DLC.rpf', 'ELC/DLC2/DLC.rpf']


def ls(f, lba, size):
    f.seek(lba * 2048); b = f.read(size); o = 0; R = {}
    while o < size:
        n = b[o]
        if not n: o = (o // 2048 + 1) * 2048; continue
        k = b[o + 32]; name = b[o + 33:o + 33 + k].decode('latin-1').split(';')[0].upper()
        R.setdefault(name, []).append((struct.unpack_from('<I', b, o + 2)[0], struct.unpack_from('<I', b, o + 10)[0], b[o + 25])); o += n
    return R


def find(f, path):
    f.seek(16 * 2048); v = f.read(2048); assert v[1:6] == b'CD001'
    at = (struct.unpack_from('<I', v, 158)[0], struct.unpack_from('<I', v, 166)[0])
    ps = ('PS3_GAME/USRDIR/' + path).upper().split('/')
    for p in ps[:-1]: at = ls(f, *at)[p][0][:2]
    return ls(f, *at)[ps[-1]]      # 4GB 넘는 파일은 조각이 여럿


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    with open(ISO, 'rb') as f:
        for p in NEED:
            ex = find(f, p); print(p, sum(e[1] for e in ex), '바이트')
            if sys.argv[1:] == ['ls']: continue
            q = os.path.join(OUT, *p.split('/')); os.makedirs(os.path.dirname(q), exist_ok=True)
            with open(q, 'wb') as g:
                for lba, n, _ in ex:
                    f.seek(lba * 2048)
                    while n: b = f.read(min(n, 1 << 24)); g.write(b); n -= len(b)
