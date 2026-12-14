// VA · passo a passo com balões (padrão comum E:\PROJETOS\_COMUM\TOUR_GUIADO), abertura, tela inicial e modo aula (Claude, 02/12/2026).
'use strict';
(() => {
  const ir = (t, extra) => () => VA.ir(t, null, extra);
  Tour.registrar({
    nome: 'principal', titulo: 'Passo a passo do Vendedor Assistente', passos: [
      {alvo: '#lateral', titulo: 'As telas ficam aqui', texto: 'Cada botão abre uma parte da loja: Gerente, Perguntas, Clientes, Estoque, Cadastrar, Mercado, Promoções, Anatel, Banimentos, Dinheiro, Marketing, Agentes e Ajustes.', antes: ir('gerente')},
      {alvo: '#bloco-objetivo', titulo: 'Primeiro, escreva o objetivo do dia', texto: 'Escreva o que quer fazer hoje, na ordem, e escolha para qual tela cada item leva. Clicar no item leva direto para ele; a caixinha marca como feito.'},
      {alvo: '#bloco-decisoes', titulo: 'Depois, as decisões que só você toma', texto: 'O gerente junta perguntas esperando, bloqueios, estoque acabando, promoções achadas e clientes que voltaram. Clique numa decisão para ir direto nela.'},
      {alvo: '#kpis', titulo: 'Dinheiro e valor do estoque', texto: 'Aqui você vê o saldo líquido disponível, o valor atual de venda do estoque e quanto ganha se vender tudo.'},
      {alvo: '#faixa', titulo: 'A faixa avisa quem está esperando', texto: 'Quando um cliente pergunta, esta faixa pulsa. Clique nela e você cai direto nas perguntas, que também pulsam.', semAlvo: 'A faixa aparece quando houver pergunta de cliente esperando.'},
      {alvo: '#bloco-nova', titulo: 'Perguntas: o atendente prepara a resposta', texto: 'Ele usa só os dados do anúncio. Se não souber, marca "precisa de você" e pode pesquisar online; o que vier da internet espera sua aprovação.', antes: ir('perguntas')},
      {alvo: '#cli-importar', titulo: 'Clientes: traga os pedidos da Shopee', texto: 'Exporte a planilha em Meus pedidos da Shopee e escolha aqui. O VA monta o banco de clientes com o que pediram, quando, a frequência e quem voltou.', antes: ir('clientes')},
      {alvo: '#cli-novo', titulo: 'Ficha do cliente', texto: 'Clique num cliente para ver tudo dele, anotar o brinde 🎁 e, se der problema, abrir a ficha com provas e gerar o documento para denúncia.'},
      {alvo: '#tela table', titulo: 'Estoque como na Shopee', texto: 'Clique num produto para editar, pausar (sai da venda sem apagar) ou apagar (vai para a lixeira). Clique no preço ou no estoque para mudar na hora.', antes: ir('estoque')},
      {alvo: '#zona-fotos', titulo: 'Cadastrar: as fotos vêm primeiro', texto: 'Clique no quadrado para pôr fotos e vídeo. A primeira é a capa; ✂ recorta, 📏 põe régua com a medida, 🎞 cria um mini vídeo e GIF.', antes: ir('cadastro')},
      {alvo: '#guia-barra', titulo: 'O guia leva você campo por campo', texto: 'Depois das fotos, o campo que falta pulsa e o cursor já fica nele. Enter vai para o próximo. Os campos mudam conforme o tipo de produto.'},
      {alvo: '#lucro', titulo: 'Quanto você ganha', texto: 'Com preço e custo, aparece na hora quanto sobra em cada site depois das taxas.'},
      {alvo: '#m-termo', titulo: 'Mercado: Paraguai, AliExpress e Anatel', texto: 'Pesquise o preço no Paraguai, abra as buscas prontas e guarde ideias. A nota junta margem, procura e o risco da Anatel.', antes: ir('mercado')},
      {alvo: '#vig-novo', titulo: 'Vigia de promoções', texto: 'Cole o link do produto e, se quiser, o preço que espera. O VA olha de tempos em tempos e avisa quando baixa.', antes: ir('vigia')},
      {alvo: '#av-txt', titulo: 'Banimentos', texto: 'Cole o aviso da Shopee: o VA acha o produto, diz se pode ser engano e escreve a contestação.', antes: ir('avisos')},
      {alvo: '#cfg-shopee', titulo: 'Ligar a Shopee', texto: 'Com a conta de desenvolvedor da Shopee, o VA responde, pausa e muda preço sozinho. Sem ela, tudo funciona e o que precisa ir para a Shopee fica na lista "Fazer na Shopee".', antes: ir('config')},
      {alvo: '#bt-aula', titulo: 'Modo aula (jogo)', texto: 'Para treinar sem medo: dados fictícios, lições com pontos. Nada do modo aula vai para a sua loja de verdade.'},
      {alvo: '#bt-tour', titulo: 'Quando quiser, repita', texto: 'Este passo a passo pode ser repetido aqui, e o manual em documento abre no botão ao lado.', antes: ir('gerente')},
    ],
  });
})();

// ------------------------------------------------------------------ abertura (splash) e tela inicial
VA.tour = () => Tour.iniciar('principal');
VA.abertura = () => new Promise(ok => {
  const s = document.createElement('div');
  s.id = 'abertura';
  s.innerHTML = `<div class="ab-logo"><i>VA</i><div><b>Vendedor Assistente</b><span>sua loja num lugar só</span></div></div><div class="ab-barra"><i></i></div>`;
  document.body.appendChild(s);
  setTimeout(() => { s.classList.add('sai'); setTimeout(() => { s.remove(); ok(); }, 450); }, 1400);
});
VA.inicio = async function () {
  const [est, cli, p] = await Promise.all([VA.api('estoque'), VA.api('clientes'), VA.api('painel')]);
  const recProd = est.produtos.filter(x => x.status !== 'apagado').sort((a, b) => (b.atualizado || '').localeCompare(a.atualizado || '')).slice(0, 5);
  const recCli = cli.clientes.slice(0, 5);
  let ultima = 'gerente'; try { ultima = localStorage.getItem('va_tela') || 'gerente'; } catch (e) {}
  const nomeUlt = (VA.MENU.find(m => m[0] === ultima) || ['', '', 'Gerente'])[2];
  const m = VA.modal(`<div class="linha"><h3 style="margin:0">Bem-vindo de volta</h3><span style="flex:1"></span><button class="x" data-fechar title="Fechar e ir para a loja">✕</button></div>
    <div class="grade g3" style="margin-top:12px">
      <button class="cartao inicio-card" data-in="continuar" title="Volta para a última tela que você usou">▶<b>Continuar</b><span class="peq">${VA.esc(nomeUlt)}</span></button>
      <button class="cartao inicio-card" data-in="novo" title="Abrir o cadastro de produto novo">➕<b>Produto novo</b><span class="peq">fotos primeiro, guia campo a campo</span></button>
      <button class="cartao inicio-card" data-in="perguntas" title="Ir às perguntas dos clientes">💬<b>Perguntas</b><span class="peq">${p.perguntas_esperando} esperando</span></button>
      <button class="cartao inicio-card" data-in="importar" title="Trazer a planilha de pedidos da Shopee">📥<b>Importar pedidos</b><span class="peq">planilha da Shopee</span></button>
      <button class="cartao inicio-card" data-in="aula" title="Treinar com dados fictícios, em forma de jogo">🎓<b>Modo aula</b><span class="peq">jogo com pontos, sem mexer na loja</span></button>
      <button class="cartao inicio-card" data-in="tour" title="Balões que mostram cada parte">❓<b>Passo a passo</b><span class="peq">balões em cada controle</span></button>
    </div>
    <div class="grade g2" style="margin-top:12px">
      <div class="cartao"><h2>Produtos mexidos por último</h2><div class="col">${recProd.map(x => `<button class="item clic" data-in-prod="${x.id}">📦 ${VA.esc(x.titulo)} <span class="peq">${VA.esc(x.status)}</span></button>`).join('') || '<span class="peq">nenhum ainda</span>'}</div></div>
      <div class="cartao"><h2>Clientes recentes</h2><div class="col">${recCli.map(x => `<button class="item clic" data-in-cli="${x.id}">👤 ${VA.esc(x.nome || x.usuario)} <span class="peq">${VA.data(x.ultima)}</span></button>`).join('') || '<span class="peq">nenhum ainda</span>'}</div></div>
    </div>`, {largo: true});
  m.addEventListener('click', async e => {
    const b = e.target.closest('[data-in],[data-in-prod],[data-in-cli]'); if (!b) return;
    m.fechar();
    if (b.dataset.inProd) return VA.ir('cadastro', null, {id: +b.dataset.inProd});
    if (b.dataset.inCli) return VA.ir('clientes', null, {abrir: +b.dataset.inCli});
    const a = b.dataset.in;
    if (a === 'continuar') return VA.ir(ultima === 'cadastro' ? 'gerente' : ultima);
    if (a === 'novo') return VA.ir('cadastro');
    if (a === 'perguntas') return VA.ir('perguntas');
    if (a === 'importar') { await VA.ir('clientes'); return VA.telas.clientes.importar(); }
    if (a === 'aula') return VA.Aula.entrar();
    if (a === 'tour') return VA.tour();
  });
};

// ------------------------------------------------------------------ modo aula (jogo): banco fictício separado
VA.Aula = {
  async entrar() {
    await VA.api('modo', {modo: 'aula'});
    VA.cat = null; VA.Aula.faixa(true);
    VA.Aula.painel();
  },
  async sair() {
    await VA.api('modo', {modo: 'real'});
    VA.cat = null; VA.Aula.faixa(false);
    VA.toast('Voltou para a sua loja de verdade.', 'ok'); VA.ir('gerente');
  },
  faixa(on) {
    document.body.classList.toggle('modo-aula', on);
    let f = document.getElementById('faixa-aula');
    if (!on) { f && f.remove(); return; }
    if (!f) {
      f = document.createElement('div'); f.id = 'faixa-aula';
      f.innerHTML = `🎓 <b>MODO AULA</b> · dados fictícios, nada vai para a loja de verdade <span id="aula-pts"></span><span style="flex:1"></span>
        <button class="b mini" id="aula-lic">Lições</button><button class="b mini pri" id="aula-sair">Sair do modo aula</button>`;
      document.body.appendChild(f);
      f.querySelector('#aula-lic').onclick = () => VA.Aula.painel();
      f.querySelector('#aula-sair').onclick = () => VA.Aula.sair();
    }
  },
  async painel() {
    const r = await VA.api('aula');
    document.getElementById('aula-pts') && (document.getElementById('aula-pts').textContent = ` · ${r.pontos} pontos · nível ${r.nivel}`);
    const m = VA.modal(`<div class="linha"><h3 style="margin:0">🎓 Lições · ${r.pontos} pontos · nível ${r.nivel}</h3><span style="flex:1"></span><button class="x" data-fechar>✕</button></div>
      <p class="peq">Escolha qualquer lição (dá para pular para frente ou voltar). Faça o que ela pede na tela e clique em "Conferir".</p>
      <div class="col">${r.licoes.map((l, i) => `<div class="item"><b>${i + 1}.</b><span style="flex:1"><b>${VA.esc(l.titulo)}</b> ${l.feita ? '<span class="et ok">✓ ' + l.pontos + ' pts</span>' : `<span class="et">${l.pontos} pts</span>`}<br><span class="peq">${VA.esc(l.texto)}</span></span>
        <button class="b mini" data-l-ir="${l.tela}" title="Abrir a tela desta lição">ir</button><button class="b mini pri" data-l-conf="${l.id}">Conferir</button></div>`).join('')}</div>
      <div class="linha fim" style="margin-top:10px"><button class="b" id="aula-zerar" title="Volta os dados fictícios ao começo (os pontos ficam)">Recomeçar os dados da aula</button></div>`, {largo: true});
    m.addEventListener('click', async e => {
      const t = e.target;
      if (t.dataset.lIr) { m.fechar(); VA.ir(t.dataset.lIr); }
      if (t.dataset.lConf) { const x = await VA.api('aula_conferir', {id: t.dataset.lConf}); VA.toast(x.ok ? `Certo! +${x.pontos} pontos.` : x.dica, x.ok ? 'ok' : 'erro'); m.fechar(); VA.Aula.painel(); }
      if (t.id === 'aula-zerar' && await VA.confirmar('Recomeçar os dados fictícios da aula?', 'Recomeçar')) { await VA.api('aula_zerar'); m.fechar(); VA.ir('gerente'); VA.Aula.painel(); }
    });
  }
};

// ------------------------------------------------------------------ início do programa: abertura → tela inicial → tutorial na 1ª vez
VA.iniciarOriginal = VA.iniciar;
VA.iniciar = async function () {
  const splash = VA.abertura();
  await VA.iniciarOriginal();
  try { const md = await VA.api('modo_atual'); if (md.modo === 'aula') VA.Aula.faixa(true); } catch (e) {}
  const lat = document.getElementById('lateral');
  lat.insertAdjacentHTML('beforeend', '<button class="nav" id="bt-aula" title="Modo aula: jogo com dados fictícios"><b>🎓</b>Aula</button><button class="nav" id="bt-inicio" title="Tela inicial: novo, continuar e recentes"><b>🏁</b>Início</button>');
  document.getElementById('bt-aula').onclick = () => document.body.classList.contains('modo-aula') ? VA.Aula.painel() : VA.Aula.entrar();
  document.getElementById('bt-inicio').onclick = () => VA.inicio();
  await splash;
  let primeira = false;
  try { primeira = !localStorage.getItem('va_tutorial_feito'); } catch (e) {}
  if (primeira) {
    try { localStorage.setItem('va_tutorial_feito', '1'); } catch (e) {}
    VA.toast('Primeira vez aqui: o passo a passo vai mostrar cada parte. Use as setas ou Enter para avançar.');
    VA.tour();
  } else VA.inicio();
};
