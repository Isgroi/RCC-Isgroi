@echo off
title Simulacao de mercado do RCC Isgroi
cd /d "%~dp0simulacao"
echo Rodando a simulacao com o MiroFish. Pode levar bastante tempo (a IA roda no seu computador).
echo O andamento aparece aqui e no sistema, em "Simulacao de mercado".
"%~dp0backend\.venv\Scripts\python.exe" rodar_simulacao.py %1
pause
