@echo off
title RCC Isgroi - servidor local
cd /d "%~dp0backend"
if not exist ".venv\Scripts\python.exe" (
  echo Preparando o ambiente pela primeira vez...
  python -m venv .venv
  .venv\Scripts\python.exe -m pip install -r requirements.txt
)
.venv\Scripts\python.exe -c "import alembic" 2>nul || .venv\Scripts\python.exe -m pip install -q -r requirements.txt
call "%~dp0backend\banco.bat"
echo.
echo Servidor ligado em http://localhost:8000  (feche esta janela para desligar)
echo.
start "" /min cmd /c "timeout /t 4 >nul & start http://localhost:8000"
.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
pause
