@echo off
title MiroFish (simulacao de mercado) - local
echo Ligando o MiroFish (Docker: MiroFish, Neo4j e Ollama)...
cd /d "%USERPROFILE%\source\MiroFish-Offline"
docker info >nul 2>&1 || (start "" "C:\Program Files\Docker\Docker\Docker Desktop.exe" & echo Aguardando o Docker Desktop abrir... & timeout /t 40 >nul)
docker compose up -d
echo.
echo Conferindo os modelos de IA (na primeira vez baixa cerca de 9 GB)...
docker exec mirofish-ollama ollama pull qwen2.5:14b
docker exec mirofish-ollama ollama pull nomic-embed-text
echo.
echo MiroFish pronto em http://localhost:3000
start "" http://localhost:3000
pause
