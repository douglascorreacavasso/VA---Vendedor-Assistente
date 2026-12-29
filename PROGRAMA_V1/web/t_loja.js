// VA · Banimentos, Dinheiro, Marketing (programa separado), Agentes e Ajustes/Shopee (Claude, 02/12/2026).
'use strict';
VA.telas.avisos = {
  async render(el) {
    const [r, est] = await Promise.all([VA.api('avisos'), VA.api('estoque')]);
    const mot = {homologacao: 'homologação Anatel', marca: 'marca / propriedade intelectual', proibido: 'produto proibido', enganoso: 'informação enganosa', preco: 'preço', outro: 'outro'};
    el.innerHTML = `
      <h1>Banimentos e bloqueios</h1>
      <p class="sub">Cole aqui o aviso que a Shopee mandou. O VA descobre o produto e o motivo, diz se pode ser engano (a Shopee às vezes erra, principalmente com homologação) e escreve a contestação.</p>
      <div class="cartao"><label class="campo">Texto do aviso<textarea id="av-txt" rows="4" placeholder="Cole o e-mail ou a notificação da Shopee"></textarea></label>
        <div class="linha" style="margin-top:8px"><label class="campo" style="flex:1">Produto (se o VA não achar sozinho)<select id="av-prod"><option value="">descobrir pelo texto</option>${est.produtos.map(p => `<option value="${p.id}">${VA.esc(p.titulo)}</option>`).join('')}</select></label>
          <button class="b pri" id="av-ok">Ler o aviso</button></div></div>
      <div class="col" style="margin-top:12px">${r.avisos.map(a => `<div class="cartao" id="aviso-${a.id}">
        <div class="linha"><b>${VA.esc(a.produto_titulo || 'produto não identificado')}</b><span class="et pe">${VA.esc(mot[a.motivo] || a.motivo)}</span>
          ${a.pode_ser_engano ? '<span class="et al">pode ser engano da Shopee</span>' : ''}<span class="et">${VA.esc(a.status)}</span><span class="peq">${VA.data(a.data)}</span></div>
        <p class="peq">${VA.esc(a.texto.slice(0, 300))}</p>
        <label class="campo">Contestação pronta (edite à vontade)<textarea rows="4" id="av-c-${a.id}">${VA.esc(a.contestacao)}</textarea></label>
        <div class="linha" style="margin-top:6px"><button class="b" data-acao="copiar" data-de="#av-c-${a.id}">Copiar contestação</button>
          <button class="b" data-acao="link" data-url="https://seller.shopee.com.br/portal/product/list/violation">Abrir anúncios com violação ↗</button>
          <button class="b" data-acao="ir" data-tela="anatel">Conferir na Anatel</button>
          ${a.status === 'aberto' ? `<button class="b" data-av="contestado" data-id="${a.id}">Marquei: contestei</button>` : ''}
          ${a.status !== 'resolvido' ? `<button class="b pri" data-av="resolvido" data-id="${a.id}" title="O produto volta para à venda">Resolvido (voltou)</button>` : ''}
          <button class="b" data-av="aceito" data-id="${a.id}" title="O bloqueio estava certo; o produto fica bloqueado">Bloqueio estava certo</button></div></div>`).join('') || '<div class="vazio">Nenhum aviso de bloqueio. 👍</div>'}</div>`;
    el.querySelector('#av-ok').onclick = async () => {
      const texto = el.querySelector('#av-txt').value.trim(); if (!texto) return VA.pulsar('#av-txt');
      try {
        const x = await VA.api('aviso_ler', {texto, produto_id: +el.querySelector('#av-prod').value || null});
        VA.toast(`Motivo: ${mot[x.motivo]}. ${x.pode_ser_engano ? 'Pode ser engano: ' + x.porque.join('; ') : ''}`, x.pode_ser_engano ? 'ok' : '');
        VA.ir('avisos', 'aviso-' + x.id);
      } catch (e) { VA.erro(e); }
    };
    el.onclick = async e => { const b = e.target.closest('[data-av]'); if (b) { await VA.api('aviso_status', {id: +b.dataset.id, status: b.dataset.av}).catch(VA.erro); VA.ir('avisos'); } };
  }
};

VA.telas.dinheiro = {
  async render(el) {
    const f = await VA.api('financeiro');
    el.innerHTML = `
      <h1>Dinheiro</h1>
      <p class="sub">Saldo líquido = saldo inicial + vendas já liberadas − saídas. Cada pedido entra sozinho como "a liberar" e vira disponível quando fica concluído.</p>
      <div class="grade g4">
        <div class="cartao"><h2>Saldo líquido disponível</h2><div class="num ${f.saldo_liquido < 0 ? 'pe' : 'ok'}">${VA.rs(f.saldo_liquido)}</div>
          <button class="b mini" id="fi-inicial" title="Quanto você tinha quando começou a usar o VA">saldo inicial: ${VA.rs(f.saldo_inicial)} ✎</button></div>
        <div class="cartao"><h2>A liberar</h2><div class="num">${VA.rs(f.a_liberar)}</div><div class="peq">pedidos ainda não concluídos</div></div>
        <div class="cartao"><h2>Lucro do mês</h2><div class="num ${f.lucro_mes < 0 ? 'pe' : 'ok'}">${VA.rs(f.lucro_mes)}</div><div class="peq">${f.pedidos_mes} pedidos · vendas ${VA.rs(f.receita_mes)} − custo ${VA.rs(f.custo_mes)} − taxas ${VA.rs(f.taxas_mes)} − gastos ${VA.rs(f.gastos_mes)}</div></div>
        <div class="cartao"><h2>Saídas (total)</h2><div class="num">${VA.rs(f.saidas_total)}</div></div>
      </div>
      <div class="cartao" style="margin-top:12px"><h2>Lançar</h2><div class="grade g4">
        <label class="campo">Tipo<select id="fi-tipo"><option value="saida">Saída (gasto)</option><option value="entrada">Entrada</option></select></label>
        <label class="campo">Categoria<select id="fi-cat">${['compra_estoque', 'frete', 'embalagem', 'brindes', 'anuncio', 'saque', 'taxa', 'outros', 'venda'].map(c => `<option>${c}</option>`).join('')}</select></label>
        <label class="campo">Valor (R$)<input id="fi-valor" inputmode="decimal"></label><label class="campo">Descrição<input id="fi-desc"></label></div>
        <div class="linha fim" style="margin-top:8px"><button class="b pri" id="fi-ok">Lançar</button></div></div>
      <div class="cartao" style="margin-top:12px"><h2>Lançamentos</h2><table><thead><tr><th>Data</th><th>Tipo</th><th>Categoria</th><th>Descrição</th><th>Valor</th><th>Situação</th><th></th></tr></thead><tbody>
        ${f.lancamentos.map(l => `<tr><td>${VA.data(l.data)}</td><td>${l.tipo}</td><td>${VA.esc(l.categoria)}</td><td>${VA.esc(l.descricao)}</td>
          <td style="color:${l.tipo === 'saida' ? 'var(--pe)' : 'var(--ok)'}">${l.tipo === 'saida' ? '−' : '+'}${VA.rs(l.valor)}</td>
          <td>${l.tipo === 'entrada' ? (l.liberado ? '<span class="et ok">liberado</span>' : `<button class="b mini" data-fi-lib="${l.id}" title="O dinheiro já caiu">a liberar → liberar</button>`) : ''}</td>
          <td>${l.pedido_id ? '' : `<button class="x" data-fi-apagar="${l.id}" title="Apagar lançamento">✕</button>`}</td></tr>`).join('') || '<tr><td colspan="7" class="peq">nada lançado</td></tr>'}</tbody></table></div>`;
    el.querySelector('#fi-ok').onclick = async () => {
      const v = VA.num(el.querySelector('#fi-valor').value); if (!v) return VA.pulsar('#fi-valor');
      await VA.api('financeiro_lancar', {lancamento: {tipo: el.querySelector('#fi-tipo').value, categoria: el.querySelector('#fi-cat').value, valor: v, descricao: el.querySelector('#fi-desc').value, liberado: 1}}).catch(VA.erro);
      VA.ir('dinheiro');
    };
    el.querySelector('#fi-inicial').onclick = async () => {
      const v = await VA.pedirTexto('Saldo inicial (R$)', String(f.saldo_inicial).replace('.', ',')); if (v === null) return;
      await VA.api('config_gravar', {valores: {saldo_inicial: VA.num(v)}}); VA.ir('dinheiro');
    };
    el.onclick = async e => {
      const t = e.target;
      if (t.dataset.fiLib) { await VA.api('financeiro_liberar', {id: +t.dataset.fiLib}); VA.ir('dinheiro'); }
      if (t.dataset.fiApagar && await VA.confirmar('Apagar este lançamento?', 'Apagar')) { await VA.api('financeiro_apagar', {id: +t.dataset.fiApagar}); VA.ir('dinheiro'); }
    };
  }
};

VA.telas.marketing = {
  async render(el) {
    let ligado = false;
    try { await fetch(VA.MARKETING + 'api/ping', {cache: 'no-store', mode: 'no-cors'}); ligado = true; } catch (e) { ligado = false; }
    const est = await VA.api('estoque');
    el.innerHTML = `
      <h1>Marketing</h1>
      <p class="sub">Pedido seu de 02/12: o marketing virou um <b>programa separado</b> (textos, imagens, vídeos, campanhas, publicação nas redes e pesquisa de anúncios). Ele lê os produtos daqui, sem mudar nada no VA.</p>
      <div class="cartao"><div class="linha"><span class="ponto ${ligado ? '' : 'al'}"></span><b>Programa de Marketing ${ligado ? 'aberto' : 'fechado'}</b>
        <span class="peq">${ligado ? '' : 'abra o programa de Marketing para os botões abaixo irem direto nele'}</span><span style="flex:1"></span>
        <button class="b pri" data-acao="link" data-url="${VA.MARKETING}">Abrir o Marketing ↗</button></div></div>
      <div class="cartao" style="margin-top:12px"><h2>Abrir um produto no Marketing</h2><div class="col">
        ${est.produtos.filter(p => p.status === 'ativo').map(p => `<div class="item">${p.fotos && p.fotos[0] ? `<img class="miniatura" src="${VA.foto(p.fotos[0])}">` : ''}<span style="flex:1">${VA.esc(p.titulo)}<br><span class="peq">${VA.rs(p.preco)}</span></span>
          <button class="b" data-acao="link" data-url="${VA.MARKETING}#produto=${p.id}">📣 Abrir no Marketing</button></div>`).join('') || '<div class="vazio">Nenhum produto à venda ainda.</div>'}</div></div>`;
  }
};

VA.telas.agentes = {
  async render(el) {
    const r = await VA.api('agentes');
    el.innerHTML = `
      <h1>Agentes da loja</h1>
      <p class="sub">Cada agente faz um trabalho de verdade com os seus dados. "Rodar agora" mostra o resultado; "abrir" leva para a tela dele.</p>
      <div class="grade g3">${r.agentes.map(a => `<div class="cartao" id="ag-${a.id}"><div class="linha"><span class="ponto ${a.estado === 'ligado' ? '' : 'al'}"></span><b>${VA.esc(a.nome)}</b><span class="peq">${VA.esc(a.estado)}</span></div>
        <p class="peq" style="min-height:3em">${VA.esc(a.faz)}</p>
        <div class="linha"><button class="b pri mini" data-ag="${a.id}">Rodar agora</button>${a.tela !== 'agentes' ? `<button class="b mini" data-acao="ir" data-tela="${a.tela}">abrir</button>` : ''}</div></div>`).join('')}
        <div class="cartao"><div class="linha"><span class="ponto"></span><b>Marketing</b><span class="peq">programa separado</span></div><p class="peq">Textos, imagens, vídeos e publicação nas redes.</p>
          <button class="b mini" data-acao="ir" data-tela="marketing">abrir</button></div></div>`;
    el.onclick = async e => {
      const b = e.target.closest('[data-ag]'); if (!b) return;
      b.textContent = 'rodando…';
      try { const x = await VA.api('agente_rodar', {id: b.dataset.ag}); this.mostrar(x); } catch (er) { VA.erro(er); }
      b.textContent = 'Rodar agora';
    };
  },
  mostrar(x) {
    const linha = i => {
      if (i.texto && i.titulo) return `<b>${VA.esc(i.titulo)}</b> · ${VA.esc(i.texto)}`;
      if (i.nome && i.data) return `<b>${VA.data(i.data)}</b> · ${VA.esc(i.nome)} · faltam ${i.faltam} dias · ${VA.esc(i.dica)}`;
      if (i.atual) return `<b>${VA.esc(i.titulo)}</b> · ganha ${VA.rs(i.atual.lucro)} (${i.atual.margem_pct}%) · para ${i.margem_alvo}%: ${Object.entries(i.sugerido).map(([s, v]) => s + ' ' + (v ? VA.rs(v) : '—')).join(', ')}`;
      if (i.batidas) return `<b>${VA.esc(i.cliente)}</b> parece com ${i.batidas.map(b => VA.esc(b.nome) + ' (' + b.motivos.join(', ') + ')').join('; ')}`;
      if (i.saldo_liquido != null) return `Saldo líquido ${VA.rs(i.saldo_liquido)} · a liberar ${VA.rs(i.a_liberar)} · lucro do mês ${VA.rs(i.lucro_mes)}`;
      if (i.pergunta) return `Pergunta ${i.pergunta}: ${i.sabe ? 'resposta pronta (' + VA.esc(i.fonte) + ')' : 'precisa de você'}`;
      if (i.veredito) return `<b>${VA.esc(i.titulo)}</b> · ${VA.esc(i.veredito)} · ${VA.esc(i.texto)}`;
      if (i.pedidos_n != null) return `<b>${VA.esc(i.nome || i.usuario)}</b> · ${i.pedidos_n} compras · ${VA.esc(i.sugestao_brinde)}`;
      return VA.esc(JSON.stringify(i)).slice(0, 300);
    };
    VA.modal(`<h3>${VA.esc(x.titulo)}</h3><div class="col">${x.itens.map(i => `<div class="item">${linha(i)}</div>`).join('') || '<div class="vazio">Nada a apontar agora.</div>'}</div>
      <div class="linha fim" style="margin-top:10px"><button class="b" data-fechar>Fechar</button></div>`, {largo: true});
  }
};

VA.telas.config = {
  async render(el) {
    const c = await VA.api('config');
    const sh = c.shopee || {};
    el.innerHTML = `
      <h1>Ajustes</h1>
      <div class="grade g2">
        <div class="cartao" id="cfg-shopee"><h2>🛒 Ligação com a Shopee (API oficial)</h2>
          <p class="peq">Com a API, o VA lê pedidos e perguntas sozinho, responde o chat, pausa/apaga anúncios e muda preço e estoque. Para isso a Shopee exige uma conta de desenvolvedor:</p>
          <ol class="peq"><li>Entre em <a href="#" data-acao="link" data-url="https://open.shopee.com">open.shopee.com</a> com a conta da loja e crie um app (tipo "Seller In House System").</li>
            <li>Quando aprovarem, copie o <b>Partner ID</b> e a <b>Partner Key</b> para cá e salve.</li>
            <li>Clique em "Autorizar a loja", entre com a loja e copie o <b>code</b> e o <b>shop_id</b> que aparecem no endereço da página final.</li>
            <li>Cole o code em "Trocar código" e pronto. O chat pela API é liberado pela Shopee só para alguns vendedores.</li></ol>
          <div class="grade g2">
            <label class="campo">Partner ID<input id="sh-partner_id" value="${VA.esc(sh.partner_id || '')}"></label>
            <label class="campo">Partner Key<input id="sh-partner_key" value="${VA.esc(sh.partner_key || '')}" type="password"></label>
            <label class="campo">Shop ID<input id="sh-shop_id" value="${VA.esc(sh.shop_id || '')}"></label>
            <label class="campo">Ambiente<select id="sh-ambiente"><option value="producao" ${sh.ambiente !== 'teste' ? 'selected' : ''}>produção</option><option value="teste" ${sh.ambiente === 'teste' ? 'selected' : ''}>teste</option></select></label></div>
          <label class="peq"><input type="checkbox" id="sh-auto" ${sh.puxar_auto === '1' || sh.puxar_auto === true ? 'checked' : ''}> puxar pedidos sozinho a cada 10 minutos</label>
          <div class="linha" style="margin-top:8px"><button class="b pri" id="sh-salvar">Salvar</button><button class="b" id="sh-autorizar">Autorizar a loja ↗</button>
            <button class="b" id="sh-code">Trocar código</button><button class="b" id="sh-testar">Testar ligação</button><button class="b" id="sh-puxar">Puxar pedidos agora</button></div>
          <div id="sh-res" class="peq" style="margin-top:6px">${sh.access_token ? 'Token salvo.' : 'Ainda sem token.'}</div></div>
        <div class="cartao" id="cfg-fila"><h2>📋 Fazer na Shopee (sem API)</h2>
          <p class="peq">O que o VA não conseguiu mandar sozinho. Faça na Central do Vendedor e marque como feito.</p>
          <div class="col">${c.fila.map(f => `<div class="item"><span class="et">${VA.esc(f.acao)}</span><span style="flex:1" class="peq">${VA.esc(f.dados.split('|').slice(-1)[0].slice(0, 120))}</span>
            <button class="b mini" data-fila="${f.id}">feito</button></div>`).join('') || '<div class="vazio">Nada pendente.</div>'}</div></div>
        <div class="cartao"><h2>🏪 Loja e atendimento</h2>
          <label class="campo">Nome da loja<input id="c-nome_loja" value="${VA.esc(c.nome_loja || '')}"></label>
          <label class="campo">Link da loja<input id="c-link_loja" value="${VA.esc(c.link_loja || '')}"></label>
          <label class="campo">Saudação das respostas<input id="c-saudacao" value="${VA.esc(c.saudacao || '')}"></label>
          <label class="campo">Despedida das respostas<input id="c-despedida" value="${VA.esc(c.despedida || '')}"></label>
          <label class="campo">Texto sobre envio/prazo<textarea id="c-texto_envio" rows="2">${VA.esc(c.texto_envio || '')}</textarea></label>
          <div class="grade g3"><label class="campo">Margem alvo (%)<input id="c-margem_alvo" value="${c.margem_alvo}"></label>
            <label class="campo">Dólar (R$)<input id="c-cotacao_dolar" value="${c.cotacao_dolar}"></label>
            <label class="campo">Dias p/ chegar do Paraguai<input id="c-prazo_paraguai" value="${c.prazo_paraguai}"></label>
            <label class="campo">Dias p/ chegar do AliExpress<input id="c-prazo_aliexpress" value="${c.prazo_aliexpress}"></label>
            <label class="campo">Base Anatel (endereço)<input id="c-anatel_url" value="${VA.esc(c.anatel_url || '')}" placeholder="padrão"></label></div>
          <label class="peq"><input type="checkbox" id="c-baixar_estoque_ao_vender" ${c.baixar_estoque_ao_vender ? 'checked' : ''}> baixar estoque sozinho ao registrar pedido</label><br>
          <label class="peq"><input type="checkbox" id="c-vigia_ocioso" ${c.vigia_ocioso ? 'checked' : ''}> vigiar promoções no momento ocioso</label>
          <div class="linha fim"><button class="b pri" id="c-salvar">Salvar</button></div></div>
        <div class="cartao"><h2>📐 Regras de cada site</h2><p class="peq">Ponto de partida; as regras mudam, confira na central de cada site.</p>
          <table><thead><tr><th>Site</th><th>Fotos</th><th>Título</th><th>Desc. mín.</th><th>Comissão %</th><th>Taxa fixa</th></tr></thead><tbody>
          ${Object.entries(c.sites).map(([k, s]) => `<tr><td>${s.nome}</td><td><input data-s="${k}.fotos_max" value="${s.fotos_max}" style="width:60px"></td><td><input data-s="${k}.titulo_max" value="${s.titulo_max}" style="width:70px"></td>
            <td><input data-s="${k}.desc_min" value="${s.desc_min}" style="width:70px"></td><td><input data-s="${k}.comissao_pct" value="${s.comissao_pct}" style="width:60px"></td><td><input data-s="${k}.taxa_fixa" value="${s.taxa_fixa}" style="width:60px"></td></tr>`).join('')}</tbody></table>
          <div class="linha fim" style="margin-top:8px"><button class="b pri" id="s-salvar">Salvar regras</button></div></div>
        <div class="cartao"><h2>💾 Dados</h2><p class="peq">Banco: ${VA.esc(c.pastas.dados)}</p>
          <div class="linha"><button class="b" id="d-backup">Fazer cópia de segurança</button><button class="b" id="d-pasta">Abrir pasta de saída</button></div></div>
      </div>`;
    const $ = s => el.querySelector(s);
    const shopee = () => ({partner_id: $('#sh-partner_id').value, partner_key: $('#sh-partner_key').value, shop_id: $('#sh-shop_id').value, ambiente: $('#sh-ambiente').value, puxar_auto: $('#sh-auto').checked ? '1' : ''});
    const res = t => { $('#sh-res').textContent = t; };
    $('#sh-salvar').onclick = async () => { await VA.api('config_gravar', {valores: {shopee: shopee()}}).catch(VA.erro); VA.toast('Salvo.', 'ok'); };
    $('#sh-autorizar').onclick = async () => { try { await VA.api('config_gravar', {valores: {shopee: shopee()}}); const r = await VA.api('shopee_link'); VA.abrirLink(r.url); } catch (e) { VA.erro(e); } };
    $('#sh-code').onclick = async () => { const code = await VA.pedirTexto('Cole o code que a Shopee devolveu'); if (!code) return; try { const r = await VA.api('shopee_codigo', {code, shop_id: $('#sh-shop_id').value}); res(r.ok ? 'Loja autorizada.' : 'A Shopee não aceitou: ' + JSON.stringify(r.resposta)); } catch (e) { res(e.message); } };
    $('#sh-testar').onclick = async () => { const r = await VA.api('shopee_testar').catch(e => ({texto: e.message})); res(r.texto); };
    $('#sh-puxar').onclick = async () => { try { const r = await VA.api('shopee_puxar'); res(`${r.pedidos_lidos} pedidos lidos.`); } catch (e) { res(e.message); } };
    $('#c-salvar').onclick = async () => {
      const v = {};
      ['nome_loja', 'link_loja', 'saudacao', 'despedida', 'texto_envio', 'anatel_url'].forEach(k => v[k] = $('#c-' + k).value);
      ['margem_alvo', 'cotacao_dolar', 'prazo_paraguai', 'prazo_aliexpress'].forEach(k => v[k] = VA.num($('#c-' + k).value));
      v.baixar_estoque_ao_vender = $('#c-baixar_estoque_ao_vender').checked; v.vigia_ocioso = $('#c-vigia_ocioso').checked;
      if (!v.anatel_url) delete v.anatel_url;
      await VA.api('config_gravar', {valores: v}).catch(VA.erro); VA.toast('Ajustes salvos.', 'ok');
    };
    $('#s-salvar').onclick = async () => {
      const s = {}; el.querySelectorAll('[data-s]').forEach(i => { const [k, campo] = i.dataset.s.split('.'); (s[k] = s[k] || {})[campo] = VA.num(i.value); });
      await VA.api('config_gravar', {valores: {sites: s}}).catch(VA.erro); VA.cat = null; VA.toast('Regras salvas.', 'ok');
    };
    $('#d-backup').onclick = async () => { const r = await VA.api('backup').catch(VA.erro); r && VA.toast('Cópia salva: ' + r.arquivo + (r.restauracao_testada === false ? ' · ATENÇÃO: a cópia não passou no teste de restauração' : ' · restauração testada ✓'), r.restauracao_testada === false ? 'erro' : 'ok'); };
    $('#d-pasta').onclick = () => VA.api('abrir_pasta', {qual: 'saida'}).catch(VA.erro);
    el.onclick = async e => { const b = e.target.closest('[data-fila]'); if (b) { await VA.api('fila_feito', {id: +b.dataset.fila}); VA.ir('config'); } };
  }
};
