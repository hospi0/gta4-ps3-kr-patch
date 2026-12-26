# -*- coding: utf-8 -*-
r"""북미판(BLUS30682) 한글판 조립 — work/us(원본) → work/us_out, 되읽어 검산
  python tools/us_build.py            # 조립+검산
  python tools/us_build.py check|install <게임 폴더>    # 원본 431개가 온전한지 보고 / 한글판 9개로 바꾸고 md5 대조"""
import hashlib, os, re, shutil, struct, subprocess, sys, zlib
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import charmap, font2, gxt, rpf2, text2, us_exe, us_text
US, OUT = text2.US, os.path.join(ROOT, 'work', 'us_out')
DST = r'D:\hospi\rpcs3\games\Grand Theft Auto IV & Episodes from Liberty City (USA, Asia) (En,Fr,De,Es,It).dec\PS3_GAME\USRDIR'
RPF = ['IV/common.rpf', 'IV/ps3.rpf', 'ELC/common.rpf', 'ELC/ps3.rpf', 'ELC/DLC1/DLC.rpf', 'ELC/DLC2/DLC.rpf']
FILES = RPF + list(us_text.LOOSE) + ['COMP.BIN']
INST = FILES + ['EBOOT.BIN']      # EBOOT 는 us_launcher.py 가 따로 만든다
FONT = {'IV': ('IV/ps3.rpf', 'textures/fonts.ctd', 'IV/common.rpf', 'data/fonts.dat'), 'ELC': ('ELC/ps3.rpf', 'textures/fonts.ctd', 'ELC/common.rpf', 'data/fonts.dat'),
        'TLAD': ('ELC/DLC1/DLC.rpf', 'ps3/textures/fonts.ctd', 'ELC/DLC1/DLC.rpf', 'common/data/fonts.dat'), 'TBOGT': ('ELC/DLC2/DLC.rpf', 'ps3/textures/fonts.ctd', 'ELC/DLC2/DLC.rpf', 'common/data/fonts.dat')}
src = lambda r: os.path.join(US, *r.split('/'))
out = lambda r: os.path.join(OUT, *r.split('/'))
md5 = lambda p: hashlib.md5(open(p, 'rb').read()).hexdigest().upper()
F1, F3, US3, Q = 0x400000 + 4096, 0x440000 + 4096, 0x56000 + 4096, 0x40000
SPACE = {8: 12, 10: 13}      # 낱말 사이(글꼴 0·2번) — 한글 글자에 맞춰 조금 넓힌다


def raw(path, name):
    e = next(x for x in rpf2.entries(path) if x[0].lower() == name.lower()); n, k = rpf2.ondisk(e[2], e[3])
    with open(path, 'rb') as f: f.seek(e[1]); b = f.read(n)
    return (zlib.decompress(b, -15) if k == 'deflate' else b), e


def font(n):
    """한글판 묶음(font4 포함)에 북미판 font1·font3 그림을 넣는다 → (.ctd, 목차 넷째 칸)"""
    r, name = font2.SRC[n]; k, e = raw(os.path.join(ROOT, 'work', 'out', *r.split('/')), name); head, a = font2.unz(k); a = bytearray(a)
    u = font2.unz(raw(src(FONT[n][0]), FONT[n][1])[0])[1]; assert len(u) == 708608 and len(a) == 5640192 and all(x in h[:4096] for h in (u, a) for x in (b'font1.dds', b'font3.dds')) and a[F1:F1 + Q] == u[4096:4096 + Q] and (n == 'ELC' or a[F3:F3 + Q] == u[US3:US3 + Q])
    a[F1:F1 + Q] = u[4096:4096 + Q]; a[F3:F3 + Q] = u[US3:US3 + Q]
    c = zlib.compressobj(9); z = head + c.compress(bytes(a)) + c.flush(); return z + bytes(-len(z) % 16), e[3], bytes(a)


def widths(n):
    t = raw(src(FONT[n][2]), FONT[n][3])[0].decode('latin-1'); m = list(re.finditer(r'(\[WHITESPACE\]\s*?\r?\n)(\d+)', t)); assert len(m) == 3, len(m)
    for x in (m[2], m[0]): t = t[:x.start(2)] + str(SPACE[int(x[2])]) + t[x.end(2):]
    return t.encode('latin-1')


def setflag(path, name, flag):
    """rpf 목차의 넷째 칸(리소스 표시)을 바꾼다"""
    toc, cnt, d = rpf2._toc_raw(path); base = 16 * cnt; hit = 0; key = name.split('/')[-1]
    for i in range(cnt):
        o, s, off, s2 = struct.unpack_from('<4I', toc, 16 * i); p = base + o
        if not off >> 31 and toc[p:toc.index(0, p)].decode('latin-1') == key: struct.pack_into('<I', toc, 16 * i + 12, flag); hit += 1
    assert hit == 1; from Crypto.Cipher import AES
    c = AES.new(rpf2.KEY, AES.MODE_ECB); b = bytes(toc)
    for _ in range(16): b = c.encrypt(b)
    d = bytearray(d); d[rpf2.TOC_OFF:rpf2.TOC_OFF + len(b)] = b; open(path, 'wb').write(d)


def exe():
    e = os.path.join(us_exe.D, 'COMP.elf'); sce = [os.path.join(us_exe.SCE, 'scetool.exe')]; run = lambda *a: subprocess.run(sce + list(a), cwd=us_exe.SCE, capture_output=True, text=True).stdout
    run('-d', src('COMP.BIN'), e); new, _ = us_exe.patch(open(e, 'rb').read()); k = os.path.join(us_exe.D, 'COMP_kr.elf'); open(k, 'wb').write(new)
    if os.path.exists(out('COMP.BIN')): os.remove(out('COMP.BIN'))
    import us_self; open(out('COMP.BIN'), 'wb').write(us_self.rebuild(open(src('COMP.BIN'), 'rb').read(), open(e, 'rb').read(), new))
    b = os.path.join(us_exe.D, 'COMP_back.elf'); run('-d', out('COMP.BIN'), b); x = open(b, 'rb').read(); assert x == new, ('다시 푼 것이 다름', len(x), len(new)); print('COMP.BIN 다시 풀어 같음', len(new))


def main():
    U = text2.units(); m = charmap.load(); news, want, flags = {r: {} for r in RPF}, {}, []
    for n, (r, d) in text2.ARC.items():
        A, st = us_text.make(n, U); enc = us_text.encoder(text2.KIND[n], m)
        for e in A.values():
            for h in e: e[h] = enc(e[h])
        news[r][d + 'american.gxt'] = gxt.build(A); want[r, d + 'american.gxt'] = A
        z, fl, a = font(n); fr, fn, dr, dn = FONT[n]; news[fr][fn] = z; flags.append((fr, fn, fl)); want[fr, fn] = a; w = widths(n); news[dr][dn] = w; want[dr, dn] = w; print(n, dict(st), '글꼴', len(z))
    for r in RPF:
        os.makedirs(os.path.dirname(out(r)), exist_ok=True); print(r, rpf2.replace(src(r), out(r), news[r]))
    for r, n, f in flags: setflag(out(r), n, f)
    for r, A in us_text.loose(U).items():
        enc = us_text.encoder(us_text.LOOSE[r], m); A[''].update({h: enc(v) for h, v in A[''].items()}); os.makedirs(os.path.dirname(out(r)), exist_ok=True); open(out(r), 'wb').write(gxt.build(A)); assert gxt.parse(out(r)) == A; print(r, os.path.getsize(src(r)), os.path.getsize(out(r)))
    exe(); bad = 0
    for r in RPF:
        A = {e[0]: e for e in rpf2.entries(src(r))}; B = {e[0]: e for e in rpf2.entries(out(r))}; assert list(A) == list(B); a, b = open(src(r), 'rb').read(), open(out(r), 'rb').read(); ch, sp = [], []
        for p, e in A.items():
            if e[4]: continue
            f = B[p]; x = a[e[1]:e[1] + rpf2.ondisk(e[2], e[3])[0]]; y = b[f[1]:f[1] + rpf2.ondisk(f[2], f[3])[0]]; sp.append((f[1], f[1] + len(y), p))
            if x != y or e[1:] != f[1:]: ch.append(p)
        sp.sort(); lap = [(s, t) for s, t in zip(sp, sp[1:]) if s[1] > t[0] and (s[2] in ch or t[2] in ch)]; ex = [k[1] for k in want if k[0] == r]; ok = sorted(ch) == sorted(ex) and not lap
        for p in ex:
            if p.endswith('.ctd'):      # 목차 종류 번호·RSC 머리·플래그·크기
                e = B[p]; o = e[1] & ~0x7FF; import struct as st
                ok &= e[1] & 0x7FF == A[p][1] & 0x7FF == 7 and b[o:o + 8] == b'RSC\x05\x07\0\0\0' and st.unpack_from('<I', b, o + 8)[0] == e[3] and o + e[2] <= len(b) and len(zlib.decompressobj().decompress(b[o + 12:o + e[2]])) == len(want[r, p])
            d = raw(out(r), p)[0]; w = want[r, p]; ok &= gxt.parse(d) == w if p.endswith('.gxt') else font2.unz(d)[1] == w if p.endswith('.ctd') else d == w
        bad += not ok; print(r, '바뀐 항목', ch, '겹침', lap[:2], '정상' if ok else '★이상')
    print('검산', '모두 정상' if not bad else '★이상'); return bad


def install(top, dry):
    """top = 하스피가 새로 설치한 게임 폴더(PS3_GAME 이 든 곳). 원본 431개가 온전할 때만 10개를 바꾼다"""
    import us_src, us_unpack
    with open(us_src.ISO, 'rb') as f: _, F = us_unpack.catalog(f)
    at = lambda p: os.path.join(top, *p.split('/')); ours = {'PS3_GAME/USRDIR/' + r for r in INST}
    miss = [p for p in F if not p.startswith('PS3_UPDATE/') and not os.path.exists(at(p))]
    bad = [p for p in F if not p.startswith('PS3_UPDATE/') and p not in miss and p not in ours and os.path.getsize(at(p)) != sum(x[1] for x in F[p])]
    odd = [r for r in INST if 'PS3_GAME/USRDIR/' + r not in miss and md5(at('PS3_GAME/USRDIR/' + r)) not in (md5(src(r)), md5(out(r)))]
    print('원본 파일', len(F), '없는 것', len(miss), miss[:5], '크기 다름', bad[:5], '바꿀 파일이 원본도 한글판도 아님', odd)
    if miss or bad or odd: print('★설치가 온전하지 않아 아무것도 바꾸지 않음'); return 1
    if dry: print('온전함 — 바꿀 수 있음'); return 0
    no = 0
    for r in INST:
        q = at('PS3_GAME/USRDIR/' + r); shutil.copyfile(out(r), q + '.new'); os.replace(q + '.new', q); ok = md5(q) == md5(out(r)); no += not ok; print(r, md5(q), '일치' if ok else '★다름')
    return no


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); sys.exit(install(sys.argv[2], sys.argv[1] == 'check') if sys.argv[1:2] in (['install'], ['check']) else main())
