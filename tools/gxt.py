# -*- coding: utf-8 -*-
"""GTA IV `.gxt` 읽기·쓰기

  python tools/gxt.py <a.gxt>        # 표·항목 수
  python tools/gxt.py rt <a.gxt>     # 라운드트립 (바이트가 같은지)

꼴: `04 00 10 00` + `TABL`(u32 길이 + 12B 기록 = 이름8 + 오프셋4)
   표마다 — 첫 표는 이름 없이 바로, 나머지는 이름 8B 뒤에 —
   `TKEY`(u32 길이 + (오프셋4, 해시4)*) + `TDAT`(u32 길이 + 문자열들)
   표 시작은 **4바이트 자리맞춤**(맨 끝 표 뒤에는 메움이 없다).
   `update\\*.GXT` 는 표가 하나뿐이라 `TABL` 없이 바로 `TKEY` 로 시작한다.

★함정 셋
 1. `TKEY` 의 «차례»와 `TDAT` 안 문자열의 «차례»가 다르다 → 두 차례를 따로 기억한다.
 2. 머리 셋째 바이트가 «한 글자 비트수»다 — 일본어·한글판 `10`(UTF-16LE),
    **영문판은 `08`(1바이트)**. 같은 도구로 읽으려면 둘 다 받아야 한다.
 3. 문자열의 코드는 유니코드가 아니라 «글꼴 칸 번호 + 32» 다
    (일본어판도 한글패치도 같은 방식이라 통째로 갈아 끼우면 된다).
"""
import struct, sys
from collections import OrderedDict

HEAD = b'\x04\x00\x10\x00'          # 판 4 · 한 글자 16비트 (일본어·한글)
HEAD8 = b'\x04\x00\x08\x00'         # 판 4 · 한 글자 8비트  (영문·불·독·서·이)
NUL = bytes(2)


class Table(OrderedDict):
    """해시 → 글. `keys_order` = TKEY 차례 · `data_order` = TDAT 차례"""
    keys_order = ()
    data_order = ()
    wide = True


def _split(dat, eo, wide):
    if not wide:
        return dat.index(b'\x00', eo)
    e = dat.index(NUL, eo)
    while (e - eo) % 2:
        e = dat.index(NUL, e + 1)
    return e


def _table(dat, keys, wide):
    tb = Table()
    for eo, h in keys:
        b = dat[eo:_split(dat, eo, wide)]
        tb[h] = b.decode('utf-16-le') if wide else b.decode('latin-1')
    tb.keys_order = [h for _, h in keys]
    tb.data_order = [h for _, h in sorted(keys)]
    tb.wide = wide
    return tb


def parse(p):
    d = p if isinstance(p, bytes) else open(p, 'rb').read()
    assert d[:4] in (HEAD, HEAD8), d[:8]
    wide = d[:4] == HEAD
    if d[4:8] == b'TKEY':               # 표 하나짜리 (update 낱 GXT)
        klen = struct.unpack_from('<I', d, 8)[0]
        keys = [struct.unpack_from('<II', d, 12 + i * 8) for i in range(klen // 8)]
        t = 12 + klen
        assert d[t:t + 4] == b'TDAT', d[t:t + 4]
        dat = d[t + 8:t + 8 + struct.unpack_from('<I', d, t + 4)[0]]
        return OrderedDict([('', _table(dat, keys, wide))])
    n = struct.unpack_from('<I', d, 8)[0]
    tabs = [(d[12 + i * 12:20 + i * 12].split(b'\x00')[0].decode('latin-1'),
             struct.unpack_from('<I', d, 20 + i * 12)[0]) for i in range(n // 12)]
    out = OrderedDict()
    for k, (nm, off) in enumerate(tabs):
        q = off if k == 0 else off + 8
        assert d[q:q + 4] == b'TKEY', (nm, d[q:q + 4])
        klen = struct.unpack_from('<I', d, q + 4)[0]
        keys = [struct.unpack_from('<II', d, q + 8 + i * 8) for i in range(klen // 8)]
        t = q + 8 + klen
        assert d[t:t + 4] == b'TDAT', (nm, d[t:t + 4])
        dat = d[t + 8:t + 8 + struct.unpack_from('<I', d, t + 4)[0]]
        out[nm] = _table(dat, keys, wide)
    return out


def _chunk(ent):
    wide = ent.wide
    ko = list(ent.keys_order) or list(ent)
    do = list(ent.data_order) or ko
    dat, at = bytearray(), {}
    end = NUL if wide else b'\x00'
    for h in do:
        at[h] = len(dat)
        dat += (ent[h].encode('utf-16-le') if wide else ent[h].encode('latin-1')) + end
    return (b'TKEY' + struct.pack('<I', len(ko) * 8)
            + b''.join(struct.pack('<II', at[h], h) for h in ko)
            + b'TDAT' + struct.pack('<I', len(dat)) + bytes(dat))


def build(tables):
    head = HEAD if next(iter(tables.values())).wide else HEAD8
    if list(tables) == ['']:                     # 표 하나짜리 — TABL 없이 쓴다
        return head + _chunk(tables[''])
    body, offs = [], []
    pos = 12 + len(tables) * 12
    for k, (nm, ent) in enumerate(tables.items()):
        chunk = (b'' if k == 0 else nm.encode('latin-1').ljust(8, b'\x00')) + _chunk(ent)
        if k + 1 < len(tables):
            chunk += bytes(-len(chunk) % 4)      # ★표는 4바이트 자리에 맞춘다
        offs.append(pos)
        body.append(chunk)
        pos += len(chunk)
    out = bytearray(head + b'TABL' + struct.pack('<I', len(tables) * 12))
    for (nm, _), o in zip(tables.items(), offs):
        out += nm.encode('latin-1').ljust(8, b'\x00') + struct.pack('<I', o)
    return bytes(out) + b''.join(body)


def merge(base, over):
    """base(일본어) 를 바탕으로, over(한글) 에 «있는 키만» 갈아 끼운다.

    ★키를 더하거나 빼지 않는다 — 원본에 없는 키는 게임이 찾지 않고,
      원본에 있던 키를 빼면 그 자리가 빈 칸이 된다."""
    n = m = 0
    for nm, ent in base.items():
        o = over.get(nm)
        for h in ent:
            if o and h in o:
                ent[h] = o[h]
                n += 1
            else:
                m += 1
    return base, n, m


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if sys.argv[1] == 'rt':
        raw = open(sys.argv[2], 'rb').read()
        print('라운드트립 %s  %s' % ('같음' if build(parse(raw)) == raw else '★다름', sys.argv[2]))
    else:
        r = parse(sys.argv[1])
        print('표 %d · 항목 %d' % (len(r), sum(len(v) for v in r.values())))
