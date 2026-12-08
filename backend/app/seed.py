"""Dados de exemplo em Jundiaí.

Empresas, pessoas, CNPJs, placas e números de documento são INVENTADOS, só para teste e para a
apresentação. Os bairros são de Jundiaí; ruas e números são fictícios.

Além das viagens em andamento, cria um histórico de cerca de dez semanas de viagens concluídas,
para o painel de cada construtora ter números de verdade para mostrar.
"""
import random
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import config
from .dominio.seguranca import hash_senha
from .dominio.validacoes import cnpj_ficticio, validar_placa
from .models import Cacamba, Empresa, Evento, Motorista, Obra, Ordem, Usuario, agora

# Nomes usados também pelos testes automáticos.
CONSTRUTORA_1 = "Bertolazzi Engenharia"
CONSTRUTORA_2 = "Ribeiro Lago Construções"
LOCADORA = "Rota Verde Caçambas"
ATT = "Triagem Medeiros (ATT)"
USINA = "Usina Reagrega de RCC"
ATERRO = "Aterro de Inertes Rio Acima"
MOTORISTA_JOAO = "João Batista Ferreira"
OBRA_PRINCIPAL = "Residencial Jardins do Eloy"


def carregar_exemplos(db: Session) -> None:
    if db.scalar(select(Empresa).limit(1)):
        return  # o banco já tem dados

    # CNPJs fictícios, mas com dígitos verificadores corretos.
    c1 = Empresa(nome=CONSTRUTORA_1, cnpj=cnpj_ficticio(1), tipo="construtora")
    c2 = Empresa(nome=CONSTRUTORA_2, cnpj=cnpj_ficticio(2), tipo="construtora")
    loc = Empresa(nome=LOCADORA, cnpj=cnpj_ficticio(10), tipo="transportadora")
    att = Empresa(nome=ATT, cnpj=cnpj_ficticio(20), tipo="destinador", categoria="att")
    usina = Empresa(nome=USINA, cnpj=cnpj_ficticio(21), tipo="destinador", categoria="usina")
    aterro = Empresa(nome=ATERRO, cnpj=cnpj_ficticio(22), tipo="destinador", categoria="aterro_inertes")
    db.add_all([c1, c2, loc, att, usina, aterro])

    eloy = Obra(nome=OBRA_PRINCIPAL, endereco="Rua das Hortênsias, 1200", bairro="Eloy Chaves", construtora=c1)
    arens = Obra(nome="Reforma Loja Vila Arens", endereco="Rua Coronel Leme, 88", bairro="Vila Arens", construtora=c1)
    paulista = Obra(nome="Casa Jardim Paulista", endereco="Rua dos Ipês, 342", bairro="Jardim Paulista", construtora=c1)
    anh = Obra(nome="Edifício Corporativo Anhangabaú", endereco="Av. das Palmeiras, 450", bairro="Anhangabaú",
               construtora=c2, grande_gerador=True)
    medeiros = Obra(nome="Condomínio Parque Medeiros", endereco="Rua Pedro Bortolotto, 1500", bairro="Medeiros",
                    construtora=c2)
    galpao = Obra(nome="Galpão Logístico Distrito Industrial", endereco="Av. Industrial, 3100",
                  bairro="Distrito Industrial", construtora=c2, grande_gerador=True)
    obras = [eloy, arens, paulista, anh, medeiros, galpao]
    db.add_all(obras)

    caps = [4, 4, 5, 4, 5, 4, 5, 3, 5, 4, 4, 5]
    cac = [Cacamba(codigo=f"RV{i + 1:02d}", capacidade_m3=c, transportadora_id=0) for i, c in enumerate(caps)]
    mot = [Motorista(nome=n, placa=validar_placa(p), transportadora_id=0) for n, p in
           [(MOTORISTA_JOAO, "FTX-2B31"), ("Marcos Aurélio Lima", "GHK-7C02"), ("Paulo Henrique Santos", "DRT-4E19")]]
    db.flush()  # gera os ids das empresas
    for x in cac + mot:
        x.transportadora_id = loc.id
    db.add_all(cac + mot)
    db.flush()

    # Contas de teste. Todas com a mesma senha (config.SENHA_TESTE). Só para uso local.
    h = hash_senha(config.SENHA_TESTE)
    contas = [("Renata Bertolazzi", "alfa@exemplo.com", "admin", c1, None),
              ("Fernando Lago", "beta@exemplo.com", "admin", c2, None),
              ("Simone Carvalho", "locadora@exemplo.com", "admin", loc, None),
              (MOTORISTA_JOAO, "joao@exemplo.com", "motorista", loc, mot[0]),
              ("Marcos Aurélio Lima", "marcos@exemplo.com", "motorista", loc, mot[1]),
              ("Paulo Henrique Santos", "paulo@exemplo.com", "motorista", loc, mot[2]),
              ("Rogério Paes", "att@exemplo.com", "admin", att, None),
              ("Elisa Fontana", "usina@exemplo.com", "admin", usina, None)]
    db.add_all([Usuario(nome=n, email=e, senha_hash=h, papel=p, empresa_id=emp.id, motorista_id=m.id if m else None)
                for n, e, p, emp, m in contas])

    pessoa = {c1.id: "Renata Bertolazzi", c2.id: "Fernando Lago", att.id: "Rogério Paes",
              usina.id: "Elisa Fontana", aterro.id: aterro.nome}

    def ordem(obra, classe, cap, status, quando, _dias_na_obra=4, **extra):
        o = Ordem(obra=obra, transportadora=loc, classe=classe, capacidade_m3=cap, status=status,
                  criado_em=quando, **extra)
        db.add(o)
        dono = obra.construtora
        o.eventos.append(Evento(tipo="solicitado", autor_empresa_id=dono.id, autor=f"{pessoa[dono.id]} ({dono.nome})",
                                detalhe=f"Caçamba de {cap} m³, Classe {classe}", quando=quando))
        passos = ["aceito", "instalada", "retirada", "recebida"]
        horas = {"aceito": 2, "instalada": 20, "retirada": 20 + 24 * _dias_na_obra, "recebida": 0}
        horas["recebida"] = horas["retirada"] + 3
        for p in passos[:passos.index(status) + 1] if status in passos else []:
            autor = (o.destinador or att) if p == "recebida" else loc
            nome = f"{pessoa.get(autor.id, 'Simone Carvalho')} ({autor.nome})"
            detalhe = ""
            if p == "retirada":
                detalhe = f"{o.volume_m3 or cap:g} m³, Classe {classe}, para {(o.destinador or att).nome}"
            if p == "recebida" and o.massa_kg:
                detalhe = f"Pesagem de {o.massa_kg:g} kg"
            o.eventos.append(Evento(tipo=p, autor_empresa_id=autor.id, autor=nome, detalhe=detalhe,
                                    quando=quando + timedelta(hours=horas[p])))
        if o.mtr_numero:
            o.eventos.append(Evento(tipo="mtr_gerado", autor_empresa_id=dono.id, autor=f"{pessoa[dono.id]} ({dono.nome})",
                                    detalhe=f"{o.mtr_numero} (simulacao)", quando=quando + timedelta(hours=21)))
        if o.cdf_numero:
            dest = o.destinador
            o.eventos.append(Evento(tipo="cdf_registrado", autor_empresa_id=dest.id,
                                    autor=f"{pessoa.get(dest.id, dest.nome)} ({dest.nome})", detalhe=o.cdf_numero,
                                    quando=quando + timedelta(hours=horas["recebida"] + 48)))
        return o

    # Histórico: cerca de dez semanas de viagens concluídas (sempre os mesmos dados).
    rnd = random.Random(2026)
    destino_por_classe = {"A": [usina, usina, att, aterro], "B": [att], "C": [att]}
    seq_ctr, seq_mtr = 1245000, 2610000
    hoje = agora()
    for dias_atras in range(70, 3, -1):
        for obra in obras:
            if rnd.random() > (0.30 if obra.grande_gerador else 0.16):
                continue
            classe = rnd.choices("ABC", weights=[75, 15, 10])[0]
            cap = rnd.choice([3, 4, 4, 5, 5])
            dest = rnd.choice(destino_por_classe[classe])
            vol = max(1.0, cap - rnd.choice([0, 0, 0.5, 1]))
            seq_ctr += rnd.randint(1, 40)
            sem_ctr = rnd.random() < 0.04  # algumas viagens antigas ficaram sem CTR (pendência real)
            mtr = None
            if obra.grande_gerador:
                seq_mtr += 1
                mtr = str(seq_mtr)
            cdf = None
            if mtr and dias_atras > 10:
                semana = (hoje - timedelta(days=dias_atras)).isocalendar()[1]
                cdf = f"{obra.construtora.id}{dest.id}{semana:02d}0{70 - dias_atras // 7}"  # um CDF por semana
            ordem(obra, classe, cap, "recebida", hoje - timedelta(days=dias_atras, hours=rnd.randint(0, 6)),
                  cacamba=rnd.choice(cac), motorista=rnd.choice(mot), volume_m3=vol,
                  massa_kg=round(vol * rnd.uniform(1150, 1450), -1), destinador=dest,
                  ctr_numero=None if sem_ctr else f"{seq_ctr:09d}", mtr_numero=mtr,
                  mtr_modo="simulacao" if mtr else None, cdf_numero=cdf,
                  instalada_em=hoje - timedelta(days=dias_atras - 1), _dias_na_obra=min(rnd.randint(2, 8), dias_atras - 2))

    # Viagens em andamento agora.
    ordem(eloy, "A", 4, "instalada", hoje - timedelta(days=10), cacamba=cac[0], motorista=mot[1],
          instalada_em=hoje - timedelta(days=9))
    ordem(anh, "A", 5, "instalada", hoje - timedelta(days=3), cacamba=cac[4], motorista=mot[2],
          instalada_em=hoje - timedelta(days=2))
    ordem(anh, "B", 5, "retirada", hoje - timedelta(days=6), cacamba=cac[6], motorista=mot[0], volume_m3=5,
          destinador=att, instalada_em=hoje - timedelta(days=5))
    ordem(galpao, "A", 5, "instalada", hoje - timedelta(days=4), cacamba=cac[8], motorista=mot[0],
          instalada_em=hoje - timedelta(days=3))
    ordem(medeiros, "C", 4, "instalada", hoje - timedelta(days=2), cacamba=cac[9], motorista=mot[2],
          instalada_em=hoje - timedelta(days=1))
    ordem(arens, "A", 4, "aceito", hoje - timedelta(days=1), cacamba=cac[1], motorista=mot[1])
    ordem(paulista, "A", 3, "solicitado", hoje)
    db.commit()
