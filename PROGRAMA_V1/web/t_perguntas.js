// VA · Perguntas dos clientes: resposta com base no anúncio, pesquisa online com aprovação, respostas aprendidas (Claude, 02/12/2026).
'use strict';
VA.CHAT_SHOPEE = 'https://seller.shopee.com.br/webchat/conversations';

VA.telas.perguntas = {
  aba: 'fila',
  async render(el) {
    const [d, est] = await Promise.all([VA.api('perguntas'), VA.api('estoque')]);
    const prods = est.produtos.filter(p => p.status !== 'apagado');
    const opcoesProd = sel => `<option value="">— qual produto? —</option>` + prods.map(p => `<option value="${p.id}" ${p.id === sel ? 'selected' : ''}>${VA.esc(p.titulo)}</option>`).join('');
    const esperando = d.perguntas.filter(q => !q.enviado && ['esperando', 'precisa_voce', 'rascunho'].includes(q.status));
    const feitas = d.perguntas.filter(q => !esperando.includes(q));
    const aba = this.aba;
    const card = q => {
      const esp = esperando.includes(q);
      const st = {rascunho: '<span class="et ok">resposta pronta, confira</span>', precisa_voce: '<span class="et pe">não sei responder: precisa de você</span>',
        esperando: '<span class="et al">esperando</span>', respondida: q.enviado ? '<span class="et ok">enviada</span>' : '<span class="et al">respondida, falta colar no chat</span>',
        pulada: '<span class="et">pulada</span>'}[q.status] || '';
      return `<div class="cartao perg ${esp ? 'esperando' : ''}" id="perg-${q.id}" data-id="${q.id}">
        <div class="linha"><b>💬 ${VA.esc(q.cliente_nome || 'cliente')}</b><span class="peq">${VA.esc(q.site)} · ${VA.data(q.recebida)}${esp ? ' · há ' + VA.tempo(VA.minDesde(q.recebida)) : ''}</span>${st}
          <span style="margin-left:auto"></span><button class="x" data-q="apagar" title="Apagar esta pergunta">✕</button></div>
        <p style="font-size:1.08em;margin:8px 0">“${VA.esc(q.texto)}”</p>
        <label class="campo">Produto da pergunta<select data-q="produto" title="Ligar a pergunta ao produto certo (o atendente usa os dados dele)">${opcoesProd(q.produto_id)}</select></label>
        ${esp ? `
        <label class="campo" style="margin-top:8px">Resposta ${q.fonte ? `<span class="dica">fonte: ${VA.esc(q.fonte)}${q.confianca ? ' · confiança ' + Math.round(q.confianca * 100) + '%' : ''}</span>` : ''}
          <textarea data-q="texto" rows="3" placeholder="${q.status === 'precisa_voce' ? 'O anúncio não tem esse dado. Escreva a resposta ou peça para pesquisar online.' : ''}">${VA.esc(q.resposta || q.sugestao || '')}</textarea></label>
        <div class="linha" style="margin-top:6px">
          <label class="peq" title="A próxima pergunta parecida já sai com esta resposta"><input type="checkbox" data-q="aprender" checked> guardar para perguntas parecidas</label>
          <label class="peq" title="Vale para qualquer produto (ex.: prazo de envio)"><input type="checkbox" data-q="geral"> vale para todos os produtos</label>
        </div>
        <div class="linha" style="margin-top:8px">
          <button class="b pri" data-q="enviar" title="${d.shopee_ok ? 'Envia pela API da Shopee' : 'Sem API: copia a resposta e abre o chat da Shopee para colar'}">${d.shopee_ok ? 'Enviar para o cliente' : 'Responder (copia e abre o chat)'}</button>
          <button class="b" data-q="pesquisar" title="Procura o dado no link do fornecedor; o que achar espera sua aprovação">🔎 Pesquisar online</button>
          <button class="b" data-q="sugerir" title="Refaz a sugestão com os dados atuais do anúncio">↻ Refazer sugestão</button>
          <button class="b" data-q="copiar" title="Copiar a resposta">Copiar</button>
          <button class="b" data-q="pular" title="Tirar da fila sem responder">Pular</button>
        </div>` : `
        ${q.resposta ? `<pre class="bloco">${VA.esc(q.resposta)}</pre>` : ''}
        <div class="linha" style="margin-top:6px">${!q.enviado && q.resposta ? `<button class="b" data-q="copiar-r" title="Copiar de novo">Copiar</button><button class="b" data-acao="link" data-url="${VA.CHAT_SHOPEE}">Abrir chat da Shopee</button><button class="b pri" data-q="enviada" title="Já colei no chat da Shopee">Marcar como enviada</button>` : ''}</div>`}
      </div>`;
    };
    el.innerHTML = `
      <h1>Perguntas dos clientes</h1>
      <p class="sub">O atendente responde só com o que está publicado no anúncio. Quando não sabe, pede para você e pode pesquisar online, mas nada da internet entra sem a sua aprovação.</p>
      <div class="abas">
        <button class="aba ${aba === 'fila' ? 'on' : ''}" data-aba="fila">Esperando você (${esperando.length})</button>
        <button class="aba ${aba === 'aprovar' ? 'on' : ''}" data-aba="aprovar">Aprovar dados pesquisados (${d.pendentes.length})</button>
        <button class="aba ${aba === 'feitas' ? 'on' : ''}" data-aba="feitas">Respondidas (${feitas.length})</button>
        <button class="aba ${aba === 'aprendidas' ? 'on' : ''}" data-aba="aprendidas">Respostas aprendidas</button>
      </div>
      <div class="grade g-lado">
        <div class="col" id="lista-perg">
          ${aba === 'fila' ? (esperando.map(card).join('') || '<div class="vazio">Nenhuma pergunta esperando. 🎉</div>') : ''}
          ${aba === 'feitas' ? (feitas.map(card).join('') || '<div class="vazio">Nada respondido ainda.</div>') : ''}
          ${aba === 'aprovar' ? `<div class="cartao" id="bloco-aprovar"><h2>🔎 Dados achados na internet</h2>
              <p class="peq">Confira se é o <b>mesmo produto</b> (pode ser um parecido). Só o que você aprovar vira dado do anúncio.</p>
              <div class="col">${d.pendentes.map(k => `<div class="item" style="flex-direction:column;align-items:stretch" data-k="${k.id}">
                <div class="linha"><b>${VA.esc(k.produto_titulo || 'produto')}</b><span class="et">${VA.esc(k.campo)}</span>
                  <button class="b mini" data-acao="link" data-url="${VA.esc(k.fonte_url)}" title="Abrir a página de onde veio">ver fonte ↗</button></div>
                <label class="campo">Campo do anúncio <input data-k="campo" value="${VA.esc(k.campo)}" title="Nome do campo onde o dado vai ficar (ex.: bateria, voltagem)"></label>
                <label class="campo">Valor (pode corrigir) <textarea data-k="valor" rows="2">${VA.esc(k.valor)}</textarea></label>
                <div class="linha"><button class="b pri" data-k="sim">✅ É o mesmo produto: aprovar</button><button class="b peri" data-k="nao">❌ Não é o mesmo / errado</button></div>
              </div>`).join('') || '<div class="vazio">Nada esperando aprovação.</div>'}</div></div>` : ''}
          ${aba === 'aprendidas' ? '<div id="aprendidas" class="col"><p class="peq">carregando…</p></div>' : ''}
        </div>
        <div class="col">
          <div class="cartao" id="bloco-nova"><h2>➕ Pergunta nova</h2>
            <p class="peq">${d.shopee_ok ? 'As perguntas chegam sozinhas pela API. Também dá para colar aqui.' : 'Sem a API da Shopee, cole aqui a pergunta do chat; o atendente prepara a resposta.'}</p>
            <label class="campo">Pergunta<textarea id="nova-texto" rows="3" placeholder="Cole a pergunta do cliente"></textarea></label>
            <label class="campo">Cliente<input id="nova-cliente" placeholder="nome ou usuário"></label>
            <label class="campo">Produto<select id="nova-prod">${opcoesProd(null)}</select></label>
            <label class="campo">Site<select id="nova-site"><option value="shopee">Shopee</option><option value="mercadolivre">Mercado Livre</option><option value="site">Site próprio</option><option value="whatsapp">WhatsApp</option></select></label>
            <button class="b pri" id="nova-ok" style="margin-top:8px">Preparar resposta</button>
          </div>
          <div class="cartao"><h2>Como sai a resposta</h2><p class="peq">${d.shopee_ok ? 'API da Shopee ligada: a resposta vai direto para o chat do cliente.' :
            'A API da Shopee ainda não está ligada. O VA copia a resposta e abre o chat; você cola e marca como enviada. Para responder sozinho, ligue a API em Ajustes.'}</p>
            <div class="linha"><button class="b" data-acao="link" data-url="${VA.CHAT_SHOPEE}">Abrir chat da Shopee ↗</button><button class="b" data-acao="ir" data-tela="config" data-alvo="cfg-shopee">Ligar a API</button></div></div>
        </div>
      </div>`;
    if (aba === 'aprendidas') this.aprendidas(el.querySelector('#aprendidas'));
    el.querySelector('#nova-ok').onclick = async () => {
      const texto = el.querySelector('#nova-texto').value.trim();
      if (!texto) return VA.pulsar('#nova-texto');
      try {
        const r = await VA.api('pergunta_nova', {texto, cliente_nome: el.querySelector('#nova-cliente').value, produto_id: +el.querySelector('#nova-prod').value || null, site: el.querySelector('#nova-site').value});
        VA.toast(r.sabe ? 'Resposta preparada com os dados do anúncio. Confira e envie.' : 'O anúncio não tem esse dado: precisa de você.', r.sabe ? 'ok' : '');
        this.aba = 'fila'; VA.ir('perguntas', 'perg-' + r.id);
      } catch (e) { VA.erro(e); }
    };
    el.onclick = async ev => {
      const t = ev.target;
      if (t.dataset.aba) { this.aba = t.dataset.aba; return VA.ir('perguntas'); }
      const k = t.closest('[data-k]');
      if (k && (t.dataset.k === 'sim' || t.dataset.k === 'nao')) {
        const box = t.closest('.item'); const id = +box.dataset.k;
        try {
          if (t.dataset.k === 'sim') { await VA.api('conhecimento_aprovar', {id, valor: box.querySelector('[data-k=valor]').value, campo: box.querySelector('[data-k=campo]').value}); VA.toast('Aprovado: virou dado do anúncio e a resposta foi refeita.', 'ok'); }
          else { await VA.api('conhecimento_recusar', {id}); VA.toast('Recusado. Não entra no anúncio.'); }
        } catch (e) { VA.erro(e); }
        return VA.ir('perguntas');
      }
      const c = t.closest('.perg'); if (!c || !t.dataset.q) return;
      const id = +c.dataset.id; const q = d.perguntas.find(x => x.id === id);
      const txt = () => (c.querySelector('[data-q=texto]') || {}).value || '';
      try {
        switch (t.dataset.q) {
          case 'apagar': if (await VA.confirmar('Apagar esta pergunta?', 'Apagar')) { await VA.api('pergunta_apagar', {id}); VA.ir('perguntas'); } break;
          case 'copiar': VA.copiar(txt()); break;
          case 'copiar-r': VA.copiar(q.resposta); break;
          case 'pular': await VA.api('pergunta_pular', {id}); VA.ir('perguntas'); break;
          case 'enviada': await VA.api('pergunta_marcar_enviada', {id}); VA.ir('perguntas'); break;
          case 'sugerir': { const r = await VA.api('pergunta_sugerir', {id}); VA.toast(r.sabe ? 'Sugestão refeita.' : 'Ainda não sei: ' + r.fonte); VA.ir('perguntas', 'perg-' + id); break; }
          case 'pesquisar': {
            const url = await VA.pedirTexto('Link para pesquisar (deixe vazio para usar o link de compra do produto)', '');
            if (url === null) break;
            t.disabled = true; t.textContent = 'pesquisando…';
            const r = await VA.api('pergunta_pesquisar', {id, url});
            VA.toast(r.achados.length ? `Achei ${r.achados.length} trecho(s). Confira na aba "Aprovar dados pesquisados".` : 'Não achei nada que responda. ' + (r.erros[0] || ''), r.achados.length ? 'ok' : '');
            if (r.achados.length) this.aba = 'aprovar';
            VA.ir('perguntas', r.achados.length ? 'bloco-aprovar' : 'perg-' + id); break;
          }
          case 'enviar': {
            const resposta = txt().trim();
            if (!resposta) return VA.pulsar(c.querySelector('[data-q=texto]'));
            const r = await VA.api('pergunta_responder', {id, resposta, aprender: c.querySelector('[data-q=aprender]').checked, geral: c.querySelector('[data-q=geral]').checked});
            if (r.envio.enviado) VA.toast('Enviado para o cliente.', 'ok');
            else { await VA.copiar(resposta); VA.abrirLink(VA.CHAT_SHOPEE); VA.toast('Resposta copiada e chat aberto: cole lá e depois clique em "Marcar como enviada".'); }
            VA.ir('perguntas'); break;
          }
        }
      } catch (e) { VA.erro(e); }
    };
    el.onchange = async ev => {
      const t = ev.target; const c = t.closest('.perg');
      if (c && t.dataset.q === 'produto') {
        // trocar o produto refaz a sugestão com os dados do produto certo
        await VA.api('pergunta_produto', {id: +c.dataset.id, produto_id: +t.value || null}).catch(VA.erro);
        VA.ir('perguntas', 'perg-' + c.dataset.id);
      }
    };
  },
  async aprendidas(box) {
    const r = await VA.api('respostas');
    box.innerHTML = r.respostas.map(a => `<div class="cartao" data-r="${a.id}">
      <div class="linha"><span class="et">${VA.esc(a.intencao || 'geral')}</span><span class="peq">${VA.esc(a.produto_titulo || 'todos os produtos')} · usada ${a.usos}×</span>
        <span style="margin-left:auto"></span><button class="x" data-r-apagar="${a.id}" title="Esquecer esta resposta">✕</button></div>
      <p class="peq">Pergunta de exemplo: “${VA.esc(a.pergunta_exemplo)}”</p>
      <textarea data-r-texto="${a.id}" rows="2">${VA.esc(a.texto)}</textarea>
      <div class="linha fim"><button class="b mini" data-r-salvar="${a.id}">Salvar mudança</button></div></div>`).join('') || '<div class="vazio">Ainda não há respostas aprendidas. Cada resposta que você enviar com "guardar" entra aqui.</div>';
    box.onclick = async ev => {
      const t = ev.target;
      if (t.dataset.rApagar && await VA.confirmar('Esquecer esta resposta aprendida?', 'Esquecer')) { await VA.api('resposta_apagar', {id: +t.dataset.rApagar}); this.aprendidas(box); }
      if (t.dataset.rSalvar) { await VA.api('resposta_salvar', {id: +t.dataset.rSalvar, texto: box.querySelector(`[data-r-texto="${t.dataset.rSalvar}"]`).value}); VA.toast('Salvo.', 'ok'); }
    };
  }
};
