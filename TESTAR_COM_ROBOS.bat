@echo off
title Robos testando o RCC Isgroi
cd /d "%~dp0testes_bots"
echo O sistema precisa estar ligado (INICIAR.bat) com os dados de exemplo.
echo.
echo [1/4] Robos aleatorios (rapido)...
"%~dp0backend\.venv\Scripts\python.exe" bots_aleatorios.py 2000 %RANDOM%
echo.
echo [2/4] Robos com personagem (IA local do MiroFish; precisa do INICIAR_MIROFISH.bat)...
"%~dp0backend\.venv\Scripts\python.exe" bots_ia.py 10
echo.
echo [3/4] Robo de ataque (tenta furar a seguranca)...
"%~dp0backend\.venv\Scripts\python.exe" bots_ataque.py
echo.
echo [4/4] Carga e corrida (30 usuarios por 60 segundos)...
"%~dp0backend\.venv\Scripts\python.exe" carga.py 30 60
echo.
echo Resultados em testes_bots\resultados
pause
