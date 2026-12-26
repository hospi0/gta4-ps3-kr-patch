# -*- coding: utf-8 -*-
"""북미판 ISO(읽기만)를 설치 폴더에 푼다.
★목차는 반드시 Joliet(종류 2) — 기본 목차(종류 1)는 8단계보다 깊은 폴더가 빠져 193개(3.2GB)가 없어진다.
  us_unpack.py check  : 쓰지 않고 대조만(없는 파일·크기·내용)
  us_unpack.py new    : 새 폴더에 통째로(있으면 멈춤)
  us_unpack.py fill   : 없는 파일만 채운다(있는 파일은 안 건드림)"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import us_src, us_build
TOP = os.path.dirname(os.path.dirname(us_build.DST))


def catalog(f):
    """→ (폴더 목록, {경로: [(자리, 길이)…]}). 경로표의 폴더 수와 맞는지까지 확인"""
    for s in range(16, 40):
        f.seek(s * 2048); v = f.read(2048); assert v[0] != 255, 'Joliet 목차 없음'
        if v[0] == 2: break
    D, F = [], {}
    def walk(lba, size, rel):
        f.seek(lba * 2048); b = f.read(size); o = 0; sub = []
        while o < size:
            n = b[o]
            if not n: o = (o // 2048 + 1) * 2048; continue
            k = b[o + 32]; nm = b[o + 33:o + 33 + k]; at = struct.unpack_from('<I', b, o + 2)[0], struct.unpack_from('<I', b, o + 10)[0]
            if nm not in (b'\0', b'\1'):
                p = rel + nm.decode('utf-16-be').split(';')[0]
                if b[o + 25] & 2: sub.append((at, p))
                else: F.setdefault(p, []).append(at)
            o += n
        for at, p in sub: D.append(p); walk(*at, p + '/')
    walk(struct.unpack_from('<I', v, 158)[0], struct.unpack_from('<I', v, 166)[0], '')
    f.seek(struct.unpack_from('<I', v, 140)[0] * 2048); t = f.read(struct.unpack_from('<I', v, 132)[0]); o = c = 0
    while o < len(t) and t[o]: c += 1; o += 8 + t[o] + (t[o] & 1)
    assert c == len(D) + 1, (c, len(D))
    return D, F


path = lambda p: os.path.join(TOP, *p.split('/'))
size = lambda e: sum(x[1] for x in e)

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); mode = sys.argv[1]
    with open(us_src.ISO, 'rb') as f:
        D, F = catalog(f); print('폴더', len(D), '파일', len(F), '바이트', sum(map(size, F.values())))
        if mode == 'new': os.makedirs(TOP)
        need = [p for p in F if not os.path.exists(path(p))]; print('없는 파일', len(need), '바이트', sum(size(F[p]) for p in need))
        if mode in ('new', 'fill'):
            for d in D: os.makedirs(path(d), exist_ok=True)
            for p in need:
                t = path(p) + '.part'
                with open(t, 'wb') as g:
                    for lba, n in F[p]:
                        f.seek(lba * 2048)
                        while n: b = f.read(min(n, 1 << 24)); assert b; g.write(b); n -= len(b)
                os.rename(t, path(p))
        # 대조: 크기 전수 + 내용(앞·가운데·뒤·조각 경계 64KB씩). 우리가 바꾼 파일은 다른 게 맞다
        bad = []; diff = []
        for p, e in F.items():
            if not os.path.exists(path(p)): continue
            if os.path.getsize(path(p)) != size(e): bad.append(p); continue
            with open(path(p), 'rb') as g:
                o = 0
                for lba, n in e:
                    for q in {0, max(0, n // 2 - 32768), max(0, n - 65536)}:
                        f.seek(lba * 2048 + q); g.seek(o + q); k = min(65536, n - q)
                        if f.read(k) != g.read(k): diff.append(p); break
                    o += n
        print('크기 다름', bad); print('내용 다름', sorted(set(diff))); print('아직 없음', sum(not os.path.exists(path(p)) for p in F))
