@echo off
rem Escolhe o banco de dados antes de ligar o servidor.
rem PostgreSQL no Docker quando o Docker Desktop estiver aberto; se nao, SQLite (um arquivo na pasta backend).
if defined DATABASE_URL goto :eof
docker info >nul 2>&1
if errorlevel 1 (
  echo Banco: SQLite ^(arquivo local^). Para usar o PostgreSQL, abra o Docker Desktop antes de iniciar.
  goto :eof
)
echo Ligando o banco PostgreSQL no Docker...
pushd "%~dp0.."
docker compose up -d --wait db >nul 2>&1
if errorlevel 1 (
  popd
  echo O PostgreSQL nao subiu. Usando SQLite desta vez.
  goto :eof
)
popd
if not defined POSTGRES_PASSWORD set "POSTGRES_PASSWORD=troque-esta-senha"
set "DATABASE_URL=postgresql+psycopg://rcc:%POSTGRES_PASSWORD%@127.0.0.1:55432/rcc"
echo Banco: PostgreSQL no Docker ^(porta 55432, so neste computador^).
