# -*- coding: utf-8 -*-
"""글꼴 아틀라스(DXT5 알파)를 통째로 풀어 PNG 로 — «칸 격자»를 눈으로 확인한다

  python tools/atlas.py pc   work/pc_font4.png
  python tools/atlas.py ps3  work/ps3_font4.png
"""
import os, sys, zlib
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def unz(path):
    d = open(path, 'rb').read()
    i = d.find(b'\x78\xda')
    return zlib.decompressobj().decompress(d[i:])


def dxt5_alpha(data, w, h):
    """DXT5 알파만 — numpy 로 한꺼번에"""
    nb = (w // 4) * (h // 4)
    b = np.frombuffer(data[:nb * 16], np.uint8).reshape(nb, 16)
    a0 = b[:, 0].astype(np.int32)
    a1 = b[:, 1].astype(np.int32)
    bits = np.zeros(nb, np.uint64)
    for k in range(6):
        bits |= b[:, 2 + k].astype(np.uint64) << np.uint64(8 * k)
    pal = np.zeros((nb, 8), np.int32)
    pal[:, 0], pal[:, 1] = a0, a1
    gt = a0 > a1
    for k in range(1, 7):
        pal[:, 1 + k] = np.where(gt, ((7 - k) * a0 + k * a1) // 7, 0)
    for k in range(1, 5):
        pal[:, 1 + k] = np.where(gt, pal[:, 1 + k], ((5 - k) * a0 + k * a1) // 5)
    pal[:, 6] = np.where(gt, pal[:, 6], 0)
    pal[:, 7] = np.where(gt, pal[:, 7], 255)
    idx = np.zeros((nb, 16), np.int64)
    for p in range(16):
        idx[:, p] = (bits >> np.uint64(3 * p)) & np.uint64(7)
    px = np.take_along_axis(pal.astype(np.uint8), idx, axis=1).reshape(nb, 4, 4)
    bw = w // 4
    return px.reshape(h // 4, bw, 4, 4).transpose(0, 2, 1, 3).reshape(h, w)


if __name__ == '__main__':
    from PIL import Image
    sys.stdout.reconfigure(encoding='utf-8')
    which, out = sys.argv[1], sys.argv[2]
    off = int(sys.argv[3], 0) if len(sys.argv) > 3 else 0
    w = int(sys.argv[4]) if len(sys.argv) > 4 else 2048
    p = {'pc': 'work/jp/PC_fonts_j.wtd.raw'}.get(which)
    raw = open(p, 'rb').read() if p else unz(which)
    g = raw[0x1000:]
    a = dxt5_alpha(g[off:off + w * w], w, w)
    Image.fromarray(a).save(out)
    print('%s → %s (%dx%d, 오프셋 0x%X)' % (which, out, w, w, off))
