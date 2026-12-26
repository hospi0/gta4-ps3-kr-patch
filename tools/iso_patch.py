# -*- coding: utf-8 -*-
r"""ISO용 배포 패치 — 일본판 .dec.iso 하나에 xdelta 하나 (2026-12-26)
  python tools/iso_patch.py make rpcs3|ps3    # 결과 ISO 를 디스크에 쓰지 않고 xdelta 로 바로 흘려 만들고 결과 md5 를 적음
  python tools/iso_patch.py check rpcs3|ps3   # 패치를 원본에 적용해 나온 바이트의 md5 + 바뀐 파일 자리 되읽기
원본 = work/iso/orig.iso (F: 원본 사본). 크기 늘어난 GXT 3개는 ISO9660·Joliet·UDF 목록의 크기를 함께 고친다(자리는 그대로, 3섹터 안)."""
import hashlib, os, struct, subprocess, sys, threading
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import build2, paths
from us_src import find
D = os.path.join(ROOT, 'work', 'iso'); ISO = os.path.join(D, 'orig.iso'); XD = r'C:\claude\utils\xdelta.exe'; S = 2048; CH = 1 << 24
SRCMD5 = 'e152dc722e27de63ea7b256c959415a6'


def crc(b):
    c = 0
    for x in b:
        c ^= x << 8
        for _ in range(8): c = (c << 1 ^ 0x1021 if c & 0x8000 else c << 1) & 0xFFFF
    return c


def overlays(kind):
    """[(자리, 새 바이트)] — 원본과 같은 자리에 덮어쓸 조각"""
    L = []
    with open(ISO, 'rb') as f:
        head = f.read(6892 * S); size = f.seek(0, 2)
        for r in build2.RPF + build2.LOOSE + ([build2.EBOOT] if kind == 'rpcs3' else []):
            (lba, n, _), = find(f, r); old, new = open(paths.src(r), 'rb').read(), open(build2.out(r), 'rb').read()
            f.seek(lba * S); assert n == len(old) and f.read(n) == old, r
            assert (len(new) + S - 1) // S == (n + S - 1) // S, r
            f.seek(lba * S + n); pad = f.read(-n % S); assert not any(pad), r
            L.append((lba * S, new + b'\0' * (-len(new) % S)))
            if len(new) == n: continue
            hit = 0; m = len(new); key = struct.pack('<I', lba) + struct.pack('>I', lba) + struct.pack('<I', n) + struct.pack('>I', n); i = head.find(key)
            while i >= 0: L.append((i + 8, struct.pack('<I', m) + struct.pack('>I', m))); hit += 1; i = head.find(key, i + 1)
            assert hit == 2, (r, hit)                                                   # ISO9660 + Joliet
            for s in range(6892):                                                       # UDF 파일 항목
                x = bytearray(head[s * S:s * S + S])
                if struct.unpack_from('<H', x)[0] != 261 or struct.unpack_from('<Q', x, 56)[0] != n: continue
                ea, ad = struct.unpack_from('<2I', x, 168); assert ad == 16; a = 176 + ea; ln, pos = struct.unpack_from('<2I', x, a)
                if udf0(head) + pos != lba: continue
                k = struct.unpack_from('<H', x, 10)[0]; assert ln == n and crc(x[16:16 + k]) == struct.unpack_from('<H', x, 8)[0] and (sum(x[:16]) - x[4]) & 255 == x[4]
                struct.pack_into('<Q', x, 56, m); struct.pack_into('<I', x, a, m); struct.pack_into('<H', x, 8, crc(x[16:16 + k])); x[4] = (sum(x[:16]) - x[4]) & 255
                L.append((s * S, bytes(x))); hit += 1
            assert hit == 3, (r, hit)
    L.sort(); assert all(a + len(b) <= c for (a, b), (c, _) in zip(L, L[1:])); return L, size


def udf0(head):
    """UDF 파티션 시작 섹터(꼬리표 5 = 파티션 기술자)"""
    v = {struct.unpack_from('<I', head, s * S + 188)[0] for s in range(6892) if struct.unpack_from('<H', head, s * S)[0] == 5 and (sum(head[s * S:s * S + 16]) - head[s * S + 4]) & 255 == head[s * S + 4]}
    assert len(v) == 1, v; return v.pop()


def main(op, kind):
    L, size = overlays(kind); pat = os.path.join(D, kind + '.xdelta'); h = hashlib.md5()
    if op == 'make':
        p = subprocess.Popen([XD, '-e', '-9', '-c', '-A=', '-s', ISO], stdin=subprocess.PIPE, stdout=open(pat, 'wb')); hs = hashlib.md5()
        with open(ISO, 'rb') as f:
            at = 0
            while b := f.read(CH):
                if kind == 'ps3': hs.update(b)
                c = bytearray(b)
                for a, n in L:
                    lo, hi = max(a, at), min(a + len(n), at + len(b))
                    if lo < hi: c[lo - at:hi - at] = n[lo - a:hi - a]
                h.update(c); p.stdin.write(c); at += len(b)
        p.stdin.close(); assert p.wait() == 0 and at == size and (kind != 'ps3' or hs.hexdigest() == SRCMD5)
        open(os.path.join(D, kind + '.md5'), 'w').write(h.hexdigest()); print(kind, '패치', os.path.getsize(pat), '결과 md5', h.hexdigest(), '크기', size)
    else:
        p = subprocess.Popen([XD, '-d', '-c', '-s', ISO, pat], stdout=subprocess.PIPE); at = 0; got = [bytearray() for _ in L]
        while b := p.stdout.read(CH):
            h.update(b)
            for g, (a, n) in zip(got, L):
                lo, hi = max(a, at), min(a + len(n), at + len(b))
                if lo < hi: g += b[lo - at:hi - at]
            at += len(b)
        assert p.wait() == 0 and at == size and h.hexdigest() == open(os.path.join(D, kind + '.md5')).read() and all(g == n for g, (_, n) in zip(got, L))
        print(kind, '적용 검사 통과', h.hexdigest(), '조각', len(L))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); main(*sys.argv[1:])
