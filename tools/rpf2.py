# -*- coding: utf-8 -*-
"""GTA IV 콘솔판 `.rpf`(RPF2) 목차를 읽는다

  python tools/rpf2.py list <rpf>          # 파일 목록
  python tools/rpf2.py find <rpf> <조각>    # 이름으로 찾기

## 짜임
```
0x000 'RPF2'
0x004 u32 목차크기 (LE)
0x008 u32 항목수   (LE)
0x010 u32 0xFFFFFFFF
0x800 목차 — AES-256 ECB, **복호를 16번 반복**
```

목차는 **항목 16바이트 배열 + 이름 문자열 뭉치**다.
```
u32 이름오프셋 (이름 뭉치 안 위치)
u32 크기        (디렉터리는 0)
u32 오프셋      (★최상위 비트 0x80000000 = 디렉터리)
u32 크기2/개수  (디렉터리면 자식 개수, 파일이면 «푼 크기»)
```
디렉터리는 `오프셋 & 0x7FFFFFFF` 가 **첫 자식 항목 번호**, 크기2가 자식 개수다.
★키는 PC판 `GTAIV.exe` 에 32바이트로 박혀 있다. 「16바이트 0」의 암호문
`20094b5d897cd228d6395cc4b89feb97` 이 세 rpf 목차에 반복해 나오므로 그걸 검증기로 삼아
전 오프셋을 훑어 찾았다(0xC5B73C).
"""
import os, struct, sys

KEY = bytes.fromhex(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'rpf_key.hex')).read())   # 저장소에는 올리지 않는다
TOC_OFF = 0x800


def toc(path):
    from Crypto.Cipher import AES
    d = open(path, 'rb').read(TOC_OFF + 0x100000)
    assert d[:4] == b'RPF2', '%s 는 RPF2 가 아니다' % path
    size, cnt = struct.unpack_from('<II', d, 4)
    b = d[TOC_OFF:TOC_OFF + size]
    c = AES.new(KEY, AES.MODE_ECB)
    for _ in range(16):
        b = c.decrypt(b)
    return b, cnt


def entries(path):
    """[(전체경로, 오프셋, 크기, 푼크기, 디렉터리인가)]"""
    b, cnt = toc(path)
    ent = [struct.unpack_from('<IIII', b, 16 * i) for i in range(cnt)]
    base = 16 * cnt

    def name(o):
        e = b.index(0, base + o)
        return b[base + o:e].decode('latin-1')

    out = []

    def walk(i, pre):
        no, size, off, s2 = ent[i]
        nm = name(no)
        if off & 0x80000000:                       # 디렉터리
            p = pre if nm in ('/', '') else (pre + nm + '/')
            out.append((p, None, None, None, True))
            first = off & 0x7FFFFFFF
            for k in range(first, first + s2):
                walk(k, p)
        else:
            out.append((pre + nm, off, size, s2, False))

    walk(0, '')
    return out


def read_file(path, want):
    """이름 조각으로 찾아 «파일에 든 바이트» 그대로 꺼낸다

    ★읽을 길이는 «크기 칸»이 아니라 `ondisk()` 다 — 크기 칸은 «푼 크기»이므로
      deflate 항목에서 그대로 쓰면 이웃 파일까지 읽어 온다."""
    for p, o, s, s2, d in entries(path):
        if not d and want.lower() in p.lower():
            n, _ = ondisk(s, s2)
            f = open(path, 'rb'); f.seek(o)
            return p, s2, f.read(n)
    return None, None, None


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    cmd, path = sys.argv[1], sys.argv[2]
    if cmd == 'extract':
        name, s2, data = read_file(path, sys.argv[3])
        out = sys.argv[4]
        open(out, 'wb').write(data)
        print('%s → %s  %d바이트 (푼크기칸 0x%08X)' % (name, out, len(data), s2))
        sys.exit()
    es = entries(path)
    fs = [e for e in es if not e[4]]
    if cmd == 'list':
        print('파일 %d개 · 디렉터리 %d개' % (len(fs), len(es) - len(fs)))
        for p, o, s, s2, _ in fs:
            print('  %10d %10d  %s' % (s, s2, p))
    else:
        q = sys.argv[3].lower()
        for p, o, s, s2, _ in fs:
            if q in p.lower():
                print('  오프셋 %10d 크기 %10d 푼크기 %10d  %s' % (o, s, s2, p))


# ── 되묶기 ────────────────────────────────────────────────────────────────
# ★넷째 칸의 뜻 (실측)
#   u32 크기칸   = «푼 크기»
#   u32 넷째칸   = 플래그 | «파일에 든 크기»
#       0x00xxxxxx  날것        (든 크기 = 넷째칸 = 크기칸)
#       0x40xxxxxx  deflate     (든 크기 = 넷째칸 & 0xFFFFFF)
#       그 밖       리소스      (든 크기 = 크기칸, 넷째칸은 RSC 플래그)
# 이 규약으로 겹침이 458개 중 0개까지 떨어졌다(`IV/common.rpf`).
#
# ⚠️되묶을 때는 «손댄 파일만» 옮긴다. 안 건드린 파일은 바이트 그대로 두므로
#   크기 해석이 애매한 항목(`gta_core.cpfl` 등)이 있어도 안전하다.

def ondisk(size, s2):
    top = s2 >> 24
    if top == 0x40:
        return s2 & 0xFFFFFF, 'deflate'
    if top == 0x00:
        return s2, 'raw'
    return size, 'rsc'


def _toc_raw(path):
    """(암호 푼 목차, 항목수, 머리 8바이트 뒤 나머지)"""
    import struct as st
    d = open(path, 'rb').read()
    size, cnt = st.unpack_from('<II', d, 4)
    from Crypto.Cipher import AES
    b = d[TOC_OFF:TOC_OFF + size]
    c = AES.new(KEY, AES.MODE_ECB)
    for _ in range(16):
        b = c.decrypt(b)
    return bytearray(b), cnt, d


def replace(path, out, news, already=()):
    """news = {아카이브 안 경로: 새 바이트} — 제자리 교체, 커지면 끝에 덧붙인다

    ★`already` 에 적은 이름은 «이미 압축된 바이트»로 본다(다시 압축하지 않는다).
      그때는 «푼 크기»를 알 수 없으므로 원본의 크기 칸을 그대로 둔다.
    ⚠️deflate 항목의 «크기 칸»은 «푼 크기»다 — 압축 크기를 넣으면 게임이 부팅 못 한다."""
    import struct as st, zlib
    from Crypto.Cipher import AES
    toc, cnt, d = _toc_raw(path)
    d = bytearray(d)
    ents = [list(st.unpack_from('<IIII', toc, 16 * i)) for i in range(cnt)]
    base = 16 * cnt
    # 항목 번호는 walk 순서와 다르다 → 이름으로 찾는다
    def nm(i):
        o = ents[i][0]
        e = toc.index(0, base + o)
        return toc[base + o:e].decode('latin-1')
    byname = {}
    for i in range(cnt):
        if not (ents[i][2] & 0x80000000):
            byname.setdefault(nm(i), []).append(i)
    tail = len(d)
    log = []
    for want, data in news.items():
        key = want.split('/')[-1]
        cands = byname.get(key, [])
        if len(cands) != 1:
            raise SystemExit('이름 %s 가 %d개 — 경로로 구분 필요' % (key, len(cands)))
        i = cands[0]
        _, size, off, s2 = ents[i]
        old, kind = ondisk(size, s2)
        if kind == 'deflate':
            if key in already or want in already:
                blob = data                      # 이미 압축된 것
                new_size = size                  # 푼 크기는 그대로
            else:
                co = zlib.compressobj(9, zlib.DEFLATED, -15)
                blob = co.compress(data) + co.flush()
                new_size = len(data)             # ★푼 크기
            new_s2 = 0x40000000 | len(blob)
        elif kind == 'raw':
            blob = data
            new_s2 = len(data)
            new_size = len(data)
        else:
            # ★리소스는 «원본 크기 그대로» 유지한다 — 짧으면 0 으로 메운다.
            #   원본 `.ctd` 도 zlib 스트림 뒤에 0 메움이 붙어 있고,
            #   7바이트만 모자라도 게임이 로딩에서 죽는다(실측).
            blob = data + bytes(old - len(data)) if len(data) < old else data
            new_s2 = s2
            new_size = old if len(data) <= old else len(data)
        ver = off & 0x7FF if kind == 'rsc' else 0    # ★리소스의 위치 칸 = 시작 자리 | 종류 번호(.ctd 7). 읽는 자리도 그만큼 뒤라 앞 7바이트(RSC 머리)가 빠져 보인다
        if len(blob) <= old:
            d[off:off + len(blob)] = blob
            no = off
        else:
            tail = (tail + 2047) // 2048 * 2048
            d.extend(b'\x00' * (tail - len(d)))
            if kind == 'rsc':                    # 옮길 때는 머리와 종류 번호까지 같이 — 빠뜨리면 게임이 읽지 않는다(북미판 본편 크래시)
                hd = bytes(d[off - ver:off]); assert ver == 7 and hd[:5] == b'RSC\x05\x07', (want, ver, hd)
                blob = hd + blob; new_size = len(blob)
            d.extend(blob)
            no = tail | ver
            tail = len(d)
        ents[i][1], ents[i][2], ents[i][3] = new_size, no, new_s2
        log.append((key, kind, old, len(blob), off, no))
    for i in range(cnt):
        st.pack_into('<IIII', toc, 16 * i, *ents[i])
    c = AES.new(KEY, AES.MODE_ECB)
    b = bytes(toc)
    for _ in range(16):
        b = c.encrypt(b)
    d[TOC_OFF:TOC_OFF + len(b)] = b
    open(out, 'wb').write(bytes(d))
    return log
