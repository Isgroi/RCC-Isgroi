@echo off
title RCC Isgroi - servidor aberto para o celular
cd /d "%~dp0backend"
if not exist ".venv\Scripts\python.exe" (
  echo Preparando o ambiente pela primeira vez...
  python -m venv .venv
  .venv\Scripts\python.exe -m pip install -r requirements.txt
)
.venv\Scripts\python.exe -c "import alembic" 2>nul || .venv\Scripts\python.exe -m pip install -q -r requirements.txt
call "%~dp0backend\banco.bat"
echo.
echo Este modo deixa o sistema visivel para aparelhos da sua rede Wi-Fi (so a rede de casa).
echo Se o Windows perguntar sobre o firewall, permita apenas em "Redes privadas".
echo.
powershell -NoProfile -Command "if (Get-NetConnectionProfile | Where-Object { $_.NetworkCategory -eq 'Public' }) { Write-Host 'ATENCAO: a rede deste computador esta como PUBLICA. Assim o Windows bloqueia o celular.' -ForegroundColor Yellow; Write-Host 'Mude para PRIVADA em Configuracoes, Rede e Internet, Ethernet (ou Wi-Fi), Tipo de perfil de rede.' -ForegroundColor Yellow; Write-Host '' }"
echo No celular, conectado no Wi-Fi da mesma casa (o computador pode estar no cabo), abra:
powershell -NoProfile -Command "Get-NetIPConfiguration | Where-Object { $_.IPv4DefaultGateway } | ForEach-Object { '   http://' + $_.IPv4Address.IPAddress + ':8000' }"
echo.
echo Para desligar, feche esta janela.
echo.
start "" /min cmd /c "timeout /t 4 >nul & start http://localhost:8000"
.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
pause
