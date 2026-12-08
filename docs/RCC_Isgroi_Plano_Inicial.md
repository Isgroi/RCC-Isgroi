# RCC Isgroi — Plano inicial do software

**Versão do planejamento:** 0.1  
**Data de registro:** 07/11/2026  
**Objetivo:** criar uma plataforma comercial para rastreabilidade de resíduos da construção civil em São Paulo, atendendo construtoras, empresas de caçambas/transportadoras e unidades de destinação.

## 1. Ideia central

O RCC Isgroi será uma plataforma web multiempresa que acompanha a caçamba e o resíduo desde a solicitação pela obra até o transporte, recebimento e comprovação de destinação. Cada caçamba possui identidade própria e pode ter inúmeras movimentações, cada uma com registros, fotos, quantidades, responsáveis e documentos específicos.

### Perfis
- **Construtora/gerador:** cadastro de obras, solicitação de caçambas, acompanhamento, documentação e relatórios.
- **Transportadora/empresa de caçambas:** frota, motoristas, caçambas, entregas, retiradas, rotas, comprovantes e produtividade.
- **Destinador:** conferência de cargas, recebimento, divergências e comprovantes de destinação.
- **Administrador da plataforma:** gestão de clientes, acessos e assinaturas.

## 2. Fluxo operacional

1. Construtora cadastra obra e solicita uma caçamba, informando resíduo e capacidade.
2. Transportadora aceita pedido e designa caçamba, veículo e motorista.
3. Motor documental verifica requisitos conforme origem, destino, classe do resíduo e regras vigentes.
4. Motorista entrega e instala a caçamba, registrando data, localização e foto.
5. Na retirada, são registrados transporte, veículo, horário, tipo e quantidade de resíduos, e destino.
6. Unidade de destinação registra recebimento e eventual divergência de quantidades/classificação.
7. Documentos e comprovantes são vinculados à movimentação; a operação só é considerada totalmente comprovada quando houver as confirmações aplicáveis.

**Importante:** instalação, retirada, recebimento e destinação final são eventos distintos. A caçamba não é a mesma entidade que uma viagem/movimentação.

## 3. Documentos oficiais em São Paulo

O produto deve distinguir **CTR/CTR-E**, **MTR** e **CDF**. Não deve emitir automaticamente um MTR para toda caçamba.

- **CTR-E:** controle de transporte de resíduos sujeito a regras municipais, em especial da cidade de São Paulo.
- **SIGOR-MTR:** sistema estadual da CETESB para os casos em que o MTR estadual é exigível.
- **CDF:** certificado de destinação final, quando aplicável e emitido pelo responsável autorizado.

As regras variam por município de geração, município/estado de destino, classe de resíduo, enquadramento legal e regulamentação vigente. Há situações de dispensa para RCC classes A, B e C, mas exceções e obrigações municipais precisam ser avaliadas. Resíduos Classe D demandam análise específica.

### Motor documental (`document_rules`)
Recebe: local de origem, local de destino, código e classe do resíduo, gerador, transportador, destinador, licenças e data da movimentação. Retorna: documentos exigíveis, justificativa e versão da regra utilizada.

### Integração oficial
- Integrar ao **SIGOR-MTR** por API/Web Service após confirmação dos requisitos atuais, credenciais, autorização e homologação. Funcionalidades documentadas incluem geração, consulta, download e operações relacionadas a MTR/CDF, sujeitas a perfil e permissão.
- **Não pressupor API pública do CTR-E municipal.** Até confirmar integração autorizada, orientar emissão no portal oficial e permitir registro/upload do comprovante.
- Registrar solicitações e respostas da API, números oficiais, status, falhas e trilha de auditoria. Evitar duplicidade de emissão.
- Cada ato oficial deve ocorrer com o perfil, consentimento e responsabilidade exigidos pelo respectivo sistema.

### Fontes de consulta inicial
- Manual CETESB SIGOR-MTR, março/2026: https://mtr.cetesb.sp.gov.br/assets/pdf/Manual_MTR_CETESB_20260330.pdf
- Manual de integração Web Service SIGOR-MTR: https://cetesb.sp.gov.br/sigor-mtr/wp-content/uploads/sites/38/2021/03/SIGOR-MTR-Manual-de-Integracao-Web-Service.pdf
- Prefeitura de São Paulo — CTR Eletrônico: https://www.prefeitura.sp.gov.br/cidade/secretarias/spregula/residuos_solidos/index.php?p=232825

**Atenção:** links e regras acima são referências de planejamento; conferir versões oficiais atualizadas antes de implementar e comercializar.

## 4. Arquitetura proposta

**Modelo:** monólito modular, multiempresa (SaaS).

| Camada | Tecnologia | Finalidade |
|---|---|---|
| Interface | React + TypeScript | Painéis web e dispositivos móveis |
| API | Python + FastAPI | Regras de negócio e endpoints |
| Banco | PostgreSQL | Dados estruturados e histórico |
| Persistência | SQLAlchemy + Alembic | ORM e migrações |
| Arquivos | Armazenamento de objetos | PDFs, fotos e evidências |
| Testes | Pytest | Regras, APIs e integrações |
| Desenvolvimento | Docker Compose + Git | Ambientes reproduzíveis e versionamento |

Implementar autenticação segura, controle de acesso por perfil (RBAC), separação lógica entre empresas, backups, logs, HTTPS em produção e práticas de LGPD.

## 5. Modelo inicial de dados

Tabelas principais:
- `empresas`: cadastro, CNPJ, tipo e status.
- `usuarios`, `papeis`, `permissoes`, `usuario_empresa`: credenciais e acesso.
- `obras`: vínculo com gerador e localização.
- `cacambas`: identificação, capacidade e proprietário.
- `veiculos` e `motoristas`: recursos da transportadora.
- `residuos`: códigos, descrições, classes e unidades.
- `solicitacoes`: pedido de entrega/retirada.
- `movimentacoes`: viagem, origem, destino, envolvidos, data, status.
- `movimentacao_residuos`: composição da carga e quantidades.
- `documentos`: CTR, MTR, CDF, número, emissor, status e arquivo.
- `evidencias`: fotos, assinatura, localização e metadados.
- `eventos_auditoria`: autor, evento, data e alterações.
- `licencas`, `integracoes`, `regras_documentais`: suporte à conformidade.

Manter **volume** (m³) e **massa** (kg/t) em campos separados. Não converter automaticamente sem pesagem ou densidade fundamentada.

## 6. Estrutura de repositório

```text
rcc-isgroi/
  backend/
    app/
      main.py
      core/
      models/
      schemas/
      api/
      services/
        document_rules/
        movements/
        integrations/
      security/
      database/
    tests/
    alembic/
  frontend/
    src/
      pages/
      components/
      services/
      auth/
  docs/
    arquitetura/
    regras_ambientais/
    integracoes/
  docker-compose.yml
  .env.example
  README.md
```

Endpoints iniciais: `POST /solicitacoes`, `POST /movimentacoes`, `GET /cacambas`, `POST /documentos/avaliar`, `GET /obras/{id}/relatorio`.

## 7. Roadmap

- **v0.1 — Fundação:** PostgreSQL, autenticação, empresas, usuários, obras e resíduos; isolamento entre clientes.
- **v0.2 — Operação:** caçambas, veículos, motoristas, pedidos, entregas, retiradas e recebimentos.
- **v0.3 — Documentação:** regras por jurisdição, relatórios, uploads de CTR-E/MTR/CDF e alertas de pendência.
- **v0.4 — Integração:** homologação SIGOR-MTR, consulta/emissão quando autorizada, download, tratamento de erros e auditoria.
- **v1.0 — Produto comercial:** assinaturas, QR Codes, painéis gerenciais, produção e suporte.

## 8. Primeiro caso de teste ponta a ponta

**Construtora A -> Obra 001 -> Transportadora B -> Caçamba CAC-001 -> Destinador C**.

Critérios de aceite:
1. A construtora solicita a caçamba.
2. A transportadora aceita e executa a entrega e retirada.
3. Todas as movimentações são preservadas em histórico.
4. O destinador confirma recebimento.
5. Documentos e evidências são vinculados à viagem.
6. Nenhum cliente acessa dados privados de outro sem autorização.

## 9. Estratégia comercial

O valor vendido será **gestão, rastreabilidade, redução do trabalho administrativo, controle de pendências e relatórios**, e não o simples ato de gerar documentos oficiais gratuitos. Validar com pelo menos uma construtora e uma empresa de caçambas antes da oferta comercial.

## 10. Próximo passo sugerido

Começar pelo backend FastAPI e pelo esquema PostgreSQL em ambiente de desenvolvimento, com testes e Git desde o início. Implementar uma movimentação ponta a ponta antes da automação oficial.
