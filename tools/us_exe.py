# -*- coding: utf-8 -*-
r"""북미판 COMP.BIN(1바이트 글자)에 한글 두 바이트 글자를 넣는다 — python tools/us_exe.py

글자 = 앞 바이트 C0~FF, 뒤 바이트 80~BF (칸 번호 = (앞&3F)<<6 | 뒤&3F). 두 범위가 겹치지 않아 문자열 코드는 그대로 둔다.
가로채는 곳: 폭 35F808 · 글자 찍기 363898 · 글꼴 전환 3637DC · 글꼴 읽은 뒤 3654DC / 365DC8.
지도 지명 대문자 함수 35E780 은 E0 이상 바이트에서도 0x20 을 빼 한글 첫 바이트를 망가뜨린다 → 그 갈래(35E7B0)만 없앤다. 영어 소문자는 그대로 대문자가 된다.
한글 그림 = fonts.ctd 의 font4(2048², 38px·53열). 텍스처 주소는 BSS 끝에 새로 둔 KTEX 에 적는다.
"""
import os, re, struct, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
D = os.path.join(ROOT, 'work', 'usprobe'); SCE = r'C:\claude\utils\scetool'
BASE, KTEX, CAVE, DICT = 0x1487a00, 0x1adf610, 0x10b3700, 0x1a557f0
SCALE, DY = .92, -.04      # 한글 크기(줄 높이 대비 칸)와 세로 옮김
CELL = 38 / 2048
K = [CELL, .001, .01755, SCALE * 38, DY, SCALE, -.06558, 1., 0., .0003]
hi = lambda v: v >> 16
lo = lambda v: v & 0xffff
ASM = f'''
draw:
 cmplwi 7,9,0x80
 blt 7,draw_org
 lwz 0,0x614(31)
 cmpwi 7,0,0
 bne 7,draw_org
 cmplwi 7,9,0xc0
 bge 7,draw_lead
 addi 10,29,-1
 rldicl 10,10,0,32
 lbz 10,0(10)
 rlwinm 10,10,6,20,25
 rlwinm 9,9,0,26,31
 or 9,9,10
 stdu 1,-0xe0(1)
 stw 9,0x90(1)
 cmpwi 7,24,-2
 beq 7,draw_bound
 lis 9,{hi(KTEX)}
 ori 9,9,{lo(KTEX)}
 lwz 3,0(9)
 cmpwi 7,3,0
 beq 7,draw_adv0
 bl 0x3ba1c0
 li 24,-2
draw_bound:
 bl 0x35eed8
 lis 8,KTAB@h
 ori 8,8,KTAB@l
 lwz 9,0x90(1)
 li 0,53
 divwu 10,9,0
 mullw 11,10,0
 subf 11,11,9
 rldicl 10,10,0,32
 rldicl 11,11,0,32
 std 11,0xa0(1)
 std 10,0xa8(1)
 lfd 2,0xa0(1)
 lfd 3,0xa8(1)
 fcfid 2,2
 fcfid 3,3
 frsp 2,2
 frsp 3,3
 lfs 4,0(8)
 fmuls 2,2,4
 fmuls 3,3,4
 fadds 5,2,4
 lfs 0,36(8)
 fadds 2,2,0
 lfs 0,4(8)
 fadds 3,3,0
 lfs 0,8(8)
 fadds 6,3,0
 stfs 2,0x70(1)
 stfs 6,0x74(1)
 stfs 5,0x78(1)
 stfs 3,0x7c(1)
 lfs 0,12(8)
 lfs 13,4(31)
 fdivs 0,0,13
 lfs 13,0x5f0(31)
 fmuls 7,0,13
 lfs 12,0x610(31)
 fmadds 0,12,13,7
 stfs 0,0xb0(1)
 lfs 0,24(8)
 fcmpu 7,30,0
 blt 7,draw_adv
 lfs 0,28(8)
 fcmpu 7,30,0
 bgt 7,draw_adv
 fcmpu 7,31,0
 bgt 7,draw_adv
 fadds 8,31,7
 lfs 0,32(8)
 fcmpu 7,8,0
 blt 7,draw_adv
 lfs 0,16(8)
 fmadds 9,0,1,30
 lfs 0,20(8)
 fmadds 10,0,1,9
 stfs 31,0x80(1)
 stfs 10,0x84(1)
 stfs 8,0x88(1)
 stfs 9,0x8c(1)
 lwz 0,0x5fc(31)
 stw 0,0x94(1)
 bl 0xc7fa50
 rlwinm 3,3,0,24,31
 cmpwi 7,3,0
 beq 7,draw_alt
 lwz 9,-0x7dac(30)
 lwz 10,-0x7da4(30)
 b draw_dim
draw_alt:
 lwz 9,-0x7da8(30)
 lwz 10,-0x7da0(30)
draw_dim:
 lwa 9,0(9)
 lwa 10,0(10)
 std 9,0xa0(1)
 std 10,0xa8(1)
 lfd 2,0xa0(1)
 lfd 3,0xa8(1)
 fcfid 2,2
 fcfid 3,3
 frsp 2,2
 frsp 3,3
 lfs 0,0x80(1)
 fmuls 0,0,2
 stfs 0,0x80(1)
 lfs 0,0x88(1)
 fmuls 0,0,2
 stfs 0,0x88(1)
 lfs 0,0x84(1)
 fmuls 0,0,3
 stfs 0,0x84(1)
 lfs 0,0x8c(1)
 fmuls 0,0,3
 stfs 0,0x8c(1)
 addi 3,1,0x80
 addi 4,1,0x70
 addi 5,1,0x94
 bl 0x3ba858
draw_adv:
 lfs 0,0xb0(1)
 fadds 31,31,0
draw_adv0:
 addi 1,1,0xe0
 li 11,1
 cmpwi 6,11,1
 b 0x3638e4
draw_lead:
 addi 28,28,1
 b 0x36390c
draw_org:
 fmr 1,31
 b 0x36389c
bind:
 rldicl 9,28,0,32
 lbz 9,0(9)
 cmplwi 7,9,0x80
 blt 7,bind_org
 b 0x363810
bind_org:
 lbz 9,0x60d(31)
 b 0x3637e0
width:
 cmplwi 7,3,0x60
 blt 7,width_org
 cmplwi 7,3,0xe0
 bge 7,width_org
 cmplwi 7,3,0xa0
 bge 7,width_zero
 mflr 0
 stdu 1,-0x80(1)
 std 0,0x90(1)
 bl 0x35eef8
 mulli 9,3,68
 lis 10,{hi(BASE)}
 ori 10,10,{lo(BASE)}
 add 9,9,10
 lis 8,KTAB@h
 ori 8,8,KTAB@l
 lfs 0,12(8)
 lfs 13,4(10)
 lfs 12,0x64c(9)
 lfs 11,0x61c(9)
 fdivs 0,0,13
 fadds 0,0,12
 fmuls 1,0,11
 ld 0,0x90(1)
 addi 1,1,0x80
 mtlr 0
 blr
width_zero:
 lis 8,KTAB@h
 ori 8,8,KTAB@l
 lfs 1,32(8)
 blr
width_org:
 stdu 1,-0xa0(1)
 b 0x35f80c
load1:
 lis 12,0x78
 ori 12,12,0x0e00
 b load
load2:
 lis 12,0x36
 ori 12,12,0x0a88
load:
 lis 9,{hi(DICT)}
 ori 9,9,{lo(DICT)}
 lwz 9,0(9)
 li 0,0
 lis 8,0x66b7
 ori 8,8,0x96d3
load_dict:
 cmpwi 7,9,0
 beq 7,load_done
 rldicl 9,9,0,32
 lwz 10,0x10(9)
 lhz 11,0x14(9)
 li 7,0
load_key:
 cmpw 7,7,11
 bge 7,load_up
 rlwinm 6,7,2,0,29
 add 5,6,10
 rldicl 5,5,0,32
 lwz 5,0(5)
 cmplw 7,5,8
 beq 7,load_hit
 addi 7,7,1
 b load_key
load_up:
 lwz 9,8(9)
 b load_dict
load_hit:
 lwz 5,0x18(9)
 add 5,6,5
 rldicl 5,5,0,32
 lwz 0,0(5)
load_done:
 lis 9,{hi(KTEX)}
 ori 9,9,{lo(KTEX)}
 stw 0,0(9)
 mtctr 12
 bctr
'''
HOOK = [(0x363898, 'b', 'draw', 0xfc20f890), (0x3637dc, 'b', 'bind', 0x893f060d), (0x35f808, 'b', 'width', 0xf821ff61),
        (0x3654dc, 'bl', 'load1', 0x4841b925), (0x365dc8, 'bl', 'load2', None)]


def assemble():
    import keystone as k
    ks = k.Ks(k.KS_ARCH_PPC, k.KS_MODE_PPC64 | k.KS_MODE_BIG_ENDIAN); L, I, a = {}, [], CAVE
    for l in ASM.strip().split('\n'):
        l = l.strip()
        if l.endswith(':'): L[l[:-1]] = a
        else: I.append((a, l)); a += 4
    L['KTAB'] = a; code = b''
    for p, l in I:
        l = l.replace('KTAB@h', str(hi(L['KTAB']))).replace('KTAB@l', str(lo(L['KTAB'])))
        m = re.match(r'(b\w*) (?:(\d),)?(\w+)$', l)
        if m and m[1] not in ('blr', 'bctr'):      # 갈래 명령은 직접 만든다(어셈블러의 기호 처리에 맡기지 않음)
            d = (L[m[3]] if m[3] in L else int(m[3], 16)) - p
            if m[1] in ('b', 'bl'): assert abs(d) < 1 << 25; w = 0x48000000 | d & 0x3fffffc | (m[1] == 'bl')
            else:
                bo, bi = {'blt': (12, 0), 'bgt': (12, 1), 'beq': (12, 2), 'bge': (4, 0), 'bne': (4, 2)}[m[1]]
                if abs(d) >= 1 << 15:              # 멀면 반대 조건으로 건너뛰는 대신 미리 막는다
                    raise ValueError('조건 갈래가 너무 멀다 ' + l)
                w = bo << 21 | 16 << 26 | (int(m[2]) * 4 + bi) << 16 | d & 0xfffc
            b = struct.pack('>I', w)
        else: b = bytes(ks.asm(l, p)[0]); assert len(b) == 4, l
        code += b
    return code + struct.pack('>%df' % len(K), *K), L


def patch(src):
    d = bytearray(src); code, L = assemble(); po = struct.unpack_from('>Q', d, 32)[0]
    f0, m0 = struct.unpack_from('>QQ', d, po + 32); assert f0 == m0 == 0x10a3648 and CAVE - 0x10000 >= f0
    end = CAVE - 0x10000 + len(code); assert not any(d[f0:end]) and end < 0x10b0000
    d[CAVE - 0x10000:end] = code; struct.pack_into('>QQ', d, po + 32, end, end)
    v1, = struct.unpack_from('>Q', d, po + 56 + 16); m1, = struct.unpack_from('>Q', d, po + 56 + 40); assert v1 + m1 == 0x1adf608
    struct.pack_into('>Q', d, po + 56 + 40, m1 + 0x28)
    for a, op, t, old in HOOK:
        o, = struct.unpack_from('>I', d, a - 0x10000); assert old is None or o == old, (hex(a), hex(o))
        if op == 'bl': assert o >> 26 == 18 and o & 1
        struct.pack_into('>I', d, a - 0x10000, 0x48000000 | (L[t] - a) & 0x3fffffc | (op == 'bl'))
    assert struct.unpack_from('>I', d, 0x35e7b0 - 0x10000)[0] == 0x41850040; struct.pack_into('>I', d, 0x35e7b0 - 0x10000, 0x60000000)
    return bytes(d), L


def main():
    new, L = patch(open(os.path.join(D, 'COMP.elf'), 'rb').read()); p = os.path.join(D, 'COMP_kr.elf'); open(p, 'wb').write(new)
    print({k: hex(v) for k, v in L.items() if '_' not in k})
    return p


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); main()
