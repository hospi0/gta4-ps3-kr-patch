# -*- coding: utf-8 -*-
r"""글자 → 칸 번호. data/charmap_v09.tsv 는 첫 배포로 «고정» — 새 글자는 뒤에만 붙인다.

한글은 칸 160 부터(IV·EFLC 두 글꼴 판 공통). 칸 0~159 는 일본판 라틴·기호를 그대로 둔다.
KS X 1001 완성형 2,350자를 차례로 깔고, 그 밖의 음절(뷁 류)은 그 뒤에 붙인다. 끝 = 칸 2808.
기호(©®é…)는 두 판의 칸이 달라 SPECIAL 로 따로 적는다.
"""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, 'data', 'charmap_v09.tsv')
FIRST, LAST = 160, 53 * 53 - 1
SPECIAL = {
    'IV': {'®': 106, 'à': 108, 'á': 109, 'ç': 110, 'è': 111, 'é': 112, 'ñ': 113, 'ú': 114, 'ü': 115, '™': 122, '©': 127},
    'ELC': {'©': 104, '®': 106, 'Á': 107, 'È': 108, 'Ö': 109, 'à': 111, 'á': 112, 'ç': 113, 'è': 114, 'é': 115,
            'ñ': 116, 'ú': 117, 'ü': 118, '™': 125, '¬': 130},
}
FOLD = {'\x85': '...', '\x92': "'", '\x94': '"', '\x97': '-', '\x99': '™', '\xa0': ' ', '’': "'", '”': '"', '“': '"', '—': '-', '…': '...',
        'ï': 'i', 'ó': 'o', 'ê': 'e', 'Ü': 'U', 'û': 'u', 'õ': 'o', 'í': 'i', 'É': 'E', 'Á': 'A', 'Ö': 'O', 'È': 'E'}


def load():
    return {l.rstrip('\n').split('\t')[1]: int(l.split('\t')[0]) for l in open(PATH, encoding='utf-8') if l[:1].isdigit()} if os.path.exists(PATH) else {}


def extend(chars):
    """새 음절을 «뒤에만» 붙여 저장한다"""
    m = load()
    if not m:
        for a in range(0xB0, 0xC9):
            for b in range(0xA1, 0xFF):
                m[bytes([a, b]).decode('euc-kr')] = FIRST + len(m)
    for c in sorted(set(chars)):
        if '가' <= c <= '힣' and c not in m:
            m[c] = max(m.values()) + 1
    assert max(m.values()) <= LAST and len(set(m.values())) == len(m)
    with open(PATH, 'w', encoding='utf-8', newline='\n') as f:
        f.write('# 칸\t글자 — 첫 배포(v0.9)로 고정. 바꾸지 말고 뒤에만 붙일 것\n')
        for c, n in sorted(m.items(), key=lambda a: a[1]):
            f.write('%d\t%s\n' % (n, c))
    return m


def encoder(kind, m=None):
    m = m or load(); sp = SPECIAL[kind]

    def enc(s):
        if s[:1] == '\ue000': return s[1:]
        if kind == 'IV':
            s = s.replace('¬ ', '')               # IV 글꼴엔 로고 글자가 없다
        out = []
        for c in s:
            if c == '\n' or 0x20 <= ord(c) <= 0x7e: out.append(c)
            elif c in m: out.append(chr(m[c] + 32))
            elif c in sp: out.append(chr(sp[c] + 32))
            elif c in FOLD:
                out.append(enc(FOLD[c]))
            else: raise ValueError('글꼴에 없는 글자 %r in %r' % (c, s[:80]))
        return ''.join(out)
    return enc


def decoder(kind, m=None):
    m = m or load(); inv = {n: c for c, n in m.items()}; inv.update({n: c for c, n in SPECIAL[kind].items()})
    return lambda s: ''.join(c if ord(c) < 127 else chr(ord(c) & 255) if 0x8000 <= ord(c) < 0x8100 else inv.get(ord(c) - 32, '〓') for c in s)
