# -*- coding: utf-8 -*-
r"""배포본 — work/out(build2.py 검산 통과본)을 원본과의 xdelta 로 묶고, 묶음만으로 적용해 md5 까지 대조한다

  python tools/dist2.py      # dist/GTA4CE_PS3_KR_v0.9_new/ + .zip
"""
import os, shutil, subprocess, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import build2, paths
VER = '0.9'; NAME = 'GTA4CE_PS3_KR_v' + VER; XD = r'C:\claude\utils\xdelta.exe'
OUT = os.path.join(ROOT, 'dist', NAME + '_새번역', NAME); FILES = build2.RPF + build2.LOOSE + [build2.EBOOT]

BAT = r'''@echo off
chcp 949 >nul
setlocal
title GTA IV 컴플리트 에디션 (PS3 일본판 BLJM60346) 한글 패치 v@VER@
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
echo  어디에서 실행하시나요?
echo    1 = RPCS3 (시작 화면의 선택·시작 글자까지 한글)
echo    2 = 실제 PS3 (EBOOT.BIN 은 바꾸지 않음)
echo.
choice /c 12 /n /m "  번호를 누르세요 [1,2]: "
set "EB=1"
if errorlevel 2 set "EB=2"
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
echo  이미 패치한 폴더이거나 다른 판(일본판 BLJM60346 이 아님)입니다.
pause
exit /b 1
:FAILMOVE
echo.
echo  [실패] 파일을 바꾸다 멈췄습니다. 에뮬레이터를 끄고, 복사해 둔 원본으로 되돌린 뒤 다시 하세요.
pause
exit /b 1
'''

README = '''GTA IV 컴플리트 에디션 (PS3 일본판 BLJM60346) 한글 패치 v@VER@
================================================================

Grand Theft Auto IV 본편과 Episodes from Liberty City
(The Lost and Damned · The Ballad of Gay Tony) 전체를 한국어로 바꿉니다.

[적용 방법]
1. 게임 폴더(안에 PS3_GAME 폴더가 있는 폴더)를 통째로 복사해 둡니다.
2. 압축을 풀고, 게임 폴더를 「한글패치_적용.bat」 위에 끌어다 놓습니다.
3. RPCS3 에서 하면 1, 실제 PS3 에서 하면 2 를 누릅니다.
4. 「한글 패치를 마쳤습니다」가 나오면 끝입니다.
* 원본 폴더에만 적용됩니다. 이미 패치한 폴더에는 다시 적용되지 않습니다.
* 되돌리려면 복사해 둔 원본으로 덮어쓰세요.

[바뀌는 것]
* 대사 자막, 임무 안내, 메뉴, 휴대폰, 이메일, 웹사이트, 경찰 데이터베이스 등 게임 안의 글
* 시작 화면(본편·에피소드 고르기) 안내 글자
* 한글 글꼴 (Noto Sans KR, SIL Open Font License)

[알려진 점]
* 북미판 영어 원문을 바탕으로 새로 번역했습니다. 욕설과 거친 표현이 나옵니다.
* 음성, 간판 같은 그림 속 글자, 노래 제목, 제작진 명단은 원문 그대로입니다.
* 일시정지 메뉴 위쪽 제목(Map, Game 등)과 임무·차량·경주·라디오 방송 이름 등 일본판이 영어로 둔 화면 문구는 영어로 나옵니다.
* 시작 화면의 안내 글자(선택·시작)는 1(RPCS3)을 골랐을 때만 한글입니다.
  바꾼 EBOOT.BIN 은 서명이 맞지 않아 실제 PS3 에서는 쓸 수 없습니다.
* 한국어는 일본어 자리에 들어 있습니다.

[파일 확인]
@MD5@
'''


def main():
    assert not os.path.exists(OUT), '먼저 있던 배포 폴더를 확인할 것: ' + OUT
    os.makedirs(os.path.join(OUT, 'patch')); shutil.copyfile(XD, os.path.join(OUT, 'xdelta.exe')); rows, mk, mv, de = [], '', '', ''
    for k, r in enumerate(FILES, 1):
        s, d, x, w = paths.src(r), build2.out(r), r.replace('/', '_') + '.xdelta', r.replace('/', '\\')
        subprocess.run([XD, '-e', '-9', '-f', '-A=', '-s', s, d, os.path.join(OUT, 'patch', x)], check=True)
        rows.append('%s\n  원본md5 %s\n  패치md5 %s' % (r, build2.md5(s), build2.md5(d)))
        eb = r == build2.EBOOT
        if eb: mk += 'if "%EB%"=="2" goto MADE\n'; mv += 'if "%EB%"=="2" goto MOVED\n'
        mk += 'echo  [%d/%d] %s\n"%%~dp0xdelta.exe" -d -f -s "%%U%%\\%s" "%%~dp0patch\\%s" "%%U%%\\%s.kr" 2>nul\nif errorlevel 1 goto FAIL\n' % (k, len(FILES), w, w, x, w)
        mv += 'move /y "%%U%%\\%s.kr" "%%U%%\\%s" >nul\nif errorlevel 1 goto FAILMOVE\n' % (w, w)
        if eb: mk += ':MADE\n'; mv += ':MOVED\n'
        de += 'if exist "%%U%%\\%s.kr" del "%%U%%\\%s.kr"\n' % (w, w)
    mk, mv = [''.join(l + '\n' for l in t.splitlines()) for t in (mk, mv)]
    f = lambda t: t.replace('@VER@', VER).replace('@N@', str(len(FILES))).replace('@MAKE@', mk).replace('@MOVE@', mv).replace('@DEL@', de).replace('@MD5@', '\n'.join(rows))
    open(os.path.join(OUT, '한글패치_적용.bat'), 'w', encoding='cp949', newline='\r\n').write(f(BAT))
    open(os.path.join(OUT, 'readme.txt'), 'w', encoding='utf-8-sig', newline='\r\n').write(f(README))
    z = os.path.join(os.path.dirname(OUT), NAME + '.zip')
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as q:
        for a, _, fs in os.walk(OUT):
            for n in fs: q.write(os.path.join(a, n), os.path.relpath(os.path.join(a, n), os.path.dirname(OUT)))
    print(z, os.path.getsize(z), build2.md5(z)); print('\n'.join(rows))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); main()
