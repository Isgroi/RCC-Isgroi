# RCC Isgroi: contexto para simulação de mercado em Jundiaí (SP)

## O produto

RCC Isgroi é um sistema web (com app para o motorista) que acompanha cada caçamba de entulho da obra até o destino final. Ele liga três tipos de empresa na mesma viagem:

- **Locadora de caçambas (transportadora):** recebe o pedido da obra, escolhe a caçamba e o motorista, registra entrega e retirada com foto, GPS e horário, e anexa o CTR (Controle de Transporte de Resíduos) emitido no sistema da Prefeitura de Jundiaí.
- **Construtora (gerador do resíduo):** pede caçamba pelo sistema, acompanha onde cada caçamba está, recebe o relatório de resíduos da obra pronto e gera o MTR (Manifesto de Transporte de Resíduos) quando ele é exigido.
- **Destino (ATT – Área de Transbordo e Triagem, usina de reciclagem ou aterro de inertes):** confirma o recebimento, registra o peso da balança, aponta divergência quando o entulho não bate com o declarado e emite o CDF (Certificado de Destinação Final).
- **Motorista:** usa o celular para tirar foto e confirmar instalação e retirada, mesmo sem sinal.

O sistema não emite documento oficial no lugar das empresas. Ele organiza os números e arquivos (CTR, MTR, CDF), avisa o que está faltando e monta o relatório por obra.

## Regras que importam para o mercado

- Em Jundiaí o transporte de entulho em caçamba usa CTR municipal, emitido pela transportadora no sistema da Prefeitura. Há fiscalização e multa para caçamba sem CTR válido.
- No estado de São Paulo, o MTR é feito no SIGOR-MTR da CETESB. Para entulho comum (classes A, B e C) ele normalmente é dispensado, mas construtoras grandes geradoras e resíduos perigosos (classe D) precisam.
- O destinador licenciado declara as entradas na DMR trimestral e emite o CDF quando há MTR.
- Construtoras com obra licenciada precisam apresentar o Plano de Gerenciamento de Resíduos da Construção (PGRCC).

## Concorrência

- Já existem pelo menos seis sistemas para locadoras de caçambas no Brasil, com planos públicos entre R$ 89 e R$ 599 por mês. Todos são feitos para uma locadora só (controle de caçambas, rotas, cobrança, app do motorista).
- Nenhum produto privado encontrado em São Paulo liga construtora, locadora e destino no mesmo registro, com relatório por obra.
- Consultorias ambientais fazem o PGRCC das construtoras como serviço.
- Empresas de software de MTR para indústria (como Ambipar e meuResíduo) já integram com a CETESB e poderiam entrar no setor de entulho.

## Situação de hoje nas empresas (hipóteses a testar)

- Muitas locadoras pequenas controlam caçambas em planilha, caderno e WhatsApp.
- Motoristas nem sempre registram foto da caçamba no lugar; reclamações de vizinhos e multas por caçamba na calçada são comuns.
- Construtoras juntam CTRs e comprovantes no fim da obra, com documentos faltando.
- Destinos recebem carga com classificação errada (por exemplo, gesso misturado em entulho classe A).

## Hipóteses de preço

- Locadora: assinatura mensal por tamanho de frota, de R$ 150 a R$ 500 por mês.
- Construtora: valor por obra ativa, pelo relatório e pelos documentos.
- Destino: gratuito, porque sem ele o ciclo não fecha.

## Pessoas e organizações envolvidas em Jundiaí

- Donos e gerentes de locadoras de caçambas pequenas (5 a 40 caçambas) e médias (40 a 150 caçambas).
- Motoristas de caminhão poliguindaste.
- Engenheiros e técnicos de segurança e meio ambiente de construtoras (pequenas, médias e incorporadoras).
- Operadores e gerentes de ATTs, usinas de reciclagem de entulho e aterros de inertes.
- Fiscais da Prefeitura de Jundiaí e técnicos da CETESB.
- Vizinhos de obras incomodados com caçambas na rua.
- Consultores ambientais que fazem PGRCC.
