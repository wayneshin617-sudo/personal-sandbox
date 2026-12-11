@echo off
chcp 65001 > nul
cd /d "%~dp0\.."
where py > nul 2>&1 && (set PY=py -3) || (set PY=python)
%PY% -m pip install --quiet --disable-pip-version-check -r bill_manager\requirements.txt
%PY% -m bill_manager
pause
