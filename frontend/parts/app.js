/* ---------- textos e cores ---------- */
const CLASSE_NOME={A:"Classe A: alvenaria, concreto, solo",B:"Classe B: madeira, plástico, metal, gesso",C:"Classe C: sem reciclagem viável",D:"Classe D: perigosos, exige análise"};
const ETAPAS=["solicitado","aceito","instalada","retirada","recebida"];
const ETAPA={solicitado:"Pedido",aceito:"Aceite",instalada:"Instalada",retirada:"Retirada",recebida:"Recebida"};
const ETAPA_LONGA={solicitado:"Pedido recebido",aceito:"Pedido aceito",instalada:"Instalada na obra",retirada:"Retirada da obra",recebida:"Recebida no destino",cancelada:"Cancelada",ctr_anexado:"CTR anexado",ctr_corrigido:"CTR corrigido",mtr_gerado:"MTR gerado",cdf_registrado:"CDF registrado",cdf_corrigido:"CDF corrigido",arquivo_enviado:"Arquivo enviado"};
const CAC={disponivel:"Disponível",reservada:"Reservada",na_obra:"Na obra",prazo_vencido:"Prazo vencido",em_transporte:"Em transporte",manutencao:"Manutenção",inativa:"Fora da frota"};
const CAC_COR={disponivel:"--c-disp",reservada:"--c-res",na_obra:"--c-obra",prazo_vencido:"--c-venc",em_transporte:"--c-trans",manutencao:"--c-man",inativa:"--c-man"};
const CAC_PILL={disponivel:"p-ok",reservada:"p-warn",na_obra:"p-info",prazo_vencido:"p-bad",em_transporte:"p-warn",manutencao:"p-idle",inativa:"p-idle"};
const SIT_DOC={exigido:["p-bad","Exigido"],nao_exigido:["p-idle","Não exigido"],verificar:["p-warn","Verificar"]};
const PRAZO=7;

const $=s=>document.querySelector(s);
const esc=s=>String(s==null?"":s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const fmt=iso=>{if(!iso)return "—";const d=new Date(iso.endsWith("Z")?iso:iso+"Z");return d.toLocaleDateString("pt-BR",{day:"2-digit",month:"short"}).replace(".","")+", "+d.toLocaleTimeString("pt-BR",{hour:"2-digit",minute:"2-digit"})};
const num=n=>Number(n).toLocaleString("pt-BR",{maximumFractionDigits:1});
const temDoc=o=>["retirada","recebida"].includes(o.status);

/* ---------- conversa com o servidor ---------- */
let EU=null, TOKEN=null, EMPRESAS=[], PADROES={};
const TIPO=()=>EU.empresa.tipo, MOTORISTA=()=>EU&&EU.papel==="motorista";
try{TOKEN=localStorage.getItem("rcc-token")}catch(e){}
async function api(caminho,opcoes={}){
  const r=await fetch(caminho,{...opcoes,headers:{...(opcoes.body instanceof FormData?{}:{"Content-Type":"application/json"}),...(TOKEN?{"Authorization":"Bearer "+TOKEN}:{})}});
  const corpo=r.headers.get("content-type")?.includes("json")?await r.json().catch(()=>({})):r;
  if(r.status===401&&!caminho.endsWith("/login")){sairLocal();throw new Error(corpo.detail||"Faça login para continuar.");}
  if(!r.ok) throw new Error(typeof corpo.detail==="string"?corpo.detail:"O servidor recusou (erro "+r.status+"). Confira os campos.");
  return corpo;
}
const post=(c,d)=>api(c,{method:"POST",body:JSON.stringify(d||{})});
async function enviarArquivo(ordemId,tipo,arquivo){
  if(!arquivo) return null;
  const fd=new FormData(); fd.append("tipo",tipo); fd.append("arquivo",arquivo);
  return api(`/api/ordens/${ordemId}/arquivos`,{method:"POST",body:fd});
}
function sairLocal(){EU=null;TOKEN=null;try{localStorage.removeItem("rcc-token")}catch(e){}}
async function carregarSessao(){
  if(EU||!TOKEN) return !!EU;
  try{EU=await api("/api/auth/eu");}catch(e){return false;}
  [EMPRESAS,PADROES]=await Promise.all([api("/api/empresas"),api("/api/padroes")]);
  filtro="andamento"; obraSel=null; drvSel=MOTORISTA()?EU.motorista_id:null; drvTask=null;
  return true;
}
const destNome=d=>`${d.nome}${d.categoria_nome?" ("+d.categoria_nome+")":""}`;
const exemplo=t=>PADROES[t]?`ex.: ${PADROES[t].exemplo}`:"";
const avisoPadrao=t=>PADROES[t]?`Formato: ${PADROES[t].descricao}.`:"";

function cacSVGs(codigo,sit,cap){return `<svg class="bin-svg" viewBox="-6 -8 152 88" role="img" aria-label="Caçamba ${esc(codigo)}, ${CAC[sit]||sit}${cap?", "+cap+" m³":""}">${cac(esc(codigo||"?"),`var(${CAC_COR[sit]||"--c-man"})`,{cheia:sit==="prazo_vencido"||sit==="em_transporte"})}</svg>`;}
function osPill(o){
  if(o.status==="cancelada") return '<span class="pill p-idle">Cancelada</span>';
  if(o.status==="recebida") return o.comprovada?'<span class="pill p-ok">Comprovada</span>':'<span class="pill p-warn">Falta documento</span>';
  if(o.status==="instalada"&&o.dias_na_obra>PRAZO) return '<span class="pill p-bad">Prazo vencido</span>';
  const m={solicitado:"p-warn",aceito:"p-info",instalada:"p-info",retirada:"p-warn"};
  return `<span class="pill ${m[o.status]}">${ETAPA_LONGA[o.status]}</span>`;
}
function docCell(o){
  if(!temDoc(o)) return '<span style="color:var(--muted)">Ainda não se aplica</span>';
  return o.ctr_numero?`CTR ${esc(o.ctr_numero)}`:'<span class="pill p-bad">CTR pendente</span>';
}
function mtrCell(o){
  if(o.mtr_numero) return `<span class="pill p-info">${esc(o.mtr_numero)}</span>`;
  return o.mtr_exigido&&o.status!=="cancelada"?'<span class="pill p-bad">Exigido</span>':'<span style="color:var(--muted)">—</span>';
}

/* ---------- rotas e menu ---------- */
const MENU={
  transportadora:[["painel","Painel"],["ordens","Ordens de serviço"],["cacambas","Caçambas"],["app-motorista","App do motorista"],["cadastros","Cadastros"],["conta","Minha conta"]],
  construtora:[["painel","Painel"],["ordens","Pedidos e ordens"],["relatorio","Relatório por obra"],["cadastros","Cadastros"],["conta","Minha conta"]],
  destinador:[["painel","Painel"],["ordens","Cargas recebidas"],["cadastros","Usuários"],["conta","Minha conta"]],
  motorista:[["app-motorista","Minhas viagens"],["conta","Minha conta"]],
};
const menuDe=()=>{const m=MENU[MOTORISTA()?"motorista":TIPO()].filter(([k])=>k!=="cadastros"||abasDe().length);
  if(EU.papel==="admin") m.splice(m.length-1,0,["simulacao","Simulação de mercado"]); return m;};
const views={painel,ordens,cacambas,relatorio,"app-motorista":appMotorista,cadastros,conta,simulacao};
let filtro="andamento", obraSel=null, drvSel=null, drvTask=null;

async function route(){
  const v=(location.hash||"#inicio").slice(1);
  const isApp=!!views[v];
  $("#site").classList.toggle("on",!isApp);
  $("#app").classList.toggle("on",isApp);
  if(!isApp){scrollyInit(); if(v&&v!=="inicio"){const el=document.getElementById(v); if(el) el.scrollIntoView();} return;}
  if(!(await carregarSessao())){telaLogin();return;}
  const permitidos=menuDe().map(x=>x[0]);
  if(!permitidos.includes(v)){location.hash="#"+permitidos[0];return;}
  $("#nav").innerHTML=menuDe().map(([k,t])=>`<a href="#${k}" data-v="${k}" class="${k===v?"on":""}">${t}${k==="ordens"?' <span class="badge" id="cnt"></span>':""}</a>`).join("");
  $("#quemSou").textContent=`${EU.nome}, ${EU.empresa.nome}`;
  const corpo=await views[v]().catch(e=>EU?`<div class="panel"><h2>Não deu para carregar</h2><p>${esc(e.message)}</p><p class="hint">O servidor está ligado? Use o INICIAR.bat.</p></div>`:null);
  if(!EU){telaLogin();return;}
  $("#main").innerHTML=barraTopo()+corpo;
  if(v==="conta") bindConta();
  const cnt=$("#cnt"); if(cnt){const n=(window._ordens||[]).filter(o=>pendenteParaMim(o)).length; cnt.textContent=n; cnt.style.display=n?"":"none";}
}
const PAPEL={admin:"administrador",operador:"operador",motorista:"motorista"};
function barraTopo(){
  return `<div class="demo-note"><span><b>Ambiente de testes</b> no seu computador, com empresas fictícias em Jundiaí.</span>
  <span style="margin-left:auto">${esc(EU.nome)}, ${PAPEL[EU.papel]||EU.papel} da ${esc(EU.empresa.nome)}</span><button class="btn sm" data-act="sair">Sair</button></div>`;
}
async function telaLogin(msg){
  $("#nav").innerHTML=""; $("#quemSou").textContent="ninguém";
  let contas=null; try{contas=await api("/api/auth/contas-teste");}catch(e){}
  const grupos={construtora:"Construtoras",transportadora:"Locadora e motoristas",destinador:"Destinos"};
  $("#main").innerHTML=`<div class="login">
    <section class="panel login-box"><h1>Entrar</h1><p class="hint" style="margin:0 0 14px">Use o e-mail e a senha da sua conta.</p>
      ${msg?`<p class="pill p-bad" style="white-space:normal">${esc(msg)}</p>`:""}
      <form id="f-login"><label for="l-email">E-mail<input id="l-email" type="email" autocomplete="username" required></label>
      <label for="l-senha">Senha<input id="l-senha" type="password" autocomplete="current-password" required minlength="8"></label>
      <button class="btn go block" type="submit">Entrar</button></form></section>
    ${contas?`<section class="panel"><h2>Contas de teste <small>senha de todas: <b>${esc(contas.senha)}</b></small></h2>
      <p class="hint" style="margin:-4px 0 12px">Só existem porque os dados de exemplo estão ligados. Clique para preencher.</p>
      ${Object.keys(grupos).map(t=>`<h3 class="sec" style="margin:10px 0 6px">${grupos[t]}</h3><div class="chips">${contas.contas.filter(c=>c.tipo===t).map(c=>`<button class="chip" data-conta="${esc(c.email)}" data-senha="${esc(contas.senha)}">${esc(c.nome)}, ${c.papel==="motorista"?"motorista":esc(c.empresa)}</button>`).join("")}</div>`).join("")}</section>`:""}
  </div>`;
  $("#f-login").onsubmit=async e=>{e.preventDefault();
    try{const r=await post("/api/auth/login",{email:$("#l-email").value,senha:$("#l-senha").value});
      TOKEN=r.token; try{localStorage.setItem("rcc-token",TOKEN)}catch(err){}
      EU=null; await carregarSessao(); const ini=menuDe()[0][0]; if(location.hash==="#"+ini) await route(); else location.hash="#"+ini;
    }catch(err){telaLogin(err.message);}
  };
}
function pendenteParaMim(o){
  if(TIPO()==="transportadora") return o.status==="solicitado";
  if(TIPO()==="destinador") return o.status==="retirada";
  return o.mtr_exigido&&!o.mtr_numero&&["aceito","instalada","retirada"].includes(o.status);
}
async function rerender(){const y=window.scrollY;await route();window.scrollTo(0,y);}

/* ---------- painel ---------- */
async function painel(){
  const ordens=window._ordens=await api("/api/ordens");
  const saud=(h=>h<12?"Bom dia":h<18?"Boa tarde":"Boa noite")(new Date().getHours());
  const data=new Date().toLocaleDateString("pt-BR",{weekday:"long",day:"numeric",month:"long"});
  const al=[], ativas=ordens.filter(o=>o.status!=="cancelada");
  let stats="", lateral="", acoes="", extra="";
  if(TIPO()==="transportadora"){
    const indL=await api(`/api/painel/locadora?dias=${PER_PAINEL}`).catch(()=>null);
    extra=indL?resumoLocadora(indL):"";
    const cs=(await api("/api/cacambas")).filter(c=>c.ativa); const n=k=>cs.filter(c=>c.situacao===k).length;
    const semDoc=ativas.filter(o=>temDoc(o)&&!o.ctr_numero);
    cs.filter(c=>c.situacao==="prazo_vencido").forEach(c=>al.push(["i-bad",`${c.codigo} passou do prazo`,`${c.obra}, há ${c.dias_na_obra} dias. O combinado é ${PRAZO}.`,c.ordem_id,"Ver ordem"]));
    semDoc.forEach(o=>al.push(["i-bad",`${o.codigo} sem CTR`,`Caçamba ${o.cacamba} já saiu da obra e o comprovante não foi anexado.`,o.id,"Anexar CTR"]));
    ativas.filter(o=>o.status==="solicitado").forEach(o=>al.push(["i-warn",`Novo pedido de ${o.construtora}`,`${o.obra.nome}, caçamba de ${o.capacidade_m3} m³.`,o.id,"Aceitar pedido"]));
    ativas.filter(o=>o.divergencia).forEach(o=>al.push(["i-info",`Divergência em ${o.codigo}`,o.divergencia,o.id,"Ver ordem"]));
    stats=[[n("na_obra")+n("prazo_vencido"),"caçambas nas obras"],[n("prazo_vencido"),"passaram do prazo",1],[n("disponivel"),"livres no pátio"],[semDoc.length,"viagens sem CTR",1]];
    lateral=`<section class="panel"><h2>Onde estão as caçambas <small>${cs.length} no total</small></h2>
      <div class="yard">${cs.map(c=>`<button data-cac="${c.id}">${cacSVGs(c.codigo,c.situacao,c.capacidade_m3)}<span class="where">${CAC[c.situacao]}<em>${c.bairro?esc(c.bairro)+(c.situacao==="na_obra"||c.situacao==="prazo_vencido"?`, ${c.dias_na_obra} dias`:""):(c.em_manutencao?"Oficina":"Pátio")}, ${c.capacidade_m3} m³</em></span></button>`).join("")}</div>
      <div class="legend">${Object.keys(CAC).map(k=>`<span><i style="background:var(${CAC_COR[k]})"></i>${CAC[k]}</span>`).join("")}</div></section>`;
  }else if(TIPO()==="construtora"){
    const [obras,ind]=await Promise.all([api("/api/obras"),api(`/api/painel/construtora?dias=${PER_PAINEL}`).catch(()=>null)]);
    extra=ind?resumoConstrutora(ind):"";
    const mtrP=ativas.filter(o=>o.mtr_exigido&&!o.mtr_numero&&["aceito","instalada","retirada"].includes(o.status));
    const ctrP=ativas.filter(o=>temDoc(o)&&!o.ctr_numero);
    mtrP.forEach(o=>al.push(["i-bad",`${o.codigo} precisa de MTR`,`${o.obra.nome}: ${o.obra.grande_gerador?"obra de grande gerador":"resíduo Classe D"}.`,o.id,"Gerar MTR"]));
    ctrP.forEach(o=>al.push(["i-warn",`${o.codigo} sem CTR`,`A locadora ainda não anexou o CTR da caçamba ${o.cacamba}.`,o.id,"Ver ordem"]));
    ativas.filter(o=>o.status==="instalada"&&o.dias_na_obra>PRAZO).forEach(o=>al.push(["i-warn",`Caçamba ${o.cacamba} há ${o.dias_na_obra} dias`,`${o.obra.nome}. Peça a retirada para não pagar a mais.`,o.id,"Ver ordem"]));
    ativas.filter(o=>o.status==="solicitado").forEach(o=>al.push(["i-info",`${o.codigo} aguardando a locadora`,`${o.obra.nome}, ${o.capacidade_m3} m³, com ${o.transportadora}.`,o.id,"Ver pedido"]));
    stats=[[ativas.filter(o=>o.status==="instalada").length,"caçambas nas suas obras"],[ativas.filter(o=>o.status==="solicitado").length,"pedidos aguardando"],[mtrP.length,"MTR para gerar",1],[ctrP.length,"viagens sem CTR",1]];
    acoes=`<button class="btn go" data-act="nova">Pedir caçamba</button>`;
    lateral=`<section class="panel"><h2>Suas obras <small>${obras.length}</small></h2><div class="alerts">${obras.map(ob=>{const os=ativas.filter(o=>o.obra.id===ob.id);
      return `<div class="alert"><i class="${ob.grande_gerador?"i-warn":"i-ok"}"></i><div><strong>${esc(ob.nome)}</strong><span>${esc(ob.bairro)}, ${esc(ob.municipio)}. ${os.filter(o=>o.status==="instalada").length} caçamba(s) na obra, ${os.filter(o=>temDoc(o)).length} retirada(s).${ob.grande_gerador?" Grande gerador: MTR obrigatório.":""}</span></div><button class="btn sm" data-rel="${ob.id}">Relatório</button></div>`}).join("")}</div></section>`;
  }else{
    const indD=await api(`/api/painel/destino?dias=${PER_PAINEL}`).catch(()=>null);
    extra=indD?resumoDestino(indD):"";
    const chegando=ativas.filter(o=>o.status==="retirada"), rec=ativas.filter(o=>o.status==="recebida");
    chegando.forEach(o=>al.push(["i-warn",`${o.codigo} a caminho`,`Caçamba ${o.cacamba} de ${o.obra.nome}, ${num(o.volume_m3)} m³ Classe ${o.classe}, ${o.transportadora}.`,o.id,"Confirmar recebimento"]));
    rec.filter(o=>o.divergencia).forEach(o=>al.push(["i-info",`Divergência em ${o.codigo}`,o.divergencia,o.id,"Ver carga"]));
    stats=[[chegando.length,"cargas a caminho"],[rec.length,"cargas recebidas"],[num(rec.reduce((s,o)=>s+(o.massa_kg||0),0)/1000)+" t","pesadas na balança"],[rec.filter(o=>o.divergencia).length,"com divergência",1]];
  }
  return `<div class="head"><div><h1>${saud}, ${esc(EU.nome.split(" ")[0])}</h1><p>${esc(EU.empresa.nome)}, ${data}</p></div><div class="actions">${acoes}</div></div>
  <div class="stats">${stats.map(([v,t,ruim])=>`<div class="stat ${ruim&&+String(v).replace(/\D/g,"")?"bad":""}"><b>${v}</b><span>${t}</span></div>`).join("")}</div>
  <div class="${lateral?"split":""}"><section class="panel"><h2>Para resolver <small>${al.length} ${al.length===1?"item":"itens"}</small></h2>
    <div class="alerts">${al.length?al.map(a=>`<div class="alert"><i class="${a[0]}"></i><div><strong>${esc(a[1])}</strong><span>${esc(a[2])}</span></div>${a[3]?`<button class="btn sm" data-os="${a[3]}">${a[4]}</button>`:""}</div>`).join(""):'<p class="empty">Tudo em dia. Nenhuma pendência agora.</p>'}</div></section>${lateral}</div>${extra}`;
}

/* ---------- painel da construtora: resíduos das obras ---------- */
let PER_PAINEL=90;
const COR_CLASSE={A:"var(--c-disp)",B:"var(--info)",C:"var(--c-trans)",D:"var(--bad)"};
const NOME_CLASSE={A:"Classe A, entulho reaproveitável",B:"Classe B, recicláveis",C:"Classe C, sem reciclagem",D:"Classe D, perigoso"};
const viagens=n=>`${n} ${n===1?"viagem":"viagens"}`;
const cargas=n=>`${n} ${n===1?"carga":"cargas"}`;
const diaMes=d=>{const [,m,dd]=d.split("-");return `${dd}/${m}`;};
function topoResumo(titulo,r){
  const per=[[30,"30 dias"],[90,"90 dias"],[365,"1 ano"]];
  return `<div class="resumo-top"><h2>${titulo}</h2>
    <div class="seg" role="group" aria-label="Período">${per.map(([d,l])=>`<button class="${d===r.periodo_dias?"on":""}" data-per="${d}" aria-pressed="${d===r.periodo_dias}">${l}</button>`).join("")}</div></div>`;
}
const kpisHtml=k=>`<div class="kpis">${k.map(([v,l,ruim])=>`<div class="${ruim?"bad":""}"><b>${v}</b><span>${l}</span></div>`).join("")}</div>`;
function semanasHtml(titulo,semanas,fmt,dica,nota){
  const max=Math.max(1,...semanas.map(s=>s.valor));
  return `<div><h3>${titulo}</h3><div class="semanas" role="img" aria-label="${esc(titulo)}: ${semanas.map(s=>`${diaMes(s.inicio)}, ${fmt(s.valor)}`).join("; ")}">
    ${semanas.map(s=>`<div class="sem" title="Semana de ${diaMes(s.inicio)}: ${dica(s)}"><em>${s.valor?fmt(s.valor):""}</em><i style="height:${Math.round(100*s.valor/max)}%"></i><span>${diaMes(s.inicio)}</span></div>`).join("")}</div>
    <p class="hint">${nota}</p></div>`;
}
function barrasHtml(titulo,itens,vazio){
  const max=Math.max(1,...itens.map(x=>x.v));
  return `<div><h3>${titulo}</h3>${itens.length?`<div class="barras">${itens.map(x=>`<div class="barra"><div class="rot"><strong>${esc(x.nome)}</strong><span>${esc(x.sub||"")}</span></div><div class="trilho"><i style="width:${Math.round(100*x.v/max)}%;${x.cor?`background:${x.cor}`:""}"></i></div><b>${x.txt}</b></div>`).join("")}</div>`:`<p class="empty" style="padding:0">${vazio}</p>`}</div>`;
}
const dd=x=>x==null?"—":num(x);

function resumoLocadora(r){
  const t=r.totais;
  const livres=t.frota-t.em_uso;
  return `<section class="panel resumo">${topoResumo("Frota e viagens",r)}
  ${kpisHtml([[`${t.viagens}`,`viagens concluídas, ${dd(t.m3)} m³`],[t.ocupacao_pct==null?"—":t.ocupacao_pct+"%","de ocupação da frota no período"],
    [t.dias_medios_na_obra==null?"—":num(t.dias_medios_na_obra)+" dias","em média em cada obra"],
    [t.ctr_em_dia_pct==null?"—":t.ctr_em_dia_pct+"%",`das viagens com CTR anexado${t.sem_ctr?`, ${t.sem_ctr} sem CTR`:""}`,t.sem_ctr>0],
    [`${t.paradas}`,`caçambas paradas há mais de 15 dias (de ${livres} livres)`,t.paradas>0]])}
  <div class="resumo-grid">
    ${semanasHtml("Viagens concluídas por semana",r.semanas,v=>num(v),s=>viagens(s.viagens),"Pela data da retirada na obra. Últimas 10 semanas.")}
    ${barrasHtml("Clientes",r.por_cliente.map(c=>({nome:c.nome,sub:viagens(c.viagens),v:c.m3,txt:`${num(c.m3)} m³`})),"Nenhuma viagem no período.")}
  </div>
  <h3>Caçambas <small>dias em obra no período</small></h3>
  <div class="frota">${r.por_cacamba.map(c=>`<div class="cac-ind ${c.em_uso?"uso":c.parada?"parada":""}" title="${esc(c.codigo)}: ${c.ocupacao_pct}% do período em obra, ${viagens(c.viagens)}">
      <div class="cac-top"><strong>${esc(c.codigo)}</strong><span>${c.ocupacao_pct}%</span></div>
      <div class="trilho"><i style="width:${c.ocupacao_pct}%"></i></div>
      <span class="cac-sit">${c.em_uso?"Em uso agora":c.parada_dias==null?"Nunca saiu":c.parada?`Parada há ${c.parada_dias} dias`:`Livre há ${c.parada_dias} dias`}</span></div>`).join("")}</div>
  <div class="resumo-grid" style="margin-top:22px">
    ${barrasHtml("Motoristas",r.por_motorista.map(m=>({nome:m.nome,sub:"",v:m.viagens,txt:viagens(m.viagens)})),"Nenhuma viagem no período.")}
    <div><h3>Como ler</h3><p class="hint" style="margin:0">Ocupação é a parte do período em que a caçamba esteve numa obra. Caçamba parada há muito tempo é dinheiro parado no pátio: vale oferecer para um cliente ou rever o tamanho da frota.</p></div>
  </div></section>`;
}

function resumoDestino(r){
  const t=r.totais;
  return `<section class="panel resumo">${topoResumo("Recebimentos",r)}
  ${kpisHtml([[`${t.cargas}`,`cargas recebidas, ${dd(t.m3)} m³`],[`${dd(t.toneladas)} t`,"pesadas na balança"],
    [t.densidade==null?"—":num(t.densidade)+" t/m³","peso médio por metro cúbico"],
    [`${t.cdf_pendente}`,"CDF para registrar",t.cdf_pendente>0],[`${t.divergencias}`,"cargas com divergência",t.divergencias>0]])}
  <div class="resumo-grid">
    ${semanasHtml("Toneladas recebidas por semana",r.semanas,v=>num(v),s=>`${num(s.valor)} t em ${cargas(s.viagens)}`,"Pela data do recebimento. Últimas 10 semanas.")}
    ${barrasHtml("De onde veio",r.por_origem.map(o=>({nome:o.nome,sub:cargas(o.cargas),v:o.toneladas,txt:`${num(o.toneladas)} t`})),"Nenhuma carga no período.")}
  </div>
  <div class="resumo-grid" style="margin-top:22px">
    ${barrasHtml("Por classe",["A","B","C","D"].filter(c=>r.por_classe[c]).map(c=>({nome:NOME_CLASSE[c],sub:"",v:r.por_classe[c],txt:`${num(r.por_classe[c])} t`,cor:COR_CLASSE[c]})),"Nenhuma carga no período.")}
    <div><h3>Como ler</h3><p class="hint" style="margin:0">Entulho costuma pesar entre 1,2 e 1,5 tonelada por metro cúbico. Muito acima disso pode ser caçamba cheia demais ou peso digitado errado; muito abaixo, caçamba com pouco material ou volume informado a mais.</p></div>
  </div></section>`;
}
function resumoConstrutora(r){
  const t=r.totais, n1=x=>x==null?"—":num(x);
  const maxS=Math.max(1,...r.semanas.map(s=>s.m3));
  const maxD=Math.max(1,...r.por_destino.map(d=>d.m3));
  const maxO=Math.max(1,...r.por_obra.map(o=>o.m3));
  const dm=d=>{const [a,m,dd]=d.split("-");return `${dd}/${m}`;};
  const kpi=[[`${n1(t.m3)} m³`,`retirados em ${t.viagens} viagens`],[`${n1(t.toneladas)} t`,"pesadas na balança do destino"],
    [t.comprovadas_pct==null?"—":t.comprovadas_pct+"%",`viagens comprovadas (${t.comprovadas} de ${t.recebidas})`,t.comprovadas_pct!=null&&t.comprovadas_pct<100],
    [t.reaproveitavel_pct==null?"—":t.reaproveitavel_pct+"%","do volume é Classe A, que volta como agregado"],
    [t.dias_medios_na_obra==null?"—":num(t.dias_medios_na_obra)+" dias","em média com a caçamba na obra"]];
  return `<section class="panel resumo">
  ${topoResumo("Resíduos das suas obras",r)}
  <div class="kpis">${kpi.map(([v,l,ruim])=>`<div class="${ruim?"bad":""}"><b>${v}</b><span>${l}</span></div>`).join("")}</div>
  <div class="resumo-grid">
    <div><h3>Volume retirado por semana</h3>
      <div class="semanas" role="img" aria-label="Metros cúbicos retirados por semana nas últimas 10 semanas: ${r.semanas.map(s=>`${dm(s.inicio)}, ${s.m3}`).join("; ")}">
      ${r.semanas.map(s=>`<div class="sem" title="Semana de ${dm(s.inicio)}: ${num(s.m3)} m³ em ${viagens(s.viagens)}"><em>${s.m3?num(s.m3):""}</em><i style="height:${Math.round(100*s.m3/maxS)}%"></i><span>${dm(s.inicio)}</span></div>`).join("")}</div>
      <p class="hint">Semanas de segunda a domingo, pela data da retirada. Últimas 10 semanas.</p></div>
    <div><h3>Para onde foi</h3>
      ${r.por_destino.length?`<div class="barras">${r.por_destino.map(d=>`<div class="barra"><div class="rot"><strong>${esc(d.nome)}</strong><span>${esc(d.tipo||"")}, ${viagens(d.viagens)}</span></div><div class="trilho"><i style="width:${Math.round(100*d.m3/maxD)}%"></i></div><b>${num(d.m3)} m³</b></div>`).join("")}</div>`:'<p class="empty" style="padding:0">Nenhuma retirada no período.</p>'}</div>
  </div>
  <h3>Por obra <small>volume por classe no período</small></h3>
  <div class="obras-resumo">${r.por_obra.map(o=>{const pend=[o.sem_ctr?`${o.sem_ctr} sem CTR`:"",o.sem_mtr?`${o.sem_mtr} sem MTR`:""].filter(Boolean);
    return `<div class="obra-linha"><div class="rot"><strong>${esc(o.nome)}</strong><span>${esc(o.bairro)}${o.grande_gerador?", grande gerador":""}${o.na_obra_agora?`, ${o.na_obra_agora} ${o.na_obra_agora===1?"caçamba":"caçambas"} na obra agora`:""}</span></div>
      <div class="pilha" role="img" aria-label="${esc(o.nome)}: ${"ABCD".split("").filter(c=>o.por_classe[c]).map(c=>`Classe ${c} ${o.por_classe[c]} m³`).join(", ")||"sem retiradas"}" style="width:${Math.max(2,Math.round(100*o.m3/maxO))}%">${"ABCD".split("").filter(c=>o.por_classe[c]).map(c=>`<i style="flex:${o.por_classe[c]};background:${COR_CLASSE[c]}" title="Classe ${c}: ${num(o.por_classe[c])} m³"></i>`).join("")}</div>
      <b>${num(o.m3)} m³<small>${viagens(o.viagens)}</small></b>
      <div class="pend">${pend.length?pend.map(p=>`<span class="pill p-bad">${p}</span>`).join(" "):'<span class="pill p-ok">Papéis em dia</span>'}</div>
      <button class="btn sm" data-rel="${o.id}">Relatório</button></div>`}).join("")}</div>
  <div class="legend">${"ABCD".split("").map(c=>`<span><i style="background:${COR_CLASSE[c]}"></i>${NOME_CLASSE[c]}</span>`).join("")}</div>
  </section>`;
}

/* ---------- ordens ---------- */
async function ordens(){
  const L0=window._ordens=await api("/api/ordens");
  const F={andamento:["Em andamento",o=>!["recebida","cancelada"].includes(o.status)],pendentes:["Precisam de mim",pendenteParaMim],semdoc:["Sem CTR",o=>temDoc(o)&&!o.ctr_numero],concluidas:["Concluídas",o=>o.status==="recebida"],todas:["Todas",()=>true]};
  const L=L0.filter(F[filtro][1]);
  return `<div class="head"><div><h1>${MENU[TIPO()].find(x=>x[0]==="ordens")[1]}</h1><p>Cada ordem acompanha uma caçamba do pedido até o destino.</p></div>
  <div class="actions">${TIPO()==="construtora"?'<button class="btn go" data-act="nova">Pedir caçamba</button>':""}</div></div>
  <div class="chips" role="group" aria-label="Filtrar">${Object.keys(F).map(k=>`<button class="chip ${k===filtro?"on":""}" data-f="${k}" aria-pressed="${k===filtro}">${F[k][0]}<b>${L0.filter(F[k][1]).length}</b></button>`).join("")}</div>
  <div class="tablewrap"><table><thead><tr><th>Ordem</th><th>Obra</th>${TIPO()!=="construtora"?"<th>Construtora</th>":"<th>Locadora</th>"}<th>Resíduo</th><th class="r">Tamanho</th><th>Caçamba</th><th>Situação</th><th>CTR</th><th>MTR</th><th>Atualizado</th></tr></thead><tbody>
  ${L.length?L.map(o=>`<tr data-os="${o.id}" tabindex="0"><td><strong>${o.codigo}</strong></td><td>${esc(o.obra.nome)}</td><td>${esc(TIPO()!=="construtora"?o.construtora:o.transportadora)}</td><td>Classe ${o.classe}</td><td class="r">${o.capacidade_m3} m³</td><td>${o.cacamba?`<span class="tag">${esc(o.cacamba)}</span>`:'<span style="color:var(--muted)">A definir</span>'}</td><td>${osPill(o)}</td><td>${docCell(o)}</td><td>${mtrCell(o)}</td><td>${fmt(o.atualizado_em)}</td></tr>`).join(""):`<tr><td colspan="10" class="empty">Nenhuma ordem neste filtro.</td></tr>`}
  </tbody></table></div>`;
}

/* ---------- caçambas ---------- */
async function cacambas(){
  const cs=await api("/api/cacambas");
  return `<div class="head"><div><h1>Caçambas</h1><p>Cada caçamba guarda o histórico de todas as viagens que já fez.</p></div></div>
  <div class="tablewrap"><table><thead><tr><th>Caçamba</th><th class="r">Tamanho</th><th>Situação</th><th>Onde está</th><th class="r">Dias na obra</th></tr></thead><tbody>
  ${cs.map(c=>`<tr data-cac="${c.id}" tabindex="0"><td><span class="tag">${esc(c.codigo)}</span></td><td class="r">${c.capacidade_m3} m³</td><td><span class="pill ${CAC_PILL[c.situacao]}">${CAC[c.situacao]}</span></td><td>${c.obra?esc(c.obra):(c.em_manutencao?"Oficina":"Pátio")}</td><td class="r">${c.dias_na_obra||"—"}</td></tr>`).join("")}
  </tbody></table></div>`;
}

/* ---------- relatório por obra ---------- */
async function relatorio(){
  const obras=await api("/api/obras");
  if(!obras.length) return `<div class="panel"><p class="empty">Nenhuma obra cadastrada.</p></div>`;
  if(!obraSel||!obras.some(o=>o.id===obraSel)) obraSel=obras[0].id;
  const r=await api(`/api/obras/${obraSel}/relatorio`), t=r.totais;
  const pend=t.ctr_pendente+t.mtr_pendente;
  window._rel=r;
  return `<div class="head"><div><h1>Relatório por obra</h1><p>Volumes, pesos, destinos e documentos de cada caçamba da obra.</p></div>
  <div class="actions"><label style="flex-direction:row;align-items:center;gap:8px" for="obraSel">Obra<select id="obraSel">${obras.map(x=>`<option value="${x.id}" ${x.id===obraSel?"selected":""}>${esc(x.nome)}</option>`).join("")}</select></label><button class="btn" data-act="copiar">Copiar relatório</button></div></div>
  <section class="panel">
    <div class="report-head"><div><h2>${esc(r.obra.nome)}</h2><p>${esc(r.obra.construtora)}, ${esc(r.obra.endereco)}, ${esc(r.obra.bairro)}, ${esc(r.obra.municipio)}${r.obra.grande_gerador?". Grande gerador: MTR obrigatório.":""}</p></div><span class="pill ${pend?"p-bad":"p-ok"}">${pend?pend+" documento"+(pend>1?"s":"")+" pendente"+(pend>1?"s":""):"Documentação em dia"}</span></div>
    <div class="figs">
      <div><b>${t.retiradas}</b><span>caçambas retiradas</span></div>
      <div><b>${num(t.volume_m3)} m³</b><span>volume declarado</span></div>
      <div><b>${t.massa_kg?num(t.massa_kg/1000)+" t":"—"}</b><span>pesado no destino</span></div>
      <div><b>${t.comprovadas}</b><span>viagens comprovadas</span></div>
      <div><b>${t.em_andamento}</b><span>na obra ou pedidas</span></div>
    </div>
    <p class="hint">Volume e peso ficam separados. O peso só entra quando houve pesagem na balança do destino.</p>
  </section>
  <div class="tablewrap"><table><thead><tr><th>Ordem</th><th>Caçamba</th><th>Resíduo</th><th class="r">Volume</th><th class="r">Peso</th><th>Destino</th><th>CTR</th><th>MTR</th><th>Situação</th></tr></thead><tbody>
  ${r.ordens.map(x=>`<tr data-os="${x.id}" tabindex="0"><td><strong>${x.codigo}</strong></td><td>${x.cacamba?`<span class="tag">${esc(x.cacamba)}</span>`:"—"}</td><td>Classe ${x.classe}</td><td class="r">${x.volume_m3?num(x.volume_m3)+" m³":"—"}</td><td class="r">${x.massa_kg?num(x.massa_kg)+" kg":"—"}</td><td>${esc(x.destinador||"—")}</td><td>${docCell(x)}</td><td>${mtrCell(x)}</td><td>${osPill(x)}</td></tr>`).join("")}
  </tbody></table></div>`;
}

/* ---------- app do motorista ---------- */
async function appMotorista(){
  const L=window._ordens=await api("/api/ordens");
  const ms=MOTORISTA()?[{id:EU.motorista_id,nome:EU.nome,placa:(L.find(o=>o.motorista)||{motorista:{}}).motorista.placa||""}]:await api("/api/motoristas");
  if(!drvSel||!ms.some(m=>m.id===drvSel)) drvSel=ms[0]&&ms[0].id;
  const m=ms.find(x=>x.id===drvSel)||{};
  const T=L.filter(o=>o.motorista&&o.motorista.id===drvSel&&["aceito","instalada"].includes(o.status));
  if(NO_CELULAR()) return `<div class="ph-body drv-real">${drvScreen(m,T,L)}</div>${avisoInstalar()}`;
  const rede=MOTORISTA()?null:await api("/api/rede").catch(()=>null);
  return `<div class="head"><div><h1>${MOTORISTA()?"Minhas viagens":"App do motorista"}</h1><p>${MOTORISTA()?"Suas entregas e retiradas de hoje.":"É assim que o motorista vê no celular. Cada motorista também tem login próprio."}</p></div>
  <div class="actions">${MOTORISTA()?"":`<label style="flex-direction:row;align-items:center;gap:8px" for="drvSel">Ver como<select id="drvSel">${ms.map(x=>`<option value="${x.id}" ${x.id===drvSel?"selected":""}>${esc(x.nome)}</option>`).join("")}</select></label>`}</div></div>
  <div class="drv">
    <div class="phone big"><div class="phone-in"><div class="ph-bar"><b>${new Date().toLocaleTimeString("pt-BR",{hour:"2-digit",minute:"2-digit"})}</b><span>${esc(m.placa||"")}</span></div><div class="ph-body">${drvScreen(m,T,L)}</div></div></div>
    <div class="drv-side"><h2>O que acontece quando ele confirma</h2>
      <ol><li>A caçamba muda de situação no painel da locadora.</li><li>A construtora vê que a caçamba chegou ou saiu da obra.</li><li>Na instalação, o prazo combinado começa a contar.</li><li>Na retirada, o sistema avisa se falta o CTR.</li></ol>
      <p class="hint">${MOTORISTA()?"Tire a foto sempre: ela protege você e a locadora se houver reclamação sobre onde a caçamba ficou.":"Para gerar novas tarefas, entre como construtora, peça uma caçamba e depois aceite o pedido como locadora escolhendo este motorista."}</p>
      ${MOTORISTA()?avisoInstalar():painelCelular(rede)}</div>
  </div>`;
}
/* ---------- app instalável (PWA) ---------- */
let pedidoInstalar=null;
const APP_ABERTO=()=>matchMedia("(display-mode: standalone)").matches||navigator.standalone===true;
const NO_CELULAR=()=>MOTORISTA()&&(APP_ABERTO()||matchMedia("(max-width:700px)").matches);
const IOS=/iphone|ipad|ipod/i.test(navigator.userAgent);
window.addEventListener("beforeinstallprompt",e=>{e.preventDefault();pedidoInstalar=e;if(location.hash==="#app-motorista")rerender();});
window.addEventListener("appinstalled",()=>{pedidoInstalar=null;toast("App instalado. Ele já está na tela inicial.");});
if("serviceWorker" in navigator&&window.isSecureContext) navigator.serviceWorker.register("/sw.js").catch(()=>{});
window.addEventListener("offline",()=>toast("Sem internet. Os registros só são enviados quando a conexão voltar."));
window.addEventListener("online",()=>toast("Conexão de volta."));
function avisoInstalar(){
  if(APP_ABERTO()) return "";
  if(pedidoInstalar) return `<div class="instalar"><div><strong>Instale o app no celular</strong><span>Abre direto nas suas viagens, em tela cheia, como um aplicativo.</span></div><button class="btn go" data-act="instalar">Instalar app</button></div>`;
  if(IOS) return `<div class="instalar"><div><strong>Instale o app no iPhone</strong><span>No Safari, toque em Compartilhar e depois em "Adicionar à Tela de Início".</span></div></div>`;
  if(!window.isSecureContext) return `<div class="instalar"><div><strong>Para instalar o app</strong><span>O celular só instala apps de endereços seguros. Veja no README do projeto o passo a passo para o teste na rede de casa. Enquanto isso, dá para usar por aqui mesmo.</span></div></div>`;
  return `<div class="instalar"><div><strong>Para instalar o app</strong><span>No menu do navegador, toque em "Instalar app" ou "Adicionar à tela inicial".</span></div></div>`;
}
function painelCelular(rede){
  const ends=rede&&rede.enderecos||[];
  return `<div class="instalar"><div><strong>Abrir no celular do motorista</strong>
    <span>Ligue o sistema pelo <b>INICIAR_CELULAR.bat</b>, conecte o celular no mesmo Wi-Fi e abra ${ends.length?`<b class="tag">http://${esc(ends[0])}:${location.port||8000}</b>`:"o endereço que aparece na janela preta"}. Entre com a conta do motorista.</span></div></div>`;
}
function drvScreen(m,T,L){
  if(drvTask){
    const o=L.find(x=>x.id===drvTask); if(!o){drvTask=null;return drvScreen(m,T,L);}
    const inst=o.status==="aceito";
    return `<button class="btn ghost" style="align-self:flex-start;padding-left:0" data-drvback="1">Voltar às tarefas</button>
    <p class="k">${o.codigo}, caçamba ${esc(o.cacamba)}</p><h4>${inst?"Instalar":"Retirar"} em ${esc(o.obra.bairro)}</h4><p>${esc(o.obra.nome)}<br>${esc(o.obra.endereco)}</p>
    <form class="drv-form" id="drvForm">
      <label class="shot-in" id="shotBox"><input type="file" accept="image/*" capture="environment" id="d-foto"><span id="shotTxt">Tirar foto da caçamba</span></label>
      ${inst?`<label for="d-obs">Observação<textarea id="d-obs" placeholder="Ex.: na frente do portão"></textarea></label>`:`
      <div class="fields"><label for="d-vol">Volume (m³)<input type="number" id="d-vol" min="0.5" step="0.5" value="${o.capacidade_m3}"></label><label for="d-cls">Classe<select id="d-cls">${"ABCD".split("").map(c=>`<option ${c===o.classe?"selected":""}>${c}</option>`).join("")}</select></label></div>
      <label for="d-dest">Destino<select id="d-dest">${EMPRESAS.filter(e=>e.tipo==="destinador").map(d=>`<option value="${d.id}">${esc(destNome(d))}</option>`).join("")}</select></label>
      <label for="d-ctr">Número do CTR<input id="d-ctr" placeholder="Se já foi emitido, ${exemplo("ctr")}"></label>`}
      <button class="btn go block" type="submit">${inst?"Confirmar instalação":"Confirmar retirada"}</button>
    </form>`;
  }
  return `<p class="k">Olá, ${esc((m.nome||"").split(" ")[0])}</p><h4>${T.length?T.length+" tarefa"+(T.length>1?"s":"")+" hoje":"Sem tarefas agora"}</h4>
  ${T.length?T.map(o=>{const inst=o.status==="aceito";const s=inst?"reservada":(o.dias_na_obra>PRAZO?"prazo_vencido":"na_obra");
    return `<div class="task">${cacSVGs(o.cacamba,s,o.capacidade_m3)}<div><span class="what">${inst?"Instalar":"Retirar"}${!inst&&o.dias_na_obra>PRAZO?", prazo vencido":""}</span><strong>${esc(o.obra.nome)}</strong><span>${esc(o.obra.endereco)}, ${esc(o.obra.bairro)}</span></div><button class="btn go block" data-drv="${o.id}">${inst?"Instalar":"Retirar"} caçamba ${esc(o.cacamba)}</button></div>`}).join(""):
  `<p>Novas entregas aparecem aqui quando a locadora aceitar um pedido e escolher você como motorista.</p>`}`;
}
function bindDrv(){
  const f=$("#drvForm"); if(!f) return;
  $("#d-foto").onchange=e=>{const file=e.target.files[0];if(file){$("#shotBox").classList.add("has");$("#shotTxt").textContent="Foto anexada: "+file.name;}};
  f.onsubmit=async e=>{e.preventDefault();
    const o=(window._ordens||[]).find(x=>x.id===drvTask); const file=$("#d-foto").files[0];
    try{
      const inst=o.status==="aceito";
      if(inst) await post(`/api/ordens/${o.id}/instalar`,{observacao:$("#d-obs").value.trim()});
      else await post(`/api/ordens/${o.id}/retirar`,{volume_m3:+$("#d-vol").value,classe:$("#d-cls").value,destinador_id:+$("#d-dest").value,ctr_numero:$("#d-ctr").value.trim()});
      try{await enviarArquivo(o.id,inst?"foto_instalacao":"foto_retirada",file);}catch(err){toast("Registrado, mas a foto não foi aceita: "+err.message);drvTask=null;await rerender();return;}
      toast(o.status==="aceito"?"Instalação registrada. Já aparece no painel.":"Retirada registrada. Já aparece no painel."); drvTask=null; await rerender();
    }catch(err){toast(err.message);}
  };
}

/* ---------- cadastros ---------- */
const ABAS={obras:"Obras",cacambas:"Caçambas",motoristas:"Motoristas",usuarios:"Usuários"};
let aba=null;
function abasDe(){
  const t=TIPO(), adm=EU.papel==="admin", l=[];
  if(t==="construtora") l.push("obras");
  if(t==="transportadora") l.push("cacambas","motoristas");
  if(adm) l.push("usuarios");
  return l;
}
async function cadastros(){
  const abas=abasDe(); if(!abas.includes(aba)) aba=abas[0];
  let corpo="";
  if(aba==="obras"){
    const obras=await api("/api/obras");
    corpo=`<div class="tablewrap"><table><thead><tr><th>Obra</th><th>Endereço</th><th>Bairro</th><th>Município</th><th>Grande gerador</th><th></th></tr></thead><tbody>
    ${obras.map(o=>`<tr><td><strong>${esc(o.nome)}</strong></td><td>${esc(o.endereco)}</td><td>${esc(o.bairro)}</td><td>${esc(o.municipio)}</td><td>${o.grande_gerador?'<span class="pill p-warn">Sim, MTR obrigatório</span>':"Não"}</td><td class="r"><button class="btn sm" data-cad="obra" data-id="${o.id}">Editar</button></td></tr>`).join("")||`<tr><td colspan="6" class="empty">Nenhuma obra ainda.</td></tr>`}
    </tbody></table></div>`;
    window._cad=obras;
  }else if(aba==="cacambas"){
    const cs=await api("/api/cacambas");
    corpo=`<div class="tablewrap"><table><thead><tr><th>Caçamba</th><th class="r">Tamanho</th><th>Situação</th><th></th></tr></thead><tbody>
    ${cs.map(c=>`<tr><td><span class="tag">${esc(c.codigo)}</span></td><td class="r">${c.capacidade_m3} m³</td><td><span class="pill ${CAC_PILL[c.situacao]}">${CAC[c.situacao]}</span></td><td class="r"><button class="btn sm" data-cad="cacamba" data-id="${c.id}">Editar</button> <button class="btn sm" data-tog="cacamba" data-id="${c.id}">${c.ativa?"Tirar da frota":"Voltar à frota"}</button></td></tr>`).join("")}
    </tbody></table></div><p class="hint">Tirar da frota não apaga o histórico: as viagens antigas continuam no relatório.</p>`;
    window._cad=cs;
  }else if(aba==="motoristas"){
    const ms=await api("/api/motoristas/todos");
    corpo=`<div class="tablewrap"><table><thead><tr><th>Motorista</th><th>Placa</th><th>Login no app</th><th>Situação</th><th></th></tr></thead><tbody>
    ${ms.map(m=>`<tr><td><strong>${esc(m.nome)}</strong></td><td><span class="tag">${esc(m.placa)}</span></td><td>${m.tem_login?'<span class="pill p-ok">Tem login</span>':'<span class="pill p-idle">Sem login</span>'}</td><td>${m.ativo?'<span class="pill p-ok">Ativo</span>':'<span class="pill p-idle">Desativado</span>'}</td><td class="r"><button class="btn sm" data-cad="motorista" data-id="${m.id}">Editar</button> <button class="btn sm" data-tog="motorista" data-id="${m.id}">${m.ativo?"Desativar":"Reativar"}</button></td></tr>`).join("")}
    </tbody></table></div><p class="hint">Para o motorista usar o app, crie um usuário com papel "motorista" na aba Usuários.</p>`;
    window._cad=ms;
  }else if(aba==="usuarios"){
    const us=await api("/api/usuarios");
    corpo=`<div class="tablewrap"><table><thead><tr><th>Nome</th><th>E-mail</th><th>Papel</th><th>Situação</th><th></th></tr></thead><tbody>
    ${us.map(x=>`<tr><td><strong>${esc(x.nome)}</strong>${x.id===EU.id?" (você)":""}</td><td>${esc(x.email)}</td><td>${PAPEL[x.papel]}</td><td>${x.ativo?'<span class="pill p-ok">Ativo</span>':'<span class="pill p-idle">Desativado</span>'}</td><td class="r"><button class="btn sm" data-cad="usuario" data-id="${x.id}">Editar</button>${x.id===EU.id?"":` <button class="btn sm" data-tog="usuario" data-id="${x.id}" data-ativo="${x.ativo?1:0}">${x.ativo?"Desativar":"Reativar"}</button>`}</td></tr>`).join("")}
    </tbody></table></div><p class="hint">Administrador gerencia usuários. Operador faz o trabalho do dia a dia. Motorista só vê as viagens dele.</p>`;
    window._cad=us;
  }
  const incluir={obras:"Incluir obra",cacambas:"Incluir caçamba",motoristas:"Incluir motorista",usuarios:"Incluir usuário"}[aba];
  const tipoCad={obras:"obra",cacambas:"cacamba",motoristas:"motorista",usuarios:"usuario"}[aba];
  return `<div class="head"><div><h1>${abas.length>1?"Cadastros":ABAS[aba]}</h1><p>${esc(EU.empresa.nome)}</p></div><div class="actions"><button class="btn go" data-cad="${tipoCad}">${incluir}</button></div></div>
  ${abas.length>1?`<div class="chips" role="tablist">${abas.map(a=>`<button class="chip ${a===aba?"on":""}" data-aba="${a}" role="tab" aria-selected="${a===aba}">${ABAS[a]}</button>`).join("")}</div>`:""}
  ${corpo}`;
}
function formCadastro(tipo,id){
  const x=id?(window._cad||[]).find(i=>i.id===id):null;
  let titulo="",campos="",enviar;
  if(tipo==="obra"){
    titulo=x?"Editar obra":"Incluir obra";
    campos=`<label for="c-nome">Nome da obra<input id="c-nome" required minlength="3" value="${esc(x?.nome||"")}" placeholder="Ex.: Residencial Jardim Botânico"></label>
    <label for="c-end">Endereço<input id="c-end" required minlength="5" value="${esc(x?.endereco||"")}" placeholder="Rua e número"></label>
    <div class="fields"><label for="c-bairro">Bairro<input id="c-bairro" required minlength="2" value="${esc(x?.bairro||"")}"></label>
    <label for="c-mun">Município<input id="c-mun" required value="${esc(x?.municipio||"Jundiaí")}"></label></div>
    <label class="check" for="c-gg"><input type="checkbox" id="c-gg" ${x?.grande_gerador?"checked":""}> Grande gerador de resíduos (a obra é obrigada a emitir MTR)</label>`;
    enviar=()=>{const d={nome:$("#c-nome").value,endereco:$("#c-end").value,bairro:$("#c-bairro").value,municipio:$("#c-mun").value,grande_gerador:$("#c-gg").checked};
      return x?api(`/api/obras/${x.id}`,{method:"PUT",body:JSON.stringify(d)}):post("/api/obras",d);};
  }else if(tipo==="cacamba"){
    titulo=x?`Editar caçamba ${esc(x.codigo)}`:"Incluir caçamba";
    campos=`<div class="fields"><label for="c-cod">Código pintado na caçamba<input id="c-cod" required maxlength="20" value="${esc(x?.codigo||"")}" placeholder="Ex.: C09"></label>
    <label for="c-cap">Tamanho (m³)<select id="c-cap">${[3,4,5,6,7,10].map(v=>`<option ${v===(x?.capacidade_m3||4)?"selected":""}>${v}</option>`).join("")}</select></label></div>
    <p class="hint" style="margin:0">Use o mesmo número que está pintado na chapa. Ele não pode se repetir na sua frota.</p>`;
    enviar=()=>{const d={codigo:$("#c-cod").value,capacidade_m3:+$("#c-cap").value};
      return x?api(`/api/cacambas/${x.id}`,{method:"PUT",body:JSON.stringify(d)}):post("/api/cacambas",d);};
  }else if(tipo==="motorista"){
    titulo=x?"Editar motorista":"Incluir motorista";
    campos=`<label for="c-nome">Nome completo<input id="c-nome" required minlength="3" value="${esc(x?.nome||"")}"></label>
    <label for="c-placa">Placa do caminhão<input id="c-placa" required value="${esc(x?.placa||"")}" placeholder="${exemplo("placa")}" style="text-transform:uppercase"></label>
    <p class="hint" style="margin:0">${avisoPadrao("placa")}</p>`;
    enviar=()=>{const d={nome:$("#c-nome").value,placa:$("#c-placa").value};
      return x?api(`/api/motoristas/${x.id}`,{method:"PUT",body:JSON.stringify(d)}):post("/api/motoristas",d);};
  }else if(tipo==="usuario"){
    titulo=x?`Editar ${esc(x.nome)}`:"Incluir usuário";
    const papeis=["admin","operador"].concat(TIPO()==="transportadora"&&!x?["motorista"]:[]);
    campos=x?`<label for="c-nome">Nome<input id="c-nome" required minlength="3" value="${esc(x.nome)}"></label>
      ${x.papel==="motorista"||x.id===EU.id?"":`<label for="c-papel">Papel<select id="c-papel">${["admin","operador"].map(p=>`<option value="${p}" ${p===x.papel?"selected":""}>${PAPEL[p]}</option>`).join("")}</select></label>`}
      <label for="c-senha">Nova senha (deixe em branco para manter)<input id="c-senha" type="password" autocomplete="new-password" minlength="8"></label>
      <p class="hint" style="margin:0">Se trocar a senha, a pessoa sai do sistema em todos os aparelhos e entra de novo com a senha nova.</p>`
     :`<div class="fields"><label for="c-nome">Nome<input id="c-nome" required minlength="3"></label>
      <label for="c-email">E-mail<input id="c-email" type="email" required autocomplete="off"></label></div>
      <div class="fields"><label for="c-papel">Papel<select id="c-papel">${papeis.map(p=>`<option value="${p}">${PAPEL[p]}</option>`).join("")}</select></label>
      <label for="c-senha">Senha inicial<input id="c-senha" type="password" required minlength="8" autocomplete="new-password"></label></div>
      <label for="c-mot" id="c-mot-l" hidden>Qual motorista da frota é essa pessoa<select id="c-mot"></select></label>
      <p class="hint" style="margin:0">A senha precisa ter pelo menos 8 caracteres, com letras e números. Passe para a pessoa e peça para ela trocar em "Minha conta".</p>`;
    enviar=()=>{
      if(x){const d={nome:$("#c-nome").value};if($("#c-papel"))d.papel=$("#c-papel").value;if($("#c-senha").value)d.nova_senha=$("#c-senha").value;
        return api(`/api/usuarios/${x.id}`,{method:"PATCH",body:JSON.stringify(d)});}
      const d={nome:$("#c-nome").value,email:$("#c-email").value,papel:$("#c-papel").value,senha:$("#c-senha").value};
      if(d.papel==="motorista") d.motorista_id=+$("#c-mot").value;
      return post("/api/usuarios",d);};
  }
  openD(dtop(titulo,esc(EU.empresa.nome))+`<form id="f-cad">${campos}<div class="dact"><button type="button" class="btn" data-act="fechar">Cancelar</button><button class="btn go" type="submit">Salvar</button></div></form>`);
  if(tipo==="usuario"&&!x&&$("#c-papel")){
    $("#c-papel").onchange=async e=>{const mot=e.target.value==="motorista";$("#c-mot-l").hidden=!mot;
      if(mot&&!$("#c-mot").options.length){const ms=(await api("/api/motoristas/todos")).filter(m=>m.ativo&&!m.tem_login);
        $("#c-mot").innerHTML=ms.length?ms.map(m=>`<option value="${m.id}">${esc(m.nome)}, ${esc(m.placa)}</option>`).join(""):'<option value="">Todos os motoristas já têm login</option>';}};
  }
  $("#f-cad").onsubmit=async e=>{e.preventDefault();try{await enviar();closeD();toast("Salvo.");await rerender();}catch(err){toast(err.message);}};
}
async function alternarCadastro(tipo,id,ativo){
  const rota={cacamba:`/api/cacambas/${id}/ativa`,motorista:`/api/motoristas/${id}/ativo`}[tipo];
  if(rota) await post(rota);
  else await api(`/api/usuarios/${id}`,{method:"PATCH",body:JSON.stringify({ativo:ativo!=="1"})});
  toast("Atualizado."); await rerender();
}

/* ---------- simulação de mercado (MiroFish) ---------- */
function mdHtml(md){
  const linhas=String(md||"").replace(/\r/g,"").split("\n"); let out="", lista=false;
  const inl=t=>esc(t).replace(/\*\*(.+?)\*\*/g,"<b>$1</b>").replace(/`(.+?)`/g,"<code>$1</code>");
  for(const l of linhas){
    const h=l.match(/^(#{1,4})\s+(.*)/), li=l.match(/^\s*[-*]\s+(.*)/);
    if(!li&&lista){out+="</ul>";lista=false;}
    if(h){const n=Math.min(4,h[1].length+1);out+=`<h${n} style="margin:18px 0 6px">${inl(h[2])}</h${n}>`;}
    else if(li){if(!lista){out+="<ul>";lista=true;}out+=`<li>${inl(li[1])}</li>`;}
    else if(l.trim().startsWith(">")) out+=`<blockquote style="margin:8px 0;padding-left:12px;border-left:3px solid var(--amarelo);color:var(--muted)">${inl(l.replace(/^\s*>\s?/,""))}</blockquote>`;
    else if(l.trim()) out+=`<p style="margin:6px 0;max-width:80ch">${inl(l)}</p>`;
  }
  return out+(lista?"</ul>":"");
}
const pega=(o,...ks)=>{for(const k of ks){if(o&&o[k]!=null&&o[k]!=="")return o[k];}return "";};
async function simulacao(){
  const r=await api("/api/simulacao");
  const cab=`<div class="head"><div><h1>Simulação de mercado</h1><p>Como locadoras, construtoras e destinos de Jundiaí reagiriam ao sistema, simulado pelo MiroFish com agentes de IA.</p></div>
  <div class="actions"><a class="btn" href="${esc(r.mirofish_url)}" target="_blank" rel="noopener">Abrir o MiroFish</a></div></div>
  <div class="api-note">Isto é uma simulação feita por IA, rodando no seu computador. Serve para levantar hipóteses e preparar perguntas, não substitui conversar com locadoras e construtoras de verdade.</div>`;
  if(!r.existe) return cab+`<section class="panel"><h2>Nenhuma simulação ainda</h2><p>Ligue o MiroFish com <b>INICIAR_MIROFISH.bat</b> e depois rode <b>RODAR_SIMULACAO.bat</b>, os dois na pasta RCC-Isgroi. O resultado aparece aqui.</p></section>`;
  return cab+`
  ${r.relatorio?`<section class="panel"><h2>Relatório da simulação</h2><div>${mdHtml(r.relatorio)}</div></section>`:`<section class="panel"><h2>Relatório ainda não gerado</h2><p class="hint">A simulação pode estar rodando. Veja o andamento abaixo.</p></section>`}
  ${r.perfis&&r.perfis.length?`<section class="panel"><h2>Agentes simulados <small>${r.perfis.length}</small></h2><div class="alerts">${r.perfis.map(p=>`<div class="alert"><i class="i-info"></i><div><strong>${esc(pega(p,"name","realname","username","user_name"))}</strong><span>${esc(String(pega(p,"profession","entity_type","persona","bio","description")).slice(0,220))}</span></div></div>`).join("")}</div></section>`:""}
  ${r.posts&&r.posts.length?`<section class="panel"><h2>O que os agentes publicaram <small>${r.posts.length}</small></h2><div class="alerts">${r.posts.map(p=>`<div class="alert"><i class="i-warn"></i><div><strong>${esc(pega(p,"user_name","agent_name","name","author","user_id"))}</strong><span>${esc(String(pega(p,"content","text","title","body")).slice(0,500))}</span></div></div>`).join("")}</div></section>`:""}
  <section class="panel"><h2>Andamento</h2><pre style="white-space:pre-wrap;font-size:13px;margin:0;max-height:320px;overflow:auto">${esc(r.log||"")}</pre></section>`;
}

/* ---------- minha conta ---------- */
async function conta(){
  return `<div class="head"><div><h1>Minha conta</h1><p>${esc(EU.empresa.nome)}</p></div></div>
  <div class="split"><section class="panel"><h2>Seus dados</h2><dl class="kv"><dt>Nome</dt><dd>${esc(EU.nome)}</dd><dt>E-mail</dt><dd>${esc(EU.email)}</dd><dt>Papel</dt><dd>${PAPEL[EU.papel]}</dd><dt>Empresa</dt><dd>${esc(EU.empresa.nome)}${EU.empresa.categoria?", "+esc(EU.empresa.categoria.replace("_"," ")):""}</dd><dt>Município</dt><dd>${esc(EU.empresa.municipio)}</dd></dl>
  <p class="hint">Para mudar nome ou e-mail, peça ao administrador da sua empresa.</p></section>
  <section class="panel"><h2>Trocar senha</h2><form id="f-senha">
    <label for="s-atual">Senha atual<input id="s-atual" type="password" required autocomplete="current-password"></label>
    <label for="s-nova">Nova senha<input id="s-nova" type="password" required minlength="8" autocomplete="new-password"></label>
    <label for="s-conf">Repita a nova senha<input id="s-conf" type="password" required minlength="8" autocomplete="new-password"></label>
    <p class="hint" style="margin:0">Pelo menos 8 caracteres, com letras e números.</p>
    <div class="dact"><button class="btn go" type="submit">Trocar senha</button></div></form></section></div>`;
}
function bindConta(){
  const f=$("#f-senha"); if(!f) return;
  f.onsubmit=async e=>{e.preventDefault();
    if($("#s-nova").value!==$("#s-conf").value){toast("As duas senhas novas não são iguais.");return;}
    try{await post("/api/auth/senha",{atual:$("#s-atual").value,nova:$("#s-nova").value});f.reset();toast("Senha trocada.");}catch(err){toast(err.message);}};
}

/* ---------- diálogos ---------- */
function openD(html){$("#dialog").innerHTML=html;$("#overlay").classList.add("open");const f=$("#dialog").querySelector("select,input,textarea,.btn.go");if(f)f.focus();}
function closeD(){$("#overlay").classList.remove("open");}
function toast(t){const e=$("#toast");e.textContent=t;e.style.display="block";clearTimeout(toast.t);toast.t=setTimeout(()=>e.style.display="none",3600);}
const dtop=(t,s)=>`<div class="dtop"><div><h2 id="dlgTitle">${t}</h2>${s?`<p>${s}</p>`:""}</div><button class="btn sm" data-act="fechar">Fechar</button></div>`;

async function abrirOS(id){
  let o,d,arqs;
  try{[o,d,arqs]=await Promise.all([api(`/api/ordens/${id}`),api(`/api/ordens/${id}/documentos`),api(`/api/ordens/${id}/arquivos`)]);}catch(e){toast(e.message);return;}
  window._osAberta=id;
  const i=ETAPAS.indexOf(o.status);
  const T=TIPO(), b=[];
  if(MOTORISTA()){ if(["aceito","instalada"].includes(o.status)) b.push(`<button class="btn go" data-drv="${o.id}">${o.status==="aceito"?"Instalar":"Retirar"} pelo app</button>`); }
  else if(T==="transportadora"){
    const prox={solicitado:"Aceitar e escolher caçamba",aceito:"Registrar instalação",instalada:"Registrar retirada"}[o.status];
    if(temDoc(o)&&!o.ctr_numero) b.push(`<button class="btn" data-ctr="${o.id}">Anexar CTR</button>`);
    if(temDoc(o)&&o.ctr_numero) b.push(`<button class="btn" data-ctrfix="${o.id}">Corrigir CTR</button>`);
    if(prox) b.push(`<button class="btn go" data-step="${o.id}">${prox}</button>`);
  }
  if(T==="destinador"&&!MOTORISTA()&&o.status==="recebida"&&!o.cdf_numero&&(o.mtr_numero||o.mtr_exigido)) b.push(`<button class="btn go" data-cdf="${o.id}">Registrar CDF</button>`);
  if(T==="destinador"&&!MOTORISTA()&&o.cdf_numero) b.push(`<button class="btn" data-cdffix="${o.id}">Corrigir CDF</button>`);
  if(T==="construtora"&&["aceito","instalada","retirada"].includes(o.status)&&!o.mtr_numero) b.push(`<button class="btn ${o.mtr_exigido?"go":""}" data-mtr="${o.id}">Gerar MTR (simulação)</button>`);
  if(o.mtr_numero) b.unshift(`<button class="btn" data-vermtr="${o.id}">Ver MTR</button>`);
  if(T==="destinador"&&o.status==="retirada") b.push(`<button class="btn go" data-step="${o.id}">Confirmar recebimento</button>`);
  if(T!=="destinador"&&!MOTORISTA()&&["solicitado","aceito"].includes(o.status)) b.unshift(`<button class="btn" data-cancel="${o.id}">Cancelar ordem</button>`);
  openD(dtop(`${o.codigo}, ${esc(o.obra.nome)}`,`${esc(o.obra.endereco)}, ${esc(o.obra.bairro)}, ${esc(o.obra.municipio)}`)+`
  ${o.status==="cancelada"?'<p><span class="pill p-idle">Ordem cancelada</span></p>':`<div class="track">${ETAPAS.map((e,k)=>`<div class="${k<=i?"done":""} ${k===i?"now":""}">${ETAPA[e]}</div>`).join("")}</div>`}
  <dl class="kv">
    <dt>Construtora</dt><dd>${esc(o.construtora)}</dd>
    <dt>Locadora</dt><dd>${esc(o.transportadora)}</dd>
    <dt>Resíduo</dt><dd>${esc(CLASSE_NOME[o.classe])}</dd>
    <dt>Caçamba</dt><dd>${o.cacamba?`<span class="tag">${esc(o.cacamba)}</span>, ${o.capacidade_m3} m³`:`Ainda não escolhida, pedido de ${o.capacidade_m3} m³`}</dd>
    <dt>Motorista</dt><dd>${o.motorista?`${esc(o.motorista.nome)}, caminhão ${esc(o.motorista.placa)}`:"—"}</dd>
    ${o.status==="instalada"?`<dt>Na obra há</dt><dd>${o.dias_na_obra} dia(s)</dd>`:""}
    ${o.volume_m3?`<dt>Volume declarado</dt><dd>${num(o.volume_m3)} m³</dd>`:""}
    ${o.massa_kg?`<dt>Peso na balança</dt><dd>${num(o.massa_kg)} kg</dd>`:""}
    ${o.destinador?`<dt>Destino</dt><dd>${esc(o.destinador)}</dd>`:""}
    ${o.cdf_numero?`<dt>CDF</dt><dd>${esc(o.cdf_numero)}</dd>`:""}
    ${o.divergencia?`<dt>Divergência</dt><dd>${esc(o.divergencia)}</dd>`:""}
  </dl>
  <h3 class="sec">Documentos desta viagem</h3>
  <div class="alerts">${d.documentos.map(x=>{const val=x.sigla==="CTR"?o.ctr_numero:x.sigla==="MTR"?o.mtr_numero:null;
    return `<div class="alert"><i class="${val?"i-ok":x.situacao==="exigido"?"i-bad":"i-info"}"></i><div><strong>${x.sigla}${val?": "+esc(val):""}</strong><span>${esc(x.motivo)}</span></div><span class="pill ${val?"p-ok":SIT_DOC[x.situacao][0]}">${val?"Anexado":SIT_DOC[x.situacao][1]}</span></div>`}).join("")}</div>
  <p class="hint" style="margin:0">${esc(d.aviso)} Regras ${esc(d.versao_regras)}.</p>
  <h3 class="sec">Arquivos <small style="font-weight:400;color:var(--muted)">${arqs.length}</small></h3>
  ${arqs.length?`<div class="alerts">${arqs.map(a=>`<div class="alert"><i class="i-info"></i><div><strong>${NOME_ANEXO[a.tipo]||esc(a.tipo)}</strong><span>${esc(a.nome)}, ${Math.max(1,Math.round(a.tamanho/1024))} KB, por ${esc(a.enviado_por)}, ${fmt(a.quando)}</span></div><button class="btn sm" data-arq="${a.id}" data-nome="${esc(a.nome)}" data-fmt="${a.formato}">Ver</button></div>`).join("")}</div>`:'<p class="empty" style="padding:0">Nenhuma foto ou PDF ainda.</p>'}
  <h3 class="sec">Histórico</h3>
  ${o.historico?`<p class="lacre ${o.historico.integro?"ok":"bad"}"><i class="${o.historico.integro?"i-ok":"i-bad"}"></i>${esc(o.historico.mensagem)}</p>`:""}
  <ul class="timeline">${o.eventos.map(e=>`<li><strong>${ETAPA_LONGA[e.tipo]||esc(e.tipo)}</strong><small>${fmt(e.quando)}, por ${esc(e.autor)}${e.detalhe?". "+esc(e.detalhe):""}</small></li>`).join("")}</ul>
  <div class="dact">${b.join("")}</div>`);
}

async function passo(id){
  const o=await api(`/api/ordens/${id}`);
  let titulo="", body="", montar;
  if(o.status==="solicitado"){
    const [cs,ms]=await Promise.all([api("/api/cacambas"),api("/api/motoristas")]);
    const livres=cs.filter(c=>c.situacao==="disponivel");
    if(!livres.length){toast("Nenhuma caçamba livre no pátio. Libere uma da manutenção ou aguarde uma retirada.");return;}
    const ok=livres.filter(c=>c.capacidade_m3===o.capacidade_m3), out=livres.filter(c=>c.capacidade_m3!==o.capacidade_m3);
    titulo="Aceitar e escolher caçamba";
    body=`<label for="f-cac">Caçamba livre no pátio<select id="f-cac">${ok.map(c=>`<option value="${c.id}">${esc(c.codigo)}, ${c.capacidade_m3} m³</option>`).join("")}${out.length?`<optgroup label="Outro tamanho">${out.map(c=>`<option value="${c.id}">${esc(c.codigo)}, ${c.capacidade_m3} m³</option>`).join("")}</optgroup>`:""}</select></label>
    <label for="f-mot">Motorista<select id="f-mot">${ms.map(m=>`<option value="${m.id}">${esc(m.nome)}, caminhão ${esc(m.placa)}</option>`).join("")}</select></label>`;
    montar=()=>["aceitar",{cacamba_id:+$("#f-cac").value,motorista_id:+$("#f-mot").value}];
  }else if(o.status==="aceito"){
    titulo="Registrar instalação";
    body=`<label for="f-foto">Foto da caçamba instalada<input type="file" id="f-foto" accept="image/*"></label>
    <label for="f-obs">Observação<textarea id="f-obs" placeholder="Ex.: deixada no recuo, sem ocupar a calçada"></textarea></label>
    <p class="hint">No dia a dia, quem registra é o motorista, pelo app no celular.</p>`;
    montar=()=>["instalar",{observacao:$("#f-obs").value.trim()},["foto_instalacao",$("#f-foto").files[0]]];
  }else if(o.status==="instalada"){
    titulo="Registrar retirada";
    body=`<div class="fields"><label for="f-vol">Volume estimado (m³)<input type="number" id="f-vol" min="0.5" step="0.5" value="${o.capacidade_m3}" required></label>
    <label for="f-cls">Classe do resíduo<select id="f-cls">${"ABCD".split("").map(c=>`<option value="${c}" ${c===o.classe?"selected":""}>${CLASSE_NOME[c]}</option>`).join("")}</select></label></div>
    <label for="f-dest">Destino<select id="f-dest">${EMPRESAS.filter(e=>e.tipo==="destinador").map(d=>`<option value="${d.id}">${esc(destNome(d))}</option>`).join("")}</select></label>
    <label for="f-ctr">Número do CTR<input id="f-ctr" placeholder="Em branco se ainda não emitiu, ${exemplo("ctr")}"></label>
    <p class="hint" style="margin:0">${avisoPadrao("ctr")}</p>
    <label for="f-foto">Foto da caçamba cheia (opcional)<input type="file" id="f-foto" accept="image/jpeg,image/png"></label>`;
    montar=()=>["retirar",{volume_m3:+$("#f-vol").value,classe:$("#f-cls").value,destinador_id:+$("#f-dest").value,ctr_numero:$("#f-ctr").value.trim()},["foto_retirada",$("#f-foto").files[0]]];
  }else if(o.status==="retirada"){
    titulo="Confirmar recebimento";
    body=`<p>Caçamba <span class="tag">${esc(o.cacamba)}</span> de ${esc(o.obra.nome)}: ${num(o.volume_m3)} m³ declarados, Classe ${o.classe}.</p>
    <label for="f-massa">Peso na balança (kg)<input type="number" id="f-massa" min="0" step="10" placeholder="Deixe em branco se não houve pesagem"></label>
    <label for="f-divt">Divergência<textarea id="f-divt" placeholder="Preencha só se o resíduo não bate com o declarado. Ex.: havia gesso misturado"></textarea></label>
    <label for="f-tk">Ticket da balança (opcional, PDF ou foto)<input type="file" id="f-tk" accept=".pdf,image/jpeg,image/png"></label>`;
    montar=()=>{const m=$("#f-massa").value;return ["receber",{massa_kg:m===""?null:+m,divergencia:$("#f-divt").value.trim()},["ticket_balanca",$("#f-tk").files[0]]]};
  }else return;
  openD(dtop(titulo,`${o.codigo}, ${esc(o.obra.nome)}`)+`<form id="f-step">${body}<div class="dact"><button type="button" class="btn" data-os="${o.id}">Voltar</button><button class="btn go" type="submit">${titulo}</button></div></form>`);
  $("#f-step").onsubmit=async e=>{e.preventDefault();const [acao,dados,anexo]=montar();
    try{await post(`/api/ordens/${o.id}/${acao}`,dados);}catch(err){toast(err.message);return;}
    let msg=titulo+": registrado.";
    if(anexo&&anexo[1]){try{await enviarArquivo(o.id,anexo[0],anexo[1]);}catch(err){msg+=" O arquivo não foi aceito: "+err.message;}}
    toast(msg);await rerender();abrirOS(o.id);};
}
function anexarCTR(id,corrigir){
  formDocumento(id,"ctr",corrigir?"Corrigir CTR":"Anexar CTR",corrigir?"O número antigo fica guardado no histórico":"Comprovante emitido no sistema da Prefeitura","/ctr","Comprovante em PDF ou foto (opcional)",".pdf,image/jpeg,image/png",corrigir);
}
function corrigirCDF(id){
  formDocumento(id,"cdf","Corrigir CDF","O número antigo fica guardado no histórico","/cdf","Certificado em PDF (opcional)",".pdf",true);
}
function registrarCDF(id){
  formDocumento(id,"cdf","Registrar CDF","Certificado de destinação final emitido pelo destino","/cdf","CDF em PDF (opcional)",".pdf");
}
function formDocumento(id,tipo,titulo,sub,rota,rotuloArq,aceita,corrigir){
  openD(dtop(titulo,sub)+`<form id="f-doc">
  <label for="f-n">Número do ${tipo.toUpperCase()}<input id="f-n" required minlength="3" placeholder="${exemplo(tipo)}"></label>
  <p class="hint" style="margin:0">${avisoPadrao(tipo)} ${PADROES[tipo]&&!PADROES[tipo].confirmado?"O formato oficial ainda será confirmado; dá para ajustar no arquivo de configuração.":""}</p>
  ${corrigir?`<label for="f-mot">Motivo da correção<textarea id="f-mot" required minlength="10" maxlength="300" placeholder="Ex.: o número foi digitado errado na retirada"></textarea></label>
  <p class="hint" style="margin:0">O número antigo e o motivo ficam no histórico, com o seu nome.</p>`:""}
  <label for="f-pdf">${rotuloArq}<input type="file" id="f-pdf" accept="${aceita}"></label>
  <div class="dact"><button type="button" class="btn" data-os="${id}">Voltar</button><button class="btn go" type="submit">${titulo}</button></div></form>`);
  $("#f-doc").onsubmit=async e=>{e.preventDefault();
    try{await post(`/api/ordens/${id}${rota}`,{numero:$("#f-n").value.trim(),corrigir:!!corrigir,motivo:corrigir?$("#f-mot").value.trim():""});}catch(err){toast(err.message);return;}
    let msg=`${tipo.toUpperCase()} registrado.`;
    try{await enviarArquivo(id,tipo,$("#f-pdf").files[0]);}catch(err){msg+=" O arquivo não foi aceito: "+err.message;}
    toast(msg);await rerender();abrirOS(id);};
}
const NOME_ANEXO={foto_instalacao:"Foto da instalação",foto_retirada:"Foto da retirada",ctr:"Comprovante do CTR",mtr:"MTR em PDF",cdf:"CDF em PDF",ticket_balanca:"Ticket da balança"};
async function verArquivo(id,nome,formato){
  const r=await api(`/api/arquivos/${id}`); const blob=await r.blob(); const url=URL.createObjectURL(blob);
  openD(dtop(esc(nome),"Arquivo guardado no servidor")+(formato==="pdf"?`<iframe src="${url}" title="${esc(nome)}" style="width:100%;height:60vh;border:1px solid var(--line);border-radius:4px"></iframe>`:`<img src="${url}" alt="${esc(nome)}" style="max-width:100%;border-radius:4px">`)+
  `<div class="dact"><a class="btn" href="${url}" download="${esc(nome)}">Baixar</a><button class="btn" data-act="voltaros">Voltar à ordem</button></div>`);
}
async function gerarMTR(id){
  const [o,d]=await Promise.all([api(`/api/ordens/${id}`),api(`/api/ordens/${id}/documentos`)]);
  const m=d.documentos.find(x=>x.sigla==="MTR");
  openD(dtop("Gerar MTR (simulação)",`${o.codigo}, ${esc(o.obra.nome)}`)+`
  <div class="api-note">${esc(m.motivo)}<br>O servidor monta o MTR com os dados da ordem. No modo simulação ele recebe um número SIM-... sem validade e nada é enviado à CETESB. Quando houver acesso ao ambiente de testes, a mesma tela passa a chamar <code>salvarManifestoLote</code>.</div>
  <dl class="kv"><dt>Gerador</dt><dd>${esc(o.construtora)}</dd><dt>Transportador</dt><dd>${esc(o.transportadora)}${o.motorista?", "+esc(o.motorista.placa):""}</dd><dt>Destino</dt><dd>${esc(o.destinador||"A definir na retirada")}</dd><dt>Resíduo</dt><dd>Classe ${o.classe}, ${num(o.volume_m3||o.capacidade_m3)} m³</dd></dl>
  <div class="dact"><button class="btn" data-os="${o.id}">Voltar</button><button class="btn go" data-act="confirmamtr" data-id="${o.id}">Gerar MTR simulado</button></div>`);
}
async function verMTR(id,via){
  const r=await api(`/api/ordens/${id}/mtr`), t=r.dados;
  const V={gerador:"Via do gerador",transportador:"Via do transportador",destinador:"Via do destinador"};
  openD(dtop("MTR "+(r.valido?"":"simulado"),"3 vias: uma fica com a construtora, uma com a locadora e uma vai para o destino.")+`
  <div class="vias" role="group" aria-label="Escolher via">${Object.keys(V).map(k=>`<button class="chip ${k===via?"on":""}" data-via="${k}" data-mtrid="${id}">${V[k]}</button>`).join("")}</div>
  <article class="mtr" aria-label="${V[via]}">
    <div class="mh"><div><strong>Manifesto de Transporte de Resíduos</strong><span>${r.valido?"":"Modelo de demonstração, sem validade. Não emitido no SIGOR-MTR."}</span></div><div style="text-align:right"><span class="via">${V[via]}</span><div class="num">${esc(r.numero)}</div><span>${fmt(r.emitido_em)}</span></div></div>
    <section><h5>Gerador</h5><div><em>Razão social</em>${esc(t.gerador_nome)}</div><div><em>CNPJ (fictício)</em>${esc(t.gerador_cnpj)}</div><div style="grid-column:1/-1"><em>Endereço da obra</em>${esc(t.obra_endereco)}</div></section>
    <section><h5>Transportador</h5><div><em>Razão social</em>${esc(t.transportador_nome)}</div><div><em>Motorista e placa</em>${esc(t.motorista||"—")}, ${esc(t.placa||"—")}</div></section>
    <section><h5>Destinador</h5><div><em>Razão social</em>${esc(t.destinador_nome)}</div><div><em>CNPJ (fictício)</em>${esc(t.destinador_cnpj||"—")}</div></section>
    <section><h5>Resíduo</h5><div><em>Código IBAMA</em>${esc(t.residuo_codigo)}</div><div><em>Classe (CONAMA 307)</em>${esc(t.classe)}</div><div><em>Quantidade</em>${num(t.quantidade)} ${esc(t.unidade)}</div><div><em>Acondicionamento</em>${esc(t.acondicionamento)}</div></section>
    <div class="sig"><div>Gerador</div><div>Transportador</div><div>Destinador</div></div>
  </article>
  <div class="dact"><button class="btn" data-os="${id}">Voltar à ordem</button><button class="btn" data-act="copiarmtr" data-id="${id}">Copiar dados</button></div>`);
  window._mtr=r;
}
async function novoPedido(){
  const obras=await api("/api/obras"), ts=EMPRESAS.filter(e=>e.tipo==="transportadora");
  openD(dtop("Pedir caçamba","A locadora recebe o pedido na hora e escolhe a caçamba e o motorista.")+`<form id="f-nova">
  <label for="n-obra">Obra<select id="n-obra">${obras.map(o=>`<option value="${o.id}">${esc(o.nome)}, ${esc(o.bairro)}</option>`).join("")}</select></label>
  <label for="n-tr">Locadora de caçambas<select id="n-tr">${ts.map(t=>`<option value="${t.id}">${esc(t.nome)}</option>`).join("")}</select></label>
  <div class="fields"><label for="n-cls">Tipo de resíduo<select id="n-cls">${"ABCD".split("").map(c=>`<option value="${c}">${CLASSE_NOME[c]}</option>`).join("")}</select></label>
  <label for="n-cap">Tamanho da caçamba<select id="n-cap"><option value="3">3 m³</option><option value="4" selected>4 m³</option><option value="5">5 m³</option></select></label></div>
  <p class="hint" id="n-aviso" hidden>Resíduo Classe D é perigoso: precisa de análise específica e de MTR antes do transporte.</p>
  <div class="dact"><button type="button" class="btn" data-act="fechar">Cancelar</button><button class="btn go" type="submit">Fazer pedido</button></div></form>`);
  $("#n-cls").onchange=e=>{$("#n-aviso").hidden=e.target.value!=="D"};
  $("#f-nova").onsubmit=async e=>{e.preventDefault();
    try{const o=await post("/api/ordens",{obra_id:+$("#n-obra").value,transportadora_id:+$("#n-tr").value,classe:$("#n-cls").value,capacidade_m3:+$("#n-cap").value});
      toast(`Pedido ${o.codigo} feito.`);await rerender();abrirOS(o.id);}catch(err){toast(err.message);}};
}
async function abrirCac(id){
  const c=await api(`/api/cacambas/${id}`);
  openD(dtop(`Caçamba ${esc(c.codigo)}`,`${c.capacidade_m3} m³. ${CAC[c.situacao]}${c.obra?", "+esc(c.obra):""}.`)+`
  <div style="max-width:220px">${cacSVGs(c.codigo,c.situacao,c.capacidade_m3)}</div>
  <h3 class="sec">Viagens</h3>
  <div class="alerts">${c.viagens.length?c.viagens.map(o=>`<div class="alert"><i class="${o.comprovada?"i-ok":"i-warn"}"></i><div><strong>${o.codigo}, ${esc(o.obra)}</strong><span>${fmt(o.criado_em)}${o.destino?", destino "+esc(o.destino):""}. ${ETAPA_LONGA[o.status]||o.status}.</span></div><button class="btn sm" data-os="${o.id}">Abrir</button></div>`).join(""):'<p class="empty">Esta caçamba ainda não fez viagens.</p>'}</div>
  <div class="dact">${c.ordem_id?"":`<button class="btn" data-man="${c.id}">${c.em_manutencao?"Liberar da manutenção":"Mandar para manutenção"}</button>`}</div>`);
}

/* ---------- eventos ---------- */
document.addEventListener("click",async e=>{
  if(e.target.id==="overlay"){closeD();return;}
  const t=e.target.closest("[data-act],[data-os],[data-cac],[data-step],[data-ctr],[data-f],[data-man],[data-go],[data-ph],[data-drv],[data-drvback],[data-mtr],[data-vermtr],[data-via],[data-cancel],[data-rel],[data-conta],[data-arq],[data-cdf],[data-cad],[data-tog],[data-aba],[data-ctrfix],[data-cdffix],[data-per]"); if(!t) return;
  const d=t.dataset;
  if(d.go){const el=document.querySelector(`.st[data-step="${d.go}"]`); if(el) el.scrollIntoView({block:"center"}); setStep(d.go); return;}
  if(d.ph){const p=$("#demoPhone");
    if(d.ph==="foto"){p.dataset.state="foto";$("#phPhoto").insertAdjacentHTML("afterbegin",`<svg viewBox="0 0 240 140" aria-hidden="true" class="ph-img"><rect width="240" height="140" fill="var(--tijolo)"/><g fill="rgba(0,0,0,.18)"><rect y="18" width="240" height="2"/><rect y="38" width="240" height="2"/><rect y="58" width="240" height="2"/></g><rect x="20" y="6" width="40" height="46" fill="var(--asfalto)" opacity=".7"/><rect x="180" y="6" width="40" height="46" fill="var(--asfalto)" opacity=".7"/><rect y="112" width="240" height="28" fill="var(--calcada)"/><g transform="translate(44 52) scale(1.08)">${cac("C05","var(--c-obra)")}</g></svg>`);const b=$("#phOk");b.disabled=false;b.textContent="Confirmar instalação";}
    if(d.ph==="ok") p.dataset.state="ok";
    if(d.ph==="reset"){p.dataset.state="inicio";const im=document.querySelector(".ph-img");if(im)im.remove();const b=$("#phOk");b.disabled=true;b.textContent="Tire a foto para continuar";}
    return;}
  try{
    if(d.act==="fechar") closeD();
    else if(d.act==="sair"){try{await post("/api/auth/sair");}catch(err){} sairLocal(); closeD(); await route();}
    else if(d.act==="voltaros") await abrirOS(window._osAberta);
    else if(d.conta){$("#l-email").value=d.conta;$("#l-senha").value=d.senha;$("#f-login").requestSubmit();}
    else if(d.arq) await verArquivo(+d.arq,d.nome,d.fmt);
    else if(d.cdf) registrarCDF(+d.cdf);
    else if(d.cad) formCadastro(d.cad,d.id?+d.id:null);
    else if(d.tog) await alternarCadastro(d.tog,+d.id,d.ativo);
    else if(d.aba){aba=d.aba;await rerender();}
    else if(d.act==="nova") await novoPedido();
    else if(d.act==="instalar"&&pedidoInstalar){pedidoInstalar.prompt();await pedidoInstalar.userChoice.catch(()=>null);pedidoInstalar=null;await rerender();}
    else if(d.act==="confirmamtr"){const r=await post(`/api/ordens/${d.id}/mtr`);toast("MTR simulado gerado: "+r.numero);await rerender();await verMTR(+d.id,"gerador");}
    else if(d.act==="copiar"){const r=window._rel;const txt=`Relatório de resíduos: ${r.obra.nome}\n${r.obra.construtora}\n\n`+r.ordens.filter(temDoc).map(x=>`${x.codigo}; caçamba ${x.cacamba}; Classe ${x.classe}; ${x.volume_m3} m³${x.massa_kg?"; "+x.massa_kg+" kg":""}; ${x.destinador}; ${x.ctr_numero?"CTR "+x.ctr_numero:"CTR pendente"}`).join("\n");
      navigator.clipboard.writeText(txt).then(()=>toast("Relatório copiado."),()=>toast("O navegador bloqueou a cópia."));}
    else if(d.act==="copiarmtr"){const r=window._mtr,t=r.dados;navigator.clipboard.writeText(`MTR ${r.numero}${r.valido?"":" (SIMULADO, sem validade)"}\nGerador: ${t.gerador_nome}, ${t.gerador_cnpj}\nTransportador: ${t.transportador_nome}, ${t.placa}\nDestinador: ${t.destinador_nome}\nResíduo: ${t.residuo_codigo}, Classe ${t.classe}, ${t.quantidade} ${t.unidade}`).then(()=>toast("Dados do MTR copiados."),()=>toast("O navegador bloqueou a cópia."));}
    else if(d.via) await verMTR(+d.mtrid,d.via);
    else if(d.vermtr) await verMTR(+d.vermtr,"gerador");
    else if(d.mtr) await gerarMTR(+d.mtr);
    else if(d.step) await passo(+d.step);
    else if(d.ctr) anexarCTR(+d.ctr);
    else if(d.ctrfix) anexarCTR(+d.ctrfix,true);
    else if(d.cdffix) corrigirCDF(+d.cdffix);
    else if(d.per){PER_PAINEL=+d.per;await rerender();}
    else if(d.cancel){await post(`/api/ordens/${d.cancel}/cancelar`);toast("Ordem cancelada.");await rerender();await abrirOS(+d.cancel);}
    else if(d.man){await post(`/api/cacambas/${d.man}/manutencao`);await rerender();await abrirCac(+d.man);}
    else if(d.f){filtro=d.f;await rerender();}
    else if(d.rel){obraSel=+d.rel;location.hash="#relatorio";}
    else if(d.drv){drvTask=+d.drv;closeD();if(location.hash!=="#app-motorista"){location.hash="#app-motorista";setTimeout(async()=>{drvTask=+d.drv;await rerender();bindDrv();},300);}else{await rerender();bindDrv();}}
    else if(d.drvback){drvTask=null;await rerender();}
    else if(d.os) await abrirOS(+d.os);
    else if(d.cac) await abrirCac(+d.cac);
  }catch(err){toast(err.message);}
});
document.addEventListener("keydown",e=>{
  if(e.key==="Escape") closeD();
  if(e.key==="Enter"&&e.target.matches("tr[tabindex]")) e.target.click();
});
document.addEventListener("change",async e=>{
  if(e.target.id==="obraSel"){obraSel=+e.target.value;await rerender();}
  if(e.target.id==="drvSel"){drvSel=+e.target.value;drvTask=null;await rerender();}
});
window.addEventListener("hashchange",()=>{closeD();drvTask=null;route().then(()=>{if(views[location.hash.slice(1)])window.scrollTo(0,0);});});

heroScene(); stageScene(); icons(); route();
