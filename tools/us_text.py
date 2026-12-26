# -*- coding: utf-8 -*-
r"""북미판 GXT(1바이트) 한글화 — 번역은 일본판과 같은 원고를 쓴다. python tools/us_text.py (통계)"""
import collections, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import charmap, gxt, rpf2, text2
US = text2.US
LOOSE = {'IV/update/AMERICAN2.GXT': 'IV', 'ELC/update/AMERICAN2.GXT': 'ELC'}


def encoder(kind, m):
    sp = charmap.SPECIAL[kind]; two = lambda n: chr(0xC0 | n >> 6) + chr(0x80 | n & 63)

    def enc(s):
        o = []
        for c in s:
            if c == '\n' or ' ' <= c <= '~': o.append(c)
            elif c in m: o.append(two(m[c]))
            elif c in sp: o.append(two(sp[c]))
            elif c == '¬': pass                          # 로고 글자가 없는 글꼴
            elif c in charmap.FOLD: o.append(enc(charmap.FOLD[c]))
            else: raise ValueError('글꼴에 없는 글자 %r in %r' % (c, s[:80]))
        return ''.join(o)
    return enc


def extra():
    return dict(l.rstrip('\n').split('\t') for l in open(os.path.join(ROOT, 'trans', 'extra_us.tsv'), encoding='utf-8') if l[:1] != '#')


def make(n, U, log=None):
    """→ 새 북미판 표(유니코드). 일본판에 실은 것과 같은 규칙, 영어로 두는 자리는 북미판 원문 그대로"""
    J = {t.lower(): e for t, e in text2.make(n, U)[0].items()}; T, own, K, X = U; r, d = text2.ARC[n]
    A = gxt.parse(rpf2.read_file(os.path.join(US, *r.split('/')), d + 'american.gxt')[2]); st = collections.Counter()
    same = {T[i]: k for i, k in K.items() if not T[i].startswith('~z~')}
    E = extra()
    for t, e in A.items():
        j = J.get(t.lower(), {})
        for h, a in list(e.items()):
            v = j.get(h); a = text2.s(a)
            if v is not None and v[:1] != text2.RAW: w = '번역'
            elif v is not None: v, w = a, '영어 유지(일본판과 같은 규칙)'
            elif own.get((n, t.lower(), h)) in K: v, w = text2.nogray(K[own[n, t.lower(), h]].replace('\\n', '\n')) if '~c~' in K[own[n, t.lower(), h]] else K[own[n, t.lower(), h]].replace('\\n', '\n'), '번역(북미판에만 있는 줄)'
            elif a.replace('\n', '\\n') in same: v, w = same[a.replace('\n', '\\n')].replace('\\n', '\n'), '번역(같은 글)'
            elif a.replace('\n', '\\n') in E: v, w = E[a.replace('\n', '\\n')].replace('\\n', '\n'), '번역(북미판에만 있는 줄)'
            else: v, w = a, '영어(북미판에만 있는 줄)'
            if a.startswith('~z~') and not v.startswith('~z~'): v = '~z~' + v; st['자막 표시 붙임'] += 1      # 원고(trans/ko)는 ~z~ 를 빼고 적었다
            e[h] = v; st[w] += 1
            if log is not None: log.append((n, t, h, w, a, v))
    return A, st


def loose(U, log=None):
    X = U[3]['UPD']; O = {}; E = extra()
    for p in LOOSE:
        A = gxt.parse(open(os.path.join(US, *p.split('/')), 'rb').read())
        for h, a in A[''].items():
            v = X.get(h) or E.get(text2.s(a).replace('\n', '\\n'), text2.s(a)).replace('\\n', '\n'); A[''][h] = v
            if log is not None: log.append((p, '', h, '번역' if v != text2.s(a) else '영어(북미판에만 있는 줄)', text2.s(a), v))
        O[p] = A
    return O


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); U = text2.units(); L = []; m = charmap.load()
    for n in text2.ARC:
        A, st = make(n, U, L); print(n, dict(st)); enc = encoder(text2.KIND[n], m)
        for e in A.values():
            for h in e: e[h] = enc(e[h])
        b = gxt.build(A); assert gxt.parse(b) == A; print('   크기', len(b))
    loose(U, L); print(collections.Counter(x[3] for x in L[-300:]))
    tok = lambda v: collections.Counter(x for x in re.findall('~[^~]*~', v) if x.lower() not in ('~c~', '~s~', '~w~'))
    bad = [x for x in L if x[3].startswith('번역') and tok(x[4]) != tok(x[5])]; print('기호 다른 줄', len(bad))
    for x in bad[:60]: print('  ', x[:2], hex(x[2]), dict(tok(x[4]) - tok(x[5])), dict(tok(x[5]) - tok(x[4])), x[5][:70].replace('\n', '/'))
    with open(os.path.join(ROOT, 'work', 'usprobe', 'us_left.txt'), 'w', encoding='utf-8') as f:
        for x in L:
            if x[3].startswith('영어(') : f.write('%s\t%s\t%08x\t%s\n' % (x[0], x[1], x[2], x[4].replace('\n', '\\n')))
