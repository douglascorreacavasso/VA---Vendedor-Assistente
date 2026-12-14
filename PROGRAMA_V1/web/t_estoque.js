// VA · Estoque igual ao da Shopee: clicar no produto → editar, pausar (sai da venda sem apagar) ou apagar (lixeira).
// Mostra valor atual de venda e "se vender isso você ganha tanto" (Claude, 02/12/2026).
'use strict';
VA.telas.estoque = {
  aba: 'ativo',
  async render(el) {
    const r = await VA.api('estoque');
    const t = r.totais;
    const lista = r.produtos.filter(p => p.status === this.aba);
    const n = s => r.produtos.filter(p => p.status === s).length;
    el.innerHTML = `
      <h1>Estoque</h1>
      <p class="sub">Clique num produto para editar, pausar ou apagar. Pausar tira da venda sem apagar; apagar manda para a lixeira (dá para voltar).</p>
      <div class="grade g4">
        <div class="cartao" title="Soma de estoque × preço de venda dos produtos à venda"><h2>Valor atual de venda</h2><div class="num">${VA.rs(t.valor_venda)}</div></div>
        <div class="cartao"><h2>Se vender tudo, você ganha</h2><div class="num ok">${VA.rs(t.lucro_potencial)}</div><div class="peq">já tirando taxas do site e custo</div></div>
        <div class="cartao"><h2>Quanto custou o estoque</h2><div class="num">${VA.rs(t.valor_custo)}</div></div>
        <div class="cartao"><h2>Situação</h2><div class="linha"><span class="et ok">${t.ativos} à venda</span><span class="et">${t.pausados} pausados</span><span class="et ${t.sem_estoque ? 'pe' : ''}">${t.sem_estoque} sem estoque</span></div></div>
      </div>
      <div class="linha" style="margin:14px 0 8px">
        <div class="abas" style="margin:0">${[['ativo', 'À venda'], ['pausado', 'Pausados'], ['rascunho', 'Rascunhos'], ['banido', 'Bloqueados'], ['apagado', '🗑 Lixeira']].map(([v, nm]) =>
          `<button class="aba ${this.aba === v ? 'on' : ''}" data-aba="${v}">${nm} (${n(v)})</button>`).join('')}</div>
        <span style="flex:1"></span><button class="b pri" data-acao="ir" data-tela="cadastro">➕ Produto novo</button>
      </div>
      <div class="cartao" style="padding:6px 10px"><table>
        <thead><tr><th></th><th>Produto</th><th title="Clique no valor para mudar">Preço</th><th>Custo</th><th title="Quanto sobra por unidade depois das taxas da Shopee e do custo">Ganha por venda</th>
          <th title="Clique no número para mudar">Estoque</th><th>Se vender tudo</th><th title="Vendidos nos últimos 30 dias">30 dias</th><th style="text-align:right">Ações</th></tr></thead>
        <tbody>${lista.map(p => `<tr class="clic" id="prod-${p.id}" data-prod="${p.id}" title="Clique para editar, pausar ou apagar">
          <td>${p.fotos && p.fotos[0] ? `<img class="miniatura" src="${VA.foto(p.fotos[0])}" alt="">` : '<div class="miniatura"></div>'}</td>
          <td><b>${VA.esc(p.titulo)}</b><br><span class="peq">${VA.esc(p.sku || '')} ${VA.esc(p.categoria || '')} · ${VA.esc(p.origem || '')}</span>
            ${p.homologacao ? ' <span class="et inf">Anatel ' + VA.esc(p.homologacao) + '</span>' : ''}</td>
          <td><button class="b mini" data-mudar="preco" data-id="${p.id}" title="Mudar o preço">${VA.rs(p.preco)}</button></td>
          <td class="peq">${VA.rs(p.custo)}</td>
          <td><b style="color:${p.calc.lucro < 0 ? 'var(--pe)' : 'var(--ok)'}">${VA.rs(p.calc.lucro)}</b><br><span class="peq">${p.calc.margem_pct}% · taxa ${VA.rs(p.calc.taxa)}</span></td>
          <td><button class="b mini ${p.estoque <= 0 ? 'peri' : ''}" data-mudar="estoque" data-id="${p.id}" title="Mudar o estoque">${p.estoque}</button>
            ${p.dias_para_acabar != null ? `<br><span class="peq">acaba em ~${p.dias_para_acabar} d</span>` : ''}</td>
          <td>${VA.rs(p.lucro_todo_estoque)}</td><td>${p.vendidos_30d}</td>
          <td style="text-align:right;white-space:nowrap">${this.botoes(p)}</td></tr>`).join('') ||
          `<tr><td colspan="9"><div class="vazio">${this.aba === 'ativo' ? 'Nenhum produto à venda. Clique em "Produto novo".' : 'Nada aqui.'}</div></td></tr>`}</tbody></table></div>
      <p class="peq">Sem a API da Shopee ligada, pausar, apagar, preço e estoque ficam anotados na lista "Fazer na Shopee" (Ajustes) para você repetir na Central do Vendedor.</p>`;
    el.onclick = async e => {
      const b = e.target.closest('button');
      if (b && b.dataset.aba) { this.aba = b.dataset.aba; return VA.ir('estoque'); }
      if (b && b.dataset.mudar) { e.stopPropagation(); return this.mudar(b.dataset.mudar, +b.dataset.id, r.produtos.find(p => p.id === +b.dataset.id)); }
      if (b && b.dataset.p) { e.stopPropagation(); return this.acao(b.dataset.p, +b.dataset.id, r.produtos.find(p => p.id === +b.dataset.id)); }
      const tr = e.target.closest('[data-prod]');
      if (tr && !b) this.menu(r.produtos.find(p => p.id === +tr.dataset.prod));
    };
  },
  botoes(p) {
    if (p.status === 'apagado') return `<button class="b mini" data-p="restaurar" data-id="${p.id}" title="Voltar da lixeira (fica pausado)">↩ Restaurar</button>
      <button class="b mini peri" data-p="de_vez" data-id="${p.id}" title="Apagar para sempre">Apagar de vez</button>`;
    return `<button class="b mini" data-p="editar" data-id="${p.id}" title="Editar o produto">✎ Editar</button>
      ${p.status === 'ativo' ? `<button class="b mini" data-p="pausar" data-id="${p.id}" title="Tirar da venda sem apagar">⏸ Pausar</button>` :
        `<button class="b mini" data-p="ativar" data-id="${p.id}" title="Colocar à venda de novo">▶ Ativar</button>`}
      <button class="x" data-p="apagar" data-id="${p.id}" title="Apagar (vai para a lixeira)">✕</button>`;
  },
  menu(p) {
    const m = VA.modal(`<div class="linha">${p.fotos && p.fotos[0] ? `<img class="miniatura" src="${VA.foto(p.fotos[0])}">` : ''}<h3 style="margin:0">${VA.esc(p.titulo)}</h3></div>
      <p class="peq">Preço ${VA.rs(p.preco)} · você ganha ${VA.rs(p.calc.lucro)} por venda · estoque ${p.estoque} · situação: ${p.status}</p>
      <div class="col">${p.status === 'apagado' ? `<button class="b" data-p="restaurar">↩ Restaurar da lixeira</button><button class="b peri" data-p="de_vez">Apagar de vez</button>` : `
        <button class="b" data-p="editar">✎ Editar o produto</button>
        ${p.status === 'ativo' ? '<button class="b" data-p="pausar">⏸ Pausar (sai da venda, não apaga)</button>' : '<button class="b" data-p="ativar">▶ Colocar à venda</button>'}
        <button class="b" data-p="duplicar">⧉ Duplicar (para fazer uma variação)</button>
        <button class="b" data-p="marketing" title="Abre o programa de Marketing já neste produto">📣 Abrir no Marketing</button>
        <button class="b peri" data-p="apagar">✕ Apagar (vai para a lixeira)</button>`}
        <button class="b" data-fechar>Fechar</button></div>`);
    m.addEventListener('click', e => { const b = e.target.closest('[data-p]'); if (b) { m.fechar(); this.acao(b.dataset.p, p.id, p); } });
  },
  async acao(a, id, p) {
    try {
      let r;
      if (a === 'editar') return VA.ir('cadastro', null, {id});
      if (a === 'marketing') return VA.ir('marketing', null, {produto_id:id});
      if (a === 'pausar') r = await VA.api('produto_status', {id, status: 'pausado'});
      if (a === 'ativar' || a === 'restaurar') r = await VA.api('produto_status', {id, status: a === 'restaurar' ? 'pausado' : 'ativo'});
      if (a === 'apagar') { if (!await VA.confirmar(`Apagar "${p.titulo}"? Ele vai para a lixeira.`, 'Apagar')) return; r = await VA.api('produto_status', {id, status: 'apagado'}); }
      if (a === 'de_vez') { if (!await VA.confirmar(`Apagar "${p.titulo}" para sempre? Não tem volta.`, 'Apagar de vez')) return; r = await VA.api('produto_apagar_de_vez', {id}); }
      if (a === 'duplicar') { const d = await VA.api('produto_duplicar', {id}); return VA.ir('cadastro', null, {id: d.id}); }
      VA.toast({pausar: 'Pausado: saiu da venda.', ativar: 'À venda de novo.', restaurar: 'Voltou da lixeira (pausado).', apagar: 'Foi para a lixeira.', de_vez: 'Apagado de vez.'}[a] +
        (r && r.loja && !r.loja.enviado ? ' Repita na Shopee (lista em Ajustes).' : ''), 'ok');
      VA.ir('estoque', 'prod-' + id);
    } catch (e) { VA.erro(e); }
  },
  async mudar(campo, id, p) {
    const v = await VA.pedirTexto(campo === 'preco' ? `Novo preço de "${p.titulo}" (R$)` : `Estoque de "${p.titulo}"`, campo === 'preco' ? String(p.preco).replace('.', ',') : String(p.estoque));
    if (v === null) return;
    try {
      const r = await VA.api('produto_rapido', {id, [campo]: campo === 'preco' ? VA.num(v) : parseInt(v, 10) || 0});
      VA.toast(campo === 'preco' ? `Preço mudado: agora você ganha ${VA.rs(r.calc.lucro)} por venda.` : 'Estoque mudado.', 'ok');
      VA.ir('estoque', 'prod-' + id);
    } catch (e) { VA.erro(e); }
  }
};
