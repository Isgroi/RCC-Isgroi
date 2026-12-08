# SIGOR-MTR, CDF e integração web service para RCC no Estado de São Paulo (situação em nov/2026)

> Notas de pesquisa para quem desenvolve um SaaS de caçambas/RCC. Data da pesquisa: 10/11/2026. Fonte principal: manual CETESB "Sistema SIGOR – Módulo MTR, Manual de Ajuda ao Usuário", vr. 1, 30/03/2026 ("ADAPTADO"), que é a versão vigente. O manual anterior (v1.01, 31/07/2024) **está desatualizado** e só serve para comparar.
> Os sites cetesb.sp.gov.br/sigor-mtr/ e mtr.cetesb.sp.gov.br (páginas HTML) não puderam ser abertos pela ferramenta. Os PDFs hospedados em mtr.cetesb.sp.gov.br/assets/pdf/ foram lidos.

## 1. Base legal e relação SIGOR-MTR x MTR federal (SINIR)

### Takeaway
No Estado de SP, quem é obrigado a usar MTR emite pelo **SIGOR-MTR da CETESB**, e não pelo MTR do SINIR. A base é a Resolução SIMA nº 27/2021 (com a Portaria MMA nº 280/2020 no plano federal). O SIGOR-MTR repassa os dados ao SINIR de forma automática. No município de São Paulo, quem a lei municipal obriga continua usando o CTR-E/SP Regula.

### Cited Findings
- **Federal:** a Portaria MMA nº 280, de 29/06/2020, art. 2º, diz que "A utilização do MTR é obrigatória em todo o território nacional" para os geradores sujeitos a Plano de Gerenciamento de Resíduos Sólidos (PGRS). O uso obrigatório começou em 1º/01/2021 (art. 19), após fase experimental até 31/12/2020 (art. 18) — [Normas Brasil – Portaria MMA 280/2020](https://www.normasbrasil.com.br/norma/portaria-280-2020_397699.html)
- Portaria 280/2020, art. 4º: os estados com sistema próprio devem compartilhar os dados para consolidação no MTR nacional, em "até 90 dias" (compatibilização) e "120 dias" (integração) contados da publicação. O art. 2º, §1º manda os órgãos com sistema compatível "proceder a integração com o SINIR" — [Normas Brasil](https://www.normasbrasil.com.br/norma/portaria-280-2020_397699.html)
- Portaria 280/2020, art. 14: "É de responsabilidade do destinador a emissão do Certificado de Destinação Final (CDF)". O destinador deve receber a carga e dar baixa no MTR em até 10 dias do recebimento. O §6º proíbe transportador e armazenador temporário de emitir o CDF — [Normas Brasil](https://www.normasbrasil.com.br/norma/portaria-280-2020_397699.html)
- **Estadual:** a Resolução SIMA nº 27, de 22/03/2021, art. 1º, institui o MTR do SIGOR no Estado de SP. O art. 1º, VII manda disponibilizar as informações ao Sinir. O art. 1º, III e VI preveem integração com o Cadri e relatórios para o Sistema Declaratório e o Inventário Estadual — [Felsberg – íntegra da Res. SIMA 27/2021](https://www.felsberg.com.br/wp-content/uploads/2021/03/felsberg_resolucao-sima-27-de-22-03-2021-_-institui-o-manifesto-de-transporte-de-residuos-mtr-do-sigor-_-estado-de-sao-paulo.pdf)
- Res. SIMA 27/2021, art. 2º, I a III: os usuários são (I) geradores "sujeitos à elaboração de Plano de Gerenciamento de Resíduos Sólidos", (II) transportadores e (III) responsáveis pelas áreas de destinação. Pelo parágrafo único, geradores de outros estados que destinam resíduos a SP também usam o MTR estadual ou um sistema municipal integrado ao estadual. O art. 6º, parágrafo único exige aceite do Termo de Uso. O art. 5º diz que usar o sistema não dispensa as demais normas — [Felsberg](https://www.felsberg.com.br/wp-content/uploads/2021/03/felsberg_resolucao-sima-27-de-22-03-2021-_-institui-o-manifesto-de-transporte-de-residuos-mtr-do-sigor-_-estado-de-sao-paulo.pdf)
- O SIGOR foi instituído pelo Decreto Estadual nº 60.520/2014 (citado como base, não lido na íntegra) — [Seven Resíduos (blog comercial)](https://sevenresiduos.com.br/?p=14906)
- **Fiscalização:** a Decisão de Diretoria CETESB nº 024/2022/P, de 15/03/2022, fixa o procedimento de fiscalização do SIGOR MTR. Segundo seu Anexo, o uso passou a ser obrigatório em SP em 04/01/2021. As condicionantes de licença da CETESB exigem registrar a movimentação no SIGOR MTR "ou em sistema municipal integrado" ao estadual, nos termos da Res. SIMA 27/2021. A DD cita também o Decreto Estadual nº 8.468/1976, o Decreto Federal nº 6.514/2008 e o Decreto Estadual nº 54.645/2009 (DMR/declaração anual) — [CETESB – DD 024/2022/P](https://cetesb.sp.gov.br/wp-content/uploads/2022/04/DD-024-2022-P-SIGOR-MTR-Ac%CC%A7o%CC%83es-de-fiscalizac%CC%A7a%CC%83o.pdf)
- Penalidades da DD 024/2022/P:
  - Não usar o SIGOR MTR ou não entregar DMR: advertência, depois multa de 150 UFESP.
  - DMR inconsistente não corrigida: R$ 5.000.
  - MTR recebido sem CDF: advertência, depois 150 UFESP.
  - Resíduo enviado a local não licenciado: R$ 30.000 (perigoso) ou R$ 15.000 (não perigoso).
  - Envio sem CADRI: advertência, depois 650 UFESP.
  - Fonte: [CETESB – DD 024/2022/P](https://cetesb.sp.gov.br/wp-content/uploads/2022/04/DD-024-2022-P-SIGOR-MTR-Ac%CC%A7o%CC%83es-de-fiscalizac%CC%A7a%CC%83o.pdf)
- **SIGOR x SINIR:**
  - Manual 2024 (desatualizado): "O SIGOR MTR é idêntico ao Sistema MTR do SINIR" — [Manual SIGOR v1.01 (2024)](https://mtr.cetesb.sp.gov.br/assets/pdf/Manual_SIGOR.pdf)
  - Manual 2026 (vigente): "O SIGOR MTR é similar ao Sistema MTR do SINIR". A integração com o SINIR "é feita automaticamente, e não depende de ações dos usuários" e serve "apenas para fins de consolidação de informações pelo MMA" — [Manual MTR CETESB 30/03/2026](https://mtr.cetesb.sp.gov.br/assets/pdf/Manual_MTR_CETESB_20260330.pdf)
  - Como SP tem sistema próprio, os geradores paulistas não podem usar o MTR do SINIR — [Econet Editora](https://blog.econeteditora.com.br/manifesto-de-transporte-de-residuos-mtr-obrigatoriedade-e-sistema-de-emissao). O SIGOR é descrito como "ponto de entrada obrigatório" em SP — [Seven Resíduos (blog comercial)](https://sevenresiduos.com.br/?p=14906)
- **Sistemas municipais de RCC (nota de dez/2020, possivelmente desatualizada):**
  - O município de São Paulo usa o CTRe RCC desde 2017 (gestão AMLURB, hoje SP Regula) e seus geradores devem continuar no CTRE.
  - Bertioga, Catanduva, Santos, São José do Rio Preto e Sertãozinho usavam o "SIGOR – Módulo Construção Civil", só para RCC.
  - No resto do estado vale o SIGOR MTR.
  - Fonte: [SEMIL – notícia dez/2020](https://semil.sp.gov.br/?p=96673)
- Manual 2026, seção 2.5: geradores do município de São Paulo obrigados por lei municipal a registrar a movimentação no SP Regula/CTR-E "devem continuar utilizando apenas estes sistemas, salvo situações específicas", como licenciamento ambiental e logística reversa. Quem envia resíduo para outros municípios do estado emite MTR pelo SIGOR MTR — [Manual MTR CETESB 30/03/2026](https://mtr.cetesb.sp.gov.br/assets/pdf/Manual_MTR_CETESB_20260330.pdf)
- Manual 2026, seção 2.2: o MTR on-line é obrigatório apenas para o transporte rodoviário em vias públicas — [Manual MTR CETESB 30/03/2026](https://mtr.cetesb.sp.gov.br/assets/pdf/Manual_MTR_CETESB_20260330.pdf)

### Inferences
- Para o SaaS fora da capital, o sistema a integrar é o SIGOR-MTR (CETESB), não o SINIR. Na capital, o fluxo de RCC passa pelo CTR-E/SP Regula, e o SIGOR só entra em casos específicos (por exemplo, envio para outro município ou exigência de licença).
- O SINIR só recebe a cópia consolidada dos dados. Integrar direto com a API do SINIR não serve para geradores paulistas.

### Gaps
- Não li o texto integral do Decreto 60.520/2014, nem a lista atualizada de municípios que ainda usam o "SIGOR – Módulo Construção Civil" em 2026.
- Não confirmei se a Res. SIMA 27/2021 foi alterada ou substituída por resolução SEMIL (a SIMA virou SEMIL em 2023). Não encontrei resolução SEMIL nova sobre o MTR.
- Mattos Filho publicou uma nota sobre consulta pública federal para aperfeiçoar a regulação do MTR ([link](https://www.mattosfilho.com.br/unico/consulta-publica-mtr/)), mas a página não abriu. Data e conteúdo não verificados.

## 2. RCC (Classes A, B, C, D – CONAMA 307): quando o MTR é obrigatório e quando é dispensado

### Takeaway
Pelo manual CETESB vigente (30/03/2026), o gerador de RCC Classes A, B e C está **dispensado** de emitir MTR no SIGOR, "se não houver exigência estadual ou municipal". Isso não depende de haver CTR municipal: a dispensa é a regra, e a exigência municipal é a exceção. Pelo manual 2024, a Classe D (perigosa) e as **construtoras grandes geradoras** (CONAMA 307/2002) são obrigadas. A dispensa de MTR não dispensa a DMR nem o CADRI.

### Cited Findings
- **Manual 2026, seção 2.5 (dispensas):**
  - Ficam dispensados os "Geradores de resíduos de construção civil classes A, B e C", aplicável apenas "se não houver exigência estadual ou municipal".
  - RCC Classe A de obras viárias é dispensado só quando vai direto para reúso como base ou sub-base de pavimentação.
  - RCC de empreendimentos lineares (rodovias, ferrovias, dutos etc.) é dispensado só quando vai para área de disposição incluída no próprio licenciamento do empreendimento.
  - Fonte: [Manual MTR CETESB 30/03/2026](https://mtr.cetesb.sp.gov.br/assets/pdf/Manual_MTR_CETESB_20260330.pdf)
- **Manual 2026, seção 2.3 (obrigados):** lista "empresas de construção civil grandes geradoras (nos termos da resolução Conama 307/2002 e suas alterações)". Nesta leitura, a lista não citou "construção civil Classe D" (ver Gaps) — [Manual MTR CETESB 30/03/2026](https://mtr.cetesb.sp.gov.br/assets/pdf/Manual_MTR_CETESB_20260330.pdf)
- **Manual 2024 (v1.01, desatualizado):**
  - §1.4, obrigados: "geradores de resíduos de construção civil Classe D;" e "empresas de construção civil grandes geradoras (nos termos da resolução Conama N°307/2002);"
  - §1.6, dispensas: "Resíduos de construção civil – RCC classes A, B e C;"
  - §1.5 condiciona as dispensas a "desde que não haja exigência específica estadual ou municipal".
  - Fonte: [Manual SIGOR v1.01 (31/07/2024)](https://mtr.cetesb.sp.gov.br/assets/pdf/Manual_SIGOR.pdf)
- Manual 2024: a Classe D é tratada como perigosa e exige número ONU, classe de risco, nome de embarque e grupo de embalagem. O RCC é cadastrado por uma "listagem complementar com Resíduos de Construção Civil – RCC, de acordo com a Resolução CONAMA N°307/2002", e os RCC são "os resíduos do capítulo 17 da IN N°13/2012 do IBAMA" — [Manual SIGOR v1.01](https://mtr.cetesb.sp.gov.br/assets/pdf/Manual_SIGOR.pdf); o mesmo critério do cap. 17 aparece no [Manual 2026](https://mtr.cetesb.sp.gov.br/assets/pdf/Manual_MTR_CETESB_20260330.pdf)
- Outras dispensas do manual 2026 relevantes para o setor:
  - coleta municipal de resíduos domiciliares e de limpeza urbana (ou equiparados), feita por prefeituras ou contratadas;
  - veículos não motorizados;
  - movimentação interna.
  - Essas movimentações "não estão dispensadas de constar na DMR".
  - Fonte: [Manual MTR CETESB 30/03/2026](https://mtr.cetesb.sp.gov.br/assets/pdf/Manual_MTR_CETESB_20260330.pdf)
- Manual 2024, §1.9: "Ressaltamos que a dispensa de MTR não significa dispensa de CADRI, e vice-versa." — [Manual SIGOR v1.01](https://mtr.cetesb.sp.gov.br/assets/pdf/Manual_SIGOR.pdf)
- No plano federal, a Portaria 280/2020 define RCC (art. 3º, XV) mas não traz lista de dispensa para RCC — [Normas Brasil](https://www.normasbrasil.com.br/norma/portaria-280-2020_397699.html)

### Inferences
- **Regra prática para o SaaS (SP, fora da capital):**
  - Caçamba com RCC Classe A/B/C de pequeno gerador: em regra sem MTR no SIGOR. Pode valer o controle municipal (CTR, lei municipal de grandes geradores ou de caçambas) e a exigência de licença.
  - Grande gerador (construtora, nos termos da CONAMA 307 e da lei municipal): MTR obrigatório.
  - Qualquer Classe D (tintas, solventes, óleos, amianto etc.): MTR obrigatório com dados de transporte de produto perigoso e, em geral, CADRI.
- O que conta é a existência de "exigência estadual ou municipal", não o fato de haver CTR municipal. Se o município (ou a licença CETESB da obra ou da área de transbordo/triagem) exigir MTR, a dispensa cai.
- O produto deve suportar duas trilhas: CTR municipal para caçamba comum e SIGOR-MTR para grandes geradores e Classe D.
- Como o mesmo resíduo dispensado ainda entra na DMR do destinador/transportador licenciado, o SaaS deve registrar todas as movimentações, inclusive as sem MTR.

### Gaps
- No manual 2026, a leitura da seção 2.3 não confirmou a menção a "geradores de RCC Classe D". Isso pode ser limitação da extração, não mudança de regra. É preciso conferir no PDF original. Como Classe D é resíduo perigoso, é muito provável que continue obrigatória.
- Não encontrei norma CETESB específica (DD própria) que trate de RCC com CTR municipal. A dispensa está só no manual, não numa DD ou resolução encontrada.
- O critério de "grande gerador" depende de cada município (por exemplo, volume em m³ por dia ou por obra). Não pesquisado aqui.

## 3. CDF (Certificado de Destinação Final)

### Takeaway
Quem emite o CDF é o **destinador**, no SIGOR-MTR (menu "CDF"), depois de dar baixa (recebimento) nos MTRs. O CDF certifica a tecnologia de tratamento ou disposição aplicada e vai para o gerador, que o consulta no sistema. O SIGOR também aceita CDF para resíduo recebido sem MTR ou com MTR de outro sistema. Se após 180 dias do recebimento ainda não houver CDF, a CETESB autua.

### Cited Findings
- Portaria 280/2020, art. 3º, II: o CDF é "emitido pelo Destinador e de sua exclusiva responsabilidade", e atesta a tecnologia de tratamento ou destinação final. O art. 14, §6º proíbe transportador e armazenador temporário de emiti-lo — [Normas Brasil](https://www.normasbrasil.com.br/norma/portaria-280-2020_397699.html)
- Manual 2024:
  - O destinador gera o CDF pelo menu "CDF" para resíduos recebidos com MTR do SIGOR, com MTR de outro sistema ou sem MTR, e para acidentes sem MTR. O gerador visualiza os CDFs recebidos. MTRs de importação ou exportação não geram CDF.
  - "O CDF deverá ser, obrigatoriamente, emitido no Sistema MTR vigente no Estado do gerador".
  - O manual não fixa periodicidade.
  - Fonte: [Manual SIGOR v1.01](https://mtr.cetesb.sp.gov.br/assets/pdf/Manual_SIGOR.pdf)
- Manual 2026, §1.9:
  - O relatório de recebimento "não substitui o CERTIFICADO DE DESTINAÇÃO FINAL – CDF", "documento legal que os Destinadores devem emitir e enviar aos Geradores".
  - O destinador pode ajustar os dados de recebimento uma vez, "antes ou mesmo após a emissão da Certificação (CDF)".
  - O destinador deve confirmar o recebimento "no prazo mais curto possível". O MTR vale 90 dias e depois "serão automaticamente cancelados".
  - Fonte: [Manual MTR CETESB 30/03/2026](https://mtr.cetesb.sp.gov.br/assets/pdf/Manual_MTR_CETESB_20260330.pdf)
- DD 024/2022/P, Situação 3.2: se após 180 dias o MTR recebido ainda não tem CDF, a CETESB notifica o destinador, que tem 30 dias para justificar e/ou emitir. Se não cumprir: advertência e depois multa de 150 UFESP. Na Situação 3.1, MTR não encerrado pelo destinador é cancelado automaticamente em 90 dias e o gerador tem 30 dias para justificar — [CETESB – DD 024/2022/P](https://cetesb.sp.gov.br/wp-content/uploads/2022/04/DD-024-2022-P-SIGOR-MTR-Ac%CC%A7o%CC%83es-de-fiscalizac%CC%A7a%CC%83o.pdf)
- No web service da mesma família de sistemas (INEA-RJ), a operação `/emiteCDF` "emite CDF para um período", e só funciona se o CNPJ autenticado for de destinador — [Manual webservice INEA (2026)](https://www.inea.rj.gov.br/wp-content/uploads/2026/03/Manual-webservice-INEA-vers%C3%A3o-atualizada_Vfinal-1.pdf)
- Blog comercial: CDF emitido fora do SIGOR não é reconhecido desde jan/2021. Não verificado em fonte primária — [Seven Resíduos](https://sevenresiduos.com.br/?p=14906)

### Inferences
- O CDF é emitido por período e cobre vários MTRs recebidos de um mesmo gerador. Isso aparece no modelo do web service INEA/SINIR; o manual CETESB 2026 não expôs o texto da seção 3. O destinador escolhe a periodicidade (mensal é o mais comum), mas precisa emitir antes de 180 dias do recebimento para não ser autuado.
- Para o SaaS: o aterro de RCC ou a ATT (destinador) deve dar baixa no MTR em até 10 dias (Portaria 280, art. 14) e dentro da validade de 90 dias. O CDF deve sair em menos de 180 dias. Vale implementar alertas para esses prazos.

### Gaps
- A seção 3 do manual CETESB 2026 (Gerando CDF, subitens 3.1–3.3, com período, responsável técnico e regras de múltiplos MTRs) não apareceu no texto extraído. É preciso abrir o PDF diretamente.

## 4. DMR (Declaração de Movimentação de Resíduos) e atores de RCC

### Takeaway
A DMR é **trimestral** e obrigatória para geradores, transportadores e destinadores do Estado de SP sujeitos ao licenciamento CETESB. Ela é pré-preenchida com os MTRs e inclui as movimentações dispensadas de MTR. A DMR substitui a declaração anual do Decreto 54.645/2009. Armazenadores temporários e usuários de fora de SP não entregam DMR.

### Cited Findings
- Manual 2026:
  - A DMR "deverá ser emitido trimestralmente pelos Geradores, pelos Transportadores e pelos Destinadores". Não se aplica a armazenadores temporários nem a usuários fora de SP.
  - Prazos: 30/04 (1º trimestre), 31/07 (2º), 31/10 (3º) e 31/01 do ano seguinte (4º).
  - As movimentações dispensadas de MTR "não estão dispensadas de constar na DMR".
  - Fonte: [Manual MTR CETESB 30/03/2026](https://mtr.cetesb.sp.gov.br/assets/pdf/Manual_MTR_CETESB_20260330.pdf)
- DD 024/2022/P:
  - As empresas sujeitas a licenciamento CETESB entregam quatro DMRs trimestrais, que substituem a declaração anual (Decreto Estadual nº 54.645/2009, arts. 19, 21 e 22).
  - Inconsistências devem ser corrigidas em 30 dias, sob pena de multa de R$ 5.000. A correção é feita reabrindo a DMR pelo "fale conosco" do SIGOR MTR.
  - Fonte: [CETESB – DD 024/2022/P](https://cetesb.sp.gov.br/wp-content/uploads/2022/04/DD-024-2022-P-SIGOR-MTR-Ac%CC%A7o%CC%83es-de-fiscalizac%CC%A7a%CC%83o.pdf)
- Manual 2024: a DMR é gerada conforme o perfil do usuário, a partir dos MTRs emitidos e recebidos, e pode incluir movimentações sem MTR — [Manual SIGOR v1.01](https://mtr.cetesb.sp.gov.br/assets/pdf/Manual_SIGOR.pdf)
- No plano federal, a DMR é definida na Portaria 280/2020, art. 3º, III, e pode ser acessada pelo órgão ambiental no SINIR (art. 15). O art. 20 prevê relatório complementar anual até 31/03 — [Normas Brasil](https://www.normasbrasil.com.br/norma/portaria-280-2020_397699.html)

### Inferences
- Para RCC, quem tem licença CETESB entra na DMR: aterros de inertes/RCC, ATTs, usinas de reciclagem de RCC e transportadores licenciados. Isso vale mesmo quando o RCC Classe A/B/C veio sem MTR, porque as entradas sem MTR também são declaradas.
- Um SaaS que registre todas as entradas e saídas por caçamba (com classe CONAMA 307, código IBAMA do cap. 17 e massa em kg ou t) pode gerar a DMR trimestral de forma quase automática. É um diferencial claro.
- Pequeno gerador dispensado e sem licença CETESB provavelmente não entrega DMR. Isso é inferência, não confirmada.

### Gaps
- Não ficou claro se o transportador de caçamba sem licença CETESB (só cadastro municipal) é obrigado à DMR. O manual fala em "Transportadores" de forma genérica.

## 5. Web service / API do SIGOR-MTR

### Takeaway
A CETESB anuncia "Web Services" para integrar o SIGOR-MTR a sistemas das empresas, mas **não encontrei publicado o manual de integração específico da CETESB**. O SIGOR-MTR deriva do mesmo código do MTR SINIR/FEAM-MG/INEA-RJ/IEMA-ES/IMA-SC, cujos manuais são públicos. A API da família é REST/JSON com POST, autenticada por CPF do usuário + senha + CNPJ/CPF da unidade + código da unidade (alguns estados usam token), e tem ambiente de homologação. É muito provável que a API da CETESB siga esse padrão, mas isso precisa ser confirmado com a CETESB.

### Cited Findings
- Manual 2026 (introdução): o sistema oferece "“Web Services” para integração com sistemas das empresas", sem detalhes técnicos — [Manual MTR CETESB 30/03/2026](https://mtr.cetesb.sp.gov.br/assets/pdf/Manual_MTR_CETESB_20260330.pdf); o mesmo texto está no [Manual SIGOR v1.01](https://mtr.cetesb.sp.gov.br/assets/pdf/Manual_SIGOR.pdf)
- **Acesso (manual 2026, seção 6):**
  - O login usa e-mail + senha do usuário, depois CNPJ ou CPF do empreendimento, depois a unidade escolhida numa lista, depois reCAPTCHA ("Eu não sou robô").
  - Não há menção a gov.br nem a token.
  - A seção 5 cita "após 14/07/2025" ao tratar de credenciais compartilhadas ("pergunte aos outros usuários se eles conseguiram entrar no sistema após 14/07/2025"). Isso sugere uma mudança no controle de acesso nessa data, que o manual não explica.
  - Fonte: [Manual MTR CETESB 30/03/2026](https://mtr.cetesb.sp.gov.br/assets/pdf/Manual_MTR_CETESB_20260330.pdf)
- Manual 2024: o acesso usa o controle de acesso corporativo CETESB (e-mail/senha) mais CNPJ/CPF e código da unidade. Seis tentativas erradas bloqueiam o acesso até o dia seguinte — [Manual SIGOR v1.01](https://mtr.cetesb.sp.gov.br/assets/pdf/Manual_SIGOR.pdf)
- Um blog comercial cita um "Manual de Integração Web Service do SIGOR-MTR" como base do fluxo SIGOR para SINIR, mas não dá link nem detalhes — [Seven Resíduos](https://sevenresiduos.com.br/?p=14906)
- **Referência da mesma família: Manual webservice INEA-RJ (publicado em mar/2026):**
  - Homologação: `https://mtr-hml.inea.rj.gov.br/api`. Produção: `https://mtr.inea.rj.gov.br/api`.
  - Tudo em POST com `Content-Type: application/json`.
  - Autenticação a cada chamada, sem endpoint de token: `login` (CPF do usuário), `senha`, `cnp` (CNPJ/CPF da unidade), `unidade`/`codUnidade`.
  - Endpoints de listas: `/retornaListaClasse`, `/retornaListaUnidade`, `/retornaListaTecnologia`, `/retornaListaEstadoFisico`, `/retornaListaResiduo`, `/retornaListaAcondicionamento`.
  - Endpoints de manifesto e CDF: `/salvarManifestoLote` (gerar MTR em lote), `/buscaPdfManifestoPorCodigoBarras`, `/buscaPdfCdf`, `/emiteCDF` (CDF por período, só destinador), `/receberManifestoLote` (destinador), `/alteraRecebimento`, `/aceiteAlteracaoRecebimento` (só gerador), `/cancelarManifesto` (só gerador), `/retornaManifesto` (consulta por código de barras), `/salvarManifestoComplementar`.
  - Datas em `YYYYMMDD`. Retornos `retornoCodigo`/`retorno` (0 = sucesso, 900 = usuário/senha inválido, 999 = erro genérico).
  - Código de barras: número do MTR (10 dígitos) + códigos das unidades do gerador, do transportador e do destinador (8 dígitos cada).
  - Uma mensagem de erro cita "MTR FEAM", o que confirma o código comum.
  - Fonte: [Manual webservice INEA (2026)](https://www.inea.rj.gov.br/wp-content/uploads/2026/03/Manual-webservice-INEA-vers%C3%A3o-atualizada_Vfinal-1.pdf)
- O IEMA-ES (manual de maio/2025) publica uma documentação por operação, que inclui `GetToken`, Salvar Lote Manifesto, Recebe Manifesto Lote, Cancela Manifesto, Download PDF Manifesto, Emitir CDF, Download CDF e Retorna Lista de CDFs por data. Isso mostra variantes com token na mesma família — [IEMA – GetToken](https://iema.es.gov.br/Media/iema/MTR-ES/GetToken.pdf); [IEMA – Manual webservice maio/2025](https://iema.es.gov.br/Media/iema/MTR-ES/Manual%20webservice%20IEMA%20maio25.pdf); [IEMA – Emitir CDF](https://iema.es.gov.br/Media/iema/MTR-ES/Emitir_CDF.pdf)
- O IMA-SC também publica operações equivalentes ("gera manifesto em lote", "consulta manifesto", "recebimento manifesto", "salva manifesto complementar") — [IMA-SC downloads MTR](https://ima.sc.gov.br/index.php/downloads/qualidade-ambiental/residuos-solidos/mtr-1/3333-gera-manifesto-em-lote)
- Manual 2026: o sistema só aceita quantidade mínima de "0,1000 kg por resíduo". Os modelos (templates) servem "para emitir MTRs de conteúdo repetitivo". Se houver armazenador temporário, só cabe 1 resíduo por MTR — [Manual MTR CETESB 30/03/2026](https://mtr.cetesb.sp.gov.br/assets/pdf/Manual_MTR_CETESB_20260330.pdf)

### Inferences
- **Quem pode usar:** pela lógica da família, a API age em nome de um usuário cadastrado de uma unidade (gerador, transportador ou destinador). O SaaS precisaria guardar credenciais de cada cliente (CPF/e-mail + senha + CNPJ + código da unidade), com cuidado de segurança e LGPD. Na família INEA não existe credencial de "integrador" separada.
- O login web da CETESB passou a ter reCAPTCHA e, aparentemente, mudanças de credencial em 14/07/2025. É provável que a API da CETESB use um mecanismo próprio (token ou credencial de integração), diferente do login web. Isso precisa ser confirmado.
- **Passo prático:** pedir à CETESB (canal "Fale Conosco" do SIGOR MTR) o manual de integração web service e o acesso a homologação. Enquanto isso, projetar o adaptador com base no contrato INEA/SINIR (`salvarManifestoLote`, `receberManifestoLote`, `emiteCDF`, `buscaPdf*`, `cancelarManifesto`, `retornaManifesto`).

### Gaps
- Não encontrei o manual de integração web service da CETESB, nem URL de produção/homologação, nem regras de autenticação ou de token específicas do SIGOR-MTR. As páginas cetesb.sp.gov.br/sigor-mtr/ e mtr.cetesb.sp.gov.br não puderam ser abertas.
- Não encontrei lista oficial de softwares de terceiros integrados ao SIGOR-MTR. Prestadores como Seven Resíduos e Estre ([guia rápido Estre](https://estre.com.br/wp-content/uploads/2020/12/SIGOR-Mo%CC%81dulo-MTR-Guia-ra%CC%81pido.pdf)) publicam guias de uso, mas sem confirmação de integração via API.

## 6. Mudanças recentes (2025–2026)

### Takeaway
A principal novidade documentada é o **novo Manual do SIGOR MTR, vr. 1 de 30/03/2026** (que substitui o v1.01 de 31/07/2024). Ele traz a dispensa expressa de RCC A/B/C, a regra SP Regula/CTR-E, DMR trimestral com prazos e reCAPTCHA no login. Há ainda o indício de mudança de credenciais em 14/07/2025 e uma atualização dos critérios de penalidades da CETESB em mar/2026.

### Cited Findings
- Manual "Sistema SIGOR – Módulo MTR, Manual de Ajuda ao Usuário", rodapé "vr. 1 30/03/2026 - ADAPTADO". Ele tem seção "Histórico de Revisões", que não apareceu no texto extraído — [Manual MTR CETESB 30/03/2026](https://mtr.cetesb.sp.gov.br/assets/pdf/Manual_MTR_CETESB_20260330.pdf)
- Diferenças observadas em relação ao manual 2024:
  - A frase "idêntico ao SINIR" virou "similar ao SINIR", e a integração passou a ser descrita como "apenas para fins de consolidação".
  - A dispensa de RCC passou a ter a ressalva "se não houver exigência estadual ou municipal" e regras para reúso de Classe A em pavimentação e para empreendimentos lineares.
  - Fontes: [Manual 2026](https://mtr.cetesb.sp.gov.br/assets/pdf/Manual_MTR_CETESB_20260330.pdf) vs [Manual 2024](https://mtr.cetesb.sp.gov.br/assets/pdf/Manual_SIGOR.pdf)
- Em mar/2026, a CETESB atualizou os critérios de penalidades ambientais em SP (alerta Mayer Brown, 31/03/2026; não li os detalhes nem o impacto específico no MTR) — [Mayer Brown](https://www.mayerbrown.com/pt/insights/publications/2026/03/cetesb-updates-criteria-for-environmental-penalties-in-sao-paulo); [Trench Rossi Watanabe](https://www.trenchrossi.com/en/legal-alerts/cetesb-updates-criteria-for-assessing-environmental-fines/)
- No plano federal, o SINIR publicou o Comunicado 006/2024 DGR (26/12/2024, reeditado em jul/2026 com o título "Defeso"). Conteúdo não lido — [SINIR – Comunicado 006/2024](https://portal-api.sinir.gov.br/wp-content/uploads/2026/07/COMUNICADO-006_2024_DGR-26.12.2024-Defeso.pdf)

### Inferences
- A fiscalização segue o roteiro da DD 024/2022/P, cruzando MTR, CDF e DMR. As novas regras de dosimetria de multas (2026) podem ter mudado os valores. Recalcular antes de citar valores ao cliente.

### Gaps
- Não encontrei Decisão de Diretoria nova (2025–2026) específica sobre o SIGOR-MTR, nem resolução SEMIL que altere a Res. SIMA 27/2021.
- O conteúdo da nova regra de penalidades CETESB de 2026 (número da DD) não foi verificado.
- Não verifiquei o que mudou em 14/07/2025 no acesso.
