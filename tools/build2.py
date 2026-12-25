# -*- coding: utf-8 -*-
r"""새 한글판 조립 — 원본(SRC)에서 읽어 work/out 에 만들고 되읽어 전수 검산한다

  python tools/build2.py            # 조립 + 검산
  python tools/build2.py install    # 검산을 통과한 work/out 을 설치본(DST)에 넣고 md5 대조
"""
import hashlib, os, shutil, struct, sys, zlib
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import atlas, charmap, font2, gxt, launcher, paths, rpf2, text2
OUT = os.path.join(ROOT, 'work', 'out')
RPF = ['IV/common.rpf', 'IV/ps3.rpf', 'ELC/common.rpf', 'ELC/ps3.rpf', 'ELC/DLC1/DLC.rpf', 'ELC/DLC2/DLC.rpf']
LOOSE = list(text2.LOOSE)
KEEP = ['IV/update/data/FONTS_JAPAN.DAT']      # 일본판 원본 그대로(옛 이식판이 고친 것을 되돌린다)
EBOOT = 'EBOOT.BIN'      # 시작 화면 안내문 그림(launcher.py)
FILES = RPF + LOOSE + KEEP + [EBOOT]
out = lambda r: os.path.join(OUT, *r.split('/'))
md5 = lambda p: hashlib.md5(open(p, 'rb').read()).hexdigest().upper()


def plain(path, name):
    """푼 바이트"""
    e = next(x for x in rpf2.entries(path) if not x[4] and x[0].lower() == name.lower())
    n, k = rpf2.ondisk(e[2], e[3])
    with open(path, 'rb') as f: f.seek(e[1]); b = f.read(n)
    return zlib.decompress(b, -15) if k == 'deflate' else b


def encode(J, kind, m):
    enc = charmap.encoder(kind, m)
    for e in J.values():
        for h in e: e[h] = enc(e[h])
    return J


def build():
    U = text2.units(); m = charmap.extend(''.join(U[2].values()) + ''.join(''.join(x.values()) for x in U[3].values()) + ''.join(text2.PLAIN.values()))
    news, want = {r: {} for r in RPF}, {}
    for n, (r, d) in text2.ARC.items():
        J, st, left = text2.make(n, U); assert not left, left[:3]
        E = encode(J, text2.KIND[n], m); news[r][d + 'japanese.gxt'] = gxt.build(E); want[r, d + 'japanese.gxt'] = E
        z, room, al = font2.make(n, m); fr, fn = font2.SRC[n]; assert len(z) <= room; news[fr][fn] = z; want[fr, fn] = al
        print(n, dict(st))
    for r in RPF:
        os.makedirs(os.path.dirname(out(r)), exist_ok=True); print(r, rpf2.replace(paths.src(r), out(r), news[r]))
    for r, J in text2.loose(U).items():
        E = encode(J, text2.LOOSE[r], m); os.makedirs(os.path.dirname(out(r)), exist_ok=True)
        open(out(r), 'wb').write(gxt.build(E)); assert gxt.parse(out(r)) == E, r
    for r in KEEP:
        os.makedirs(os.path.dirname(out(r)), exist_ok=True); shutil.copyfile(paths.src(r), out(r))
    launcher.main(); shutil.copyfile(os.path.join(launcher.E, 'EBOOT_kr.BIN'), out(EBOOT)); a, b = open(paths.src(EBOOT), 'rb').read(), open(out(EBOOT), 'rb').read()
    assert len(a) == len(b) and all(any(o + 0x980 + 128 <= i < o + 0x980 + 128 + w * h // 2 for o, w, h, _ in launcher.JOB) for i in range(len(a)) if a[i] != b[i]); print(EBOOT, '바뀐 바이트', sum(x != y for x, y in zip(a, b)))
    return want


def verify(want):
    import numpy as np
    bad = 0
    for r in RPF:
        A = {e[0]: e for e in rpf2.entries(paths.src(r))}; B = {e[0]: e for e in rpf2.entries(out(r))}; assert list(A) == list(B), r
        a, b = open(paths.src(r), 'rb').read(), open(out(r), 'rb').read(); ch = []; span = []
        for p, e in A.items():
            if e[4]: continue
            f = B[p]; x = a[e[1]:e[1] + rpf2.ondisk(e[2], e[3])[0]]; y = b[f[1]:f[1] + rpf2.ondisk(f[2], f[3])[0]]
            span.append((f[1], f[1] + len(y), p))
            if x != y or e[1:] != f[1:]: ch.append(p)
        span.sort(); lap = [(s, t) for s, t in zip(span, span[1:]) if s[1] > t[0] and s[2] in ch + [t[2]] and t[2] in ch + [s[2]] and (s[2] in ch or t[2] in ch)]
        exp = [k[1] for k in want if k[0] == r]
        ok = sorted(ch) == sorted(exp) and not lap
        for p in exp:
            d = plain(out(r), p); w = want[r, p]
            if p.endswith('.gxt'): same = gxt.parse(d) == w
            else:
                g = font2.unz(d)[1][font2.SYS:]; g0 = font2.unz(plain(paths.src(r), p))[1][font2.SYS:]; S = font2.SIDE ** 2
                same = g[S:] == g0[S:] and len(g) == len(g0) and int(np.abs(atlas.dxt5_alpha(g[:S], font2.SIDE, font2.SIDE)[152:].astype(int) - w[152:]).max()) <= 40
            ok &= bool(same); print('   ', p, '되읽기', '같음' if same else '다름')
        bad += not ok; print(r, '바뀐 항목', ch, '겹침', lap[:2], '정상' if ok else '★이상')
    return bad


def install():
    for r in FILES:
        tmp = paths.dst(r) + '.new'; shutil.copyfile(out(r), tmp); os.replace(tmp, paths.dst(r))
        a, b, c = md5(paths.src(r)), md5(out(r)), md5(paths.dst(r)); print(r, '원본', a, '설치', c, '일치' if b == c else '★다름')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if sys.argv[1:] == ['install']: install()
    else:
        n = verify(build()); print('검산', '모두 정상' if not n else '★이상 %d' % n); sys.exit(bool(n))
