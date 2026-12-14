// VA · Vendedor Assistente — núcleo da interface (Claude, 02/12/2026).
// Todo botão tem ação de verdade (pedido do doug: "não é só uma imagem"). Cada tela registra VA.telas[nome] = {titulo, icone, render}.
'use strict';
const VA = window.VA = {telas: {}, atual: null, cat: null, cache: {}, acessoClientes: null};

VA.api = async function (acao, dados = {}) {
  const payload = {acao, ...dados};
  if (VA.acessoClientes && payload._acesso === undefined) payload._acesso = VA.acessoClientes;
  const r = await fetch('/api/va', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(payload)});
  let j = {};
  try { j = await r.json(); } catch (e) { j = {erro: 'resposta inválida do programa'}; }
  if (!r.ok) throw new Error(j.erro || ('erro ' + r.status));
  return j;
};

// ------------------------------------------------------------------ utilidades
VA.esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
VA.rs = v => 'R$ ' + Number(v || 0).toLocaleString('pt-BR', {minimumFractionDigits: 2, maximumFractionDigits: 2});
VA.num = v => { if (v === '' || v == null) return 0; const s = String(v).replace(/R\$|\s/g, ''); return Number(s.includes(',') ? s.replace(/\./g, '').replace(',', '.') : s) || 0; };
VA.data = s => { if (!s) return '—'; const [d, h] = String(s).split(' '); const [a, m, dd] = d.split('-'); return `${dd}/${m}/${a}` + (h ? ' ' + h.slice(0, 5) : ''); };
VA.diasDesde = s => { if (!s) return null; return Math.round((Date.now() - new Date(String(s).replace(' ', 'T'))) / 864e5); };
VA.minDesde = s => { if (!s) return null; return Math.round((Date.now() - new Date(String(s).replace(' ', 'T'))) / 6e4); };
VA.tempo = m => m == null ? '' : m < 60 ? `${m} min` : m < 1440 ? `${Math.round(m / 60)} h` : `${Math.round(m / 1440)} dias`;
VA.foto = rel => rel ? '/fotos/' + rel.split('/').map(encodeURIComponent).join('/') : '';

VA.toast = function (txt, tipo = '') {
  const t = document.createElement('div');
  t.className = 'toast ' + tipo;
  t.textContent = txt;
  document.getElementById('avisos').appendChild(t);
  setTimeout(() => t.remove(), tipo === 'erro' ? 9000 : 5000);
};
VA.erro = e => VA.toast(e.message || String(e), 'erro');

VA.modal = function (html, opcoes = {}) {
  const f = document.createElement('div');
  f.className = 'fundo-modal';
  f.innerHTML = `<div class="modal ${opcoes.largo ? 'largo' : ''}">${html}</div>`;
  f.addEventListener('mousedown', e => { if (e.target === f && !opcoes.travado) fechar(); });
  const fechar = () => { f.remove(); document.removeEventListener('keydown', esc); opcoes.aoFechar && opcoes.aoFechar(); };
  const esc = e => { if (e.key === 'Escape') fechar(); };
  document.addEventListener('keydown', esc);
  document.body.appendChild(f);
  f.fechar = fechar;
  f.querySelectorAll('[data-fechar]').forEach(b => b.addEventListener('click', fechar));
  const foco = f.querySelector('[autofocus],input,textarea,select');
  foco && setTimeout(() => foco.focus(), 30);
  return f;
};
VA.confirmar = (texto, botao = 'Sim') => new Promise(ok => {
  const m = VA.modal(`<h3>${VA.esc(texto)}</h3><div class="linha fim"><button class="b" data-fechar>Cancelar</button><button class="b pri" id="sim">${VA.esc(botao)}</button></div>`,
    {aoFechar: () => ok(false)});
  m.querySelector('#sim').onclick = () => { ok(true); m.remove(); };
});
VA.pedirTexto = (titulo, valor = '', area = false) => new Promise(ok => {
  const m = VA.modal(`<h3>${VA.esc(titulo)}</h3>${area ? `<textarea id="v" rows="6">${VA.esc(valor)}</textarea>` : `<input id="v" value="${VA.esc(valor)}">`}
    <div class="linha fim" style="margin-top:10px"><button class="b" data-fechar>Cancelar</button><button class="b pri" id="ok">OK</button></div>`, {aoFechar: () => ok(null)});
  const ir = () => { const v = m.querySelector('#v').value; ok(v); m.remove(); };
  m.querySelector('#ok').onclick = ir;
  if (!area) m.querySelector('#v').addEventListener('keydown', e => { if (e.key === 'Enter') ir(); });
});
VA.copiar = async txt => {
  try { await navigator.clipboard.writeText(txt); VA.toast('Copiado. Agora é só colar (Ctrl+V).', 'ok'); }
  catch (e) { const t = document.createElement('textarea'); t.value = txt; document.body.appendChild(t); t.select(); document.execCommand('copy'); t.remove(); VA.toast('Copiado.', 'ok'); }
};
VA.abrirLink = url => VA.api('abrir_link', {url}).catch(VA.erro);
VA.lerArquivo = (arq, comoTexto) => new Promise((ok, falha) => { const r = new FileReader(); r.onload = () => ok(r.result); r.onerror = falha; comoTexto ? r.readAsText(arq) : r.readAsDataURL(arq); });
VA.escolherArquivo = (aceita, multiplo = false) => new Promise(ok => {
  const i = document.createElement('input'); i.type = 'file'; i.accept = aceita; i.multiple = multiplo;
  i.onchange = () => ok([...i.files]); i.click();
});

// pulsar um elemento (aviso suave) e levar o cursor até ele
VA.pulsar = function (sel, sempre = false) {
  const el = typeof sel === 'string' ? document.querySelector(sel) : sel;
  if (!el) return null;
  el.scrollIntoView({behavior: 'smooth', block: 'center'});
  el.classList.remove('pulsar', 'pulsar-sempre');
  void el.offsetWidth;
  el.classList.add(sempre ? 'pulsar-sempre' : 'pulsar');
  return el;
};

// ------------------------------------------------------------------ navegação
VA.MENU = [
  ['gerente', '🏠', 'Gerente'], ['perguntas', '💬', 'Perguntas'], ['clientes', '👥', 'Clientes'], ['estoque', '📦', 'Estoque'],
  ['cadastro', '➕', 'Cadastrar'], ['mercado', '📈', 'Mercado'], ['pesquisa', '🔎', 'Pesquisa'], ['vigia', '🔔', 'Promoções'], ['anatel', '📡', 'Anatel'],
  ['avisos', '⛔', 'Banimentos'], ['dinheiro', '💰', 'Dinheiro'], ['marketing', '📣', 'Marketing'], ['agentes', '🤖', 'Agentes'],
  ['config', '⚙️', 'Ajustes']];

VA.montarMenu = function () {
  document.getElementById('lateral').innerHTML = VA.MENU.map(([id, ic, nome]) =>
    `<button class="nav" id="nav-${id}" data-acao="nav" data-tela="${id}"><b>${ic}</b>${nome}<span class="n" id="n-${id}"></span></button>`).join('');
};

VA.ir = async function (tela, alvo, extra) {
  if (!VA.telas[tela]) tela = 'gerente';
  if (VA.atual === 'cadastro' && tela !== 'cadastro' && VA.Cad && VA.Cad.sujo) {
    if (!await VA.confirmar('O cadastro tem mudanças não salvas. Sair mesmo assim?', 'Sair sem salvar')) return;
    VA.Cad.sujo = false;
  }
  VA.atual = tela;
  document.querySelectorAll('.nav').forEach(n => n.classList.toggle('on', n.dataset.tela === tela));
  const el = document.getElementById('tela');
  el.innerHTML = '<p class="peq">carregando…</p>';
  el.onclick = el.onchange = el.oninput = null;
  el.scrollTop = 0;
  try { localStorage.setItem('va_tela', tela); } catch (e) {}
  try {
    await VA.telas[tela].render(el, extra);
    if (alvo) setTimeout(() => VA.pulsar('#' + alvo, false), 120);
  } catch (e) { el.innerHTML = `<div class="vazio">Não consegui abrir esta tela: ${VA.esc(e.message)}</div>`; }
  VA.atualizarContadores();
};

VA.atualizarContadores = async function () {
  try {
    const p = await VA.api('painel');
    VA.cache.painel = p;
    const n = p.perguntas_esperando;
    const f = document.getElementById('faixa');
    f.classList.toggle('on', n > 0);
    f.classList.toggle('pulso', n > 0);
    document.getElementById('faixa-txt').textContent = n === 1 ? '1 pergunta de cliente esperando você' : `${n} perguntas de clientes esperando você`;
    document.getElementById('faixa-rel').textContent = p.mais_antiga ? 'mais antiga: ' + VA.tempo(VA.minDesde(p.mais_antiga)) : '';
    const set = (id, v, verm) => { const e = document.getElementById('n-' + id); if (e) { e.textContent = v || ''; e.classList.toggle('v', !!verm); } };
    set('perguntas', n, true);
    set('estoque', p.estoque.sem_estoque);
    set('avisos', p.decisoes.filter(d => d.tipo === 'banido').length, true);
    set('vigia', p.decisoes.filter(d => d.tipo === 'promocao').length);
    set('clientes', p.decisoes.filter(d => d.tipo === 'brinde').length);
  } catch (e) { /* programa fechando */ }
};

VA.catalogo = async () => VA.cat || (VA.cat = await VA.api('catalogo'));

// ------------------------------------------------------------------ cliques (um lugar só para todos os botões comuns)
document.addEventListener('click', async e => {
  const b = e.target.closest('[data-acao]');
  if (!b) return;
  const a = b.dataset.acao;
  if (a === 'nav') return VA.ir(b.dataset.tela);
  if (a === 'ir') return VA.ir(b.dataset.tela, b.dataset.alvo);
  if (a === 'ir-perguntas') { await VA.ir('perguntas'); document.querySelectorAll('.perg.esperando').forEach(x => VA.pulsar(x, true)); return; }
  if (a === 'tour') return VA.tour();
  if (a === 'manual') return VA.api('abrir_manual').then(r => VA.toast('Abrindo o manual…', 'ok')).catch(VA.erro);
  if (a === 'tamanho') {
    const g = document.documentElement.dataset.tam === 'grande' ? '' : 'grande';
    document.documentElement.dataset.tam = g;
    try { localStorage.setItem('va_tam', g); } catch (e2) {}
    return;
  }
  if (a === 'link') return VA.abrirLink(b.dataset.url);
  if (a === 'copiar') return VA.copiar(b.dataset.texto || (document.querySelector(b.dataset.de) || {}).value || '');
});

// balãozinho ao passar o mouse (padrão comum): mostra o que o botão faz, usando o title dele
(() => {
  let bal, tm;
  document.addEventListener('mouseover', e => {
    const el = e.target.closest('[title],[data-dica]');
    if (!el) return;
    if (el.title) { el.dataset.dica = el.title; el.removeAttribute('title'); }
    if (!bal) { bal = document.createElement('div'); bal.id = 'balao-dica'; document.body.appendChild(bal); }
    clearTimeout(tm);
    tm = setTimeout(() => {
      bal.textContent = el.dataset.dica;
      const r = el.getBoundingClientRect();
      bal.style.left = Math.min(innerWidth - 310, Math.max(6, r.left)) + 'px';
      bal.style.top = (r.bottom + 8 + 40 > innerHeight ? r.top - 36 : r.bottom + 6) + 'px';
      bal.classList.add('on');
    }, 350);
  });
  document.addEventListener('mouseout', e => { if (e.target.closest('[data-dica]')) { clearTimeout(tm); bal && bal.classList.remove('on'); } });
  document.addEventListener('mousedown', () => { clearTimeout(tm); bal && bal.classList.remove('on'); });
})();

// busca geral: procura em clientes, produtos e perguntas
document.addEventListener('keydown', e => {
  if (e.ctrlKey && e.key.toLowerCase() === 'k') { e.preventDefault(); document.getElementById('busca-geral').focus(); }
});
VA.buscaGeral = async function (termo) {
  termo = termo.trim().toLowerCase();
  if (!termo) return;
  const [c, est, pg] = await Promise.all([VA.api('clientes', {busca: termo}), VA.api('estoque'), VA.api('perguntas')]);
  const prods = est.produtos.filter(p => (p.titulo + ' ' + (p.sku || '')).toLowerCase().includes(termo));
  const pergs = pg.perguntas.filter(p => p.texto.toLowerCase().includes(termo));
  const m = VA.modal(`<h3>Resultado para “${VA.esc(termo)}”</h3>
   <div class="col">${c.clientes.slice(0, 8).map(x => `<button class="item clic" data-cli="${x.id}">👤 ${VA.esc(x.nome || x.usuario)} <span class="peq">${x.pedidos_n} pedido(s)</span></button>`).join('')}
   ${prods.slice(0, 8).map(x => `<button class="item clic" data-prod="${x.id}">📦 ${VA.esc(x.titulo)} <span class="peq">${VA.rs(x.preco)}</span></button>`).join('')}
   ${pergs.slice(0, 8).map(x => `<button class="item clic" data-perg="${x.id}">💬 ${VA.esc(x.texto)}</button>`).join('')}
   ${!c.clientes.length && !prods.length && !pergs.length ? '<div class="vazio">Nada encontrado.</div>' : ''}</div>
   <div class="linha fim" style="margin-top:10px"><button class="b" data-fechar>Fechar</button></div>`);
  m.addEventListener('click', ev => {
    const x = ev.target.closest('[data-cli],[data-prod],[data-perg]');
    if (!x) return;
    m.fechar();
    if (x.dataset.cli) VA.ir('clientes', null, {abrir: +x.dataset.cli});
    if (x.dataset.prod) VA.ir('cadastro', null, {id: +x.dataset.prod});
    if (x.dataset.perg) VA.ir('perguntas', 'perg-' + x.dataset.perg);
  });
};

VA.iniciar = async function () {
  try { if (localStorage.getItem('va_tam')) document.documentElement.dataset.tam = localStorage.getItem('va_tam'); } catch (e) {}
  VA.montarMenu();
  document.getElementById('busca-geral').addEventListener('keydown', e => { if (e.key === 'Enter') VA.buscaGeral(e.target.value).catch(VA.erro); });
  try { const c = await VA.api('config'); document.getElementById('nome-loja').textContent = c.nome_loja ? '· ' + c.nome_loja : ''; } catch (e) {}
  let inicial = 'gerente';
  try { inicial = localStorage.getItem('va_tela') || 'gerente'; } catch (e) {}
  await VA.ir(inicial === 'cadastro' ? 'gerente' : inicial);
  setInterval(VA.atualizarContadores, 30000);
};
