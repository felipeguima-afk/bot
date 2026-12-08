@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    where py >nul 2>&1
    if errorlevel 1 (
        python -m venv .venv
    ) else (
        py -3 -m venv .venv
    )
    if errorlevel 1 goto erro
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto erro
".venv\Scripts\python.exe" bot.py
if errorlevel 1 goto erro
pause
exit /b 0
:erro
echo.
echo Falha ao iniciar. Verifique o erro acima e se Python 3.10+ esta instalado.
pause
exit /b 1
