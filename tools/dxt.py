# -*- coding: utf-8 -*-
"""DXT5 디코더 (글꼴 확인용) — 알파만 쓰면 충분하다(글꼴은 알파 마스크다)"""
import struct
import numpy as np


def decode_a8(data, w, h, be=False):
    """DXT5 의 «알파 채널만» 풀어 (h,w) uint8 로"""
    out = np.zeros((h, w), np.uint8)
    bw, bh = w // 4, h // 4
    f = '>Q' if be else '<Q'
    for by in range(bh):
        for bx in range(bw):
            i = (by * bw + bx) * 16
            a0, a1 = data[i], data[i + 1]
            bits = int.from_bytes(data[i + 2:i + 8], 'big' if be else 'little')
            if a0 > a1:
                pal = [a0, a1] + [((7 - k) * a0 + k * a1) // 7 for k in range(1, 7)]
            else:
                pal = [a0, a1] + [((5 - k) * a0 + k * a1) // 5 for k in range(1, 5)] + [0, 255]
            for p in range(16):
                out[by * 4 + p // 4, bx * 4 + p % 4] = pal[(bits >> (3 * p)) & 7]
    return out
