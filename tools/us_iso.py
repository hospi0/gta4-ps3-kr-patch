# -*- coding: utf-8 -*-
r"""북미판(BLUS30682) ISO용 배포 패치 — .dec.iso 하나에 xdelta 하나
  python tools/us_iso.py plan    # 목차 고침까지만 계산하고 새 목차를 되읽어 검사
  python tools/us_iso.py make    # 결과 ISO 를 디스크에 쓰지 않고 xdelta 로 흘려 만들고 md5 를 적음
  python tools/us_iso.py check   # 패치를 원본에 적용한 바이트의 md5 + 바꾼 파일 되읽기
원본 = work/iso/us_orig.iso(F: 원본 사본).
rpf 4개가 원래 자리보다 270섹터쯤 크다 → 그 뒤 파일을 밀고, 맨 끝 PS3UPDAT.PUP(256MB)의 0 채움 꼬리를 민 만큼 줄여 ISO 크기를 지킨다.
고치는 목차: ISO9660 · Joliet · UDF 파일 항목(자리·크기·검사합) · 0번 섹터 영역표(PUP 시작)."""
import hashlib, os, struct, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import us_build as B, us_unpack
from iso_patch import crc
D = os.path.join(ROOT, 'work', 'iso'); ISO = os.path.join(D, 'us_orig.iso'); PAT = os.path.join(D, 'us.xdelta'); MD = os.path.join(D, 'us.md5')
XD = r'C:\claude\utils\xdelta.exe'; S = 2048; CH = 1 << 24; SRCMD5 = '13a113411a111d07c81bbaa9e804a8fa'
PUP = 'PS3_UPDATE/PS3UPDAT.PUP'; sec = lambda n: (n + S - 1) // S; U = 'PS3_GAME/USRDIR/'


def records(head):
    """ISO9660·Joliet 두 목차의 모든 파일 기록 → [(기록 자리, 섹터, 크기)]"""
    R = []
    for s in range(16, 40):
        v = head[s * S:s * S + S]
        if v[0] == 255: break
        if v[0] not in (1, 2): continue
        st = [(struct.unpack_from('<I', v, 158)[0], struct.unpack_from('<I', v, 166)[0])]
        while st:
            lba, n = st.pop(); o = lba * S; e = o + n
            while o < e:
                k = head[o]
                if not k: o = (o // S + 1) * S; continue
                a, z = struct.unpack_from('<I', head, o + 2)[0], struct.unpack_from('<I', head, o + 10)[0]
                if head[o + 25] & 2:
                    if head[o + 33:o + 33 + head[o + 32]] not in (b'\0', b'\1'): st.append((a, z))
                else: R.append((o, a, z))
                o += k
    return R


def udf(head, base):
    """UDF 파일 항목 → [(섹터, 전체 크기, [(조각 기록 자리, 섹터, 길이)])]"""
    R = []
    for s in range(len(head) // S):
        x = head[s * S:s * S + S]
        if struct.unpack_from('<H', x)[0] != 261 or (sum(x[:16]) - x[4]) & 255 != x[4] or x[27] != 5: continue
        ea, ad = struct.unpack_from('<2I', x, 168); assert x[34] & 7 == 1 and ad % 16 == 0; L = []
        for a in range(176 + ea, 176 + ea + ad, 16):
            ln, pos, part = struct.unpack_from('<2IH', x, a); assert ln >> 30 == 0 and part == 0, (s, ln, part); L.append((s * S + a, base + pos, ln))
        R.append((s, struct.unpack_from('<Q', x, 56)[0], L))
    return R


def pbase(head):
    v = {struct.unpack_from('<I', head, s * S + 188)[0] for s in range(256) if struct.unpack_from('<H', head, s * S)[0] == 5}; assert len(v) == 1; return v.pop()


def plan():
    with open(ISO, 'rb') as f:
        size = f.seek(0, 2); _, F = us_unpack.catalog(f); lo = min(x[0] for l in F.values() for x in l); f.seek(0); h0 = f.read(lo * S); head = bytearray(h0); N = {}
        for r in B.INST:
            (a, n), = F[U + r]; old, new = open(B.src(r), 'rb').read(), open(B.out(r), 'rb').read(); f.seek(a * S); assert len(old) == n and f.read(n) == old, r; N[a] = (r, n, new)
        (pa, pn), = F[PUP]; f.seek(pa * S); m = f.read(48); real = sum(struct.unpack_from('>2Q', m, 32)); assert m[:5] == b'SCEUF'
        grow = sorted((a, max(0, sec(len(w)) - sec(n))) for a, (r, n, w) in N.items()); grow = [g for g in grow if g[1]]; tot = sum(g[1] for g in grow); pad = -tot % 32; grow[-1] = (grow[-1][0], grow[-1][1] + pad); tot += pad
        assert grow[-1][0] < pa and pn - tot * S > real + (1 << 20); f.seek(pa * S + pn - tot * S); assert not any(f.read(tot * S)) and size - (pa * S + pn) == 32 * S
    mv = lambda a: a + sum(k for g, k in grow if g < a); ln = {a: len(w) for a, (r, n, w) in N.items()}; ln[pa] = pn - tot * S
    R = records(h0); base = pbase(h0); Q = udf(h0, base); assert len(R) == len(set(o for o, _, _ in R))
    for o, a, n in R:
        z = ln.get(a, n) if n else n; assert a not in ln or n == (pn if a == pa else N[a][1])
        struct.pack_into('<I', head, o + 2, mv(a)); struct.pack_into('>I', head, o + 6, mv(a)); struct.pack_into('<I', head, o + 10, z); struct.pack_into('>I', head, o + 14, z)
    for s, tl, L in Q:
        for a, p, n in L:
            if p in ln and n: assert len(L) == 1 and tl == n; struct.pack_into('<I', head, a, ln[p]); struct.pack_into('<Q', head, s * S + 56, ln[p]); struct.pack_into('<Q', head, s * S + 64, sec(ln[p]))
            struct.pack_into('<I', head, a + 4, mv(p) - base)
        x = s * S; k, = struct.unpack_from('<H', head, x + 10); assert crc(h0[x + 16:x + 16 + k]) == struct.unpack_from('<H', h0, x + 8)[0]
        struct.pack_into('<H', head, x + 8, crc(head[x + 16:x + 16 + k])); head[x + 4] = (sum(head[x:x + 16]) - head[x + 4]) & 255
    g = struct.unpack_from('>I', h0)[0]; T = list(struct.unpack_from('>%dI' % (2 * g), h0, 8)); assert T[1] < grow[0][0] and pa in T and T[-1] == size // S - 1; struct.pack_into('>%dI' % (2 * g), head, 8, *[mv(t) if t == pa else t for t in T])
    # 결과 = 조각 목록 (새 바이트 | 원본의 자리·길이)
    P = [bytes(head)]; at = lo
    for a in sorted(N):
        r, n, w = N[a]; P.append((at * S, (a - at) * S)); k = sec(n) + dict(grow).get(a, 0); assert len(w) <= k * S; P.append(w + bytes(k * S - len(w))); at = a + sec(n)
    P += [(at * S, (pa * S + pn - tot * S) - at * S), (pa * S + pn, size - pa * S - pn)]; P = [p for p in P if isinstance(p, bytes) or p[1]]
    assert sum(len(p) if isinstance(p, bytes) else p[1] for p in P) == size
    return P, size, h0, bytes(head), F, N, mv, tot


class View:
    """조각 목록을 파일처럼 읽기"""
    def __init__(s, P): s.P, s.p, s.f = P, 0, open(ISO, 'rb')
    def seek(s, p): s.p = p
    def read(s, n):
        o = []; at = 0
        for p in s.P:
            k = len(p) if isinstance(p, bytes) else p[1]; lo, hi = max(at, s.p), min(at + k, s.p + n)
            if lo < hi:
                if isinstance(p, bytes): o.append(p[lo - at:hi - at])
                else: s.f.seek(p[0] + lo - at); o.append(s.f.read(hi - lo))
            at += k
        b = b''.join(o); s.p += len(b); return b


def verify(P, h0, head, F, N, tot):
    """새 목차 세 벌을 따로 읽어 같은 파일 자리를 가리키는지, 파일마다 원본 내용(또는 새 파일)이 거기 있는지"""
    v = View(P); _, G = us_unpack.catalog(v); assert list(G) == list(F); by = {U + r: w for r, _, w in N.values()}; bad = []; V = View([(0, os.path.getsize(ISO))])
    for p, e in F.items():
        x = G[p]; assert len(x) == len(e)
        if p in by: (a, n), = x; v.seek(a * S); ok = v.read(n) == by[p] and n == len(by[p])
        else:
            ok = True
            for (a, n), (b, m) in zip(x, e):
                ok &= n == m - (tot * S if p == PUP else 0)
                for o in {0, max(0, n // 2), max(0, n - 65536)}: v.seek(a * S + o); V.seek(b * S + o); k = min(65536, n - o); ok &= v.read(k) == V.read(k)
        if not ok: bad.append(p)
    j = sorted({x for e in G.values() for x in e if x[1]}); i = sorted({(a, n) for _, a, n in records(head) if n}); q = {(a, n) for _, _, L in udf(head, pbase(head)) for _, a, n in L if n}
    iv = [z for a, n in j for z in [(a, a + sec(n))]]; lap = [t for t in zip(iv, iv[1:]) if t[0][1] > t[1][0]]
    def cover(L):      # 1GB 넘는 파일은 목차마다 조각 나누는 크기가 다르다 → 이어 붙여 비교
        o = []
        for a, n in sorted(L):
            if o and o[-1][1] == a and o[-1][2]: o[-1][1:] = [a + sec(n), n % S == 0 and n >= 1 << 29]
            else: o.append([a, a + sec(n), n % S == 0 and n >= 1 << 29])
        return {(a, b) for a, b, _ in o}
    print('파일', len(G), '내용 다름', bad, '목차 두 벌 같음', i == j, 'UDF 같음', cover(q) == cover(j), '겹침', lap); assert not bad and i == j and cover(q) == cover(j) and not lap


def main(op):
    P, size, h0, head, F, N, mv, tot = plan(); h = hashlib.md5(); print('민 섹터', tot, '바뀐 목차 바이트', sum(a != b for a, b in zip(h0, head)))
    if op == 'plan': verify(P, h0, head, F, N, tot); return
    if op == 'make':
        p = subprocess.Popen([XD, '-e', '-9', '-c', '-A=', '-s', ISO], stdin=subprocess.PIPE, stdout=open(PAT, 'wb')); at = 0; f = open(ISO, 'rb')
        for x in P:
            if isinstance(x, bytes): h.update(x); p.stdin.write(x); at += len(x); continue
            f.seek(x[0]); n = x[1]
            while n: b = f.read(min(CH, n)); h.update(b); p.stdin.write(b); n -= len(b); at += len(b)
        p.stdin.close(); assert p.wait() == 0 and at == size; open(MD, 'w').write(h.hexdigest()); print('패치', os.path.getsize(PAT), '결과 md5', h.hexdigest(), '크기', size)
    if op == 'check':
        p = subprocess.Popen([XD, '-d', '-c', '-s', ISO, PAT], stdout=subprocess.PIPE); at = 0
        while b := p.stdout.read(CH): h.update(b); at += len(b)
        assert p.wait() == 0 and at == size and h.hexdigest() == open(MD).read(); print('적용 검사 통과', h.hexdigest())
    if op == 'src':
        with open(ISO, 'rb') as f:
            while b := f.read(CH): h.update(b)
        assert h.hexdigest() == SRCMD5; print('원본 사본 md5 맞음')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); main(sys.argv[1])
