"""Monta frontend/index.html a partir do protótipo (visual e cenas) + parts/app.js (sistema)."""
src=open('/home/claude/rcc-isgroi/index.html').read().split('\n')
head=src[:622]; site=src[693:759]; fim=src[1086:]
head=[l for l in head if not l.startswith('function cacSVG(')]
h='\n'.join(head)
nav_old=h[h.index('    <nav id="nav">'):h.index('    </nav>',h.index('    <nav id="nav">'))+len('    </nav>')]
h=h.replace(nav_old,'    <nav id="nav"></nav>')
h=h.replace('<span>Conectado como<br><strong>Transportadora Exemplo</strong></span>','<span>Conectado como<br><strong id="quemSou">…</strong></span>')
h=h.replace('<a class="btn go sm" href="#painel">Abrir a demonstração</a>','<a class="btn go sm" href="#painel">Entrar no sistema</a>')
h=h.replace('<title>RCC Isgroi</title>','<title>RCC Isgroi</title>\n<link rel="manifest" href="/manifest.webmanifest">\n<meta name="theme-color" content="#1f2d36">\n<link rel="apple-touch-icon" href="/app/apple-touch-icon.png">\n<meta name="apple-mobile-web-app-capable" content="yes">\n<meta name="apple-mobile-web-app-title" content="Isgroi">\n<meta name="mobile-web-app-capable" content="yes">')
h=h.replace('/* MTR simulado */','''/* painel da construtora */\n.resumo{margin-top:18px}\n.resumo-top{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}\n.resumo-top h2{margin:0}\n.seg{display:inline-flex;border:1.5px solid var(--line);border-radius:10px;overflow:hidden}\n.seg button{border:0;background:transparent;color:var(--muted);padding:7px 12px;font:inherit;font-size:13px;cursor:pointer}\n.seg button.on{background:var(--aco);color:#fff;font-weight:700}\n.seg button:focus-visible{outline:2px solid var(--amarelo);outline-offset:-2px}\n.kpis{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:10px;margin:14px 0 18px}\n.kpis div{border-left:4px solid var(--amarelo);padding:4px 0 4px 10px}\n.kpis div.bad{border-left-color:var(--bad)}\n.kpis b{display:block;font-size:24px;font-weight:800;font-variation-settings:"wdth" 108;font-variant-numeric:tabular-nums}\n.kpis span{font-size:12.5px;color:var(--muted)}\n.resumo-grid{display:grid;grid-template-columns:minmax(0,1.2fr) minmax(0,1fr);gap:24px}\n.resumo h3{font-size:15px;margin:0 0 10px}\n.resumo .resumo-grid+h3{margin-top:22px}\n.resumo h3 small{font-weight:400;color:var(--muted)}\n.semanas{display:grid;grid-template-columns:repeat(10,1fr);gap:6px;align-items:end;height:170px}\n.sem{display:flex;flex-direction:column;align-items:center;justify-content:flex-end;height:100%;gap:4px}\n.sem i{display:block;width:100%;max-width:34px;background:var(--amarelo);border-radius:4px 4px 0 0;min-height:2px}\n.sem em{font-style:normal;font-size:11px;color:var(--muted);font-variant-numeric:tabular-nums}\n.sem span{font-size:10.5px;color:var(--muted)}\n.barras{display:grid;gap:10px}\n.barra{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr) 88px;gap:10px;align-items:center}\n.rot strong{display:block;font-size:14px;line-height:1.2}\n.rot span{font-size:12px;color:var(--muted)}\n.trilho{height:10px;background:var(--idle-bg);border-radius:6px;overflow:hidden}\n.trilho i{display:block;height:100%;background:var(--c-obra)}\n.barra b{text-align:right}\n.barra b,.obra-linha>b{font-size:14px;font-variant-numeric:tabular-nums;white-space:nowrap}\n.obras-resumo{display:grid;gap:6px}\n.obra-linha{display:grid;grid-template-columns:minmax(0,1.4fr) minmax(0,1.5fr) 92px minmax(0,1fr) auto;gap:12px;align-items:center;padding:8px 0;border-top:1px solid var(--line)}\n.obra-linha>b small{display:block;font-weight:400;font-size:11.5px;color:var(--muted)}\n.pilha{display:flex;height:16px;border-radius:4px;overflow:hidden;min-width:6px}\n.pilha i{display:block;height:100%}\n.pend{display:flex;gap:4px;flex-wrap:wrap}\n@media (max-width:980px){.kpis{grid-template-columns:repeat(2,minmax(0,1fr))}.resumo-grid{grid-template-columns:1fr}\n  .obra-linha{grid-template-columns:1fr auto;}.obra-linha .pilha{grid-column:1/-1;order:3}.obra-linha .pend{grid-column:1/-1;order:4}}\n\n.frota{display:grid;grid-template-columns:repeat(auto-fill,minmax(130px,1fr));gap:8px}\n.cac-ind{border:1.5px solid var(--line);border-radius:10px;padding:8px 10px;display:grid;gap:6px}\n.cac-ind.uso{border-color:var(--c-obra)}\n.cac-ind.parada{border-color:var(--bad)}\n.cac-top{display:flex;justify-content:space-between;align-items:baseline}\n.cac-top span{font-size:12px;color:var(--muted);font-variant-numeric:tabular-nums}\n.cac-sit{font-size:11.5px;color:var(--muted)}\n.cac-ind.parada .cac-sit{color:var(--bad);font-weight:700}\n\n/* lacre do histórico */\n.lacre{display:flex;gap:8px;align-items:center;margin:0 0 8px;font-size:13px;padding:8px 10px;border-radius:10px}\n.lacre.ok{background:var(--ok-bg);color:var(--ink)}\n.lacre.bad{background:var(--bad-bg);color:var(--ink);font-weight:700}\n.lacre i{flex:none}\n\n/* app instalável */
.instalar{border:1.5px solid var(--line);border-radius:14px;padding:14px;display:flex;gap:14px;align-items:center;justify-content:space-between;flex-wrap:wrap;background:var(--papel);margin-top:14px}
.instalar strong{display:block;font-size:15px}
.instalar span{font-size:13px;color:var(--muted)}
.instalar .tag{font-family:inherit}
.drv-real{width:100%;box-sizing:border-box;max-width:520px;margin:0 auto;padding:4px 0 20px}
.drv-real h4{font-size:24px}
.drv-real p{font-size:15px}
.drv-real .btn.block{min-height:48px;font-size:16px}
.drv-real+.instalar{width:100%;box-sizing:border-box;max-width:520px;margin:14px auto 0}
@media (max-width:700px){.demo-note{font-size:12px}}

/* login */
.login{display:grid;grid-template-columns:minmax(0,380px) minmax(0,1fr);gap:20px;align-items:start;max-width:1000px}
.login-box h1{margin:0 0 6px;font-size:30px;font-weight:800;font-variation-settings:"wdth" 112}
.login .chips .chip{font-size:13px}
@media (max-width:860px){.login{grid-template-columns:1fr}}
.tablewrap td.r .btn{margin-left:4px}

/* MTR simulado */''')
app=open('/home/claude/sistema/frontend/parts/app.js').read()
out=h+'\n'+'\n'.join(site)+'\n'+app+'\n})();\n'+'\n'.join(fim)
# Nomes de exemplo do site iguais aos do sistema (app/seed.py). Todos inventados.
for velho, novo in [("Residencial Eloy Chaves", "Residencial Jardins do Eloy"), ("Construtora Alfa", "Bertolazzi Engenharia"),
                    ("Construtora Beta", "Ribeiro Lago Construções"), ("Transportadora Exemplo", "Rota Verde Caçambas"),
                    ("ATT Jundiaí", "Triagem Medeiros (ATT)")]:
    out = out.replace(velho, novo)
out=out.replace('<footer class="site-foot">RCC Isgroi. Protótipo de TCC','<footer class="site-foot">RCC Isgroi. Sistema de TCC rodando no seu computador')
open('/home/claude/sistema/frontend/index.html','w').write(out)
print("montado", len(out))
