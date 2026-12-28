// VA · Cadastro no padrão Shopee: fotos primeiro (capa, recorte, régua com medida, mini vídeo/GIF), depois um guia que pulsa
// e põe o cursor campo por campo; os campos mudam com o tipo do produto; categoria sugerida; lucro na hora (Claude, 02/12/2026).
'use strict';
const Cad = VA.Cad = {p: null, sujo: false, ref: '', guiaLigado: true, guiaI: 0};

VA.telas.cadastro = {
  async render(el, extra) {
    const cat = await VA.catalogo();
    Cad.cat = cat;
    Cad.sujo = false;
    if (extra && extra.id) { Cad.p = await VA.api('produto', {id: extra.id}); Cad.ref = String(extra.id); Cad.guiaLigado = false; }
    else {
      Cad.p = {titulo: '', tipo: 'outro', categoria: '', marca: '', sem_marca: 1, modelo: '', homologacao: '', origem: 'paraguai', custo: 0, preco: 0, preco_promo: 0,
        estoque: 1, estoque_min: 1, peso_g: 0, comp_cm: 0, larg_cm: 0, alt_cm: 0, descricao: '', atributos: {}, fotos: [], video: '', gif: '', link_compra: '', sku: '', sites: ['shopee'], status: 'ativo'};
      Cad.ref = 'novo' + Date.now(); Cad.guiaLigado = true;
    }
    const p = Cad.p;
    el.innerHTML = `
      <div class="passo-guia" id="guia-barra">
        <span>🧭</span><span id="guia-txt" style="flex:1">Guia do cadastro</span>
        <button class="b mini" id="guia-voltar" title="Campo anterior">← Anterior</button>
        <button class="b mini pri" id="guia-prox" title="Ir para o próximo campo que falta (Enter)">Próximo campo →</button>
        <button class="b mini" id="guia-onoff" title="Ligar ou desligar o guia que pulsa">${Cad.guiaLigado ? 'Desligar guia' : 'Ligar guia'}</button>
      </div>
      <h1>${p.id ? 'Editar produto' : 'Cadastrar produto'} <span class="peq" id="cad-status">${p.id ? '· ' + VA.esc(p.status) : ''}</span></h1>
      <div class="linha" style="margin-bottom:10px" id="cad-sites" title="Em quais sites vai anunciar: o VA junta o mínimo que cada um pede">
        <span class="peq">Vai anunciar em:</span>${Object.entries(cat.sites).map(([k, s]) =>
          `<label class="et ${p.sites.includes(k) ? 'ok' : ''}" style="cursor:pointer"><input type="checkbox" data-site="${k}" ${p.sites.includes(k) ? 'checked' : ''} style="vertical-align:middle"> ${s.nome}</label>`).join('')}
      </div>
      <div class="fotos-zona" id="zona-fotos" data-guia="fotos">
        <div class="linha" style="margin-bottom:8px"><b>📷 Fotos e vídeo</b><span class="peq">a 1ª é a capa · arraste para mudar a ordem · ✂ recorta quadrado como a Shopee</span>
          <span style="flex:1"></span>
          <button class="b mini" id="bt-regua" title="Desenha uma régua com a medida real ao lado do produto e vira uma foto nova">📏 Foto com medida</button>
          <button class="b mini" id="bt-video" title="Cria um vídeo curto (mp4) e um GIF passando pelas fotos">🎞 Criar mini vídeo / GIF</button></div>
        <div class="fotos-grade" id="fotos"></div>
        <div class="limites" id="limites"></div>
      </div>
      <div class="grade g-lado" style="margin-top:14px">
        <div class="col">
          <div class="cartao"><h2>1 · O básico</h2>
            <label class="campo" data-guia="titulo"><span class="obrig">Nome do produto (título)</span><input id="f-titulo" value="${VA.esc(p.titulo)}" placeholder="Produto + marca/modelo + 2 ou 3 características">
              <span class="dica" id="dica-titulo"></span></label>
            <div class="grade g2" style="margin-top:8px">
              <label class="campo" data-guia="tipo"><span class="obrig">Tipo de produto</span><select id="f-tipo">${Object.entries(cat.tipos).map(([k, t]) => `<option value="${k}" ${p.tipo === k ? 'selected' : ''}>${t.nome}</option>`).join('')}</select>
                <span class="dica">os campos de baixo mudam conforme o tipo</span></label>
              <label class="campo" data-guia="categoria"><span class="obrig">Categoria</span><input id="f-categoria" list="lista-cat" value="${VA.esc(p.categoria)}" placeholder="o VA sugere pelo nome">
                <datalist id="lista-cat">${cat.categorias.map(c => `<option value="${VA.esc(c)}">`).join('')}</datalist>
                <span class="linha" id="sug-cat"></span></label>
            </div>
            <label class="campo" data-guia="descricao" style="margin-top:8px"><span class="obrig">Descrição</span><textarea id="f-descricao" rows="6" placeholder="O que é, para que serve, o que vem na caixa, medidas. O atendente responde clientes com este texto.">${VA.esc(p.descricao)}</textarea>
              <span class="dica" id="dica-desc"></span></label>
          </div>
          <div class="cartao"><h2>2 · Marca e Anatel</h2>
            <div class="grade g2">
              <label class="campo" data-guia="marca">Marca<input id="f-marca" value="${VA.esc(p.marca)}" ${p.sem_marca ? 'disabled' : ''}>
                <label class="peq"><input type="checkbox" id="f-sem-marca" ${p.sem_marca ? 'checked' : ''}> anunciar como <b>sem marca</b></label></label>
              <label class="campo" data-guia="modelo">Modelo<input id="f-modelo" value="${VA.esc(p.modelo)}" placeholder="código do modelo na caixa"></label>
            </div>
            <label class="campo" id="caixa-homolog" style="margin-top:8px">Número de homologação Anatel (se tiver)<input id="f-homologacao" value="${VA.esc(p.homologacao)}" placeholder="12 dígitos"></label>
            <div id="anatel-caixa" class="peq" style="margin-top:8px"></div>
          </div>
          <div class="cartao" id="cartao-extras"><h2>3 · Detalhes deste tipo</h2><div class="grade g2" id="extras"></div></div>
          <div class="cartao"><h2>4 · Envio</h2>
            <div class="grade g4">
              <label class="campo" data-guia="peso_g"><span class="obrig">Peso com embalagem (g)</span><input id="f-peso_g" type="number" min="0" value="${p.peso_g || ''}"></label>
              <label class="campo" data-guia="comp_cm"><span class="obrig">Comprimento (cm)</span><input id="f-comp_cm" type="number" min="0" value="${p.comp_cm || ''}"></label>
              <label class="campo" data-guia="larg_cm"><span class="obrig">Largura (cm)</span><input id="f-larg_cm" type="number" min="0" value="${p.larg_cm || ''}"></label>
              <label class="campo" data-guia="alt_cm"><span class="obrig">Altura (cm)</span><input id="f-alt_cm" type="number" min="0" value="${p.alt_cm || ''}"></label>
            </div>
            <label class="campo" style="margin-top:8px">Medida do produto em si (para a régua e para responder clientes)<input id="f-medidas_produto" value="${VA.esc((p.atributos || {}).medidas_produto || '')}" placeholder="Ex.: 12 × 5 cm"></label>
          </div>
        </div>
        <div class="col">
          <div class="cartao" style="position:sticky;top:60px"><h2>💰 Preço e lucro</h2>
            <div class="grade g2">
              <label class="campo" data-guia="preco"><span class="obrig">Preço de venda (R$)</span><input id="f-preco" inputmode="decimal" value="${p.preco ? String(p.preco).replace('.', ',') : ''}"></label>
              <label class="campo" data-guia="custo"><span class="obrig">Quanto custou (R$)</span><input id="f-custo" inputmode="decimal" value="${p.custo ? String(p.custo).replace('.', ',') : ''}"></label>
              <label class="campo">Preço promocional<input id="f-preco_promo" inputmode="decimal" value="${p.preco_promo ? String(p.preco_promo).replace('.', ',') : ''}"></label>
              <label class="campo" data-guia="estoque"><span class="obrig">Estoque</span><input id="f-estoque" type="number" min="0" value="${p.estoque}"></label>
            </div>
            <div id="lucro" style="margin-top:10px"></div>
            <button class="b mini" id="bt-margem" style="margin-top:6px" title="Calcula o preço que dá a margem que você quer">Qual preço dá ${VA.esc(String((VA.cache.painel && 30) || 30))}% de margem?</button>
            <hr style="border-color:var(--borda);margin:12px 0">
            <div class="grade g2">
              <label class="campo">De onde vem<select id="f-origem">${cat.origens.map(o => `<option ${p.origem === o ? 'selected' : ''}>${o}</option>`).join('')}</select></label>
              <label class="campo">Código (SKU)<input id="f-sku" value="${VA.esc(p.sku || '')}"></label>
              <label class="campo">Estoque mínimo (aviso)<input id="f-estoque_min" type="number" min="0" value="${p.estoque_min}"></label>
              <label class="campo">ID do anúncio na Shopee<input id="f-shopee_item" value="${VA.esc((p.links_anuncio || {}).shopee_item_id || '')}" title="Para pausar/mudar preço pela API"></label>
            </div>
            <label class="campo" style="margin-top:6px">Link de onde você compra<input id="f-link_compra" value="${VA.esc(p.link_compra || '')}" placeholder="AliExpress, fornecedor…"></label>
            <label class="campo" style="margin-top:6px">Link do anúncio publicado<input id="f-link_shopee" value="${VA.esc((p.links_anuncio || {}).shopee || '')}" placeholder="https://shopee.com.br/…"></label>
            <div class="col" style="margin-top:12px">
              <button class="b pri" id="bt-salvar" title="Confere o que cada site pede e salva">✔ Salvar e colocar à venda</button>
              <button class="b" id="bt-rascunho">Salvar como rascunho</button>
              ${p.id ? '<button class="b" id="bt-mkt" title="Abre o programa de Marketing neste produto">📣 Abrir no Marketing</button>' : ''}
              <button class="b" id="bt-cancelar">Cancelar</button>
            </div>
            <div id="falta" class="peq" style="margin-top:8px"></div>
          </div>
        </div>
      </div>`;
    this.ligar(el);
  },

  // ------------------------------------------------------------------ campos
  ligar(el) {
    const p = Cad.p, $ = s => el.querySelector(s);
    const marcar = () => { Cad.sujo = true; };
    el.addEventListener('input', marcar);
    $('#f-tipo').onchange = () => { p.tipo = $('#f-tipo').value; this.extras(); this.anatel(); Cad.guiaReiniciar(); };
    $('#f-sem-marca').onchange = () => { $('#f-marca').disabled = $('#f-sem-marca').checked; this.anatel(); };
    let tm;
    $('#f-titulo').addEventListener('input', () => { clearTimeout(tm); tm = setTimeout(() => this.sugerir(), 450); this.contadores(); });
    $('#f-descricao').addEventListener('input', () => this.contadores());
    ['#f-modelo', '#f-homologacao'].forEach(s => $(s).addEventListener('change', () => this.anatel()));
    ['#f-preco', '#f-custo', '#f-preco_promo'].forEach(s => $(s).addEventListener('input', () => this.lucro()));
    el.querySelectorAll('[data-site]').forEach(c => c.onchange = () => {
      p.sites = [...el.querySelectorAll('[data-site]:checked')].map(x => x.dataset.site);
      if (!p.sites.length) { c.checked = true; p.sites = [c.dataset.site]; }
      el.querySelectorAll('[data-site]').forEach(x => x.parentElement.classList.toggle('ok', x.checked));
      this.contadores(); this.lucro(); Cad.guiaReiniciar();
    });
    $('#bt-regua').onclick = () => this.regua();
    $('#bt-video').onclick = () => this.miniVideo();
    $('#bt-margem').onclick = () => this.precoMargem();
    $('#bt-salvar').onclick = () => this.salvar('ativo');
    $('#bt-rascunho').onclick = () => this.salvar('rascunho');
    $('#bt-cancelar').onclick = async () => { if (!Cad.sujo || await VA.confirmar('Descartar as mudanças?', 'Descartar')) { Cad.sujo = false; VA.ir('estoque'); } };
    if ($('#bt-mkt')) $('#bt-mkt').onclick = () => VA.ir('marketing', null, {produto_id:p.id});
    $('#guia-prox').onclick = () => Cad.guiaIr(+1);
    $('#guia-voltar').onclick = () => Cad.guiaIr(-1);
    $('#guia-onoff').onclick = () => { Cad.guiaLigado = !Cad.guiaLigado; $('#guia-onoff').textContent = Cad.guiaLigado ? 'Desligar guia' : 'Ligar guia'; Cad.guiaLigado ? Cad.guiaReiniciar() : Cad.guiaLimpar(); };
    el.addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.matches('input') && Cad.guiaLigado) { e.preventDefault(); Cad.guiaIr(+1); } });
    el.addEventListener('change', e => { if (Cad.guiaLigado && e.target.closest('.guia-ativo') && Cad.preenchido(e.target.closest('[data-guia]'))) setTimeout(() => Cad.guiaIr(+1), 250); });
    this.fotos(); this.extras(); this.contadores(); this.lucro(); this.anatel();
    if (p.titulo && !p.categoria) this.sugerir();
    Cad.guiaReiniciar();
  },

  extras() {
    const p = Cad.p, t = Cad.cat.tipos[p.tipo] || Cad.cat.tipos.outro, box = document.getElementById('extras');
    const at = p.atributos || {};
    box.innerHTML = t.campos.map(([id, rot, ops, obrig]) => `<label class="campo" data-guia="x_${id}" ${obrig ? 'data-obrig="1"' : ''}><span class="${obrig ? 'obrig' : ''}">${rot}</span>
      ${ops ? `<select data-x="${id}"><option value="">—</option>${ops.map(o => `<option ${at[id] === o ? 'selected' : ''}>${o}</option>`).join('')}</select>` : `<input data-x="${id}" value="${VA.esc(at[id] || '')}">`}</label>`).join('')
      + `<label class="campo">Destaque (para anúncio e marketing)<input data-x="destaque" value="${VA.esc(at.destaque || '')}" placeholder="o que mais chama atenção"></label>`;
    document.getElementById('caixa-homolog').style.display = t.anatel ? '' : 'none';
  },

  async sugerir() {
    const titulo = document.getElementById('f-titulo').value;
    if (titulo.length < 4) return;
    const s = await VA.api('sugerir', {titulo}).catch(() => null);
    if (!s) return;
    const box = document.getElementById('sug-cat');
    const cat = document.getElementById('f-categoria');
    if (s.tipo !== 'outro' && Cad.p.tipo === 'outro') { Cad.p.tipo = s.tipo; document.getElementById('f-tipo').value = s.tipo; this.extras(); }
    box.innerHTML = (s.categorias.length ? '<span class="dica">sugestões:</span>' + s.categorias.map(c => `<button class="b mini" data-cat="${VA.esc(c)}" title="Usar esta categoria">${VA.esc(c.split(' > ').slice(-2).join(' › '))}</button>`).join('')
      : '<span class="dica">não achei categoria pelo nome: escreva o que quer e clique em procurar</span>') + '<button class="b mini" data-cat-procurar="1" title="Procura a categoria mais parecida com o que você escreveu">🔎 procurar</button>';
    box.onclick = async e => {
      const b = e.target.closest('button'); if (!b) return;
      e.preventDefault();
      if (b.dataset.cat) { cat.value = b.dataset.cat; Cad.sujo = true; return; }
      const r = await VA.api('procurar_categoria', {texto: cat.value || titulo});
      box.innerHTML = r.categorias.length ? '<span class="dica">mais parecidas:</span>' + r.categorias.map(c => `<button class="b mini" data-cat="${VA.esc(c)}">${VA.esc(c)}</button>`).join('')
        : '<span class="dica">nenhuma parecida: o que você escreveu fica como categoria nova e o VA aprende</span>';
    };
    if (s.precisa_anatel) this.anatel();
  },

  async anatel() {
    const box = document.getElementById('anatel-caixa');
    const nome = document.getElementById('f-titulo').value;
    if (!nome) { box.innerHTML = ''; return; }
    const r = await VA.api('anatel_cruzar', {nome, modelo: document.getElementById('f-modelo').value, numero: document.getElementById('f-homologacao').value, tipo: Cad.p.tipo}).catch(() => null);
    if (!r) return;
    const cor = {homologado: 'ok', nao_precisa: 'ok', parecidos: 'al', sem_base: 'al', sem_registro: 'pe'}[r.veredito] || '';
    const semMarca = document.getElementById('f-sem-marca').checked;
    box.innerHTML = `<span class="et ${cor}">Anatel: ${VA.esc(r.veredito.replace('_', ' '))}</span> ${VA.esc(r.texto)}
      ${r.motivos.length && semMarca ? '<br>Anunciar como sem marca não tira a exigência da Anatel quando o produto transmite rádio (Bluetooth/Wi-Fi): a Shopee pode bloquear mesmo assim.' : ''}
      ${r.achados.length ? '<br>' + r.achados.slice(0, 3).map(a => `<button class="b mini" data-num="${VA.esc(a.numero)}" title="Usar este número">${VA.esc(a.numero)} · ${VA.esc(a.modelo)} · ${VA.esc(a.fabricante)}</button>`).join(' ') : ''}
      <button class="b mini" data-acao="link" data-url="${r.consulta}">consulta pública ↗</button>`;
    box.onclick = e => { const b = e.target.closest('[data-num]'); if (b) { document.getElementById('f-homologacao').value = b.dataset.num; Cad.sujo = true; this.anatel(); } };
  },

  limitesSites() {
    const s = Cad.cat.sites, sel = Cad.p.sites.map(k => s[k]).filter(Boolean);
    return {fotos: Math.min(...sel.map(x => x.fotos_max)), titulo: Math.min(...sel.map(x => x.titulo_max)), tituloMin: Math.max(...sel.map(x => x.titulo_min)),
      descMin: Math.max(...sel.map(x => x.desc_min)), descMax: Math.min(...sel.map(x => x.desc_max)), sel};
  },

  contadores() {
    const L = this.limitesSites();
    const t = document.getElementById('f-titulo').value.length, d = document.getElementById('f-descricao').value.length;
    document.getElementById('dica-titulo').innerHTML = `${t}/${L.titulo} letras` + (t > L.titulo ? ' <b style="color:var(--pe)">longo demais para ' + L.sel.filter(x => t > x.titulo_max).map(x => x.nome).join(', ') + '</b>' : t && t < L.tituloMin ? ` · mínimo ${L.tituloMin}` : '');
    document.getElementById('dica-desc').innerHTML = `${d} letras` + (d < L.descMin ? ` · mínimo ${L.descMin} (${L.sel.filter(x => d < x.desc_min).map(x => x.nome).join(', ')})` : '') + (d > L.descMax ? ' · longa demais' : '');
    const nf = Cad.p.fotos.length;
    document.getElementById('limites').innerHTML = L.sel.map(x => `<span class="et ${nf > x.fotos_max ? 'pe' : nf ? 'ok' : 'al'}" title="${VA.esc(x.formato_foto)}">${x.nome}: ${nf}/${x.fotos_max} fotos${x.video ? ' + 1 vídeo' : ''}</span>`).join('')
      + (Cad.p.video ? ' <span class="et ok">vídeo ✓</span>' : '') + (Cad.p.gif ? ' <span class="et ok">GIF ✓</span>' : '');
  },

  lucro() {
    const preco = VA.num(document.getElementById('f-preco').value), custo = VA.num(document.getElementById('f-custo').value), promo = VA.num(document.getElementById('f-preco_promo').value);
    const venda = promo || preco;
    const linhas = this.limitesSites().sel.map(s => {
      const taxa = venda * s.comissao_pct / 100 + s.taxa_fixa, l = venda - taxa - custo;
      return `<div class="lucro-caixa ${l < 0 ? 'ruim' : ''}" style="margin-bottom:6px"><b>${s.nome}:</b> se vender por ${VA.rs(venda)}, você ganha <b>${VA.rs(l)}</b>
        <br><span class="peq">taxa ~${VA.rs(taxa)} (${s.comissao_pct}% + ${VA.rs(s.taxa_fixa)}) · margem ${venda ? Math.round(100 * l / venda) : 0}%${s.conferir ? ' · confira as taxas em Ajustes' : ''}</span></div>`;
    });
    const est = +document.getElementById('f-estoque').value || 0;
    document.getElementById('lucro').innerHTML = venda ? linhas.join('') + `<div class="peq">Valor do estoque à venda: ${VA.rs(venda * est)}</div>` : '<span class="peq">Preencha preço e custo para ver quanto você ganha.</span>';
  },

  async precoMargem() {
    const custo = VA.num(document.getElementById('f-custo').value);
    if (!custo) return VA.pulsar('#f-custo');
    const m = await VA.pedirTexto('Qual margem você quer (%)?', '30');
    if (m === null) return;
    const s = Cad.cat.sites.shopee, pct = s.comissao_pct / 100, mm = VA.num(m) / 100;
    if (1 - pct - mm <= 0.05) return VA.toast('Margem alta demais com essas taxas.', 'erro');
    const preco = (custo + s.taxa_fixa) / (1 - pct - mm);
    document.getElementById('f-preco').value = preco.toFixed(2).replace('.', ',');
    this.lucro(); Cad.sujo = true;
    VA.toast(`Para ${m}% de margem na Shopee: ${VA.rs(preco)}`, 'ok');
  },

  // ------------------------------------------------------------------ fotos
  fotos() {
    const p = Cad.p, box = document.getElementById('fotos');
    const max = this.limitesSites().fotos;
    box.innerHTML = p.fotos.map((f, i) => `<div class="foto-caixa" draggable="true" data-i="${i}" title="Arraste para mudar a ordem">
        <img src="${VA.foto(f)}" alt="">${i === 0 ? '<span class="tag">CAPA</span>' : ''}
        <div class="acoes">${i ? `<button data-f="capa" title="Usar como capa">★</button>` : ''}<button data-f="recortar" title="Recortar quadrado">✂</button>
          <button data-f="regua" title="Pôr régua com medida">📏</button><button data-f="tirar" title="Tirar esta foto">✕</button></div></div>`).join('')
      + (p.video ? `<div class="foto-caixa"><video src="${VA.foto(p.video)}" muted loop autoplay></video><span class="tag">VÍDEO</span><div class="acoes"><button data-f="tirar-video" title="Tirar o vídeo">✕</button></div></div>` : '')
      + (p.gif ? `<div class="foto-caixa"><img src="${VA.foto(p.gif)}"><span class="tag">GIF</span><div class="acoes"><button data-f="tirar-gif" title="Tirar o GIF">✕</button></div></div>` : '')
      + (p.fotos.length < max || !p.video ? `<button class="foto-add" id="foto-add" title="Clique para escolher fotos ou vídeos (ou arraste os arquivos para cá)">＋<br>Adicionar fotos<br>ou vídeo<br><span class="peq">${p.fotos.length}/${max}</span></button>` : '');
    const add = document.getElementById('foto-add');
    if (add) add.onclick = async () => { const arqs = await VA.escolherArquivo('image/*,video/*', true); this.subir(arqs); };
    box.onclick = e => {
      const b = e.target.closest('[data-f]'); if (!b) return;
      const c = b.closest('[data-i]'), i = c ? +c.dataset.i : -1;
      if (b.dataset.f === 'capa') { p.fotos.unshift(p.fotos.splice(i, 1)[0]); }
      if (b.dataset.f === 'tirar') p.fotos.splice(i, 1);
      if (b.dataset.f === 'tirar-video') p.video = '';
      if (b.dataset.f === 'tirar-gif') p.gif = '';
      if (b.dataset.f === 'recortar') return this.recortar(i);
      if (b.dataset.f === 'regua') return this.regua(i);
      Cad.sujo = true; this.fotos();
    };
    let arrastado = null;
    box.querySelectorAll('[draggable]').forEach(c => {
      c.addEventListener('dragstart', () => { arrastado = +c.dataset.i; });
      c.addEventListener('dragover', e => e.preventDefault());
      c.addEventListener('drop', e => { e.preventDefault(); e.stopPropagation(); const alvo = +c.dataset.i; if (arrastado == null || alvo === arrastado) return; p.fotos.splice(alvo, 0, p.fotos.splice(arrastado, 1)[0]); arrastado = null; Cad.sujo = true; this.fotos(); });
    });
    const zona = document.getElementById('zona-fotos');
    zona.ondragover = e => e.preventDefault();
    zona.ondrop = e => { e.preventDefault(); if (e.dataTransfer.files.length) this.subir([...e.dataTransfer.files]); };
    this.contadores();
    document.getElementById('bt-video').hidden = !!p.video && !!p.gif;
  },

  async reduzir(arq) {
    // fotos grandes do celular viram JPEG de até 1600 px (rápido e aceito em todos os sites)
    const url = await VA.lerArquivo(arq);
    const img = await new Promise((ok, f) => { const i = new Image(); i.onload = () => ok(i); i.onerror = f; i.src = url; });
    const esc = Math.min(1, 1600 / Math.max(img.width, img.height));
    const c = document.createElement('canvas'); c.width = Math.round(img.width * esc); c.height = Math.round(img.height * esc);
    const g = c.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, c.width, c.height); g.drawImage(img, 0, 0, c.width, c.height);
    return c.toDataURL('image/jpeg', 0.9);
  },

  async subir(arqs) {
    const p = Cad.p, max = this.limitesSites().fotos;
    for (const a of arqs) {
      try {
        if (a.type.startsWith('video/')) {
          if (a.size > 60e6) { VA.toast('Vídeo grande demais (máx. 60 MB).', 'erro'); continue; }
          VA.toast('Enviando o vídeo (vira mp4 se precisar)…');
          const r = await VA.api('arquivo', {ref: Cad.ref, nome: a.name, data_url: await VA.lerArquivo(a)});
          p.video = r.rel;
        } else if (a.type.startsWith('image/')) {
          if (p.fotos.length >= max) { VA.toast(`Limite de ${max} fotos para os sites escolhidos.`, 'erro'); break; }
          const r = await VA.api('arquivo', {ref: Cad.ref, nome: a.name, data_url: await this.reduzir(a)});
          p.fotos.push(r.rel);
        }
        Cad.sujo = true; this.fotos();
      } catch (e) { VA.erro(e); }
    }
    if (Cad.p.fotos.length && !Cad.p.video) VA.toast('Dica: sem vídeo? Clique em "Criar mini vídeo / GIF".');
    if (Cad.guiaLigado && Cad.p.fotos.length) Cad.guiaIr(+1);
  },

  carregarImg: src => new Promise((ok, f) => { const i = new Image(); i.onload = () => ok(i); i.onerror = f; i.src = src; }),

  // recorte quadrado: arrastar a imagem e dar zoom (como na Shopee); sai 1000×1000 com fundo branco
  async recortar(i) {
    const img = await this.carregarImg(VA.foto(Cad.p.fotos[i]));
    const m = VA.modal(`<h3>✂ Recortar a foto (quadrada)</h3><p class="peq">Arraste a foto para enquadrar; use o controle para aproximar.</p>
      <canvas class="editor" id="rc" width="520" height="520"></canvas>
      <label class="campo">Zoom<input type="range" id="rc-zoom" min="0.5" max="4" step="0.01" value="1"></label>
      <div class="linha fim"><button class="b" data-fechar>Cancelar</button><button class="b" id="rc-cheio" title="Encaixa a foto inteira com fundo branco">Foto inteira</button><button class="b pri" id="rc-ok">Usar recorte</button></div>`);
    const cv = m.querySelector('#rc'), g = cv.getContext('2d'), S = cv.width;
    const base = Math.max(S / img.width, S / img.height);
    let z = 1, ox = 0, oy = 0;
    const desenhar = (alvo = g, T = S) => {
      const k = T / S, esc = base * z * k, w = img.width * esc, h = img.height * esc;
      alvo.fillStyle = '#fff'; alvo.fillRect(0, 0, T, T);
      alvo.drawImage(img, (T - w) / 2 + ox * k, (T - h) / 2 + oy * k, w, h);
    };
    desenhar();
    let arr = null;
    cv.onpointerdown = e => { arr = {x: e.clientX - ox, y: e.clientY - oy}; cv.setPointerCapture(e.pointerId); };
    cv.onpointermove = e => { if (arr) { ox = e.clientX - arr.x; oy = e.clientY - arr.y; desenhar(); } };
    cv.onpointerup = () => { arr = null; };
    m.querySelector('#rc-zoom').oninput = e => { z = +e.target.value; desenhar(); };
    m.querySelector('#rc-cheio').onclick = () => { z = Math.min(S / img.width, S / img.height) / base; ox = oy = 0; m.querySelector('#rc-zoom').value = z; desenhar(); };
    m.querySelector('#rc-ok').onclick = async () => {
      const c = document.createElement('canvas'); c.width = c.height = 1000; desenhar(c.getContext('2d'), 1000);
      try { const r = await VA.api('arquivo', {ref: Cad.ref, nome: 'recorte', data_url: c.toDataURL('image/jpeg', 0.92)}); Cad.p.fotos[i] = r.rel; Cad.sujo = true; m.fechar(); this.fotos(); }
      catch (e) { VA.erro(e); }
    };
  },

  // régua: o VA põe uma régua ao lado do produto; o doug arrasta as pontas para acertar e escreve a medida
  async regua(i) {
    const p = Cad.p;
    if (!p.fotos.length) { VA.toast('Primeiro acrescente uma foto.'); return VA.pulsar('#zona-fotos'); }
    if (i == null || i < 0) i = 0;
    const img = await this.carregarImg(VA.foto(p.fotos[i]));
    const medida = document.getElementById('f-medidas_produto').value || '';
    const m = VA.modal(`<h3>📏 Foto com a medida real</h3><p class="peq">Arraste as bolinhas até as pontas do produto (ou clique e arraste para traçar de novo). Escreva a medida e gere a foto.</p>
      <canvas class="editor" id="rg"></canvas>
      <div class="grade g3"><label class="campo">Medida<input id="rg-txt" value="${VA.esc(medida.split(/[×x]/)[0].trim() || '')}" placeholder="Ex.: 12 cm"></label>
        <label class="campo">Cor<select id="rg-cor"><option value="#1b1b1b">preta</option><option value="#ffffff">branca</option><option value="#d9480f">laranja</option></select></label>
        <label class="campo">Lado do texto<select id="rg-lado"><option value="1">em cima/direita</option><option value="-1">embaixo/esquerda</option></select></label></div>
      <div class="linha fim" style="margin-top:8px"><button class="b" data-fechar>Cancelar</button><button class="b pri" id="rg-ok">Gerar foto com medida</button></div>`, {largo: true});
    const cv = m.querySelector('#rg');
    const esc = Math.min(1, 900 / Math.max(img.width, img.height));
    cv.width = Math.round(img.width * esc); cv.height = Math.round(img.height * esc);
    const g = cv.getContext('2d');
    let a = {x: cv.width * 0.18, y: cv.height * 0.9}, b = {x: cv.width * 0.82, y: cv.height * 0.9};
    const desenhaRegua = (ctx, A, B, k) => {
      const cor = m.querySelector('#rg-cor').value, lado = +m.querySelector('#rg-lado').value, txt = m.querySelector('#rg-txt').value;
      const dx = B.x - A.x, dy = B.y - A.y, L = Math.hypot(dx, dy) || 1, nx = -dy / L * lado, ny = dx / L * lado;
      ctx.save(); ctx.strokeStyle = cor; ctx.fillStyle = cor; ctx.lineWidth = 3 * k; ctx.lineCap = 'round';
      ctx.beginPath(); ctx.moveTo(A.x, A.y); ctx.lineTo(B.x, B.y); ctx.stroke();
      const n = 10;
      for (let j = 0; j <= n; j++) {
        const t = j / n, x = A.x + dx * t, y = A.y + dy * t, h = (j === 0 || j === n ? 16 : j === n / 2 ? 11 : 7) * k;
        ctx.beginPath(); ctx.moveTo(x - nx * h, y - ny * h); ctx.lineTo(x + nx * h, y + ny * h); ctx.stroke();
      }
      if (txt) {
        ctx.font = `600 ${Math.round(26 * k)}px Segoe UI, sans-serif`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        const mx = (A.x + B.x) / 2 - nx * 30 * k, my = (A.y + B.y) / 2 - ny * 30 * k, w = ctx.measureText(txt).width + 16 * k;
        ctx.fillStyle = cor === '#ffffff' ? 'rgba(0,0,0,.55)' : 'rgba(255,255,255,.85)'; ctx.fillRect(mx - w / 2, my - 18 * k, w, 36 * k);
        ctx.fillStyle = cor === '#ffffff' ? '#fff' : cor; ctx.fillText(txt, mx, my);
      }
      ctx.restore();
    };
    const desenhar = () => {
      g.drawImage(img, 0, 0, cv.width, cv.height); desenhaRegua(g, a, b, 1);
      [a, b].forEach(q => { g.beginPath(); g.arc(q.x, q.y, 9, 0, 7); g.fillStyle = 'rgba(226,184,74,.9)'; g.fill(); });
    };
    desenhar();
    m.querySelectorAll('input,select').forEach(x => x.addEventListener('input', desenhar));
    let pega = null;
    const pos = e => { const r = cv.getBoundingClientRect(); return {x: (e.clientX - r.left) * cv.width / r.width, y: (e.clientY - r.top) * cv.height / r.height}; };
    cv.onpointerdown = e => {
      const q = pos(e); cv.setPointerCapture(e.pointerId);
      pega = Math.hypot(q.x - a.x, q.y - a.y) < 18 ? 'a' : Math.hypot(q.x - b.x, q.y - b.y) < 18 ? 'b' : 'novo';
      if (pega === 'novo') { a = q; b = {...q}; pega = 'b'; }
    };
    cv.onpointermove = e => { if (!pega) return; const q = pos(e); if (pega === 'a') a = q; else b = q; desenhar(); };
    cv.onpointerup = () => { pega = null; };
    m.querySelector('#rg-ok').onclick = async () => {
      if (!m.querySelector('#rg-txt').value.trim()) return VA.pulsar(m.querySelector('#rg-txt'));
      if (p.fotos.length >= this.limitesSites().fotos) return VA.toast('Limite de fotos atingido: tire uma antes.', 'erro');
      const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
      const ctx = c.getContext('2d'), k = 1 / esc; ctx.drawImage(img, 0, 0);
      desenhaRegua(ctx, {x: a.x * k, y: a.y * k}, {x: b.x * k, y: b.y * k}, k);
      try {
        const r = await VA.api('arquivo', {ref: Cad.ref, nome: 'medida', data_url: c.toDataURL('image/jpeg', 0.92)});
        p.fotos.push(r.rel); Cad.sujo = true; m.fechar(); this.fotos(); VA.toast('Foto com a medida acrescentada.', 'ok');
      } catch (e) { VA.erro(e); }
    };
  },

  async miniVideo() {
    const p = Cad.p;
    if (!p.fotos.length) { VA.toast('Acrescente fotos primeiro: o vídeo passa por elas.'); return VA.pulsar('#zona-fotos'); }
    const b = document.getElementById('bt-video'); b.disabled = true; b.textContent = 'criando o vídeo…';
    try {
      const r = await VA.api('mini_video', {ref: Cad.ref, fotos: p.fotos});
      p.video = p.video || r.video; p.gif = r.gif || p.gif; Cad.sujo = true;
      VA.toast(`Mini vídeo de ${r.segundos} s e GIF prontos.`, 'ok'); this.fotos();
    } catch (e) { VA.erro(e); }
    b.disabled = false; b.textContent = '🎞 Criar mini vídeo / GIF';
  },

  // ------------------------------------------------------------------ salvar
  coletar() {
    const $ = s => document.getElementById(s), p = Cad.p;
    const at = {...(p.atributos || {})};
    document.querySelectorAll('[data-x]').forEach(x => { at[x.dataset.x] = x.value; });
    at.medidas_produto = $('f-medidas_produto').value;
    const links = {...(p.links_anuncio || {}), shopee: $('f-link_shopee').value.trim(), shopee_item_id: $('f-shopee_item').value.trim()};
    return {titulo: $('f-titulo').value.trim(), tipo: $('f-tipo').value, categoria: $('f-categoria').value.trim(), descricao: $('f-descricao').value,
      marca: $('f-sem-marca').checked ? '' : $('f-marca').value.trim(), sem_marca: $('f-sem-marca').checked ? 1 : 0, modelo: $('f-modelo').value.trim(),
      homologacao: $('f-homologacao').value.trim(), preco: VA.num($('f-preco').value), custo: VA.num($('f-custo').value), preco_promo: VA.num($('f-preco_promo').value),
      estoque: +$('f-estoque').value || 0, estoque_min: +$('f-estoque_min').value || 0, peso_g: +$('f-peso_g').value || 0, comp_cm: +$('f-comp_cm').value || 0,
      larg_cm: +$('f-larg_cm').value || 0, alt_cm: +$('f-alt_cm').value || 0, origem: $('f-origem').value, sku: $('f-sku').value.trim(), link_compra: $('f-link_compra').value.trim(),
      atributos: at, fotos: p.fotos, video: p.video, gif: p.gif, sites: p.sites, links_anuncio: links};
  },

  faltando(d) {
    const L = this.limitesSites(), falta = [];
    const nomes = {titulo: ['#f-titulo', 'nome do produto'], categoria: ['#f-categoria', 'categoria'], preco: ['#f-preco', 'preço'], estoque: ['#f-estoque', 'estoque'],
      peso_g: ['#f-peso_g', 'peso'], descricao: ['#f-descricao', 'descrição'], marca: ['#f-marca', 'marca'], modelo: ['#f-modelo', 'modelo'], fotos: ['#zona-fotos', 'pelo menos 1 foto']};
    const req = new Set(L.sel.flatMap(s => s.obrigatorios));
    for (const k of req) {
      if (k === 'marca' && d.sem_marca) continue;
      const v = k === 'fotos' ? d.fotos.length : d[k];
      if (!v) falta.push(nomes[k]);
    }
    if (d.titulo.length > L.titulo) falta.push(['#f-titulo', `título com no máximo ${L.titulo} letras`]);
    if (d.descricao.length < L.descMin) falta.push(['#f-descricao', `descrição com pelo menos ${L.descMin} letras`]);
    document.querySelectorAll('#extras [data-obrig] [data-x]').forEach(x => { if (!x.value) falta.push(['[data-x="' + x.dataset.x + '"]', x.closest('label').querySelector('span').textContent]); });
    return falta;
  },

  async salvar(status) {
    const d = this.coletar();
    if (!d.titulo) return VA.pulsar('#f-titulo');
    if (status === 'ativo') {
      const falta = this.faltando(d);
      document.getElementById('falta').innerHTML = falta.length ? '⚠ Falta para os sites escolhidos: ' + falta.map(f => f[1]).join(', ') : '';
      if (falta.length) {
        // Falta de comprimento de descrição não autoriza inventar fatos ou vender.
        // CAIN usa exclusivamente campos de catálogo e nunca salva nem envia.
        const L=this.limitesSites();
        if(d.descricao.length<L.descMin && Number.isFinite(L.descMin) && Number.isFinite(L.descMax)) {
          try {
            const attrs={};for(const k of ['cor','material','medidas_produto','capacidade']) if(typeof d.atributos[k]==='string' && d.atributos[k].trim())attrs[k]=d.atributos[k];
            const fatos={titulo:d.titulo,descricao:d.descricao,categoria:d.categoria,marca:d.marca,modelo:d.modelo,sem_marca:d.sem_marca,atributos:attrs};
            const snapshot=JSON.stringify(fatos);
            const r=await VA.api('cain_ficha',{fatos,minimo:L.descMin,maximo:L.descMax});
            const prop=r.alternativas?.[0];
            if(prop) {
              const current=this.coletar(), curattrs={};
              for(const k of ['cor','material','medidas_produto','capacidade']) if(typeof current.atributos[k]==='string'&&current.atributos[k].trim())curattrs[k]=current.atributos[k];
              const now={titulo:current.titulo,descricao:current.descricao,categoria:current.categoria,marca:current.marca,modelo:current.modelo,sem_marca:current.sem_marca,atributos:curattrs};
              if(JSON.stringify(now)!==snapshot){VA.toast('O cadastro mudou. Revise antes de tentar novamente.');return;}
              if(await VA.confirmar('CAIN R24 — proposta factual de rascunho (nenhum produto salvo):\n'+prop.descricao,'Aplicar somente ao formulário')){
                const after=this.coletar(), al=this.limitesSites(), aattrs={};
                for(const k of ['cor','material','medidas_produto','capacidade']) if(typeof after.atributos[k]==='string'&&after.atributos[k].trim())aattrs[k]=after.atributos[k];
                const afinal={titulo:after.titulo,descricao:after.descricao,categoria:after.categoria,marca:after.marca,modelo:after.modelo,sem_marca:after.sem_marca,atributos:aattrs};
                if(JSON.stringify(afinal)!==snapshot||al.descMin!==L.descMin||al.descMax!==L.descMax){VA.toast('Cadastro mudou. Consulte novamente.');return;}
                document.getElementById('f-descricao').value=prop.descricao;Cad.sujo=true;this.contadores();
                try{await VA.api('cain_ficha_feedback',{receipt:prop.receipt,aceitou:true});}catch(e){VA.toast('Proposta aplicada; memória CAIN indisponível.');}
                VA.toast('Rascunho aplicado. Revise e salve manualmente.','ok');return;
              }
            }
          } catch(e) { /* baseline de rascunho preservado se CAIN falhar */ }
        }
        const el = document.querySelector(falta[0][0]); VA.pulsar(el); el && el.focus && el.focus();
        if (!await VA.confirmar(`Falta: ${falta.map(f => f[1]).join(', ')}. Salvar como rascunho por enquanto?`, 'Salvar como rascunho')) return;
        status = 'rascunho';
      }
    }
    d.status = status;
    try {
      const r = await VA.api('produto_salvar', {id: Cad.p.id, produto: d, ref_fotos: Cad.p.id ? null : Cad.ref});
      Cad.sujo = false;
      VA.toast(status === 'ativo' ? 'Produto salvo e à venda.' : 'Salvo como rascunho.', 'ok');
      if (r.anatel && r.anatel.veredito === 'sem_registro') VA.toast('⚠ Anatel: ' + r.anatel.texto, 'erro');
      VA.ir('estoque', 'prod-' + r.id);
    } catch (e) { VA.erro(e); }
  }
};

// ------------------------------------------------------------------ guia que pulsa campo por campo e põe o cursor
Cad.passos = () => {
  const L = VA.telas.cadastro.limitesSites();
  const req = new Set(L.sel.flatMap(s => s.obrigatorios));
  const ordem = ['fotos', 'titulo', 'tipo', 'categoria', 'descricao', 'marca', 'modelo', 'preco', 'custo', 'estoque', 'peso_g', 'comp_cm', 'larg_cm', 'alt_cm'];
  const extras = [...document.querySelectorAll('#extras [data-obrig]')].map(x => x.dataset.guia);
  const lista = ordem.filter(k => ['fotos', 'titulo', 'tipo', 'categoria', 'descricao', 'preco', 'custo', 'estoque', 'peso_g', 'comp_cm', 'larg_cm', 'alt_cm'].includes(k) || req.has(k));
  lista.splice(lista.indexOf('descricao') + 1, 0, ...extras);
  return lista.map(k => document.querySelector(`[data-guia="${k}"]`)).filter(Boolean);
};
Cad.preenchido = box => {
  if (!box) return true;
  if (box.dataset.guia === 'fotos') return Cad.p.fotos.length > 0;
  const i = box.querySelector('input:not([type=checkbox]),select,textarea');
  if (box.dataset.guia === 'marca' && document.getElementById('f-sem-marca').checked) return true;
  if (box.dataset.guia === 'tipo') return true;
  return i && String(i.value).trim() !== '' && String(i.value) !== '0';
};
Cad.guiaLimpar = () => { document.querySelectorAll('.guia-ativo').forEach(x => x.classList.remove('guia-ativo')); const t = document.getElementById('guia-txt'); if (t) t.textContent = 'Guia desligado'; };
Cad.guiaMostrar = () => {
  const ps = Cad.passos();
  Cad.guiaLimpar();
  if (!Cad.guiaLigado || !ps.length) return;
  Cad.guiaI = Math.max(0, Math.min(Cad.guiaI, ps.length - 1));
  const box = ps[Cad.guiaI];
  box.classList.add('guia-ativo');
  box.scrollIntoView({behavior: 'smooth', block: 'center'});
  const rot = box.dataset.guia === 'fotos' ? 'Fotos: clique no quadrado para acrescentar fotos e vídeo' : (box.querySelector('span') || box).textContent.replace(' *', '');
  document.getElementById('guia-txt').innerHTML = `<b>Passo ${Cad.guiaI + 1} de ${ps.length}:</b> ${VA.esc(rot)} ${Cad.preenchido(box) ? '<span class="et ok">ok</span>' : ''}`;
  const campo = box.dataset.guia === 'fotos' ? document.getElementById('foto-add') : box.querySelector('input:not([type=checkbox]):not([disabled]),select,textarea');
  campo && setTimeout(() => campo.focus({preventScroll: true}), 300);
};
Cad.guiaIr = passo => {
  const ps = Cad.passos();
  let i = Cad.guiaI + passo;
  if (passo > 0) while (i < ps.length && Cad.preenchido(ps[i])) i++;      // pula o que já está preenchido
  if (i >= ps.length) { Cad.guiaLimpar(); document.getElementById('guia-txt').innerHTML = '✅ Tudo o que os sites pedem está preenchido. Confira o lucro e clique em <b>Salvar e colocar à venda</b>.'; VA.pulsar('#bt-salvar'); return; }
  Cad.guiaI = Math.max(0, i); Cad.guiaMostrar();
};
Cad.guiaReiniciar = () => {
  if (!Cad.guiaLigado) { Cad.guiaLimpar(); return; }
  const ps = Cad.passos(); const i = ps.findIndex(b => !Cad.preenchido(b));
  Cad.guiaI = i < 0 ? 0 : i;
  if (i < 0) { Cad.guiaI = ps.length; Cad.guiaIr(0); return; }
  Cad.guiaMostrar();
};
