# -*- coding: utf-8 -*-
"""북미판 실행 파일(SELF, 앱 키 0007) 고쳐 넣기 — 원본 껍데기·구역 열쇠를 그대로 두고 고친 구역만 다시 암호화, 구역 해시와 머리 서명을 새로 만든다.
scetool 로 새로 싸면 열쇠가 바뀌어 파일 전체가 달라지고, 배포 패치에 실행 파일이 통째로 들어간다."""
import hashlib, hmac, os, struct
from Crypto.Cipher import AES
from Crypto.Util import Counter
SCE = r'C:\claude\utils\scetool'
ctr = lambda k, iv, x: AES.new(k, AES.MODE_CTR, counter=Counter.new(128, initial_value=int.from_bytes(iv, 'big'))).encrypt(x)


def keyset(rev):
    for sec in open(os.path.join(SCE, 'data', 'keys')).read().split('['):
        v = dict(l.split('=', 1) for l in sec.splitlines() if '=' in l)
        if v.get('type') == 'SELF' and v.get('self_type') == 'APP' and int(v.get('revision', 'ffff'), 16) == rev: return v


def curve(K):
    c = bytes(x ^ 255 for x in open(os.path.join(SCE, 'data', 'ldr_curves'), 'rb').read()[int(K['ctype'], 16) * 121:][:121])
    return [int.from_bytes(x, 'big') for x in (c[:20], c[20:40], c[40:60], c[60:81], c[81:101], c[101:121])]


def mul(k, u, P, A):
    def add(u, v):
        if not u or not v: return u or v
        if u[0] == v[0] and (u[1] + v[1]) % P == 0: return None
        l = (3 * u[0] ** 2 + A) * pow(2 * u[1], -1, P) if u == v else (v[1] - u[1]) * pow(v[0] - u[0], -1, P); x = (l * l - u[0] - v[0]) % P; return x, (l * (u[0] - x) - u[1]) % P
    r = None
    while k:
        if k & 1: r = add(r, u)
        u = add(u, u); k >>= 1
    return r


def elf_of(b):
    """SELF → 풀린 구역들로 ELF 머리·구역만 맞춰 보기 위한 {구역 번호: 바이트}"""
    H, q, n, key, T = head(b); return {ix: ctr(key(ki), key(ii), b[o:o + z]) for _, o, z, ty, ix, hs, si, en, ki, ii, co in T if ty == 2 and z}


def head(b):
    rev, = struct.unpack_from('>H', b, 8); mo, = struct.unpack_from('>I', b, 12); hl, = struct.unpack_from('>Q', b, 16); K = keyset(rev); p = 32 + mo
    info = AES.new(bytes.fromhex(K['erk']), AES.MODE_CBC, bytes.fromhex(K['riv'])).decrypt(bytes(b[p:p + 64])); H = bytearray(bytes(b[:p]) + info + ctr(info[:16], info[32:48], bytes(b[p + 64:hl]))); q = p + 64
    _, _, n, _ = struct.unpack_from('>QIII', H, q); ks = q + 32 + 48 * n; key = lambda i: bytes(H[ks + 16 * i:ks + 16 * i + 16])
    return H, q, n, key, [(i,) + struct.unpack_from('>QQIIIIIIII', H, q + 32 + 48 * i) for i in range(n)]


def rebuild(src, old, new):
    """src = 원본 SELF, old = 그 ELF, new = 고친 ELF(크기 같음) → 새 SELF"""
    b = bytearray(src); hl, = struct.unpack_from('>Q', b, 16); H, q, n, key, T = head(b); K = keyset(struct.unpack_from('>H', b, 8)[0]); eh, ph, sh, si_, _, ci = struct.unpack_from('>6Q', b, 48); assert len(old) == len(new)
    po, = struct.unpack_from('>Q', new, 32); pn, = struct.unpack_from('>H', new, 56); so, = struct.unpack_from('>Q', new, 40); seg = lambda e, i: struct.unpack_from('>II6Q', e, po + 56 * i); done = bytearray(len(new)); ks = q + 32 + 48 * n
    H[eh:eh + 64] = new[:64]; H[ph:ph + 56 * pn] = new[po:po + 56 * pn]; done[:64] = b'\1' * 64; done[po:po + 56 * pn] = b'\1' * (56 * pn)
    for i, o, z, ty, ix, hs, si, en, ki, ii, co in T:
        if ty != 2 or not z: continue
        a = seg(old, ix); w = seg(new, ix); assert co == 1 and en == 3 and hs == 2 and a[5] == z and a[2] == w[2]; fo, m = w[2], w[5]; assert ctr(key(ki), key(ii), bytes(b[o:o + z])) == old[fo:fo + z]
        if m > z: assert all(not (o < t[1] + t[2] and t[1] < o + m) for t in T if t[0] != i and t[2])      # 구역 사이는 뜻 없는 채움값(모든 파일이 같음)
        x = new[fo:fo + m]; b[o:o + m] = ctr(key(ki), key(ii), x); struct.pack_into('>Q', H, q + 32 + 48 * i + 8, m); assert struct.unpack_from('>2Q', H, si_ + 32 * ix) == (o, z); struct.pack_into('>Q', H, si_ + 32 * ix + 8, m)
        H[ks + 16 * si:ks + 16 * si + 20] = hmac.new(b''.join(key(si + 2 + t) for t in range(4)), x, hashlib.sha1).digest(); done[fo:fo + m] = b'\1' * m
    assert all(done[i] for i in range(len(new)) if new[i] != old[i]), '구역 밖이 바뀜'
    d = ci                                                    # 관리 정보: 종류 2 = 파일 해시(원본이 ELF 의 SHA-1 이면 새 값으로)
    while True:
        t, z, nx = struct.unpack_from('>IIQ', H, d); i = H.find(hashlib.sha1(old).digest(), d, d + z)
        if i >= 0: H[i:i + 20] = hashlib.sha1(new).digest()
        if t == 2: print('   파일 해시 칸', '새로 적음' if i >= 0 else '원본과 셈법이 달라 그대로 둠')
        d += z
        if not nx: break
    P, A, _, N, GX, GY = curve(K); sl, = struct.unpack_from('>Q', H, q); sig = hashlib.sha1(H[:sl]).digest(); e = int.from_bytes(sig, 'big'); pv = int(K['priv'], 16)
    k = int.from_bytes(hashlib.sha512(K['priv'].encode() + sig).digest(), 'big') % (N - 1) + 1; r = mul(k, (GX, GY), P, A)[0] % N; s = pow(k, -1, N) * (e + r * pv) % N; H[sl:sl + 42] = r.to_bytes(21, 'big') + s.to_bytes(21, 'big')
    p = q - 64; b[:p] = H[:p]; b[q:hl] = ctr(bytes(H[p:p + 16]), bytes(H[p + 32:p + 48]), bytes(H[q:hl])); return bytes(b)
