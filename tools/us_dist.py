# -*- coding: utf-8 -*-
r"""북미판(BLUS30682) 배포 묶음 두 개 — python tools/us_dist.py folder|iso|test
  folder → dist/GTA4CE_PS3_USA_KR_v0.9/ + .zip (파일 10개 xdelta)
  iso    → dist/GTA4CE_PS3_USA_KR_v0.9_ISO/ + .zip (us_iso.py make·check 뒤)
  test   → 폴더 묶음의 bat 를 원본 10개만 담은 가짜 게임 폴더에 실제로 돌려 md5 대조"""
import os, shutil, subprocess, sys, zipfile
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import dist2, dist_iso, us_build as B
VER = '0.9'; NAME = 'GTA4CE_PS3_USA_KR_v' + VER; XD = dist2.XD; T = 'GTA IV 컴플리트 에디션 (PS3 북미판 BLUS30682) 한글 패치 v' + VER
OUT = lambda n: os.path.join(ROOT, 'dist', n, n)
INFO = '''[바뀌는 것]
* 본편과 The Lost and Damned, The Ballad of Gay Tony 의 대사 자막, 임무 안내, 메뉴, 휴대폰, 이메일, 웹사이트, 경찰 데이터베이스 등 게임 안의 글
* 시작 화면(본편·에피소드 고르기) 안내 글자
* 한글 글꼴 (Noto Sans KR, SIL Open Font License)

[알려진 점]
* 영어 원문을 바탕으로 번역했습니다. 욕설과 거친 표현이 나옵니다.
* 음성, 간판 같은 그림 속 글자, 노래 제목, 제작진 명단은 원문 그대로입니다.
* 일시정지 메뉴 위쪽 제목(Map, Game 등)과 임무·차량·경주·라디오 방송 이름 등은 영어로 나옵니다.
* 한국어는 영어 자리에 들어 있습니다. 게임 언어를 영어로 두세요.
* 실행 파일(EBOOT.BIN, COMP.BIN)이 바뀝니다. 실제 PS3 에서는 커스텀 펌웨어가 필요하고, 실제 기기에서 돌려 본 적은 없습니다.
'''
BAT = r'''@echo off
chcp 949 >nul
setlocal
title @T@
set "GAME=%~1"
if "%~1"=="" set "GAME=%CD%"
if exist "%GAME%\PS3_GAME\USRDIR\IV\common.rpf" goto FOUND
if exist "%~dp0..\PS3_GAME\USRDIR\IV\common.rpf" set "GAME=%~dp0.."
if exist "%GAME%\PS3_GAME\USRDIR\IV\common.rpf" goto FOUND
echo.
echo  [오류] 게임 폴더를 찾지 못했습니다.
echo  PS3_GAME 폴더가 들어 있는 게임 폴더를 이 파일 위에 끌어다 놓으세요.
echo.
pause
exit /b 1
:FOUND
set "U=%GAME%\PS3_GAME\USRDIR"
echo.
echo  게임 파일 @N@개를 한글판으로 바꿉니다. 원본은 덮어쓰므로 미리 복사해 두세요.
echo  그만두려면 이 창을 닫으세요.
echo.
pause
echo.
@MAKE@echo.
echo  모두 확인했습니다. 파일을 바꿉니다.
@MOVE@echo.
echo  한글 패치를 마쳤습니다.
pause
exit /b 0
:FAIL
@DEL@echo.
echo  [실패] 한글 패치를 적용하지 못했습니다. 게임 파일은 바뀌지 않았습니다.
echo  이미 패치한 폴더이거나 다른 판(북미판 BLUS30682 가 아님)입니다.
pause
exit /b 1
:FAILMOVE
echo.
echo  [실패] 파일을 바꾸다 멈췄습니다. 에뮬레이터를 끄고, 복사해 둔 원본으로 되돌린 뒤 다시 하세요.
pause
exit /b 1
'''
README = T + '\n' + '=' * 64 + '''

[적용 방법]
1. 게임 폴더(안에 PS3_GAME 폴더가 있는 폴더)를 통째로 복사해 둡니다.
2. 압축을 풀고, 게임 폴더를 「한글패치_적용.bat」 위에 끌어다 놓습니다.
3. 안내가 나오면 아무 키나 누르고, 「한글 패치를 마쳤습니다」가 나오면 끝입니다.
* 원본 폴더에만 적용됩니다. 이미 패치한 폴더에는 다시 적용되지 않습니다.
* 되돌리려면 복사해 둔 원본으로 덮어쓰세요.
* 게임을 ISO 로 갖고 있으면 ISO용 묶음(@ISO@.zip)을 쓰세요.

''' + INFO + '''
[파일 확인]
@MD5@
'''
IREAD = T + ' - ISO용\n' + '=' * 73 + '''

[적용 방법]
1. 압축을 풀고, 원본 ISO 를 「한글패치_적용.bat」 위에 끌어다 놓습니다.
2. 원본 옆에 이름 끝이 (한글판) 인 ISO 가 새로 생깁니다. 이것을 쓰세요.
* 빈 공간이 19GB 넘게 있어야 합니다. 원본 ISO 는 바뀌지 않습니다.
* 복호화된 북미판 ISO(.dec.iso)만 됩니다. 아래 원본md5 와 다르면 적용되지 않습니다.
* 다른 xdelta 프로그램으로 GTA4CE_USA_KR.xdelta 를 원본 ISO 에 적용해도 됩니다.
* 게임을 폴더로 갖고 있으면 폴더용 묶음(@FOLDER@.zip)을 쓰세요.

''' + INFO + '''
[파일 확인]
원본md5 @SRC@
패치md5 @NEW@
'''


def pack(n, files):
    o = OUT(n); z = os.path.join(os.path.dirname(o), n + '.zip')
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as q:
        for a, _, fs in os.walk(o):
            for x in sorted(fs): q.write(os.path.join(a, x), os.path.relpath(os.path.join(a, x), os.path.dirname(o)))
    print(z, os.path.getsize(z), B.md5(z))


def write(o, bat, readme):
    open(os.path.join(o, '한글패치_적용.bat'), 'w', encoding='cp949', newline='\r\n').write(bat); open(os.path.join(o, 'readme.txt'), 'w', encoding='utf-8-sig', newline='\r\n').write(readme)


def folder():
    o = OUT(NAME); assert not os.path.exists(o), o; os.makedirs(os.path.join(o, 'patch')); shutil.copyfile(XD, os.path.join(o, 'xdelta.exe')); F = B.INST; X = {r: r.replace('/', '_') + '.xdelta' for r in F}
    with ThreadPoolExecutor(4) as ex: list(ex.map(lambda r: subprocess.run([XD, '-e', '-9', '-f', '-A=', '-s', B.src(r), B.out(r), os.path.join(o, 'patch', X[r])], check=True), F))
    mk = mv = de = ''; rows = []
    for k, r in enumerate(F, 1):
        w = r.replace('/', '\\'); rows.append('%s\n  원본md5 %s\n  패치md5 %s' % (r, B.md5(B.src(r)), B.md5(B.out(r))))
        mk += 'echo  [%d/%d] %s\n"%%~dp0xdelta.exe" -d -f -s "%%U%%\\%s" "%%~dp0patch\\%s" "%%U%%\\%s.kr" 2>nul\nif errorlevel 1 goto FAIL\n' % (k, len(F), w, w, X[r], w)
        mv += 'move /y "%%U%%\\%s.kr" "%%U%%\\%s" >nul\nif errorlevel 1 goto FAILMOVE\n' % (w, w); de += 'if exist "%%U%%\\%s.kr" del "%%U%%\\%s.kr"\n' % (w, w)
    write(o, BAT.replace('@T@', T).replace('@N@', str(len(F))).replace('@MAKE@', mk).replace('@MOVE@', mv).replace('@DEL@', de), README.replace('@ISO@', NAME + '_ISO').replace('@MD5@', '\n'.join(rows)))
    pack(NAME, F); print('\n'.join(rows))


def iso():
    import us_iso as I
    n = NAME + '_ISO'; o = OUT(n); assert not os.path.exists(o), o; os.makedirs(o); shutil.copyfile(XD, os.path.join(o, 'xdelta.exe')); shutil.copyfile(I.PAT, os.path.join(o, 'GTA4CE_USA_KR.xdelta'))
    b = dist_iso.BAT; i, j = b.index('echo.\necho  어디에서'), b.index('echo.\necho  만드는 중'); b = b[:i] + b[j:]; b = b.replace('%~dp0%P%', '%~dp0GTA4CE_USA_KR.xdelta').replace('PS3 일본판 BLJM60346', 'PS3 북미판 BLUS30682').replace('@VER@', VER); assert '%P%' not in b and '일본판' not in b and '[1,2]' not in b
    write(o, b, IREAD.replace('@FOLDER@', NAME).replace('@SRC@', I.SRCMD5.upper()).replace('@NEW@', open(I.MD).read().upper())); pack(n, None)


def test():
    g = os.path.join(ROOT, 'work', 'us_disttest'); assert not os.path.exists(g), g; u = os.path.join(g, 'PS3_GAME', 'USRDIR'); at = lambda r: os.path.join(u, *r.split('/'))
    for r in B.INST: os.makedirs(os.path.dirname(at(r)), exist_ok=True); shutil.copyfile(B.src(r), at(r))
    run = lambda: subprocess.run(['cmd', '/c', os.path.join(OUT(NAME), '한글패치_적용.bat'), g], input=b'\r\n' * 8, capture_output=True)
    p = run(); print('적용 끝값', p.returncode, '전부 한글판', all(B.md5(at(r)) == B.md5(B.out(r)) for r in B.INST)); p = run(); print('두 번째(거부돼야 함) 끝값', p.returncode, '그대로', all(B.md5(at(r)) == B.md5(B.out(r)) for r in B.INST), '찌꺼기', [f for _, _, fs in os.walk(g) for f in fs if f.endswith('.kr')])


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); {'folder': folder, 'iso': iso, 'test': test}[sys.argv[1]]()
