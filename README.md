# GTA IV 컴플리트 에디션 (PS3 일본판 BLJM60346) 한글 패치

Grand Theft Auto IV 본편과 Episodes from Liberty City(The Lost and Damned · The Ballad of Gay Tony)의 글 전체를 한국어로 바꾸는 패치입니다. 북미판 영어 원문을 바탕으로 새로 번역했습니다. 배포 묶음은 릴리즈에 있습니다.

## 방식

- 글: 일본어 자리(`japanese.gxt`)에 한글을 넣습니다. 임무 대사·메뉴·이메일·웹·경찰 데이터베이스까지 56,724줄입니다.
- 글자: 일본판 글꼴 그림의 가나·한자 칸(160번부터)을 한글(Noto Sans KR)로 다시 그립니다. 글자표는 원본 그대로입니다. 영문 전용 글꼴로 찍는 일시정지 메뉴 제목과 제작진 명단은 일본판 값을 그대로 둡니다. 임무·차량·경주·방송 이름 등 일본판이 영어로 둔 화면 문구도 영어로 둡니다.
- 시작 화면: `EBOOT.BIN` 안 안내문 그림 두 장의 글자 칸만 다시 그립니다. 서명이 맞지 않게 되므로 RPCS3 에서만 씁니다(적용할 때 고릅니다).
- 바꾸는 파일: rpf 6개, `update` 폴더의 GXT 3개, `EBOOT.BIN`(RPCS3 를 골랐을 때)

## 폴더

- `trans/` — 번역(`ko/`, 번호와 한글)·번역 기준(`STYLE.md`)·번호표 밖 문구(`extra.tsv`)
- `data/` — 글자표(`charmap_v09.tsv`, 첫 배포로 고정)
- `tools/` — 글(`text2.py`)·글꼴(`font2.py`)·시작 화면 그림(`launcher.py`)·조립과 검산(`build2.py`)·배포(`dist2.py`)
- `docs/` — 조사·작업 기록

원본 게임 데이터와 영어 원문(`trans/units.tsv`), rpf 목차 키(`data/rpf_key.hex`)는 들어 있지 않아, 이 저장소만으로는 조립되지 않습니다.
