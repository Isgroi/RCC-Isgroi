# RCC Isgroi

**Rastreabilidade de caçambas e resíduos da construção civil (RCC), da obra ao destino final.**
Projeto de TCC de Engenharia Civil, ambientado em Jundiaí (SP), por Luiz Isgroi.

Hoje, o caminho do entulho fica espalhado entre a construtora que pede a caçamba, a locadora que leva, o motorista que instala e retira e o destino que recebe (ATT, usina de reciclagem ou aterro de inertes). Os documentos obrigatórios (CTR da Prefeitura, MTR da CETESB e CDF do destino) ficam em sistemas e papéis separados. O RCC Isgroi junta tudo num registro só por viagem, e cada empresa vê apenas a parte dela.

## O que o sistema faz

- **Construtora:** pede caçamba, acompanha as obras, gera o MTR (simulado), vê o relatório por obra e um painel com m³ retirados, toneladas, viagens comprovadas e volume por classe.
- **Locadora:** aceita pedidos, escolhe caçamba e motorista, anexa o CTR e vê a ocupação da frota, as caçambas paradas e as viagens por motorista.
- **Motorista:** app instalável no celular (PWA) para registrar instalação e retirada com foto.
- **Destino:** confirma o recebimento com o peso, aponta divergências, registra o CDF e acompanha toneladas e origem das cargas.
- **Documentos à prova de burla:** o mesmo CTR ou MTR não vale para duas viagens, nem escrito de outro jeito; correção só com motivo; cada passo do histórico tem um lacre criptográfico que denuncia alteração direta no banco.

## Tecnologias

Python, FastAPI, SQLAlchemy 2, Alembic, PostgreSQL (Docker) ou SQLite, Pydantic, pytest; front-end em HTML, CSS e JavaScript sem framework, instalável como PWA.

## Testes

- 59 testes automáticos, rodando no SQLite e no PostgreSQL.
- Robôs que usam o sistema como cada empresa, com milhares de ações e dados certos e errados, conferindo as regras de negócio depois de cada uma; e personagens controlados por uma IA local, inclusive tentando o que não podem.
- Robô de ataque: acesso a dados de outra empresa, token falso, injeção de SQL, XSS, arquivos falsos, força bruta. Mais de 3.000 ataques sem nenhum furo.
- Carga e concorrência: 20 pessoas reservando a mesma caçamba no mesmo instante (só 1 consegue) e 30 usuários simultâneos com 95% das respostas abaixo de 0,6 s.

## Situação

Protótipo funcional, rodando localmente. O MTR é **simulado** (o código bloqueia o ambiente de produção da CETESB) e os formatos de número do CTR, MTR e CDF ainda são provisórios. Empresas, pessoas, CNPJs e documentos dos dados de exemplo são inventados.

## Como ligar o sistema

No Windows, com o Python 3.12 instalado:

**Jeito mais fácil:** dê dois cliques em `INICIAR.bat`. Ele liga o servidor e abre o navegador em http://localhost:8000. Para desligar, feche a janela preta.

**Pelo terminal (PowerShell), dentro da pasta `backend`:**

```powershell
.\.venv\Scripts\activate
uvicorn app.main:app --reload
```

- Tela: http://localhost:8000
- Todas as rotas da API, com botão para testar: http://localhost:8000/docs

**Banco de dados:** com o Docker Desktop aberto, o `INICIAR.bat` liga o PostgreSQL no Docker (porta 55432, só neste computador) e usa ele. Com o Docker fechado, usa o SQLite (um arquivo na pasta `backend`). A estrutura do banco é criada e atualizada pelas migrações em `backend/migracoes`, que o servidor aplica sozinho ao ligar; mudar a estrutura não apaga mais os dados.

**Mudou algo em `app/models.py`?** Crie a migração: dentro de `backend`, `.\.venv\Scripts\alembic revision --autogenerate -m "o que mudou"`. Confira o arquivo gerado em `migracoes/versoes` antes de salvar no Git.

**Tudo no Docker (servidor e banco):** na pasta principal, `docker compose up --build`.

**Rodar os testes:** dentro de `backend`, `.\.venv\Scripts\python -m pytest`

**Rodar os testes no PostgreSQL:** com o Docker aberto, crie um banco vazio e aponte para ele:
`docker exec rcc-isgroi-db-1 psql -U rcc -d rcc -c "DROP DATABASE IF EXISTS rcc_teste" -c "CREATE DATABASE rcc_teste"` e depois, em `backend`, `$env:DATABASE_URL="postgresql+psycopg://rcc:troque-esta-senha@127.0.0.1:55432/rcc_teste"; .\.venv\Scripts\python -m pytest`.

## Segurança

- Senhas guardadas com PBKDF2 (nunca a senha em si); sessão de 12 horas; o token só existe no navegador de quem entrou.
- Força bruta: 5 senhas erradas bloqueiam o e-mail por 15 minutos; 30 erros vindos do mesmo computador bloqueiam esse computador.
- Trocar a senha derruba as outras sessões abertas (outro computador, celular perdido).
- Cada empresa só vê as viagens de que participa; quem não participa recebe "não encontrada", sem saber que a viagem existe. O motorista só vê as viagens dele.
- Arquivos: o tipo é conferido pelo conteúdo (foto ou PDF de verdade), até 10 MB, guardados com nome aleatório.
- Cabeçalhos de segurança: o navegador só roda o script da própria página (CSP com hash), não deixa colocar o sistema dentro de outro site, não "adivinha" tipo de arquivo e não guarda respostas da API.
- Duas pessoas ao mesmo tempo: a mesma caçamba não entra em duas ordens ativas e a segunda pessoa a mexer na mesma ordem é avisada, em vez de apagar o que a primeira fez (garantido pelo banco).
- Falta antes de publicar: HTTPS, "esqueci minha senha", backup, trocar `SEGREDO_AUDITORIA` e a senha do banco no `.env`, e desligar as contas de teste.

## Testes brutos

`TESTAR_COM_ROBOS.bat` (com o sistema ligado) roda quatro baterias, com resultados em `testes_bots/resultados`:

1. **Robôs aleatórios**: milhares de ações, com dados certos e errados, conferindo as regras depois de cada uma.
2. **Personagens com IA** (precisa do `INICIAR_MIROFISH.bat`): cada empresa representada por uma IA, inclusive tentando o que não pode.
3. **Robô de ataque** (`bots_ataque.py`): tenta ver e mexer em dados de outras empresas, entrar com token falso, injeção de SQL, textos com código (XSS), arquivos falsos, JSON gigante e força bruta.
4. **Carga e corrida** (`carga.py`): 20 pessoas reservando a mesma caçamba ao mesmo tempo, 10 aceitando o mesmo pedido, 10 usando o mesmo CTR; depois 30 usuários simultâneos por 60 segundos.

## Proteções da numeração (CTR, MTR, CDF)

- O mesmo CTR ou MTR não vale para duas viagens, nem escrito de outro jeito (`2026/000451`, ` 2026-000451 `, `02026/000451` contam como o mesmo). O banco também recusa, mesmo que duas pessoas tentem ao mesmo tempo.
- Um CDF pode cobrir várias viagens, mas só da mesma construtora para o mesmo destino.
- Trocar um número já registrado só com "Corrigir", por um gestor, com motivo escrito. O número antigo e o motivo ficam no histórico.
- Cada passo do histórico tem um lacre (HMAC-SHA256) encadeado ao anterior. Se alguém mexer direto no banco, a tela da ordem mostra que o histórico foi alterado. A chave do lacre fica em `SEGREDO_AUDITORIA` no `.env`.

**Robôs testadores:** com o sistema ligado (`INICIAR.bat`), rode `TESTAR_COM_ROBOS.bat`. Primeiro os robôs aleatórios fazem milhares de ações pela API, com dados certos e errados, e conferem as regras depois de cada uma. Depois os personagens com IA (a IA local do MiroFish, que precisa do `INICIAR_MIROFISH.bat`) tentam usar o sistema como cada empresa, inclusive fazendo o que não deviam. O código fica em `testes_bots/` e os relatórios em `testes_bots/resultados/`.

## App do motorista no celular

A tela do motorista vira um app instalável no celular (ícone na tela inicial, tela cheia, abre direto em "Minhas viagens").

1. No computador, ligue o sistema pelo `INICIAR_CELULAR.bat` (em vez do `INICIAR.bat`). A janela mostra o endereço para o celular, por exemplo `http://192.168.15.5:8000`. Se o Windows perguntar sobre o firewall, permita só em **Redes privadas**.
2. No celular, conectado no mesmo Wi-Fi, abra esse endereço e entre com a conta de um motorista (`joao@exemplo.com`, senha `rcc12345`).
3. Já dá para usar assim, inclusive tirar a foto pela câmera.

**Para instalar como app:** o celular só instala apps de endereços seguros (https). No computador, `http://localhost:8000` conta como seguro e o botão "Instalar app" aparece; no celular pela rede de casa, não. Para o teste do TCC no Android:

- No Chrome do celular, abra `chrome://flags`, procure **Insecure origins treated as secure**, ative e escreva o endereço do passo 1 (ex.: `http://192.168.15.5:8000`). Toque em **Relaunch**.
- Volte ao sistema e use **Instalar app** (ou o menu do Chrome, "Adicionar à tela inicial").
- No iPhone: Safari, Compartilhar, **Adicionar à Tela de Início** (funciona como atalho em tela cheia).

Quando o sistema for para um servidor de verdade com https, nada disso será preciso.

**Simulação de mercado (MiroFish):** `RODAR_SIMULACAO.bat` monta a simulação a partir de `simulacao/rcc_isgroi_contexto.md`; o resultado aparece em "Simulação de mercado" para administradores.

## Entrar no sistema

Abra http://localhost:8000, clique em "Entrar no sistema" e escolha uma conta de teste (senha de todas: `rcc12345`):

- Construtoras: `alfa@exemplo.com`, `beta@exemplo.com`
- Locadora: `locadora@exemplo.com`
- Motoristas (veem só as viagens deles): `joao@exemplo.com`, `marcos@exemplo.com`, `paulo@exemplo.com`
- Destinos: `att@exemplo.com` (Área de Transbordo e Triagem), `usina@exemplo.com`

Essas contas só existem com os dados de exemplo ligados (`CARREGAR_EXEMPLOS=1`).

## Cadastros

No menu "Cadastros" (cada empresa vê só o que é dela):

- Construtora: obras (com a marcação de grande gerador, que torna o MTR obrigatório).
- Locadora: caçambas (o código pintado na chapa, sem repetir) e motoristas (placa validada).
- Todas: usuários, só para o administrador. Papéis: administrador, operador e motorista (o motorista é ligado a um motorista da frota e só vê as viagens dele).
- Desativar uma caçamba, um motorista ou um usuário não apaga nada: o histórico continua no relatório.
- "Minha conta": cada pessoa troca a própria senha.

## O que tem em cada pasta

- `backend/app/dominio/`: as regras do negócio (ciclo da caçamba, documentos exigidos, MTR). Não dependem de banco nem de servidor, por isso são fáceis de testar.
- `backend/app/api/`: as rotas da API (o que a tela chama).
- `backend/app/models.py`: as tabelas do banco.
- `backend/app/seed.py`: empresas e obras de exemplo em Jundiaí.
- `backend/tests/`: os testes automáticos.
- `frontend/index.html`: o site completo (apresentação com animação + sistema) ligado ao servidor. No sistema, use "Entrando como" para trocar entre construtora, locadora e destino.
- `prototipo/index.html`: a versão antiga, só visual, com dados fictícios no navegador. Fica guardada para comparação.
- `docs/`: plano inicial, relatório de pesquisa e notas com fontes.

## Regras importantes já no código

- Cada empresa só vê as ordens das quais participa.
- Só a transportadora aceita, instala e retira. Só o destino confirma o recebimento.
- Só a construtora (gerador) emite MTR, como na API da CETESB.
- O MTR é **simulado** (número SIM-..., sem validade). O código **bloqueia o ambiente de produção da CETESB**; só aceita o ambiente de testes (homologação).
- Volume (m³) e peso (kg) ficam separados. Peso só com pesagem real.
- Todo passo fica registrado no histórico (quem, quando, o quê).
- Login com senha guardada com hash (PBKDF2). Depois de 5 senhas erradas, o e-mail fica bloqueado por 15 minutos.
- Fotos e PDFs: o tipo é conferido pelo conteúdo do arquivo (não pelo nome), até 10 MB. Só quem participa da ordem consegue abrir.
- CNPJ (dígitos verificadores) e placa (antiga e Mercosul) são validados de verdade.
- CTR, MTR e CDF têm formato **provisório**, configurável no `.env` (`PADRAO_CTR` etc.). Trocar quando o formato oficial for confirmado.
- Destinos separados por tipo: ATT (Área de Transbordo e Triagem), usina de reciclagem e aterro de inertes.

## Ainda não é seguro para ir ao ar

- Falta: HTTPS, backups automáticos, "esqueci minha senha", termos de uso e LGPD.
- O banco é recriado sozinho quando a estrutura muda (apaga os dados de teste). Antes de ir para o ar, trocar por migrações com Alembic.
- As regras de documentos são simplificadas para o TCC. Conferir com a Prefeitura e a CETESB.

## Próximos passos

1. Confirmar o formato oficial do CTR de Jundiaí e do MTR do SIGOR e ajustar os padrões.
2. Banco de dados no Docker (PostgreSQL) como padrão e migrações com Alembic.
3. App do motorista instalável no celular, usando o mesmo servidor.
4. MTR no ambiente de testes da CETESB, quando houver acesso.
