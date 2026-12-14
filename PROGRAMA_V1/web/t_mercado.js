// VA · Pesquisa de mercado (Paraguai × AliExpress, margem, Anatel), Vigia de promoções e Fiscal Anatel (Claude, 02/12/2026).
'use strict';
VA.telas.mercado = {
  async render(el) {
    const r = await VA.api('mercado');
    const tot = Object.values(r.por_origem).reduce((a, b) => a + b, 0) || 1;
    const corAn = {homologado: 'ok', nao_precisa: 'ok', parecidos: 'al', sem_base: 'al', nao_conferido: 'al', sem_registro: 'pe'};
    el.innerHTML = `
      <h1>Pesquisa de mercado</h1>
      <p class="sub">O que mais vende na sua loja (por origem), e ideias de produtos com preço na Shopee, custo no Paraguai/AliExpress, margem e situação na Anatel, tudo cruzado.</p>
      <div class="grade g2">
        <div class="cartao"><h2>📊 O que você mais vende (90 dias)</h2>
          <div class="col">${Object.entries(r.por_origem).sort((a, b) => b[1] - a[1]).map(([o, q]) => `<div><div class="linha"><b>${VA.esc(o)}</b><span class="peq">${q} unidade(s)</span></div>
            <div class="barra-prog"><i style="width:${Math.round(100 * q / tot)}%"></i></div></div>`).join('') || '<span class="peq">Ainda sem vendas registradas: importe os pedidos em Clientes.</span>'}</div>
          <div class="col" style="margin-top:10px">${r.mais_vendidos.map(m => `<div class="item"><span style="flex:1">${VA.esc(m.titulo)} <span class="et">${VA.esc(m.origem)}</span></span><b>${m.vendidos_90d}×</b><span class="peq">${VA.rs(m.lucro_un)}/un</span></div>`).join('')}</div>
        </div>
        <div class="cartao"><h2>🔎 Pesquisar um produto</h2>
          <label class="campo">Produto<input id="m-termo" placeholder="Ex.: mini projetor portátil"></label>
          <div class="linha" style="margin-top:8px">
            <button class="b pri" id="m-py" title="Lê a busca do Compras Paraguai e mostra os preços em dólar e reais">Preço no Paraguai</button>
            <button class="b" id="m-links" title="Abre as buscas prontas (Shopee mais vendidos, menor preço, AliExpress, Anatel…)">Abrir buscas</button>
            <button class="b" id="m-link" title="Cole o link de um anúncio para ler título e preço">Ler um link</button>
          </div>
          <div id="m-res" class="peq" style="margin-top:8px"></div>
          <p class="peq">Cotação usada: US$ 1 = ${VA.rs(r.cotacao_dolar)} (mude em Ajustes).</p>
        </div>
      </div>
      <div class="cartao" style="margin-top:12px"><h2>💡 Ideias de produtos <span class="dir"><button class="b mini pri" id="m-nova">➕ Ideia</button></span></h2>
        <p class="peq">Nota = margem × procura × risco Anatel. Produto que precisa de homologação e não tem registro cai muito.</p>
        <table><thead><tr><th>Produto</th><th>Origem</th><th>Custo</th><th>Preço na Shopee</th><th>Ganha/un</th><th>Procura</th><th>Anatel</th><th>Nota</th><th></th></tr></thead><tbody>
        ${r.ideias.map(m => `<tr id="merc-${m.id}"><td><b>${VA.esc(m.nome)}</b><br><span class="peq">${VA.esc(m.nota || '')}</span></td><td>${VA.esc(m.origem)}</td>
          <td>${VA.rs(m.custo)}<br><span class="peq">US$ ${m.custo_usd ?? '—'}</span></td><td>${VA.rs(m.preco_shopee)}</td>
          <td style="color:${m.calc.lucro < 0 ? 'var(--pe)' : 'var(--ok)'}">${VA.rs(m.calc.lucro)}<br><span class="peq">${m.calc.margem_pct}%</span></td>
          <td>${m.vendas_vistas || 0} vendas vistas</td><td><span class="et ${corAn[m.anatel] || ''}" title="${VA.esc(m.anatel_nota)}">${VA.esc(m.anatel.replace('_', ' '))}</span></td>
          <td><b>${m.nota}</b></td>
          <td style="white-space:nowrap"><button class="b mini" data-m-ed="${m.id}" title="Editar">✎</button>
            <button class="b mini" data-m-prod="${m.id}" title="Vira rascunho no cadastro">→ Cadastrar</button>
            <button class="b mini" data-m-vig="${m.id}" title="Vigiar promoção do link do fornecedor">🔔</button>
            <button class="x" data-m-apagar="${m.id}" title="Apagar ideia">✕</button></td></tr>`).join('') || '<tr><td colspan="9"><div class="vazio">Nenhuma ideia ainda. Clique em ➕ Ideia.</div></td></tr>'}</tbody></table></div>`;
    const termo = () => el.querySelector('#m-termo').value.trim();
    el.querySelector('#m-py').onclick = async () => {
      if (!termo()) return VA.pulsar('#m-termo');
      const box = el.querySelector('#m-res'); box.textContent = 'lendo o Compras Paraguai…';
      try {
        const p = await VA.api('mercado_paraguai', {termo: termo()});
        box.innerHTML = p.quantos ? `Achei ${p.quantos} preço(s): menor US$ ${p.menor} (${VA.rs(p.menor_brl)}), mediana US$ ${p.mediana} (${VA.rs(p.mediana_brl)}).
          <button class="b mini" data-acao="link" data-url="${VA.esc(p.url)}">ver ↗</button>` : 'A página abriu mas não mostrou preços. <button class="b mini" data-acao="link" data-url="' + VA.esc(p.url) + '">abrir ↗</button>';
      } catch (e) { box.textContent = 'Não consegui ler: ' + e.message; }
    };
    el.querySelector('#m-links').onclick = async () => {
      if (!termo()) return VA.pulsar('#m-termo');
      const l = (await VA.api('mercado_links', {termo: termo()})).links;
      VA.modal(`<h3>Buscas prontas para “${VA.esc(termo())}”</h3><div class="col">${Object.entries(l).map(([n, u]) => `<button class="b" data-acao="link" data-url="${VA.esc(u)}">${VA.esc(n)} ↗</button>`).join('')}</div>
        <div class="linha fim" style="margin-top:10px"><button class="b" data-fechar>Fechar</button></div>`);
    };
    el.querySelector('#m-link').onclick = async () => {
      const u = await VA.pedirTexto('Cole o link do anúncio'); if (!u) return;
      const box = el.querySelector('#m-res'); box.textContent = 'lendo…';
      try { const p = await VA.api('mercado_ler_link', {url: u}); box.innerHTML = `<b>${VA.esc(p.titulo)}</b><br>${p.preco ? 'preço lido: ' + p.preco.preco + ' ' + VA.esc(p.preco.moeda || '') + ' (' + p.preco.fonte + ')' : 'não achei o preço nesta página'}`; }
      catch (e) { box.textContent = 'Não consegui ler: ' + e.message; }
    };
    el.querySelector('#m-nova').onclick = () => this.editar(null);
    el.onclick = async e => {
      const t = e.target;
      if (t.dataset.mEd) this.editar(r.ideias.find(m => m.id === +t.dataset.mEd));
      if (t.dataset.mProd) { const x = await VA.api('mercado_virar_produto', {id: +t.dataset.mProd}); VA.ir('cadastro', null, {id: x.produto_id}); }
      if (t.dataset.mVig) { const m = r.ideias.find(x => x.id === +t.dataset.mVig); if (!m.link_fornecedor) return VA.toast('Esta ideia não tem link do fornecedor: edite e cole o link.', 'erro'); await VA.api('vigia_salvar', {vigia: {nome: m.nome, url: m.link_fornecedor}}).then(() => VA.toast('Vigiando promoções deste link.', 'ok')).catch(VA.erro); }
      if (t.dataset.mApagar && await VA.confirmar('Apagar esta ideia?', 'Apagar')) { await VA.api('mercado_apagar', {id: +t.dataset.mApagar}); VA.ir('mercado'); }
    };
  },
  editar(m) {
    m = m || {nome: '', origem: 'paraguai', custo: '', preco_shopee: '', vendas_vistas: '', link_fornecedor: '', link_shopee: '', tipo: 'outro', nota: ''};
    const md = VA.modal(`<h3>${m.id ? 'Editar ideia' : 'Ideia de produto'}</h3>
      <label class="campo">Produto<input id="i-nome" value="${VA.esc(m.nome)}"></label>
      <div class="grade g3"><label class="campo">Origem<select id="i-origem">${['paraguai', 'aliexpress', 'nacional', 'outro'].map(o => `<option ${m.origem === o ? 'selected' : ''}>${o}</option>`).join('')}</select></label>
        <label class="campo">Custo (R$)<input id="i-custo" value="${m.custo || ''}" inputmode="decimal"></label><label class="campo">Preço na Shopee (R$)<input id="i-preco" value="${m.preco_shopee || ''}" inputmode="decimal"></label></div>
      <div class="grade g2"><label class="campo">Vendas vistas na Shopee<input id="i-vendas" type="number" value="${m.vendas_vistas || ''}" title="O número de vendidos que aparece no anúncio concorrente"></label>
        <label class="campo">Tipo<select id="i-tipo">${Object.entries(VA.cat ? VA.cat.tipos : {outro: {nome: 'Outro'}}).map(([k, t]) => `<option value="${k}" ${m.tipo === k ? 'selected' : ''}>${t.nome}</option>`).join('')}</select></label></div>
      <label class="campo">Link do fornecedor<input id="i-forn" value="${VA.esc(m.link_fornecedor)}"></label>
      <label class="campo">Link do anúncio na Shopee<input id="i-shopee" value="${VA.esc(m.link_shopee)}"></label>
      <label class="campo">Nota<input id="i-nota" value="${VA.esc(m.nota)}"></label>
      <div class="linha fim" style="margin-top:10px"><button class="b" data-fechar>Cancelar</button><button class="b pri" id="i-ok">Salvar e cruzar com a Anatel</button></div>`);
    md.querySelector('#i-ok').onclick = async () => {
      const q = s => md.querySelector(s).value;
      try {
        const r = await VA.api('mercado_salvar', {id: m.id, item: {nome: q('#i-nome'), origem: q('#i-origem'), custo: VA.num(q('#i-custo')), preco_shopee: VA.num(q('#i-preco')),
          vendas_vistas: +q('#i-vendas') || 0, tipo: q('#i-tipo'), link_fornecedor: q('#i-forn'), link_shopee: q('#i-shopee'), nota: q('#i-nota')}});
        md.fechar(); VA.toast('Anatel: ' + r.anatel.texto, r.anatel.veredito === 'sem_registro' ? 'erro' : 'ok'); VA.ir('mercado', 'merc-' + r.id);
      } catch (e) { VA.erro(e); }
    };
    VA.catalogo();
  }
};

VA.telas.vigia = {
  async render(el) {
    const r = await VA.api('vigias');
    el.innerHTML = `
      <h1>Vigia de promoções</h1>
      <p class="sub">Cole o link de um produto (AliExpress, Compras Paraguai, Shopee…). No momento ocioso o VA olha o preço de tempos em tempos e avisa quando cai.</p>
      <div class="cartao" id="vig-novo"><div class="grade g4">
        <label class="campo" style="grid-column:span 2">Link do produto<input id="v-url" placeholder="https://…"></label>
        <label class="campo">Nome (opcional)<input id="v-nome"></label>
        <label class="campo">Avisar abaixo de (preço)<input id="v-alvo" inputmode="decimal" placeholder="opcional"></label></div>
        <div class="linha" style="margin-top:8px"><label class="campo" style="width:200px">Olhar a cada<select id="v-int"><option value="3">3 horas</option><option value="6" selected>6 horas</option><option value="12">12 horas</option><option value="24">1 dia</option></select></label>
          <span style="flex:1"></span><button class="b pri" id="v-ok">Começar a vigiar</button></div></div>
      <div class="col" style="margin-top:12px">${r.vigias.map(v => `<div class="cartao" id="vig-${v.id}">
        <div class="linha"><b>${VA.esc(v.nome || v.url)}</b><span class="et">${VA.esc(v.loja)}</span>
          ${v.status === 'promocao' ? '<span class="et ok">🔔 PROMOÇÃO</span>' : v.status === 'erro' || v.status === 'sem_preco' ? '<span class="et al">não li o preço</span>' : ''}
          ${v.ativo ? '' : '<span class="et">pausado</span>'}<span style="flex:1"></span>
          <button class="b mini" data-v-ler="${v.id}" title="Olhar o preço agora">↻ Olhar agora</button>
          <button class="b mini" data-acao="link" data-url="${VA.esc(v.url)}">abrir ↗</button>
          ${v.status === 'promocao' ? `<button class="b mini" data-v-visto="${v.id}">Já vi</button>` : ''}
          <button class="b mini" data-v-pausa="${v.id}" data-ativo="${v.ativo}">${v.ativo ? '⏸ Pausar' : '▶ Retomar'}</button>
          <button class="x" data-v-apagar="${v.id}" title="Parar de vigiar e apagar">✕</button></div>
        <div class="peq">Agora: <b>${v.ultimo_preco != null ? v.ultimo_preco + ' ' + VA.esc(v.moeda || '') : '—'}</b> · menor visto: ${v.menor_preco ?? '—'} · alvo: ${v.preco_alvo || '—'} · última olhada: ${VA.data(v.ultima_leitura)} · a cada ${v.intervalo_h} h</div>
        <div class="peq">${v.leituras.slice(0, 8).map(l => l.ok ? `${VA.data(l.data)}: ${l.preco}` : `${VA.data(l.data)}: ${VA.esc(l.nota)}`).join(' · ')}</div></div>`).join('') || '<div class="vazio">Nenhum link vigiado ainda.</div>'}</div>`;
    el.querySelector('#v-ok').onclick = async () => {
      const url = el.querySelector('#v-url').value.trim(); if (!url) return VA.pulsar('#v-url');
      const b = el.querySelector('#v-ok'); b.disabled = true; b.textContent = 'lendo o preço…';
      try {
        const x = await VA.api('vigia_salvar', {vigia: {url, nome: el.querySelector('#v-nome').value, preco_alvo: VA.num(el.querySelector('#v-alvo').value), intervalo_h: +el.querySelector('#v-int').value}});
        VA.toast(x.leitura && x.leitura.ok ? `Vigiando. Preço agora: ${x.leitura.preco}` : 'Vigiando, mas não consegui ler o preço desta página agora (vou tentar de novo).', x.leitura && x.leitura.ok ? 'ok' : '');
        VA.ir('vigia', 'vig-' + x.id);
      } catch (e) { VA.erro(e); b.disabled = false; b.textContent = 'Começar a vigiar'; }
    };
    el.onclick = async e => {
      const t = e.target;
      try {
        if (t.dataset.vLer) { t.textContent = 'olhando…'; const x = await VA.api('vigia_rodar', {id: +t.dataset.vLer}); VA.toast(x.ok ? `Preço: ${x.preco}` : x.erro, x.ok ? 'ok' : 'erro'); VA.ir('vigia', 'vig-' + t.dataset.vLer); }
        if (t.dataset.vVisto) { await VA.api('vigia_visto', {id: +t.dataset.vVisto}); VA.ir('vigia'); }
        if (t.dataset.vPausa) { await VA.api('vigia_salvar', {id: +t.dataset.vPausa, vigia: {url: r.vigias.find(v => v.id === +t.dataset.vPausa).url, ativo: t.dataset.ativo === '1' ? 0 : 1}, ler_agora: false}); VA.ir('vigia'); }
        if (t.dataset.vApagar && await VA.confirmar('Parar de vigiar este link?', 'Parar')) { await VA.api('vigia_apagar', {id: +t.dataset.vApagar}); VA.ir('vigia'); }
      } catch (er) { VA.erro(er); }
    };
  }
};

VA.telas.anatel = {
  async render(el) {
    const s = await VA.api('anatel_status');
    const est = await VA.api('agente_rodar', {id: 'anatel'});
    const cor = {homologado: 'ok', nao_precisa: 'ok', parecidos: 'al', sem_base: 'al', sem_registro: 'pe'};
    const t = s.tarefa;
    el.innerHTML = `
      <h1>Fiscal Anatel</h1>
      <p class="sub">Cruza seus produtos e ideias com a base pública de produtos homologados. A Shopee às vezes bloqueia produto homologado porque o banco dela está desatualizado: aqui você guarda o número para contestar.</p>
      <div class="grade g2">
        <div class="cartao"><h2>Base local da Anatel</h2>
          <p>${s.base ? `<b>${s.base.linhas.toLocaleString('pt-BR')}</b> produtos · atualizada em ${VA.esc(s.base.importado)}` : 'Ainda não baixada.'}</p>
          ${t && t.rodando ? `<p class="peq">${t.etapa}… ${t.total ? Math.round(100 * t.feito / t.total) + '%' : Math.round(t.feito / 1e6) + ' MB'}</p>` : ''}${t && t.etapa === 'erro' ? `<p class="peq" style="color:var(--pe)">Erro: ${VA.esc(t.erro)}</p>` : ''}
          <div class="linha"><button class="b pri" id="an-baixar" title="Baixa o arquivo público da Anatel (dados abertos) e importa">⬇ Atualizar base da Anatel</button>
            <button class="b" id="an-arq" title="Se o download falhar: baixe o .zip/.csv no site da Anatel e escolha aqui">Escolher arquivo baixado</button>
            <button class="b" data-acao="link" data-url="${s.consulta}">Consulta pública ↗</button></div>
          <p class="peq">Endereço do arquivo: ${VA.esc(s.url)} (muda em Ajustes se a Anatel trocar).</p></div>
        <div class="cartao"><h2>Conferir um produto</h2>
          <div class="grade g3"><label class="campo">Nome<input id="an-nome"></label><label class="campo">Modelo<input id="an-modelo"></label><label class="campo">Nº homologação<input id="an-num"></label></div>
          <button class="b pri" id="an-ok" style="margin-top:8px">Conferir</button><div id="an-res" class="peq" style="margin-top:8px"></div></div>
      </div>
      <div class="cartao" style="margin-top:12px"><h2>Seus produtos</h2><table><thead><tr><th>Produto</th><th>Situação</th><th>O que fazer</th><th></th></tr></thead><tbody>
        ${est.itens.map(i => `<tr><td>${VA.esc(i.titulo)}</td><td><span class="et ${cor[i.veredito] || ''}">${VA.esc(i.veredito.replace('_', ' '))}</span></td><td class="peq">${VA.esc(i.texto)}</td>
          <td><button class="b mini" data-acao="ir" data-tela="estoque" data-alvo="prod-${i.id}">ver</button></td></tr>`).join('') || '<tr><td colspan="4" class="peq">nenhum produto</td></tr>'}</tbody></table></div>`;
    if (t && t.rodando) setTimeout(() => { if (VA.atual === 'anatel') VA.ir('anatel'); }, 3000);
    el.querySelector('#an-baixar').onclick = async () => { await VA.api('anatel_atualizar').catch(VA.erro); VA.toast('Baixando a base da Anatel em segundo plano…'); VA.ir('anatel'); };
    el.querySelector('#an-arq').onclick = async () => {
      const [a] = await VA.escolherArquivo('.zip,.csv'); if (!a) return;
      VA.toast('Importando…');
      try { const r = await VA.api('anatel_importar_arquivo', {nome: a.name, base64: await VA.lerArquivo(a)}); VA.toast(`${r.linhas} produtos importados.`, 'ok'); VA.ir('anatel'); } catch (e) { VA.erro(e); }
    };
    el.querySelector('#an-ok').onclick = async () => {
      const q = s2 => el.querySelector(s2).value;
      if (!q('#an-nome') && !q('#an-modelo') && !q('#an-num')) return VA.pulsar('#an-nome');
      const r = await VA.api('anatel_cruzar', {nome: q('#an-nome'), modelo: q('#an-modelo'), numero: q('#an-num')});
      el.querySelector('#an-res').innerHTML = `<span class="et ${cor[r.veredito] || ''}">${VA.esc(r.veredito.replace('_', ' '))}</span> ${VA.esc(r.texto)}<br>` +
        r.achados.slice(0, 10).map(a => `${VA.esc(a.numero)} · ${VA.esc(a.nome)} · ${VA.esc(a.modelo)} · ${VA.esc(a.fabricante)}`).join('<br>') + `<br><i>${VA.esc(r.aviso_shopee)}</i>`;
    };
  }
};
