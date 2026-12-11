@echo off
chcp 65001 > nul
title 고지서 관리
cd /d "%~dp0\.."
where py > nul 2>&1 && (set PY=py -3) || (
  where python > nul 2>&1 && (set PY=python) || (
    echo Python이 설치되어 있지 않습니다.
    echo https://www.python.org/downloads/ 에서 설치할 때 "Add python.exe to PATH"를 꼭 체크해 주세요.
    start "" https://www.python.org/downloads/
    pause
    exit /b 1
  )
)
%PY% -m pip install --quiet --disable-pip-version-check -r bill_manager\requirements.txt
%PY% -m bill_manager
pause
