# -*- coding: utf-8 -*-
"""북미판 시작 화면 안내문 — EBOOT.BIN 안 DXT5 그림(영어 두 장)의 SELECT·START 를 «선택»·«시작»으로 바꾸고 다시 서명한다.
  python tools/us_launcher.py     # work/usprobe/EBOOT.BIN(원본) → work/us_out/EBOOT.BIN (설치는 안 함)
글자 칸의 4x4 블록만 다시 쓴다. 서명 키 0007 은 공개돼 있어 us_self.py 로 정식 서명한다 → check() 가 서명·구역 해시를 따로 검산."""
import hashlib, hmac, os, struct, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from Crypto.Cipher import AES
from Crypto.Util import Counter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import launcher, us_exe
ROOT = os.path.dirname(HERE); D = us_exe.D; SRC = os.path.join(D, 'EBOOT.BIN'); OUT = os.path.join(ROOT, 'work', 'us_out', 'EBOOT.BIN')
# 그림 자리, 크기, 같은 자리 일본판 그림(글자 높이 견본), (지울 칸 — 4의 배수), 글
JOB = [(0x3E6AF8, 512, 128, 0, [((260, 36, 324, 64), '선택'), ((368, 36, 424, 64), '시작')]),
       (0x436D78, 256, 64, 1, [((104, 0, 144, 20), '선택'), ((168, 0, 204, 20), '시작')])]


def dec(d, o, w, h): return np.array(Image.frombytes('RGBA', (w, h), bytes(d[o + 128:o + 128 + w * h]), 'bcn', 3)).astype(int)


def block5(g, a):
    """회색·투명도 4x4 → DXT5"""
    hi, lo = int(a.max()), int(a.min())
    if hi == lo: al = bytes([hi, lo]) + bytes(6)
    else:
        pal = [hi, lo] + [((7 - i) * hi + i * lo) // 7 for i in range(1, 7)]; bits = 0
        for i, v in enumerate(a.reshape(-1)): bits |= min(range(8), key=lambda k: abs(pal[k] - int(v))) << (3 * i)
        al = bytes([hi, lo]) + bits.to_bytes(6, 'little')
    return al + launcher.block(g)


def draw(src):
    d = bytearray(src); jp = open(os.path.join(launcher.E, 'EBOOT.elf'), 'rb').read(); ok = set()
    for o, w, h, j, items in JOB:
        old = dec(src, o, w, h); jo, jw, jh, ji = launcher.JOB[j]; b = ji[0][0]
        z = launcher.dec(jp, jo, jw, jh)[b[1]:b[3], b[0]:b[2]].max(2) > 40; ys = np.where(z.any(1))[0]; want = int(ys[-1] - ys[0] + 1)      # 일본판 한글과 같은 글자 높이
        S = 8; size = 10
        while (lambda q: q[3] - q[1])(launcher.face(size + 1).getbbox('선택')) <= want * S: size += 1
        for (x0, y0, x1, y1), t in items:
            box = old[y0:y1, x0:x1, :3].max(2); ys, xs = np.where(box > 40); left = int(xs.min()); mid = (ys.min() + ys.max() + 1) / 2; ink = 140
            f = launcher.face(size); q = f.getbbox(t); L = Image.new('L', ((x1 - x0) * S, (y1 - y0) * S), 0); top = round(mid * S - (q[3] - q[1]) / 2)
            ImageDraw.Draw(L).text((left * S - q[0], top - q[1]), t, font=f, fill=255); assert left * S + q[2] - q[0] <= L.width - 2 * S and top >= S and top + q[3] - q[1] <= L.height - S
            m = L.resize((x1 - x0, y1 - y0), Image.BOX); g = np.array(m).astype(float) * ink / 255; a = np.array(m.filter(ImageFilter.MaxFilter(3))).astype(int); a = np.where(a > 0, 255, 0)
            print('%dx%d «%s» 글자 높이 %d 폭 %d' % (w, h, t, want, (q[2] - q[0]) // S))
            for by in range(y0, y1, 4):
                for bx in range(x0, x1, 4):
                    k = o + 128 + (by // 4 * (w // 4) + bx // 4) * 16; s = np.s_[by - y0:by - y0 + 4, bx - x0:bx - x0 + 4]; d[k:k + 16] = block5(g[s], a[s]); ok |= set(range(k, k + 16))
        new = dec(d, o, w, h); m = np.ones((h, w), bool)
        for (x0, y0, x1, y1), _ in items: m[y0:y1, x0:x1] = False
        assert (new[m] == old[m]).all()
    assert len(d) == len(src) and all(i in ok for i in range(len(d)) if d[i] != src[i]); return bytes(d)


def check(path):
    """SELF 의 머리 서명(ECDSA)과 구역 해시(HMAC-SHA1)를 scetool 없이 검산 → (서명 맞음, 해시 맞은 수, 전체)"""
    b = open(path, 'rb').read(); rev, = struct.unpack_from('>H', b, 8); mo, = struct.unpack_from('>I', b, 12); hl, = struct.unpack_from('>Q', b, 16)
    K = None
    for sec in open(os.path.join(us_exe.SCE, 'data', 'keys')).read().split('['):
        v = dict(l.split('=', 1) for l in sec.splitlines() if '=' in l)
        if v.get('type') == 'SELF' and v.get('self_type') == 'APP' and int(v.get('revision', 'ffff'), 16) == rev: K = v
    p = 32 + mo; info = AES.new(bytes.fromhex(K['erk']), AES.MODE_CBC, bytes.fromhex(K['riv'])).decrypt(b[p:p + 64])
    ctr = lambda k, iv, x: AES.new(k, AES.MODE_CTR, counter=Counter.new(128, initial_value=int.from_bytes(iv, 'big'))).decrypt(x)
    H = b[:p] + info + ctr(info[:16], info[32:48], b[p + 64:hl]); q = p + 64; sl, _, n, kc = struct.unpack_from('>QIII', H, q); keys = q + 32 + 48 * n; key = lambda i: H[keys + 16 * i:keys + 16 * i + 16]; good = tot = 0
    for i in range(n):
        off, sz, ty, ix, hs, si, en, ki, ii, co = struct.unpack_from('>QQIIIIIIII', H, q + 32 + 48 * i)
        if hs != 2: continue
        x = b[off:off + sz]; x = ctr(key(ki), key(ii), x) if en == 3 else x; tot += 1; good += hmac.new(b''.join(key(si + 2 + t) for t in range(4)), x, hashlib.sha1).digest() == (key(si) + key(si + 1))[:20]
    c = bytes(x ^ 255 for x in open(os.path.join(us_exe.SCE, 'data', 'ldr_curves'), 'rb').read()[int(K['ctype'], 16) * 121:][:121]); P, A, B, N, GX, GY = (int.from_bytes(x, 'big') for x in (c[:20], c[20:40], c[40:60], c[60:81], c[81:101], c[101:121]))
    assert (GY * GY - GX ** 3 - A * GX - B) % P == 0; pub = bytes.fromhex(K['pub']); Q = int.from_bytes(pub[:20], 'big'), int.from_bytes(pub[20:40], 'big'); assert (Q[1] ** 2 - Q[0] ** 3 - A * Q[0] - B) % P == 0
    def add(u, v):
        if not u or not v: return u or v
        if u[0] == v[0] and (u[1] + v[1]) % P == 0: return None
        l = (3 * u[0] ** 2 + A) * pow(2 * u[1], -1, P) if u == v else (v[1] - u[1]) * pow(v[0] - u[0], -1, P); x = (l * l - u[0] - v[0]) % P; return x, (l * (u[0] - x) - u[1]) % P
    def mul(k, u):
        r = None
        while k:
            if k & 1: r = add(r, u)
            u = add(u, u); k >>= 1
        return r
    r, s = (int.from_bytes(H[sl + z:sl + z + 21], 'big') for z in (0, 21)); e = int.from_bytes(hashlib.sha1(H[:sl]).digest(), 'big'); w = pow(s, -1, N); R = add(mul(e * w % N, (GX, GY)), mul(r * w % N, Q)); return bool(R) and R[0] % N == r % N, good, tot


def main():
    run = lambda *a: subprocess.run([os.path.join(us_exe.SCE, 'scetool.exe'), *a], cwd=us_exe.SCE, capture_output=True, text=True).stdout
    e, k, b = (os.path.join(D, x) for x in ('EBOOT.elf', 'EBOOT_kr.elf', 'EBOOT_back.elf')); run('-d', SRC, e); src = open(e, 'rb').read(); new = draw(src); open(k, 'wb').write(new)
    if os.path.exists(OUT): os.remove(OUT)
    import us_self; open(OUT, 'wb').write(us_self.rebuild(open(SRC, 'rb').read(), src, new)); run('-d', OUT, b); assert open(b, 'rb').read() == new, '다시 푼 것이 다름'
    print('다시 풀어 같음, 바뀐 바이트', sum(x != y for x, y in zip(src, new))); print('원본 검산', check(SRC)); print('새 파일 검산', check(OUT), os.path.getsize(OUT), hashlib.md5(open(OUT, 'rb').read()).hexdigest().upper())
    print('COMP.BIN 검산', check(os.path.join(ROOT, 'work', 'us_out', 'COMP.BIN')))
    im = Image.new('RGB', (1080, 520), (70, 0, 70)); y = 8
    for o, w, h, _, _ in JOB:
        for x in (src, new):
            q = Image.fromarray(dec(x, o, w, h).astype('uint8')); z = Image.new('RGBA', q.size, (0, 0, 0, 255)); z.alpha_composite(q); z = z.convert('RGB').crop((216, 36, 440, 68) if w == 512 else (76, 0, 212, 24)); im.paste(z.resize((z.width * 4, z.height * 4), 0), (8, y)); y += z.height * 4 + 8
    im.save(os.path.join(D, 'EBOOT_kr.png'))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); main()
