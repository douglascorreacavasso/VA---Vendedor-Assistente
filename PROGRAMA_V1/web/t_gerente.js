// VA · tela do Gerente: objetivo do dia (lista do doug), decisões clicáveis, dinheiro e estoque (Claude, 02/12/2026).
'use strict';
VA.DESTINOS = [['', 'sem destino'], ['cadastro', 'Cadastrar produto'], ['estoque', 'Estoque'], ['perguntas', 'Perguntas'], ['clientes', 'Clientes'],
  ['mercado', 'Mercado'], ['vigia', 'Promoções'], ['anatel', 'Anatel'], ['avisos', 'Banimentos'], ['dinheiro', 'Dinheiro'], ['marketing', 'Marketing']];

VA.telas.gerente = {
  async render(el) {
    const p = await VA.api('painel');
    const e = p.estoque;
    const icone = {perguntas: '💬', aprovar: '🔎', banido: '⛔', estoque: '📦', promocao: '🔔', brinde: '🎁', preco: '💸'};
    el.innerHTML = `
    <h1>Bom dia! O gerente organizou o dia</h1>
    <p class="sub">${new Date().toLocaleDateString('pt-BR', {weekday: 'long', day: '2-digit', month: 'long'})} ·
      ${p.shopee_ok ? '<span class="et ok">Shopee conectada</span>' : '<button class="b mini" data-acao="ir" data-tela="config" data-alvo="cfg-shopee" title="Ligar a API oficial da Shopee">Shopee ainda não conectada: ligar</button>'}
      ${p.aprende ? '<span class="et inf" title="Cada resposta, brinde e categoria que você aprova vira aprendizado no grafo do programa">aprendendo</span>' : ''}</p>
    <div class="grade g4" id="kpis">
      <div class="cartao" title="Pedidos e valor vendido hoje"><h2>Vendido hoje</h2><div class="num">${VA.rs(p.vendido_hoje)}</div><div class="peq">${p.pedidos_hoje} pedido(s)</div></div>
      <button class="cartao" style="text-align:left;cursor:pointer" data-acao="ir" data-tela="dinheiro" title="Dinheiro já liberado, menos as saídas"><h2>Saldo líquido disponível</h2><div class="num ${p.saldo_liquido < 0 ? 'pe' : 'ok'}">${VA.rs(p.saldo_liquido)}</div><div class="peq">a liberar: ${VA.rs(p.a_liberar)} · lucro do mês ${VA.rs(p.lucro_mes)}</div></button>
      <button class="cartao" style="text-align:left;cursor:pointer" data-acao="ir" data-tela="estoque" title="Quanto vale o que está anunciado"><h2>Valor atual de venda do estoque</h2><div class="num">${VA.rs(e.valor_venda)}</div><div class="peq">se vender tudo, você ganha <b style="color:var(--ok)">${VA.rs(e.lucro_potencial)}</b> (custo ${VA.rs(e.valor_custo)})</div></button>
      <button class="cartao" style="text-align:left;cursor:pointer" data-acao="ir-perguntas" title="Abrir as perguntas que esperam você"><h2>Perguntas esperando</h2><div class="num ${p.perguntas_esperando ? 'pe' : 'ok'}">${p.perguntas_esperando}</div><div class="peq">${p.mais_antiga ? 'mais antiga há ' + VA.tempo(VA.minDesde(p.mais_antiga)) : 'nenhuma esperando'}</div></button>
    </div>
    <div class="grade g-lado" style="margin-top:12px">
      <div class="col">
        <div class="cartao" id="bloco-objetivo">
          <h2>🎯 Objetivo do dia <span class="dir peq">clique num item para ir direto para ele</span></h2>
          <div class="linha" style="margin-bottom:8px">
            <input id="obj-texto" placeholder="Escreva um objetivo. Ex.: cadastrar produtos novos" style="flex:1" title="Escreva e aperte Enter">
            <select id="obj-destino" style="width:180px" title="Para qual tela este objetivo leva">${VA.DESTINOS.map(([v, n]) => `<option value="${v}">${n}</option>`).join('')}</select>
            <button class="b pri" id="obj-add" title="Acrescentar o objetivo na lista de hoje">Acrescentar</button>
          </div>
          <div class="col" id="obj-lista">${p.objetivos.length ? p.objetivos.map((o, i) => `
            <div class="obj ${o.feito ? 'feito' : ''}" id="obj-${o.id}">
              <input type="checkbox" ${o.feito ? 'checked' : ''} data-obj-feito="${o.id}" title="Marcar como feito">
              <span class="peq">${i + 1}º</span>
              <span class="t" data-obj-ir="${o.id}" title="${o.destino ? 'Ir para ' + (VA.DESTINOS.find(d => d[0] === o.destino) || ['', ''])[1] : 'Sem tela ligada'}">${VA.esc(o.texto)} ${o.destino ? `<span class="et">→ ${VA.esc((VA.DESTINOS.find(d => d[0] === o.destino) || ['', o.destino])[1])}</span>` : ''}</span>
              <button class="b mini" data-obj-subir="${o.id}" title="Subir na ordem" ${i ? '' : 'disabled'}>↑</button>
              <button class="b mini" data-obj-editar="${o.id}" title="Editar o texto">✎</button>
              <button class="x" data-obj-apagar="${o.id}" title="Apagar este objetivo">✕</button>
            </div>`).join('') : '<div class="vazio">Nenhum objetivo hoje. Escreva acima o que quer fazer, na ordem.</div>'}</div>
        </div>
        <div class="cartao" id="bloco-decisoes">
          <h2>⚖️ Decisões que só você toma <span class="dir peq">${p.decisoes.length} agora</span></h2>
          <div class="col">${p.decisoes.length ? p.decisoes.map((d, i) => `
            <button class="decisao ${d.urgente ? 'urg' : ''}" data-dec="${i}" title="Abrir e resolver">
              <span class="ic">${icone[d.tipo] || '•'}</span><span><b>${VA.esc(d.titulo)}</b><br><span class="peq">${VA.esc(d.texto)}</span></span>
            </button>`).join('') : '<div class="vazio">Nada para decidir agora. 👍</div>'}</div>
        </div>
      </div>
      <div class="col">
        <div class="cartao"><h2>📦 Estoque</h2>
          <div class="linha"><span class="et ok">${e.ativos} à venda</span><span class="et">${e.pausados} pausados</span><span class="et ${e.sem_estoque ? 'pe' : ''}">${e.sem_estoque} sem estoque</span></div>
          <div class="linha" style="margin-top:10px"><button class="b" data-acao="ir" data-tela="cadastro" title="Cadastrar um produto novo">➕ Produto novo</button><button class="b" data-acao="ir" data-tela="estoque">Ver estoque</button></div>
        </div>
        <div class="cartao"><h2>📅 Próximas datas de venda</h2><div class="col">${p.calendario.map(c => `<div class="item"><b>${VA.data(c.data)}</b><span>${VA.esc(c.nome)}<br><span class="peq">faltam ${c.faltam} dias · ${VA.esc(c.dica)}</span></span></div>`).join('') || '<span class="peq">nenhuma nos próximos 45 dias</span>'}</div></div>
        <div class="cartao"><h2>🕑 O que aconteceu</h2><div class="col peq">${p.eventos.map(ev => `<div>${VA.data(ev.data)} · ${VA.esc(ev.texto)}</div>`).join('') || 'nada ainda'}</div></div>
      </div>
    </div>`;
    const add = async () => {
      const t = el.querySelector('#obj-texto').value.trim();
      if (!t) { VA.pulsar('#obj-texto'); return; }
      await VA.api('objetivo_salvar', {texto: t, destino: el.querySelector('#obj-destino').value}).catch(VA.erro);
      VA.ir('gerente');
    };
    el.querySelector('#obj-add').onclick = add;
    el.querySelector('#obj-texto').addEventListener('keydown', ev => { if (ev.key === 'Enter') add(); });
    el.onclick = async ev => {
      const t = ev.target;
      const dec = t.closest('[data-dec]');
      if (dec) { const d = p.decisoes[+dec.dataset.dec]; return VA.ir(d.ir, d.alvo); }
      if (t.dataset.objFeito) { await VA.api('objetivo_feito', {id: +t.dataset.objFeito, feito: t.checked}); return VA.ir('gerente'); }
      const ir = t.closest('[data-obj-ir]');
      if (ir) { const o = p.objetivos.find(x => x.id === +ir.dataset.objIr); if (o.destino) return VA.ir(o.destino); return VA.toast('Este objetivo não tem tela ligada. Use ✎ para editar.'); }
      if (t.dataset.objApagar) { await VA.api('objetivo_apagar', {id: +t.dataset.objApagar}); return VA.ir('gerente'); }
      if (t.dataset.objEditar) {
        const o = p.objetivos.find(x => x.id === +t.dataset.objEditar);
        const n = await VA.pedirTexto('Editar objetivo', o.texto);
        if (n) { await VA.api('objetivo_salvar', {id: o.id, texto: n, destino: o.destino}); VA.ir('gerente'); }
      }
      if (t.dataset.objSubir) {
        const ids = p.objetivos.map(o => o.id); const i = ids.indexOf(+t.dataset.objSubir);
        [ids[i - 1], ids[i]] = [ids[i], ids[i - 1]];
        await VA.api('objetivo_ordem', {ids}); VA.ir('gerente');
      }
    };
  }
};
