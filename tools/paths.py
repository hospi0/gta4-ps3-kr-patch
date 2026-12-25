# -*- coding: utf-8 -*-
r"""경로 규약 — ★원본과 설치본을 절대 헷갈리지 말 것

* **원본**(⛔절대 쓰지 말 것, 읽기 전용)
  `F:\hospi\roms\ps3 roms\Grand Theft Auto IV … (Japan).dec\`
* **설치본**(실제 패치를 쓰는 곳 · RPCS3)
  `D:\hospi\rpcs3\games\Grand Theft Auto IV … (Japan)\`

빌드는 언제나 «원본에서 읽어 → 설치본에 쓴다». 설치본이 더러워지면 원본에서 다시 복사하면 된다.
"""
import os

SRC = (r"F:\hospi\roms\ps3 roms\Grand Theft Auto IV & Episodes from Liberty City (Japan).dec"
       r"\PS3_GAME\USRDIR")      # 하스피가 준 원본(12-25) — 읽기만
DST = r"D:\hospi\rpcs3\games\Grand Theft Auto IV & Episodes from Liberty City (Japan)" \
      r"\PS3_GAME\USRDIR"
PATCH = r"C:\claude\utils\한글화 이식\gta4 스팀 한글 패치"      # PC판 한글패치 원본


def src(*p):
    return os.path.join(SRC, *p)


def dst(*p):
    return os.path.join(DST, *p)


def pc(*p):
    return os.path.join(PATCH, *p)
