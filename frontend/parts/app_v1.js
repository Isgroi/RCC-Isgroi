/* ---------- textos e cores ---------- */
const CLASSE_NOME={A:"Classe A: alvenaria, concreto, solo",B:"Classe B: madeira, plástico, metal, gesso",C:"Classe C: sem reciclagem viável",D:"Classe D: perigosos, exige análise"};
const ETAPAS=["solicitado","aceito","instalada","retirada","recebida"];
const ETAPA={solicitado:"Pedido",aceito:"Aceite",instalada:"Instalada",retirada:"Retirada",recebida:"Recebida"};
const ETAPA_LONGA={solicitado:"Pedido recebido",aceito:"Pedido aceito",instalada:"Instalada na obra",retirada:"Retirada da obra",recebida:"Recebida no destino",cancelada:"Cancelada",ctr_anexado:"CTR anexado",mtr_gerado:"MTR gerado"};
const CAC={disponivel:"Disponível",reservada:"Reservada",na_obra:"Na obra",prazo_vencido:"Prazo vencido",em_transporte:"Em transporte",manutencao:"Manutenção"};
const CAC_COR={disponivel:"--c-disp",reservada:"--c-res",na_obra:"--c-obra",prazo_vencido:"--c-venc",em_transporte:"--c-trans",manutencao:"--c-man"};
const CAC_PILL={disponivel:"p-ok",reservada:"p-warn",na_obra:"p-info",prazo_vencido:"p-bad",em_transporte:"p-warn",manutencao:"p-idle"};
const SIT_DOC={exigido:["p-bad","Exigido"],nao_exigido:["p-idle","Não exigido"],verificar:["p-warn","Verificar"]};
const PRAZO=7;

const $=s=>document.querySelector(s);
const esc=s=>String(s==null?"":s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const fmt=iso=>{if(!iso)return "—";const d=new Date(iso.endsWith("Z")?iso:iso+"Z");return d.toLocaleDateString("pt-BR",{day:"2-digit",month:"short"}).replace(".","")+", "+d.toLocaleTimeString("pt-BR",{hour:"2-digit",minute:"2-digit"})};
const num=n=>Number(n).toLocaleString("pt-BR",{maximumFractionDigits:1});
const temDoc=o=>["retirada","recebida"].includes(o.status);

/* ---------- conversa com o servidor ---------- */
let EU=null, EMPRESAS=[];
async function api(caminho,opcoes={}){
  const r=await fetch(caminho,{...opcoes,headers:{"Content-Type":"application/json",...(EU?{"X-Empresa-Id":String(EU.id)}:{})}});
  const corpo=await r.json().catch(()=>({}));
  if(!r.ok) throw new Error(typeof corpo.detail==="string"?corpo.detail:"O servidor recusou (erro "+r.status+"). Confira os campos.");
  return corpo;
}
const post=(c,d)=>api(c,{method:"POST",body:JSON.stringify(d||{})});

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
  transportadora:[["painel","Painel"],["ordens","Ordens de serviço"],["cacambas","Caçambas"],["app-motorista","App do motorista"]],
  construtora:[["painel","Painel"],["ordens","Pedidos e ordens"],["relatorio","Relatório por obra"]],
  destinador:[["painel","Painel"],["ordens","Cargas recebidas"]],
};
const views={painel,ordens,cacambas,relatorio,"app-motorista":appMotorista};
let filtro="andamento", obraSel=null, drvSel=null, drvTask=null;

async function route(){
  const v=(location.hash||"#inicio").slice(1);
  const isApp=!!views[v];
  $("#site").classList.toggle("on",!isApp);
  $("#app").classList.toggle("on",isApp);
  if(!isApp){scrollyInit(); if(v&&v!=="inicio"){const el=document.getElementById(v); if(el) el.scrollIntoView();} return;}
  if(!EU){await entrar(); if(!EU) return;}
  const permitidos=MENU[EU.tipo].map(x=>x[0]);
  if(!permitidos.includes(v)){location.hash="#painel";return;}
  $("#nav").innerHTML=MENU[EU.tipo].map(([k,t])=>`<a href="#${k}" data-v="${k}" class="${k===v?"on":""}">${t}${k==="ordens"?' <span class="badge" id="cnt"></span>':""}</a>`).join("");
  $("#quemSou").textContent=EU.nome;
  const corpo=await views[v]().catch(e=>`<div class="panel"><h2>Não deu para carregar</h2><p>${esc(e.message)}</p><p class="hint">O servidor está ligado? Use o INICIAR.bat.</p></div>`);
  $("#main").innerHTML=barraTopo()+corpo;
  const cnt=$("#cnt"); if(cnt){const n=(window._ordens||[]).filter(o=>pendenteParaMim(o)).length; cnt.textContent=n; cnt.style.display=n?"":"none";}
}
function barraTopo(){
  return `<div class="demo-note"><span><b>Ambiente de testes</b> no seu computador, com empresas fictícias em Jundiaí.</span>
  <label style="flex-direction:row;align-items:center;gap:8px;margin-left:auto" for="trocaEmpresa">Entrando como
  <select id="trocaEmpresa">${["construtora","transportadora","destinador"].map(t=>`<optgroup label="${t==="destinador"?"Destino":t[0].toUpperCase()+t.slice(1)}">${EMPRESAS.filter(e=>e.tipo===t).map(e=>`<option value="${e.id}" ${e.id===EU.id?"selected":""}>${esc(e.nome)}</option>`).join("")}</optgroup>`).join("")}</select></label></div>`;
}
async function entrar(id){
  try{ if(!EMPRESAS.length) EMPRESAS=await api("/api/empresas"); }
  catch(e){ $("#main").innerHTML=`<div class="panel"><h2>Servidor desligado</h2><p>Esta tela precisa do servidor. Dê dois cliques em INICIAR.bat e recarregue a página.</p></div>`; $("#app").classList.add("on"); return; }
  let salvo=null; try{salvo=+localStorage.getItem("rcc-empresa")}catch(e){}
  EU=EMPRESAS.find(e=>e.id===(id||salvo))||EMPRESAS.find(e=>e.tipo==="transportadora")||EMPRESAS[0];
  try{localStorage.setItem("rcc-empresa",EU.id)}catch(e){}
  filtro="andamento"; obraSel=null; drvSel=null; drvTask=null;
}
function pendenteParaMim(o){
  if(EU.tipo==="transportadora") return o.status==="solicitado";
  if(EU.tipo==="destinador") return o.status==="retirada";
  return o.mtr_exigido&&!o.mtr_numero&&["aceito","instalada","retirada"].includes(o.status);
}
async function rerender(){const y=window.scrollY;await route();window.scrollTo(0,y);}

/* ---------- painel ---------- */
async function painel(){
  const ordens=window._ordens=await api("/api/ordens");
  const saud=(h=>h<12?"Bom dia":h<18?"Boa tarde":"Boa noite")(new Date().getHours());
  const data=new Date().toLocaleDateString("pt-BR",{weekday:"long",day:"numeric",month:"long"});
  const al=[], ativas=ordens.filter(o=>o.status!=="cancelada");
  let stats="", lateral="", acoes="";
  if(EU.tipo==="transportadora"){
    const cs=await api("/api/cacambas"); const n=k=>cs.filter(c=>c.situacao===k).length;
    const semDoc=ativas.filter(o=>temDoc(o)&&!o.ctr_numero);
    cs.filter(c=>c.situacao==="prazo_vencido").forEach(c=>al.push(["i-bad",`${c.codigo} passou do prazo`,`${c.obra}, há ${c.dias_na_obra} dias. O combinado é ${PRAZO}.`,c.ordem_id,"Ver ordem"]));
    semDoc.forEach(o=>al.push(["i-bad",`${o.codigo} sem CTR`,`Caçamba ${o.cacamba} já saiu da obra e o comprovante não foi anexado.`,o.id,"Anexar CTR"]));
    ativas.filter(o=>o.status==="solicitado").forEach(o=>al.push(["i-warn",`Novo pedido de ${o.construtora}`,`${o.obra.nome}, caçamba de ${o.capacidade_m3} m³.`,o.id,"Aceitar pedido"]));
    ativas.filter(o=>o.divergencia).forEach(o=>al.push(["i-info",`Divergência em ${o.codigo}`,o.divergencia,o.id,"Ver ordem"]));
    stats=[[n("na_obra")+n("prazo_vencido"),"caçambas nas obras"],[n("prazo_vencido"),"passaram do prazo",1],[n("disponivel"),"livres no pátio"],[semDoc.length,"viagens sem CTR",1]];
    lateral=`<section class="panel"><h2>Onde estão as caçambas <small>${cs.length} no total</small></h2>
      <div class="yard">${cs.map(c=>`<button data-cac="${c.id}">${cacSVGs(c.codigo,c.situacao,c.capacidade_m3)}<span class="where">${CAC[c.situacao]}<em>${c.bairro?esc(c.bairro)+(c.situacao==="na_obra"||c.situacao==="prazo_vencido"?`, ${c.dias_na_obra} dias`:""):(c.em_manutencao?"Oficina":"Pátio")}, ${c.capacidade_m3} m³</em></span></button>`).join("")}</div>
      <div class="legend">${Object.keys(CAC).map(k=>`<span><i style="background:var(${CAC_COR[k]})"></i>${CAC[k]}</span>`).join("")}</div></section>`;
  }else if(EU.tipo==="construtora"){
    const obras=await api("/api/obras");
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
    const chegando=ativas.filter(o=>o.status==="retirada"), rec=ativas.filter(o=>o.status==="recebida");
    chegando.forEach(o=>al.push(["i-warn",`${o.codigo} a caminho`,`Caçamba ${o.cacamba} de ${o.obra.nome}, ${num(o.volume_m3)} m³ Classe ${o.classe}, ${o.transportadora}.`,o.id,"Confirmar recebimento"]));
    rec.filter(o=>o.divergencia).forEach(o=>al.push(["i-info",`Divergência em ${o.codigo}`,o.divergencia,o.id,"Ver carga"]));
    stats=[[chegando.length,"cargas a caminho"],[rec.length,"cargas recebidas"],[num(rec.reduce((s,o)=>s+(o.massa_kg||0),0)/1000)+" t","pesadas na balança"],[rec.filter(o=>o.divergencia).length,"com divergência",1]];
  }
  return `<div class="head"><div><h1>${saud}, ${esc(EU.nome.split(" ").slice(-1)[0])}</h1><p>${data}, Jundiaí</p></div><div class="actions">${acoes}</div></div>
  <div class="stats">${stats.map(([v,t,ruim])=>`<div class="stat ${ruim&&+String(v).replace(/\D/g,"")?"bad":""}"><b>${v}</b><span>${t}</span></div>`).join("")}</div>
  <div class="${lateral?"split":""}"><section class="panel"><h2>Para resolver <small>${al.length} ${al.length===1?"item":"itens"}</small></h2>
    <div class="alerts">${al.length?al.map(a=>`<div class="alert"><i class="${a[0]}"></i><div><strong>${esc(a[1])}</strong><span>${esc(a[2])}</span></div>${a[3]?`<button class="btn sm" data-os="${a[3]}">${a[4]}</button>`:""}</div>`).join(""):'<p class="empty">Tudo em dia. Nenhuma pendência agora.</p>'}</div></section>${lateral}</div>`;
}

/* ---------- ordens ---------- */
async function ordens(){
  const L0=window._ordens=await api("/api/ordens");
  const F={andamento:["Em andamento",o=>!["recebida","cancelada"].includes(o.status)],pendentes:["Precisam de mim",pendenteParaMim],semdoc:["Sem CTR",o=>temDoc(o)&&!o.ctr_numero],concluidas:["Concluídas",o=>o.status==="recebida"],todas:["Todas",()=>true]};
  const L=L0.filter(F[filtro][1]);
  return `<div class="head"><div><h1>${MENU[EU.tipo].find(x=>x[0]==="ordens")[1]}</h1><p>Cada ordem acompanha uma caçamba do pedido até o destino.</p></div>
  <div class="actions">${EU.tipo==="construtora"?'<button class="btn go" data-act="nova">Pedir caçamba</button>':""}</div></div>
  <div class="chips" role="group" aria-label="Filtrar">${Object.keys(F).map(k=>`<button class="chip ${k===filtro?"on":""}" data-f="${k}" aria-pressed="${k===filtro}">${F[k][0]}<b>${L0.filter(F[k][1]).length}</b></button>`).join("")}</div>
  <div class="tablewrap"><table><thead><tr><th>Ordem</th><th>Obra</th>${EU.tipo!=="construtora"?"<th>Construtora</th>":"<th>Locadora</th>"}<th>Resíduo</th><th class="r">Tamanho</th><th>Caçamba</th><th>Situação</th><th>CTR</th><th>MTR</th><th>Atualizado</th></tr></thead><tbody>
  ${L.length?L.map(o=>`<tr data-os="${o.id}" tabindex="0"><td><strong>${o.codigo}</strong></td><td>${esc(o.obra.nome)}</td><td>${esc(EU.tipo!=="construtora"?o.construtora:o.transportadora)}</td><td>Classe ${o.classe}</td><td class="r">${o.capacidade_m3} m³</td><td>${o.cacamba?`<span class="tag">${esc(o.cacamba)}</span>`:'<span style="color:var(--muted)">A definir</span>'}</td><td>${osPill(o)}</td><td>${docCell(o)}</td><td>${mtrCell(o)}</td><td>${fmt(o.atualizado_em)}</td></tr>`).join(""):`<tr><td colspan="10" class="empty">Nenhuma ordem neste filtro.</td></tr>`}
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
  const [ms,L]=await Promise.all([api("/api/motoristas"),api("/api/ordens")]);
  window._ordens=L;
  if(!drvSel||!ms.some(m=>m.id===drvSel)) drvSel=ms[0]&&ms[0].id;
  const m=ms.find(x=>x.id===drvSel)||{};
  const T=L.filter(o=>o.motorista&&o.motorista.id===drvSel&&["aceito","instalada"].includes(o.status));
  return `<div class="head"><div><h1>App do motorista</h1><p>É assim que o motorista vê no celular. O que ele confirma vai direto para o servidor.</p></div>
  <div class="actions"><label style="flex-direction:row;align-items:center;gap:8px" for="drvSel">Motorista<select id="drvSel">${ms.map(x=>`<option value="${x.id}" ${x.id===drvSel?"selected":""}>${esc(x.nome)}</option>`).join("")}</select></label></div></div>
  <div class="drv">
    <div class="phone big"><div class="phone-in"><div class="ph-bar"><b>${new Date().toLocaleTimeString("pt-BR",{hour:"2-digit",minute:"2-digit"})}</b><span>${esc(m.placa||"")}</span></div><div class="ph-body">${drvScreen(m,T,L)}</div></div></div>
    <div class="drv-side"><h2>O que acontece quando ele confirma</h2>
      <ol><li>A caçamba muda de situação no painel da locadora.</li><li>A construtora vê que a caçamba chegou ou saiu da obra.</li><li>Na instalação, o prazo combinado começa a contar.</li><li>Na retirada, o sistema avisa se falta o CTR.</li></ol>
      <p class="hint">Para gerar novas tarefas, entre como construtora, peça uma caçamba e depois aceite o pedido como locadora escolhendo este motorista.</p></div>
  </div>`;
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
      <label for="d-dest">Destino<select id="d-dest">${EMPRESAS.filter(e=>e.tipo==="destinador").map(d=>`<option value="${d.id}">${esc(d.nome)}</option>`).join("")}</select></label>
      <label for="d-ctr">Número do CTR<input id="d-ctr" placeholder="Se já foi emitido"></label>`}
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
      if(o.status==="aceito") await post(`/api/ordens/${o.id}/instalar`,{observacao:$("#d-obs").value.trim(),foto_nome:file?file.name:""});
      else await post(`/api/ordens/${o.id}/retirar`,{volume_m3:+$("#d-vol").value,classe:$("#d-cls").value,destinador_id:+$("#d-dest").value,ctr_numero:$("#d-ctr").value.trim()});
      toast(o.status==="aceito"?"Instalação registrada. Já aparece no painel.":"Retirada registrada. Já aparece no painel."); drvTask=null; await rerender();
    }catch(err){toast(err.message);}
  };
}

/* ---------- diálogos ---------- */
function openD(html){$("#dialog").innerHTML=html;$("#overlay").classList.add("open");const f=$("#dialog").querySelector("select,input,textarea,.btn.go");if(f)f.focus();}
function closeD(){$("#overlay").classList.remove("open");}
function toast(t){const e=$("#toast");e.textContent=t;e.style.display="block";clearTimeout(toast.t);toast.t=setTimeout(()=>e.style.display="none",3600);}
const dtop=(t,s)=>`<div class="dtop"><div><h2 id="dlgTitle">${t}</h2>${s?`<p>${s}</p>`:""}</div><button class="btn sm" data-act="fechar">Fechar</button></div>`;

async function abrirOS(id){
  let o,d;
  try{[o,d]=await Promise.all([api(`/api/ordens/${id}`),api(`/api/ordens/${id}/documentos`)]);}catch(e){toast(e.message);return;}
  const i=ETAPAS.indexOf(o.status);
  const T=EU.tipo, b=[];
  if(T==="transportadora"){
    const prox={solicitado:"Aceitar e escolher caçamba",aceito:"Registrar instalação",instalada:"Registrar retirada"}[o.status];
    if(temDoc(o)&&!o.ctr_numero) b.push(`<button class="btn" data-ctr="${o.id}">Anexar CTR</button>`);
    if(prox) b.push(`<button class="btn go" data-step="${o.id}">${prox}</button>`);
  }
  if(T==="construtora"&&["aceito","instalada","retirada"].includes(o.status)&&!o.mtr_numero) b.push(`<button class="btn ${o.mtr_exigido?"go":""}" data-mtr="${o.id}">Gerar MTR (simulação)</button>`);
  if(o.mtr_numero) b.unshift(`<button class="btn" data-vermtr="${o.id}">Ver MTR</button>`);
  if(T==="destinador"&&o.status==="retirada") b.push(`<button class="btn go" data-step="${o.id}">Confirmar recebimento</button>`);
  if(T!=="destinador"&&["solicitado","aceito"].includes(o.status)) b.unshift(`<button class="btn" data-cancel="${o.id}">Cancelar ordem</button>`);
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
    ${o.divergencia?`<dt>Divergência</dt><dd>${esc(o.divergencia)}</dd>`:""}
  </dl>
  <h3 class="sec">Documentos desta viagem</h3>
  <div class="alerts">${d.documentos.map(x=>{const val=x.sigla==="CTR"?o.ctr_numero:x.sigla==="MTR"?o.mtr_numero:null;
    return `<div class="alert"><i class="${val?"i-ok":x.situacao==="exigido"?"i-bad":"i-info"}"></i><div><strong>${x.sigla}${val?": "+esc(val):""}</strong><span>${esc(x.motivo)}</span></div><span class="pill ${val?"p-ok":SIT_DOC[x.situacao][0]}">${val?"Anexado":SIT_DOC[x.situacao][1]}</span></div>`}).join("")}</div>
  <p class="hint" style="margin:0">${esc(d.aviso)} Regras ${esc(d.versao_regras)}.</p>
  <h3 class="sec">Histórico</h3>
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
    montar=()=>{const f=$("#f-foto").files[0];return ["instalar",{observacao:$("#f-obs").value.trim(),foto_nome:f?f.name:""}]};
  }else if(o.status==="instalada"){
    titulo="Registrar retirada";
    body=`<div class="fields"><label for="f-vol">Volume estimado (m³)<input type="number" id="f-vol" min="0.5" step="0.5" value="${o.capacidade_m3}" required></label>
    <label for="f-cls">Classe do resíduo<select id="f-cls">${"ABCD".split("").map(c=>`<option value="${c}" ${c===o.classe?"selected":""}>${CLASSE_NOME[c]}</option>`).join("")}</select></label></div>
    <label for="f-dest">Destino<select id="f-dest">${EMPRESAS.filter(e=>e.tipo==="destinador").map(d=>`<option value="${d.id}">${esc(d.nome)}</option>`).join("")}</select></label>
    <label for="f-ctr">Número do CTR<input id="f-ctr" placeholder="Deixe em branco se ainda não emitiu"></label>`;
    montar=()=>["retirar",{volume_m3:+$("#f-vol").value,classe:$("#f-cls").value,destinador_id:+$("#f-dest").value,ctr_numero:$("#f-ctr").value.trim()}];
  }else if(o.status==="retirada"){
    titulo="Confirmar recebimento";
    body=`<p>Caçamba <span class="tag">${esc(o.cacamba)}</span> de ${esc(o.obra.nome)}: ${num(o.volume_m3)} m³ declarados, Classe ${o.classe}.</p>
    <label for="f-massa">Peso na balança (kg)<input type="number" id="f-massa" min="0" step="10" placeholder="Deixe em branco se não houve pesagem"></label>
    <label for="f-divt">Divergência<textarea id="f-divt" placeholder="Preencha só se o resíduo não bate com o declarado. Ex.: havia gesso misturado"></textarea></label>`;
    montar=()=>{const m=$("#f-massa").value;return ["receber",{massa_kg:m===""?null:+m,divergencia:$("#f-divt").value.trim()}]};
  }else return;
  openD(dtop(titulo,`${o.codigo}, ${esc(o.obra.nome)}`)+`<form id="f-step">${body}<div class="dact"><button type="button" class="btn" data-os="${o.id}">Voltar</button><button class="btn go" type="submit">${titulo}</button></div></form>`);
  $("#f-step").onsubmit=async e=>{e.preventDefault();const [acao,dados]=montar();
    try{await post(`/api/ordens/${o.id}/${acao}`,dados);toast(titulo+": registrado.");await rerender();abrirOS(o.id);}catch(err){toast(err.message);}};
}
function anexarCTR(id){
  openD(dtop("Anexar CTR","Comprovante emitido no sistema da Prefeitura")+`<form id="f-ctrf">
  <label for="f-n">Número do CTR<input id="f-n" required minlength="3" placeholder="Ex.: 2026/000140"></label>
  <label for="f-pdf">Comprovante em PDF ou foto<input type="file" id="f-pdf" accept=".pdf,image/*"></label>
  <p class="hint" style="margin:0">Nesta versão o servidor guarda só o número. O envio do arquivo vem depois.</p>
  <div class="dact"><button type="button" class="btn" data-os="${id}">Voltar</button><button class="btn go" type="submit">Anexar CTR</button></div></form>`);
  $("#f-ctrf").onsubmit=async e=>{e.preventDefault();try{await post(`/api/ordens/${id}/ctr`,{numero:$("#f-n").value.trim()});toast("CTR anexado.");await rerender();abrirOS(id);}catch(err){toast(err.message);}};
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
  const t=e.target.closest("[data-act],[data-os],[data-cac],[data-step],[data-ctr],[data-f],[data-man],[data-go],[data-ph],[data-drv],[data-drvback],[data-mtr],[data-vermtr],[data-via],[data-cancel],[data-rel]"); if(!t) return;
  const d=t.dataset;
  if(d.go){const el=document.querySelector(`.st[data-step="${d.go}"]`); if(el) el.scrollIntoView({block:"center"}); setStep(d.go); return;}
  if(d.ph){const p=$("#demoPhone");
    if(d.ph==="foto"){p.dataset.state="foto";$("#phPhoto").insertAdjacentHTML("afterbegin",`<svg viewBox="0 0 240 140" aria-hidden="true" class="ph-img"><rect width="240" height="140" fill="var(--tijolo)"/><g fill="rgba(0,0,0,.18)"><rect y="18" width="240" height="2"/><rect y="38" width="240" height="2"/><rect y="58" width="240" height="2"/></g><rect x="20" y="6" width="40" height="46" fill="var(--asfalto)" opacity=".7"/><rect x="180" y="6" width="40" height="46" fill="var(--asfalto)" opacity=".7"/><rect y="112" width="240" height="28" fill="var(--calcada)"/><g transform="translate(44 52) scale(1.08)">${cac("C05","var(--c-obra)")}</g></svg>`);const b=$("#phOk");b.disabled=false;b.textContent="Confirmar instalação";}
    if(d.ph==="ok") p.dataset.state="ok";
    if(d.ph==="reset"){p.dataset.state="inicio";const im=document.querySelector(".ph-img");if(im)im.remove();const b=$("#phOk");b.disabled=true;b.textContent="Tire a foto para continuar";}
    return;}
  try{
    if(d.act==="fechar") closeD();
    else if(d.act==="nova") await novoPedido();
    else if(d.act==="confirmamtr"){const r=await post(`/api/ordens/${d.id}/mtr`);toast("MTR simulado gerado: "+r.numero);await rerender();await verMTR(+d.id,"gerador");}
    else if(d.act==="copiar"){const r=window._rel;const txt=`Relatório de resíduos: ${r.obra.nome}\n${r.obra.construtora}\n\n`+r.ordens.filter(temDoc).map(x=>`${x.codigo}; caçamba ${x.cacamba}; Classe ${x.classe}; ${x.volume_m3} m³${x.massa_kg?"; "+x.massa_kg+" kg":""}; ${x.destinador}; ${x.ctr_numero?"CTR "+x.ctr_numero:"CTR pendente"}`).join("\n");
      navigator.clipboard.writeText(txt).then(()=>toast("Relatório copiado."),()=>toast("O navegador bloqueou a cópia."));}
    else if(d.act==="copiarmtr"){const r=window._mtr,t=r.dados;navigator.clipboard.writeText(`MTR ${r.numero}${r.valido?"":" (SIMULADO, sem validade)"}\nGerador: ${t.gerador_nome}, ${t.gerador_cnpj}\nTransportador: ${t.transportador_nome}, ${t.placa}\nDestinador: ${t.destinador_nome}\nResíduo: ${t.residuo_codigo}, Classe ${t.classe}, ${t.quantidade} ${t.unidade}`).then(()=>toast("Dados do MTR copiados."),()=>toast("O navegador bloqueou a cópia."));}
    else if(d.via) await verMTR(+d.mtrid,d.via);
    else if(d.vermtr) await verMTR(+d.vermtr,"gerador");
    else if(d.mtr) await gerarMTR(+d.mtr);
    else if(d.step) await passo(+d.step);
    else if(d.ctr) anexarCTR(+d.ctr);
    else if(d.cancel){await post(`/api/ordens/${d.cancel}/cancelar`);toast("Ordem cancelada.");await rerender();await abrirOS(+d.cancel);}
    else if(d.man){await post(`/api/cacambas/${d.man}/manutencao`);await rerender();await abrirCac(+d.man);}
    else if(d.f){filtro=d.f;await rerender();}
    else if(d.rel){obraSel=+d.rel;location.hash="#relatorio";}
    else if(d.drv){drvTask=+d.drv;await rerender();bindDrv();}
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
  if(e.target.id==="trocaEmpresa"){await entrar(+e.target.value);closeD();if(location.hash==="#painel")await route();else location.hash="#painel";}
});
window.addEventListener("hashchange",()=>{closeD();drvTask=null;route().then(()=>{if(views[location.hash.slice(1)])window.scrollTo(0,0);});});

heroScene(); stageScene(); icons(); route();
