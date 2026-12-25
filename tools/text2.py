# -*- coding: utf-8 -*-
r"""새 번역(trans/)을 일본판 GXT 열쇠에 싣는다 — 번역 안 된 줄은 «북미판 영어»

차례: 번역 → (번호는 있는데 번역이 아직) 영어 → 일본판 값이 라틴뿐이면 그대로 → 영어 → 못 채우면 목록에 남긴다.
표 이름은 대소문자를 무시하고 찾는다. TLAD·TBOGT 의 화면 문구는 «본편과 글자까지 같은 영문»이면 본편 번역을 쓴다.
"""
import glob, os, re, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import gxt, rpf2, paths, charmap
US = os.path.join(ROOT, 'work', 'us')      # 북미판 rpf 네 개(tools/us_src.py 가 ISO 에서 뽑는다)
ARC = {'IV': ('IV/common.rpf', 'text/'), 'ELC': ('ELC/common.rpf', 'text/'),
       'TLAD': ('ELC/DLC1/DLC.rpf', 'common/text/'), 'TBOGT': ('ELC/DLC2/DLC.rpf', 'common/text/')}
KIND = {'IV': 'IV', 'ELC': 'ELC', 'TLAD': 'ELC', 'TBOGT': 'ELC'}
LOOSE = {'IV/update/JAPANESE2.GXT': 'IV', 'IV/update/JAPANESEEP2.GXT': 'ELC', 'ELC/update/JAPANESE2.GXT': 'ELC'}
PLAIN = {'~a~ Joint Winner': '~a~ 공동 승자', 'Super Drop Diamond': '슈퍼 드롭 다이아몬드'}      # 일본판도 영어로 둔 화면 글
PLAIN.update({'Player %d' % i: '플레이어 %d' % i for i in range(1, 5)}); PLAIN.update({'Buddy %d' % i: '친구 %d' % i for i in range(1, 4)})
PLAIN.update({'Enemy %d' % i: '적 %d' % i for i in range(1, 7)})
for _o in ('st', 'nd', 'rd', 'th'): PLAIN['~a~ Joint ~1~' + _o] = '~a~ 공동 ~1~위'; PLAIN['Joint ~1~' + _o] = '공동 ~1~위'
RAW = '\ue000'      # 이 표시로 시작하는 값은 일본판 코드 그대로 쓴다
# 영문 전용 글꼴로 찍는 줄 — 한글을 넣으면 깨진다. 일본판·옛 이식판도 영어로 둔 자리라 일본판 값 그대로 쓴다.
#   일시정지 메뉴 위쪽 탭 제목 8개(글꼴 0번), 제작진 명단 표 전체(글꼴 4번, 명단은 원래 번역하지 않는다)
def joaat(v):
    h = 0
    for c in v.lower().encode(): h = (h + c) & 0xffffffff; h = (h + (h << 10)) & 0xffffffff; h ^= h >> 6
    h = (h + (h << 3)) & 0xffffffff; h ^= h >> 11; return (h + (h << 15)) & 0xffffffff
TABS = {joaat('MH_' + v) for v in ('AUD', 'BRI', 'CON', 'DIS', 'GAM', 'MAP', 'SAV', 'STA')}
latin_only = lambda t, h: t.upper().startswith('CREDIT') or (t.upper() == 'MAIN' and h in TABS)
# 같은 영문이라도 자리마다 뜻이 다른 줄 — 일본판 문구로 용도를 확인했다
KEY = {('MAIN', 0x965215ec): '경찰', ('MAIN', 0x9c1cc48d): '높음', ('MAIN', 0xd4f738df): '낮음', ('MAIN', 0x7c33e374): '추방', ('MAIN', 0xd6e57f1d): '줍기',
       ('MAIN', 0x5ba38aa3): '발신자 모름', ('EMAILBK', 0x6309d982): '장소', ('MAFYA', 0x5f2001ea): '종료 조건', ('LOVEMTM', 0x9ea125a3): '큰 체격',
       ('LCPDAE', 0xe97f25cf): '브리지스', ('LCPDFJ', 0x148b93ab): '그린', ('LCPDFJ', 0x1aa8affd): '폭스', ('LCPDKO', 0xc2f2884c): '로', ('MAIN', 0xfa716782): '무기 배달'}
s = lambda v: v.encode('latin-1').decode('cp1252', 'replace') if any('\x80' <= c < '\xa0' for c in v) else v
latin = lambda v: all(ord(c) < 127 or 0x8000 <= ord(c) < 0x807f for c in v)


def nogray(v):
    """대사의 회색(~c~, 북미판의 고향 말 표시)을 뺀다 — 일본판에는 없는 색이다(하스피 12-26)"""
    v = re.sub(r'(?<= )~c~ +|~c~', '', v); v = re.sub(r'(~[nzx]~) +', r'\1', v).strip(' ')
    return v if re.search('~[rybgpwolh]~', v) else re.sub('(?<= )~s~ +|~s~', '', v).strip(' ')      # 닫을 색이 없어진 ~s~ 도 뺀다


def units():
    T, own = {}, {}
    for l in open(os.path.join(ROOT, 'trans', 'units.tsv'), encoding='utf-8'):
        i, n, t, L, x = l.rstrip('\n').split('\t'); T[int(i)] = x
        for q in L.split(','):
            a, b, h = q.split(':'); own[(a, b.lower(), int(h, 16))] = int(i)
    K = {}
    for p in glob.glob(os.path.join(ROOT, 'trans', 'ko', '*.txt')):
        for l in open(p, encoding='utf-8'):
            if l[:1].isdigit():
                a, _, b = l.rstrip('\n').partition(' '); K[int(a)] = b
    X = collections.defaultdict(dict)
    for l in open(os.path.join(ROOT, 'trans', 'extra.tsv'), encoding='utf-8'):
        if l[:1] != '#':
            a, h, k = l.rstrip('\n').split('\t'); X[a][int(h, 16)] = k
    return T, own, K, X


def make(n, U=None, log=None):
    """→ (새 GXT 표들, 통계). 글은 아직 유니코드"""
    T, own, K, X = U or units()
    r, d = ARC[n]
    J = gxt.parse(rpf2.read_file(paths.src(r), d + 'japanese.gxt')[2])
    A = gxt.parse(rpf2.read_file(os.path.join(US, *r.split('/')), d + 'american.gxt')[2])
    A = {t.lower(): e for t, e in A.items()}
    same = {T[i]: k for i, k in K.items() if not T[i].startswith('~z~')}
    st = collections.Counter(); left = []
    nz = lambda v: re.sub(r'[^a-z0-9~_]', '', v.replace('\\n', '').lower())      # 상표·따옴표·줄표 모양만 다른 글은 같은 글로 본다
    for t, e in J.items():
        us = A.get(t.lower(), {})
        for h, jp in list(e.items()):
            a = us.get(h); a = s(a) if a is not None else None
            i = own.get((n, t.lower(), h))
            if n == 'ELC' and i is None:
                i = own.get(('IV', t.lower(), h))
                if i is not None and a is not None and nz(T[i]) != nz(a.replace('\n', '\\n')): i = None
            if latin_only(t, h): v, w = RAW + jp, '영문 전용 글꼴(일본판 그대로)'
            elif latin(jp) and not (a or '').startswith('~z~'): v, w = RAW + jp, '일본판이 영어인 화면 문구'      # 임무·차량·경주·방송 이름 등. 영문 전용 글꼴로 찍는 자리가 섞여 있어 전부 영어로 둔다(하스피 12-26)
            elif (t.upper(), h) in KEY: v, w = KEY[t.upper(), h], '번역(자리별)'
            elif n == 'ELC' and t == 'MAIN' and h in X['ELC']: v, w = X['ELC'][h], '번역'
            elif i in K: v, w = K[i].replace('\\n', '\n'), '번역'
            elif n != 'IV' and a is not None and a.replace('\n', '\\n') in same: v, w = same[a.replace('\n', '\\n')].replace('\\n', '\n'), '번역(본편과 같은 글)'
            elif i is not None and a is not None: v, w = a, '영어'
            elif a is not None and re.match(r'zit! spotted ', a, re.I): v, w = 'ZiT! 찾은 곡 ' + a[13:], '번역'
            elif latin(jp) and ''.join(chr(ord(c) & 0xff) for c in jp) in PLAIN: v, w = PLAIN[''.join(chr(ord(c) & 0xff) for c in jp)], '번역'
            elif latin(jp): v, w = ''.join(chr(ord(c) & 0xff) for c in jp), '일본판 라틴 그대로'
            elif a is not None: v, w = a, '영어(번호 밖)'
            elif t == 'MAIN' and h in X['JP']:
                v, w = X['JP'][h], '번역'
                if v == 'RAW': v = RAW + jp
                elif v.startswith('LEGAL'): v = T[int(v[5:])].replace('2007-2008', '2007-2010', 1).replace('\\n', '\n')
            elif all(ord(c) < 32 + 140 or 0x8000 <= ord(c) < 0x807f for c in jp): v, w = RAW + jp, '일본판 기호 그대로'
            else: v, w = None, '못 채움'; left.append((t, h, jp))
            if v is not None and '~c~' in v: v = nogray(v); st['회색 뺌'] += 1
            st[w] += 1
            if v is not None: e[h] = v
            if log is not None: log.append((n, t, h, w, v))
    return J, st, left


def loose(U=None):
    X = (U or units())[3]['UPD']; O = {}
    for p in LOOSE:
        J = gxt.parse(paths.src(p))
        for h in J['']: J[''][h] = X[h]
        O[p] = J
    return O
