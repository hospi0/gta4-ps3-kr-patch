# -*- coding: utf-8 -*-
r"""경로 규약 — ★원본과 설치본을 절대 헷갈리지 말 것

* **원본**(⛔절대 쓰지 말 것, 읽기 전용)
  `work/orig`(원본 10개 사본). 전체 원본은 F: 의 `(Japan).dec.iso`
* **설치본**(실제 패치를 쓰는 곳 · RPCS3)
  `D:\hospi\rpcs3\games\Grand Theft Auto IV … (Japan).dec\`

빌드는 언제나 «원본에서 읽어 → 설치본에 쓴다». 설치본이 더러워지면 원본에서 다시 복사하면 된다.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "work", "orig")      # 일본판 원본 10개 사본(md5 확인, 12-26) — 읽기만. 전체 원본 = F: 의 (Japan).dec.iso
DST = r"D:\hospi\rpcs3\games\Grand Theft Auto IV & Episodes from Liberty City (Japan).dec" \
      r"\PS3_GAME\USRDIR"      # RPCS3 games.yml 에 등록된 폴더(12-26 부터 .dec)
PATCH = ROOT      # PC판 한글패치 원본


def src(*p):
    return os.path.join(SRC, *p)


def dst(*p):
    return os.path.join(DST, *p)


def pc(*p):
    return os.path.join(PATCH, *p)
