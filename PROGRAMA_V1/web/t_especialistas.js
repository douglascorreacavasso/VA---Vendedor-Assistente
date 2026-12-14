// VA · Central cooperativa: Pesquisa Extrema + Marketing + especialistas compartilhando missões.
'use strict';
const CentralVA = {
  nomes: {pesquisa:'Pesquisa Extrema',mercado:'Mercado',marketing:'Marketing',atendimento:'Atendimento',estoque:'Estoque',reposicao:'Reposição',
    precificador:'Precificador',clientes:'Clientes',financeiro:'Financeiro',anatel:'Fiscal Anatel'},
  estadoCor(e) { return e === 'concluida' || e === 'concluido' || e === 'ligado' ? 'ok' : e === 'erro' ? 'pe' : 'al'; },
  missao(m) {
    return `<button class="item clic missao-item" data-missao="${m.id}"><span class="et ${this.estadoCor(m.estado)}">${VA.esc(m.estado)}</span>
      <span style="flex:1"><b>${VA.esc(m.objetivo)}</b><br><span class="peq">${VA.data(m.criado)} · ${m.progresso || 0}% · origem: ${VA.esc(m.origem)}</span></span>
      <span aria-hidden="true">›</span></button>`;
  },
  grafos(gs) {
    return gs.map(g => `<div class="item"><span class="ponto ${g.estado === 'ligado' ? '' : 'al'}"></span><span style="flex:1"><b>${VA.esc(g.nome)}</b>
      <br><span class="peq">${VA.esc(g.estado)}${g.episodios != null ? ` · ${g.episodios} episódios · ${g.nos} nós` : ''}</span></span></div>`).join('');
  },
  resumoExec(x) {
    const s = x.saida || {};
    if (x.estado === 'erro') return `<span style="color:var(--pe)">${VA.esc(x.erro)}</span>`;
    if (x.especialista === 'pesquisa') return `${VA.esc(s.ligacao || s.estado || 'pronto')} · ${(s.achados || []).length} achado(s)${s.aviso ? ' · ' + VA.esc(s.aviso) : ''}`;
    if (x.especialista === 'marketing') return VA.esc((s.revisao_integrada || s.rascunho || {}).titulo || s.texto || 'rascunho preparado');
    if (x.especialista === 'clientes') return `${s.recorrentes || 0} recorrentes · ${s.oportunidades_brinde || 0} brinde(s) a decidir`;
    if (x.especialista === 'atendimento') return `${(s.perguntas_abertas || []).length} pergunta(s) aberta(s) · ${s.respostas_aprovadas || 0} resposta(s) aprovada(s)`;
    if (x.especialista === 'financeiro') return `saldo ${VA.rs(s.saldo_liquido)} · a liberar ${VA.rs(s.a_liberar)}`;
    if (x.especialista === 'anatel') return VA.esc(s.texto || s.estado || 'conferido');
    if (Array.isArray(s.itens)) return `${s.itens.length} item(ns) apontado(s)`;
    if (s.ideias) return `${s.ideias.length} ideia(s) · ${(s.mais_vendidos || []).length} mais vendido(s)`;
    return VA.esc(JSON.stringify(s)).slice(0, 240) || 'sem apontamentos';
  },
  async abrir(id) {
    const d = (await VA.api('central_missao', {id})).missao;
    const m = VA.modal(`<div class="linha"><h3 style="margin:0">Missão #${d.id}</h3><span class="et ${this.estadoCor(d.estado)}">${VA.esc(d.estado)}</span><span style="flex:1"></span><button class="x" data-fechar>✕</button></div>
      <p>${VA.esc(d.objetivo)}</p><div class="barra-prog"><i style="width:${d.progresso || 0}%"></i></div>
      ${d.resumo && d.resumo.texto ? `<div class="cartao central-resumo" style="margin-top:10px"><b>Resumo do gerente</b><p>${VA.esc(d.resumo.texto)}</p></div>` : ''}
      <div class="grade g2" style="margin-top:10px">${d.execucoes.map(x => `<div class="cartao"><div class="linha"><span class="ponto ${x.estado === 'concluido' ? '' : x.estado === 'erro' ? 'pe' : 'al'}"></span>
        <b>${VA.esc(this.nomes[x.especialista] || x.especialista)}</b><span class="peq">${VA.esc(x.estado)}</span></div><p class="peq">${this.resumoExec(x)}</p>
        ${x.saida && Object.keys(x.saida).length ? `<details><summary>ver dados compartilhados</summary><pre class="bloco central-json">${VA.esc(JSON.stringify(x.saida, null, 2)).slice(0, 6000)}</pre></details>` : ''}</div>`).join('')}</div>
      <div class="linha fim" style="margin-top:10px"><button class="b" data-fechar>Fechar</button></div>`, {largo:true});
    if (!String(d.estado).startsWith('concluida')) setTimeout(() => { if (document.body.contains(m)) { m.fechar(); this.abrir(id); } }, 1800);
  },
  ligarCliques(el) {
    el.querySelectorAll('[data-missao]').forEach(b => b.onclick = () => this.abrir(+b.dataset.missao));
  },
  async rodar(objetivo, produtoId, origem) {
    if (!objetivo.trim()) throw new Error('Escreva o objetivo da equipe.');
    const r = await VA.api('central_rodar', {objetivo, produto_id:+produtoId || null, origem});
    VA.toast(`Missão #${r.missao_id} distribuída aos especialistas.`, 'ok');
    return r.missao_id;
  }
};

VA.telas.pesquisa = {
  async render(el) {
    const [c, est] = await Promise.all([VA.api('central_estado'), VA.api('estoque')]);
    const ativas = c.missoes.some(m => !String(m.estado).startsWith('concluida'));
    el.innerHTML = `<h1>Pesquisa Extrema</h1>
      <p class="sub">Uma missão entra aqui e é distribuída simultaneamente. Pesquisa, Mercado, Estoque, Clientes, Financeiro, Atendimento, Anatel e Marketing compartilham os resultados pelo banco e pelos grafos.</p>
      <div class="grade g-lado"><div class="cartao"><h2>🔎 Nova missão de pesquisa</h2>
        <label class="campo">O que precisa descobrir<input id="px-alvo" placeholder="Ex.: concorrentes, preço, vídeos e argumentos para vender mini projetor"></label>
        <label class="campo" style="margin-top:8px">Produto ligado<select id="px-prod"><option value="">pesquisa geral</option>${est.produtos.filter(p => p.status !== 'apagado').map(p => `<option value="${p.id}">${VA.esc(p.titulo)}</option>`).join('')}</select></label>
        <div class="linha" style="margin-top:10px"><button class="b pri" id="px-rodar">Executar equipe simultaneamente</button>
          <button class="b" data-acao="link" data-url="http://127.0.0.1:47910/">Abrir Pesquisador completo ↗</button></div>
        <p class="peq">Se o Pesquisador V4 estiver fechado, a missão continua com os dados locais e prepara os links; o painel informa claramente a limitação.</p></div>
        <div class="cartao"><h2>🧠 Grafos especializados</h2><div class="col central-grafos">${CentralVA.grafos(c.especialistas)}</div></div></div>
      <div class="cartao" style="margin-top:12px"><h2>Missões compartilhadas</h2><div class="col">${c.missoes.map(m => CentralVA.missao(m)).join('') || '<div class="vazio">Nenhuma missão ainda.</div>'}</div></div>`;
    el.querySelector('#px-rodar').onclick = async () => { const b=el.querySelector('#px-rodar'); b.disabled=true; b.textContent='distribuindo…'; try { const id=await CentralVA.rodar(el.querySelector('#px-alvo').value, el.querySelector('#px-prod').value, 'pesquisa'); CentralVA.abrir(id); setTimeout(()=>VA.ir('pesquisa'),1200); } catch(e){VA.erro(e);b.disabled=false;b.textContent='Executar equipe simultaneamente';} };
    CentralVA.ligarCliques(el);
    if (ativas) setTimeout(() => { if (VA.atual === 'pesquisa') VA.ir('pesquisa'); }, 2500);
  }
};

VA.telas.marketing = {
  async render(el, extra) {
    const [mk, est, c] = await Promise.all([VA.api('marketing'), VA.api('estoque'), VA.api('central_estado')]);
    const produtos = est.produtos.filter(p => p.status !== 'apagado');
    const ativas = c.missoes.some(m => !String(m.estado).startsWith('concluida'));
    el.innerHTML = `<h1>Marketing especializado</h1>
      <p class="sub">Cria campanhas com os dados confirmados do cadastro. Quando você executa a equipe, recebe também os resumos de Pesquisa, Mercado, Estoque, Clientes e Financeiro — sem publicar nada automaticamente.</p>
      <div class="grade g2"><div class="cartao"><h2>📣 Campanha integrada</h2>
        <label class="campo">Produto<select id="mk-prod"><option value="">escolha</option>${produtos.map(p => `<option value="${p.id}">${VA.esc(p.titulo)}</option>`).join('')}</select></label>
        <label class="campo" style="margin-top:8px">Objetivo<input id="mk-obj" placeholder="Ex.: vender mais sem baixar a margem"></label>
        <button class="b pri" id="mk-equipe" style="margin-top:10px">Executar todos e montar campanha</button>
        <p class="peq">A primeira rodada é paralela; depois o Marketing relê as saídas compartilhadas e salva um rascunho integrado.</p></div>
        <div class="cartao"><h2>✍ Criar peça direta</h2><div class="grade g2">
          <label class="campo">Rede<select id="mk-rede">${Object.entries(mk.redes).map(([v,n]) => `<option value="${v}">${VA.esc(n)}</option>`).join('')}</select></label>
          <label class="campo">Tática<select id="mk-tatica">${Object.entries(mk.taticas).map(([v,t]) => `<option value="${v}">${VA.esc(t.nome)}</option>`).join('')}</select></label></div>
          <label class="campo">Link do produto<input id="mk-link" placeholder="opcional"></label><button class="b" id="mk-gerar" style="margin-top:10px">Gerar rascunho</button>
          <p class="peq">${mk.modelos_aprendidos} modelo(s) aprendido(s) das suas edições.</p></div></div>
      <div class="grade g2" style="margin-top:12px"><div class="cartao"><h2>Rascunhos e campanhas</h2><div class="col">${mk.pecas.map(p => `<button class="item clic" data-peca="${p.id}"><span class="et">${VA.esc(p.rede)}</span><span style="flex:1"><b>${VA.esc(p.produto_titulo || p.titulo)}</b><br><span class="peq">${VA.esc(p.titulo)} · ${VA.esc(p.status)}</span></span></button>`).join('') || '<div class="vazio">Nenhuma peça ainda.</div>'}</div></div>
        <div class="cartao"><h2>Missões da equipe</h2><div class="col">${c.missoes.slice(0,8).map(m => CentralVA.missao(m)).join('') || '<div class="vazio">Nenhuma missão ainda.</div>'}</div></div></div>`;
    if(extra&&extra.produto_id)el.querySelector('#mk-prod').value=String(extra.produto_id);
    const gerar = async () => { const pid=+el.querySelector('#mk-prod').value; if(!pid)return VA.pulsar('#mk-prod'); const p=await VA.api('marketing_gerar',{produto_id:pid,rede:el.querySelector('#mk-rede').value,tatica:el.querySelector('#mk-tatica').value,link:el.querySelector('#mk-link').value}); this.editar(p); };
    el.querySelector('#mk-gerar').onclick=()=>gerar().catch(VA.erro);
    el.querySelector('#mk-equipe').onclick=async()=>{const pid=el.querySelector('#mk-prod').value;if(!pid)return VA.pulsar('#mk-prod');const b=el.querySelector('#mk-equipe');b.disabled=true;b.textContent='especialistas trabalhando…';try{const id=await CentralVA.rodar(el.querySelector('#mk-obj').value||'Criar campanha completa para este produto',pid,'marketing');CentralVA.abrir(id);setTimeout(()=>VA.ir('marketing'),1200);}catch(e){VA.erro(e);b.disabled=false;b.textContent='Executar todos e montar campanha';}};
    el.querySelectorAll('[data-peca]').forEach(b=>b.onclick=()=>this.editar(mk.pecas.find(p=>p.id===+b.dataset.peca)));
    CentralVA.ligarCliques(el);
    if(ativas)setTimeout(()=>{if(VA.atual==='marketing')VA.ir('marketing');},2500);
  },
  editar(p) {
    const m=VA.modal(`<h3>${p.id?'Editar peça':'Novo rascunho'}</h3><label class="campo">Título<input id="me-tit" value="${VA.esc(p.titulo||'')}"></label>
      <label class="campo">Roteiro<textarea id="me-rot" rows="7">${VA.esc(p.roteiro||'')}</textarea></label><label class="campo">Legenda<textarea id="me-leg" rows="6">${VA.esc(p.legenda||'')}</textarea></label>
      <label class="campo">Hashtags<input id="me-hash" value="${VA.esc(p.hashtags||'')}"></label><label class="campo">Sugestão de imagem<textarea id="me-img" rows="3">${VA.esc(p.sugestao_imagem||'')}</textarea></label>
      <div class="linha fim"><button class="b" data-fechar>Cancelar</button>${p.id?'<button class="b peri" id="me-apagar">Apagar</button>':''}<button class="b pri" id="me-ok">Salvar rascunho</button></div>`,{largo:true});
    m.querySelector('#me-ok').onclick=async()=>{const peca={...p,titulo:m.querySelector('#me-tit').value,roteiro:m.querySelector('#me-rot').value,legenda:m.querySelector('#me-leg').value,hashtags:m.querySelector('#me-hash').value,sugestao_imagem:m.querySelector('#me-img').value,status:p.status||'rascunho',editado:1};delete peca.id;delete peca.produto_titulo;delete peca.origem;delete peca.insumos_compartilhados;delete peca.aviso_pesquisa;await VA.api('marketing_salvar',{id:p.id,peca});m.fechar();VA.toast('Rascunho salvo e estilo aprendido.','ok');VA.ir('marketing');};
    if(p.id)m.querySelector('#me-apagar').onclick=async()=>{if(await VA.confirmar('Apagar esta peça?','Apagar')){await VA.api('marketing_apagar',{id:p.id});m.fechar();VA.ir('marketing');}};
  }
};
