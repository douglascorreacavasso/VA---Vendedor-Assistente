// VA · Clientes: banco de clientes com compras, frequência, recompra, brindes com anotação e ficha de problema (Claude, 02/12/2026).
'use strict';
VA.telas.clientes = {
  filtro: '', busca: '',
  async garantirAcesso() {
    if (VA.acessoClientes) return true;
    const estado = await VA.api('privacidade_estado');
    return new Promise(resolve => {
      let concluido = false;
      const configurar = !estado.configurado;
      const m = VA.modal(`<div class="privacidade-cab"><span aria-hidden="true">🔒</span><div><h3>${configurar ? 'Proteger dados de clientes' : 'Desbloquear clientes'}</h3>
        <p>CPF, telefone, endereço, pedidos e anotações são internos. A sessão fica aberta por ${estado.sessao_minutos} minutos e o PIN não sai deste computador.</p></div></div>
        ${configurar ? `<label class="campo">Finalidade legítima<input id="pr-finalidade" value="${VA.esc(estado.finalidade_padrao)}" placeholder="Ex.: atender e enviar os pedidos"></label>` : ''}
        <div class="grade ${configurar ? 'g2' : ''}"><label class="campo">PIN local<input id="pr-pin" type="password" inputmode="numeric" autocomplete="current-password" minlength="4" autofocus></label>
        ${configurar ? '<label class="campo">Repetir PIN<input id="pr-pin2" type="password" inputmode="numeric" autocomplete="new-password" minlength="4"></label>' : ''}</div>
        <p class="privacidade-nota">Use estes dados somente para atendimento, execução do pedido, obrigação aplicável ou outra finalidade registrada. Não exponha fichas publicamente.</p>
        <div class="linha fim"><button class="b" data-fechar>Voltar</button><button class="b pri" id="pr-ok">${configurar ? 'Criar proteção e entrar' : 'Desbloquear'}</button></div>`,
        {aoFechar: () => { if (!concluido) resolve(false); }});
      const entrar = async () => {
        const pin = m.querySelector('#pr-pin').value.trim();
        if (configurar && pin !== m.querySelector('#pr-pin2').value.trim()) return VA.toast('Os dois PINs precisam ser iguais.', 'erro');
        try {
          const r = configurar
            ? await VA.api('privacidade_configurar', {pin, finalidade: m.querySelector('#pr-finalidade').value})
            : await VA.api('privacidade_entrar', {pin});
          VA.acessoClientes = r.acesso;
          concluido = true;
          resolve(true);
          m.fechar();
        } catch (e) { VA.erro(e); }
      };
      m.querySelector('#pr-ok').onclick = entrar;
      m.querySelector('#pr-pin').addEventListener('keydown', e => { if (e.key === 'Enter') entrar(); });
    });
  },

  async render(el, extra) {
    if (!await this.garantirAcesso()) {
      el.innerHTML = `<h1>Clientes</h1><div class="cartao privacidade-bloqueada"><span aria-hidden="true">🔒</span><div><h2>Dados pessoais bloqueados</h2><p>Desbloqueie para consultar pedidos, contato, anotações e brindes.</p></div><button class="b pri" id="cli-desbloquear">Desbloquear</button></div>`;
      el.querySelector('#cli-desbloquear').onclick = () => VA.ir('clientes');
      return;
    }
    const r = await VA.api('clientes', {busca: this.busca, filtro: this.filtro});
    const f = this.filtro;
    el.innerHTML = `
      <h1>Clientes</h1>
      <p class="sub">Tudo que cada cliente pediu, quando, de quanto em quanto tempo volta, brindes enviados e fichas de quem deu problema. Os dados ficam só neste computador.</p>
      <div class="linha" style="margin-bottom:10px">
        <input id="cli-busca" type="search" placeholder="Nome, contato, pedido, item comprado ou anotação…" value="${VA.esc(this.busca)}" style="max-width:430px" title="Digite e aperte Enter">
        <div class="abas" style="margin:0">
          ${[['', 'Todos'], ['recompra', 'Compraram de novo'], ['brinde', 'Brinde a decidir'], ['problema', 'Problemáticos']].map(([v, n]) =>
            `<button class="aba ${f === v ? 'on' : ''}" data-filtro="${v}">${n}</button>`).join('')}
        </div>
        <span style="flex:1"></span>
        <button class="b" id="cli-bloquear" title="Encerra agora a sessão de dados pessoais">🔒 Bloquear</button>
        <button class="b" id="cli-importar" title="Planilha exportada da Central do Vendedor da Shopee (Meus pedidos > Exportar), .xlsx ou .csv">📥 Importar pedidos da Shopee</button>
        <button class="b pri" id="cli-novo">➕ Cliente novo</button>
      </div>
      <div class="cartao clientes-tabela" style="padding:6px 10px">
        <table><thead><tr><th>Cliente</th><th>Pedidos</th><th>Última compra</th><th>O que pediu por último</th><th title="Média de dias entre uma compra e outra">Frequência</th><th>Próxima prevista</th><th>Brindes</th><th></th></tr></thead>
        <tbody>${r.clientes.map(c => `<tr class="clic" id="cli-${c.id}" data-cli="${c.id}" title="Abrir a ficha do cliente">
          <td><b>${VA.esc(c.nome || c.usuario)}</b>${c.usuario && c.nome ? `<br><span class="peq">@${VA.esc(c.usuario)}</span>` : ''}
            ${c.problema || c.ocorrencias_n ? ' <span class="et pe">⚠ problema</span>' : ''}${c.recompra ? ' <span class="et ok">comprou de novo</span>' : ''}</td>
          <td>${c.pedidos_n}<br><span class="peq">${VA.rs(c.gasto_total)}</span></td>
          <td>${c.ultima ? VA.data(c.ultima) + `<br><span class="peq">há ${VA.diasDesde(c.ultima)} dias</span>` : '—'}</td>
          <td class="peq" style="max-width:260px">${VA.esc(c.ultimo_pedido || '—')}</td>
          <td>${c.intervalo_dias ? 'a cada ' + c.intervalo_dias + ' dias' : '<span class="peq">1 compra só</span>'}</td>
          <td>${c.proxima_prevista ? VA.data(c.proxima_prevista) : '—'}</td>
          <td>${c.brindes_n}${c.brinde_pendente ? ' <span class="et al" title="Comprou de novo e ainda não tem brinde anotado neste pedido">decidir</span>' : ''}</td>
          <td><button class="b mini" data-brinde="${c.id}" title="Anotar o brinde que vai mandar">🎁</button></td></tr>`).join('') ||
          `<tr><td colspan="8"><div class="vazio">Nenhum cliente${this.busca || f ? ' com este filtro' : ' ainda. Importe a planilha de pedidos da Shopee ou cadastre um cliente.'}</div></td></tr>`}</tbody></table>
      </div>`;
    el.querySelector('#cli-busca').addEventListener('keydown', e => { if (e.key === 'Enter') { this.busca = e.target.value; VA.ir('clientes'); } });
    el.querySelector('#cli-novo').onclick = () => this.ficha(null);
    el.querySelector('#cli-importar').onclick = () => this.importar();
    el.querySelector('#cli-bloquear').onclick = async () => { await VA.api('privacidade_sair'); VA.acessoClientes = null; VA.ir('clientes'); };
    el.onclick = e => {
      const t = e.target;
      if (t.dataset.filtro !== undefined) { this.filtro = t.dataset.filtro; return VA.ir('clientes'); }
      if (t.dataset.brinde) { e.stopPropagation(); return this.novoBrinde(+t.dataset.brinde); }
      const tr = t.closest('[data-cli]'); if (tr) this.ficha(+tr.dataset.cli);
    };
    if (extra && extra.abrir) this.ficha(extra.abrir);
  },

  async importar() {
    const [arq] = await VA.escolherArquivo('.xlsx,.csv');
    if (!arq) return;
    try {
      const b64 = await VA.lerArquivo(arq);
      const r = await VA.api('importar_pedidos', {nome: arq.name, base64: b64});
      VA.toast(`Importado: ${r.pedidos_novos} pedidos novos, ${r.pedidos_atualizados} atualizados, ${r.clientes_novos} clientes novos.`, 'ok');
      VA.ir('clientes');
    } catch (e) { VA.erro(e); }
  },

  async novoBrinde(cid, pedidos) {
    if (!pedidos) pedidos = (await VA.api('cliente', {id: cid})).pedidos;
    const fic = (await VA.api('cliente', {id: cid})).ficha;
    const m = VA.modal(`<h3>🎁 Brinde para ${VA.esc(fic.nome || fic.usuario)}</h3>
      <p class="peq">${fic.pedidos_n}ª compra · sugestão: ${VA.esc(fic.sugestao_brinde)}${fic.ultimo_brinde ? ' · último brinde: ' + VA.esc(fic.ultimo_brinde) : ''}</p>
      <label class="campo">Brinde<input id="br-desc" placeholder="Ex.: chaveiro + bala + bilhete"></label>
      <label class="campo">Valor do brinde (R$)<input id="br-valor" inputmode="decimal"></label>
      <label class="campo">Pedido<select id="br-ped"><option value="">—</option>${pedidos.map(p => `<option value="${p.id}">${VA.data(p.data)} · nº ${VA.esc(p.numero)} · ${VA.rs(p.total)}</option>`).join('')}</select></label>
      <label class="campo">Anotação<textarea id="br-nota" rows="3" placeholder="Por que esse brinde, o que escreveu no bilhete…"></textarea></label>
      <div class="linha fim" style="margin-top:10px"><button class="b" data-fechar>Cancelar</button><button class="b pri" id="br-ok">Salvar brinde</button></div>`);
    m.querySelector('#br-ok').onclick = async () => {
      if (!m.querySelector('#br-desc').value.trim()) return VA.pulsar('#br-desc');
      try {
        await VA.api('brinde_salvar', {brinde: {cliente_id: cid, pedido_id: +m.querySelector('#br-ped').value || null, descricao: m.querySelector('#br-desc').value,
          valor: VA.num(m.querySelector('#br-valor').value), anotacao: m.querySelector('#br-nota').value}});
        m.fechar(); VA.toast('Brinde anotado.', 'ok'); VA.ir('clientes');
      } catch (e) { VA.erro(e); }
    };
  },

  async ficha(id) {
    const vazio = {ficha: {nome: '', usuario: '', site: 'shopee', finalidade: 'atendimento e execução do pedido', base_legal: 'execucao_pedido'}, pedidos: [], brindes: [], ocorrencias: [], alerta: []};
    const d = id ? await VA.api('cliente', {id}) : vazio;
    const c = d.ficha;
    const campo = (k, rot, ph = '') => `<label class="campo">${rot}<input data-c="${k}" value="${VA.esc(c[k] || '')}" placeholder="${ph}"></label>`;
    const m = VA.modal(`
      <div class="linha"><h3 style="margin:0">${id ? '👤 ' + VA.esc(c.nome || c.usuario) : 'Cliente novo'}</h3>
        ${c.problema || (d.ocorrencias || []).length ? '<span class="et pe">⚠ cliente problemático</span>' : ''}
        <span style="flex:1"></span>${id ? '<button class="b peri mini" id="cf-apagar" title="Apagar o cliente e tudo dele">Apagar cliente</button>' : ''}<button class="x" data-fechar title="Fechar">✕</button></div>
      ${(d.alerta || []).length ? `<div class="cartao" style="border-color:var(--pe);margin-top:8px"><b>⚠ Sentinela de golpe:</b> ${d.alerta.map(a => `parece com <b>${VA.esc(a.nome)}</b> (${a.motivos.join(', ')})`).join('; ')}</div>` : ''}
      ${id ? `<div class="grade g4" style="margin:10px 0">
        <div class="cartao"><h2>Pedidos</h2><div class="num">${c.pedidos_n}</div><div class="peq">${VA.rs(c.gasto_total)} no total</div></div>
        <div class="cartao"><h2>Última compra</h2><div class="num" style="font-size:1.2em">${VA.data(c.ultima)}</div><div class="peq">${VA.esc(c.ultimo_pedido)}</div></div>
        <div class="cartao"><h2>Frequência</h2><div class="num" style="font-size:1.2em">${c.intervalo_dias ? c.intervalo_dias + ' dias' : '—'}</div><div class="peq">próxima prevista ${VA.data(c.proxima_prevista)}</div></div>
        <div class="cartao"><h2>Brinde sugerido</h2><div class="peq">${VA.esc(c.sugestao_brinde)}</div></div></div>` : ''}
      <div class="abas"><button class="aba on" data-ab="dados">Dados pessoais</button>${id ? `<button class="aba" data-ab="pedidos">Pedidos (${d.pedidos.length})</button>
        <button class="aba" data-ab="brindes">Brindes (${d.brindes.length})</button><button class="aba" data-ab="ocorr">Ficha de problema (${d.ocorrencias.length})</button>` : ''}</div>
      <div data-painel="dados"><div class="cartao privacidade-resumo"><b>🔐 Uso interno e restrito</b><span>Guarde somente os dados necessários à finalidade registrada abaixo. A ficha não é publicada nem enviada ao grafo.</span></div>
        <div class="grade g3" style="margin-top:10px">
        ${campo('nome', 'Nome completo')}${campo('usuario', 'Usuário no site')}<label class="campo">Site<select data-c="site">${['shopee', 'mercadolivre', 'olx', 'site', 'whatsapp', 'outro'].map(s => `<option ${c.site === s ? 'selected' : ''}>${s}</option>`).join('')}</select></label>
        ${campo('cpf', 'CPF')}${campo('telefone', 'Telefone')}${campo('email', 'E-mail')}
        ${campo('endereco', 'Endereço', 'rua, número, complemento')}${campo('cidade', 'Cidade')}${campo('uf', 'UF')}${campo('cep', 'CEP')}</div>
        <div class="grade g3" style="margin-top:10px"><label class="campo">Base permitida<select data-c="base_legal">
          ${[['execucao_pedido', 'Executar/atender o pedido'], ['consentimento', 'Consentimento do cliente'], ['obrigacao_legal', 'Obrigação legal'], ['interesse_legitimo', 'Interesse legítimo avaliado']].map(([v, n]) => `<option value="${v}" ${c.base_legal === v ? 'selected' : ''}>${n}</option>`).join('')}</select></label>
          <label class="campo" style="grid-column:span 2">Finalidade<input data-c="finalidade" value="${VA.esc(c.finalidade || '')}" placeholder="Por que estes dados são necessários"></label>
          <label class="campo">Autorizado/registrado em<input data-c="dados_permitidos_em" type="date" value="${VA.esc((c.dados_permitidos_em || '').slice(0, 10))}"></label></div>
        <label class="campo" style="margin-top:8px">Observações do atendimento<textarea data-c="observacoes" rows="2" placeholder="Preferências e informações úteis ao atendimento">${VA.esc(c.observacoes || '')}</textarea></label>
        <label class="campo" style="margin-top:8px">Anotações internas<textarea data-c="anotacoes_internas" rows="3" placeholder="Só a equipe autorizada vê; registre fatos, não suposições">${VA.esc(c.anotacoes_internas || '')}</textarea></label>
        <div class="linha fim" style="margin-top:10px"><button class="b pri" id="cf-salvar">Salvar dados</button></div></div>
      ${id ? `<div data-painel="pedidos" hidden>
        <div class="linha fim"><button class="b pri mini" id="cf-ped-novo">➕ Pedido</button></div>
        <table><thead><tr><th>Data</th><th>Nº</th><th>Itens</th><th>Total</th><th>Situação</th><th></th></tr></thead><tbody>
        ${d.pedidos.map(p => `<tr><td>${VA.data(p.data)}</td><td>${VA.esc(p.numero)}</td><td class="peq">${(p.itens || []).map(i => `${i.qtd}× ${VA.esc(i.titulo)}`).join(', ')}</td><td>${VA.rs(p.total)}</td><td>${VA.esc(p.status)}</td>
          <td><button class="x" data-ped-apagar="${p.id}" title="Apagar pedido">✕</button></td></tr>`).join('') || '<tr><td colspan="6" class="peq">nenhum pedido</td></tr>'}</tbody></table></div>
      <div data-painel="brindes" hidden>
        <div class="linha fim"><button class="b pri mini" id="cf-br-novo">🎁 Anotar brinde</button></div>
        <div class="col">${d.brindes.map(b => `<div class="item"><b>${VA.data(b.data)}</b><span style="flex:1">${VA.esc(b.descricao)} ${b.valor ? '· ' + VA.rs(b.valor) : ''}<br><span class="peq">${VA.esc(b.anotacao)}</span></span>
          <button class="x" data-br-apagar="${b.id}" title="Apagar brinde">✕</button></div>`).join('') || '<div class="vazio">Nenhum brinde ainda.</div>'}</div></div>
      <div data-painel="ocorr" hidden>
        <p class="peq">Registre tudo do problema: o que aconteceu, prejuízo, provas (prints, links, conversas) e número do boletim. A ficha gerada serve para denúncia.</p>
        <div class="grade g2"><label class="campo">Tipo<select id="oc-tipo">${['golpe', 'reembolso indevido', 'devolução de produto trocado', 'chargeback', 'ameaça/ofensa', 'endereço falso', 'outro'].map(t => `<option>${t}</option>`).join('')}</select></label>
          <label class="campo">Prejuízo (R$)<input id="oc-prej" inputmode="decimal"></label></div>
        <label class="campo">O que aconteceu<textarea id="oc-desc" rows="3"></textarea></label>
        <label class="campo">Provas (onde estão os prints, links, conversas)<textarea id="oc-prov" rows="2"></textarea></label>
        <div class="grade g2"><label class="campo">Boletim de ocorrência (nº)<input id="oc-bo"></label>
          <label class="campo">Pedido ligado<select id="oc-ped"><option value="">—</option>${d.pedidos.map(p => `<option value="${p.id}">${VA.esc(p.numero)} · ${VA.data(p.data)}</option>`).join('')}</select></label></div>
        <div class="linha fim" style="margin-top:8px"><button class="b pri" id="oc-ok">Registrar ocorrência</button><button class="b" id="oc-ficha" title="Gera um documento com todos os dados para denúncia">📄 Gerar ficha para denúncia</button><button class="b" id="oc-pasta">Abrir pasta das fichas</button></div>
        <div class="col" style="margin-top:10px">${d.ocorrencias.map(o => `<div class="item"><span class="et pe">${VA.esc(o.tipo)}</span><span style="flex:1">${VA.data(o.data)} · ${VA.esc(o.descricao)}<br><span class="peq">prejuízo ${VA.rs(o.prejuizo)} · B.O. ${VA.esc(o.boletim || '—')}</span></span>
          <button class="x" data-oc-apagar="${o.id}" title="Apagar ocorrência">✕</button></div>`).join('')}</div></div>` : ''}`, {largo: true});
    const recarregar = () => { m.fechar(); this.ficha(id); };
    m.querySelectorAll('[data-ab]').forEach(b => b.onclick = () => {
      m.querySelectorAll('[data-ab]').forEach(x => x.classList.toggle('on', x === b));
      m.querySelectorAll('[data-painel]').forEach(p => p.hidden = p.dataset.painel !== b.dataset.ab);
    });
    m.querySelector('#cf-salvar').onclick = async () => {
      const dados = {}; m.querySelectorAll('[data-c]').forEach(i => dados[i.dataset.c] = i.value);
      try {
        const r = await VA.api('cliente_salvar', {id, cliente: dados});
        VA.toast('Cliente salvo.', 'ok');
        if (r.alerta.length) VA.toast('⚠ Sentinela: este cliente parece com ' + r.alerta.map(a => a.nome + ' (' + a.motivos.join(', ') + ')').join('; '), 'erro');
        m.fechar(); VA.ir('clientes'); this.ficha(r.id);
      } catch (e) { VA.erro(e); }
    };
    if (!id) return;
    m.querySelector('#cf-apagar').onclick = async () => { if (await VA.confirmar('Apagar este cliente, os pedidos, brindes e fichas dele? Não tem volta.', 'Apagar tudo')) { await VA.api('cliente_apagar', {id}); m.fechar(); VA.ir('clientes'); } };
    m.querySelector('#cf-br-novo').onclick = () => { m.fechar(); this.novoBrinde(id, d.pedidos); };
    m.querySelector('#cf-ped-novo').onclick = () => { m.fechar(); this.novoPedido(id); };
    m.querySelector('#oc-ok').onclick = async () => {
      if (!m.querySelector('#oc-desc').value.trim()) return VA.pulsar('#oc-desc');
      await VA.api('ocorrencia_salvar', {ocorrencia: {cliente_id: id, tipo: m.querySelector('#oc-tipo').value, prejuizo: VA.num(m.querySelector('#oc-prej').value),
        descricao: m.querySelector('#oc-desc').value, provas: m.querySelector('#oc-prov').value, boletim: m.querySelector('#oc-bo').value, pedido_id: +m.querySelector('#oc-ped').value || null}}).catch(VA.erro);
      VA.toast('Ocorrência registrada; cliente marcado como problemático.', 'ok'); recarregar();
    };
    m.querySelector('#oc-ficha').onclick = async () => { try { const r = await VA.api('cliente_ficha', {id}); VA.toast('Ficha gerada: ' + r.arquivo, 'ok'); } catch (e) { VA.erro(e); } };
    m.querySelector('#oc-pasta').onclick = () => VA.api('abrir_pasta', {qual: 'fichas'}).catch(VA.erro);
    m.addEventListener('click', async e => {
      const t = e.target;
      for (const [attr, acao, txt] of [['pedApagar', 'pedido_apagar', 'Apagar este pedido?'], ['brApagar', 'brinde_apagar', 'Apagar este brinde?'], ['ocApagar', 'ocorrencia_apagar', 'Apagar esta ocorrência?']]) {
        if (t.dataset[attr] && await VA.confirmar(txt, 'Apagar')) { await VA.api(acao, {id: +t.dataset[attr]}); recarregar(); }
      }
    });
  },

  async novoPedido(cid) {
    const est = await VA.api('estoque');
    const prods = est.produtos.filter(p => p.status !== 'apagado');
    const m = VA.modal(`<h3>➕ Pedido</h3>
      <div class="grade g3"><label class="campo">Número<input id="pd-num"></label><label class="campo">Data<input id="pd-data" type="date" value="${new Date().toISOString().slice(0, 10)}"></label>
      <label class="campo">Situação<select id="pd-st"><option>pago</option><option>a enviar</option><option>enviado</option><option>concluído</option><option>cancelado</option></select></label></div>
      <label class="campo">Produto<select id="pd-prod">${prods.map(p => `<option value="${p.id}" data-preco="${p.preco}">${VA.esc(p.titulo)} · ${VA.rs(p.preco)}</option>`).join('')}</select></label>
      <div class="grade g3"><label class="campo">Quantidade<input id="pd-qtd" type="number" value="1" min="1"></label><label class="campo">Total (R$)<input id="pd-total" inputmode="decimal"></label><label class="campo">Taxas do site (R$)<input id="pd-taxa" inputmode="decimal"></label></div>
      <p class="peq">Ao salvar, o estoque do produto baixa sozinho e o valor entra no Dinheiro como "a liberar" até o pedido ficar concluído.</p>
      <div class="linha fim"><button class="b" data-fechar>Cancelar</button><button class="b pri" id="pd-ok">Salvar pedido</button></div>`);
    const sel = m.querySelector('#pd-prod');
    const calc = () => { const o = sel.selectedOptions[0]; if (o) m.querySelector('#pd-total').value = (o.dataset.preco * (+m.querySelector('#pd-qtd').value || 1)).toFixed(2).replace('.', ','); };
    sel.onchange = calc; m.querySelector('#pd-qtd').oninput = calc; calc();
    m.querySelector('#pd-ok').onclick = async () => {
      const o = sel.selectedOptions[0];
      try {
        const r = await VA.api('pedido_salvar', {pedido: {cliente_id: cid, numero: m.querySelector('#pd-num').value, data: m.querySelector('#pd-data').value + ' 12:00',
          status: m.querySelector('#pd-st').value, total: VA.num(m.querySelector('#pd-total').value), taxa: VA.num(m.querySelector('#pd-taxa').value),
          itens: o ? [{produto_id: +o.value, titulo: prods.find(p => p.id === +o.value).titulo, qtd: +m.querySelector('#pd-qtd').value || 1, preco: +o.dataset.preco}] : []}});
        m.fechar(); VA.toast('Pedido salvo.', 'ok');
        if (r.alerta.length) VA.toast('⚠ Sentinela: ' + r.alerta.map(a => a.nome + ' (' + a.motivos.join(', ') + ')').join('; '), 'erro');
        this.ficha(cid);
      } catch (e) { VA.erro(e); }
    };
  }
};
