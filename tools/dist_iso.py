# -*- coding: utf-8 -*-
r"""ISO용 배포 묶음 — iso_patch.py make·check 두 가지를 마친 뒤  python tools/dist_iso.py → dist/GTA4CE_PS3_KR_v0.9_ISO/ + .zip"""
import os, shutil, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import build2, dist2, iso_patch as I
NAME = dist2.NAME + '_ISO'; OUT = os.path.join(ROOT, 'dist', NAME, NAME)
BAT = r'''@echo off
chcp 949 >nul
setlocal
title GTA IV 컴플리트 에디션 (PS3 일본판 BLJM60346) 한글 패치 v@VER@ - ISO용
set "ISO=%~1"
if "%~1"=="" goto NOISO
if not exist "%ISO%" goto NOISO
set "NEW=%~dpn1 (한글판).iso"
if exist "%NEW%" goto EXIST
echo.
echo  원본 ISO 는 그대로 두고, 같은 폴더에 한글판 ISO 를 새로 만듭니다.
echo  빈 공간이 19GB 넘게 있어야 합니다.
echo.
echo  어디에서 실행하시나요?
echo    1 = RPCS3 (시작 화면의 선택·시작 글자까지 한글)
echo    2 = 실제 PS3 (EBOOT.BIN 은 바꾸지 않음)
echo.
choice /c 12 /n /m "  번호를 누르세요 [1,2]: "
set "P=RPCS3용.xdelta"
if errorlevel 2 set "P=실제PS3용.xdelta"
echo.
echo  만드는 중입니다. 몇 분 걸립니다.
"%~dp0xdelta.exe" -d -s "%ISO%" "%~dp0%P%" "%NEW%"
if errorlevel 1 goto FAIL
echo.
echo  한글 패치를 마쳤습니다. 이름 끝에 (한글판) 이 붙은 ISO 를 쓰세요.
pause
exit /b 0
:NOISO
echo.
echo  [오류] 원본 ISO 파일을 이 파일 위에 끌어다 놓으세요.
pause
exit /b 1
:EXIST
echo.
echo  [오류] 같은 폴더에 (한글판) ISO 가 이미 있습니다. 옮기거나 지운 뒤 다시 하세요.
pause
exit /b 1
:FAIL
if exist "%NEW%" del "%NEW%"
echo.
echo  [실패] 한글판 ISO 를 만들지 못했습니다. 원본 ISO 는 바뀌지 않았습니다.
echo  빈 공간이 모자라거나, 원본 md5 가 readme.txt 에 적힌 것과 다른 ISO 입니다.
pause
exit /b 1
'''
README = '''GTA IV 컴플리트 에디션 (PS3 일본판 BLJM60346) 한글 패치 v@VER@ - ISO용
=========================================================================

[적용 방법]
1. 압축을 풀고, 원본 ISO 를 「한글패치_적용.bat」 위에 끌어다 놓습니다.
2. RPCS3 에서 하면 1, 실제 PS3 에서 하면 2 를 누릅니다.
3. 원본 옆에 이름 끝이 (한글판) 인 ISO 가 새로 생깁니다. 이것을 쓰세요.
* 빈 공간이 19GB 넘게 있어야 합니다. 원본 ISO 는 바뀌지 않습니다.
* 복호화된 일본판 ISO(.dec.iso)만 됩니다. 아래 원본md5 와 다르면 적용되지 않습니다.
* 다른 xdelta 프로그램을 쓰면 두 .xdelta 가운데 하나만 원본 ISO 에 적용하세요.
* 게임을 폴더로 갖고 있으면 폴더용 묶음(@FOLDER@.zip)을 쓰세요.

''' + dist2.README[dist2.README.index('[바뀌는 것]'):dist2.README.index('[파일 확인]')] + '''[파일 확인]
원본md5 @SRC@
패치md5 (RPCS3용)    @RP@
패치md5 (실제 PS3용) @PS@
'''


def main():
    assert not os.path.exists(OUT), OUT
    m = {k: open(os.path.join(I.D, k + '.md5')).read() for k in ('rpcs3', 'ps3')}; os.makedirs(OUT)
    shutil.copyfile(I.XD, os.path.join(OUT, 'xdelta.exe')); shutil.copyfile(os.path.join(I.D, 'rpcs3.xdelta'), os.path.join(OUT, 'RPCS3용.xdelta')); shutil.copyfile(os.path.join(I.D, 'ps3.xdelta'), os.path.join(OUT, '실제PS3용.xdelta'))
    f = lambda t: t.replace('@VER@', dist2.VER).replace('@FOLDER@', dist2.NAME).replace('@SRC@', I.SRCMD5.upper()).replace('@RP@', m['rpcs3'].upper()).replace('@PS@', m['ps3'].upper())
    open(os.path.join(OUT, '한글패치_적용.bat'), 'w', encoding='cp949', newline='\r\n').write(f(BAT)); open(os.path.join(OUT, 'readme.txt'), 'w', encoding='utf-8-sig', newline='\r\n').write(f(README))
    z = os.path.join(os.path.dirname(OUT), NAME + '.zip')
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as q:
        for n in sorted(os.listdir(OUT)): q.write(os.path.join(OUT, n), NAME + '/' + n)
    print(z, os.path.getsize(z), build2.md5(z)); print(f(README))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8'); main()
