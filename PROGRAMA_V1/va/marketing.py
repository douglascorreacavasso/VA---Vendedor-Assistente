# -*- coding: utf-8 -*-
"""Marketing do VA: gera roteiro, legenda, hashtags, chamada e sugestão de imagem para cada rede e tática,
SÓ com os dados reais do produto (não inventa característica). O doug edita; o texto editado vira modelo
para a próxima vez (aprende o jeito dele). Sem modelo de IA de fora (regra do doug: o programa aprende sozinho).
Escrito pelo Claude em 02/12/2026."""
import random
import re

from .catalogo import norm

REDES = {
    'instagram_reels': 'Instagram Reels', 'tiktok': 'TikTok', 'facebook': 'Facebook (post/Reels)', 'whatsapp_status': 'Status do WhatsApp',
    'kwai': 'Kwai', 'youtube_shorts': 'YouTube Shorts', 'shopee_video': 'Shopee Vídeo / Live',
}

TATICAS = {
    'compra_aqui': {'nome': 'Vídeo curto "olha isso… compra aqui"', 'desc': 'Mostra o produto funcionando em 3–5 s e termina com "compra aqui" e o link direto do produto.',
                    'roteiro': ['0–2 s: o produto já em ação (sem introdução).', '2–6 s: o detalhe que surpreende ({destaque}).',
                                '6–9 s: preço na tela: {preco}.', 'Final: "Compra aqui 👇" + link do produto na legenda/comentário fixado.']},
    'problema_solucao': {'nome': 'Problema → solução', 'desc': 'Mostra a dor do cliente e o produto resolvendo.',
                         'roteiro': ['Cena 1: o problema do dia a dia que o {produto} resolve.', 'Cena 2: o {produto} resolvendo ({destaque}).',
                                     'Cena 3: resultado + preço {preco}.', 'Chamada: "Link do produto aqui embaixo".']},
    'unboxing': {'nome': 'Abrindo a caixa (unboxing)', 'desc': 'Mostra o que vem na caixa e passa confiança.',
                 'roteiro': ['Mãos abrindo a embalagem (som ambiente).', 'Mostrar cada item: {itens}.', 'Primeiro uso rápido.',
                             'Texto final: "{preco} · link na bio/legenda".']},
    'antes_depois': {'nome': 'Antes e depois', 'desc': 'Corte seco entre o antes e o depois.',
                     'roteiro': ['Antes: situação sem o {produto}.', 'Corte seco.', 'Depois: com o {produto} ({destaque}).', 'Preço e link.']},
    'prova_social': {'nome': 'Prova social (o pessoal está comprando)', 'desc': 'Usa número de vendas/avaliações reais da loja.',
                     'roteiro': ['Texto na tela: "{vendidos} pessoas já levaram".', 'Mostrar o produto em uso.', 'Avaliação real de cliente (print, sem dados pessoais).',
                                 'Chamada com link.']},
    'oferta_relampago': {'nome': 'Oferta relâmpago', 'desc': 'Preço com prazo curto (use só se for verdade).',
                         'roteiro': ['Texto grande: "Só hoje".', 'Produto girando/ em uso.', 'De {preco_de} por {preco}.', 'Link + "acaba à meia-noite".']},
    'comparacao': {'nome': 'Comparação de tamanho/medida', 'desc': 'Usa a régua/medida real do produto para não ter dúvida.',
                   'roteiro': ['Produto ao lado de objeto conhecido (moeda, celular).', 'Mostrar a régua: {medidas}.', 'Destaque: {destaque}.', 'Link.']},
}

HASH_BASE = ['#achadinhos', '#achadinhosshopee', '#shopee', '#promoção', '#comprinhas', '#novidade']


def _dados(prod, link):
    at = prod.get('atributos') or {}
    destaque = (at.get('destaque') or at.get('conexao') or at.get('bateria') or at.get('material') or '').strip()
    if not destaque:
        fr = [f.strip() for f in re.split(r'[.\n]', prod.get('descricao') or '') if 12 < len(f.strip()) < 110]
        destaque = fr[0] if fr else 'o principal diferencial'
    medidas = at.get('medidas_produto') or (f"{prod.get('comp_cm') or 0:g}×{prod.get('larg_cm') or 0:g}×{prod.get('alt_cm') or 0:g} cm"
                                            if prod.get('comp_cm') else 'medida real do produto')
    preco = prod.get('preco_promo') or prod.get('preco') or 0
    return {'produto': prod.get('titulo', '')[:60], 'preco': f'R$ {preco:.2f}'.replace('.', ','),
            'preco_de': f"R$ {prod.get('preco') or 0:.2f}".replace('.', ','), 'destaque': destaque, 'itens': at.get('itens_caixa') or 'o que vem na caixa',
            'medidas': medidas, 'vendidos': prod.get('vendidos') or 'Muitas', 'link': link or '[link do produto]'}


def _hashtags(prod):
    ws = [w for w in re.findall(r'[a-z0-9]+', norm(prod.get('titulo', ''))) if len(w) > 3][:4]
    return ' '.join(HASH_BASE[:4] + ['#' + w for w in ws])


def gerar(banco, prod, rede, tatica, link=''):
    t = TATICAS.get(tatica) or TATICAS['compra_aqui']
    d = _dados(prod, link or (prod.get('links_anuncio') or {}).get('shopee', ''))
    roteiro = '\n'.join(f'{i + 1}. ' + linha.format(**d) for i, linha in enumerate(t['roteiro']))
    modelos = [m for m in (banco.cfg('mkt_modelos', []) or []) if m.get('tatica') == tatica]
    if modelos:                                   # o jeito do doug (aprendido das edições dele)
        m = max(modelos, key=lambda x: x.get('usos', 0) + random.random())
        legenda = m['legenda']
        for k, v in d.items():
            legenda = legenda.replace('{' + k + '}', str(v))
        origem = 'modelo aprendido das suas edições'
    else:
        aberturas = {'compra_aqui': 'Olha isso 👀', 'problema_solucao': 'Cansou disso? 😩', 'unboxing': 'Chegou! 📦',
                     'antes_depois': 'Antes x depois ✨', 'prova_social': 'Todo mundo está levando 🔥', 'oferta_relampago': '⚡ SÓ HOJE',
                     'comparacao': 'Tamanho real 📏'}
        legenda = (f"{aberturas.get(tatica, 'Olha isso')} {d['produto']}\n✅ {d['destaque']}\n💰 {d['preco']}"
                   + (f"\n📏 {d['medidas']}" if tatica == 'comparacao' else '') + f"\n👉 Compra aqui: {d['link']}")
        origem = 'modelo padrão'
    img = (f"Foto quadrada do {d['produto']} em fundo claro liso, produto ocupando 70% da imagem, etiqueta de preço "
           f"{d['preco']} no canto inferior direito, faixa com \"{d['destaque'][:40]}\"" + (' e régua com a medida real ao lado' if tatica == 'comparacao' else '')
           + f". Formato: {'9:16 vertical' if rede in ('instagram_reels', 'tiktok', 'kwai', 'youtube_shorts', 'whatsapp_status', 'shopee_video') else '1:1'}.")
    return {'produto_id': prod['id'], 'rede': rede, 'tatica': tatica, 'titulo': f"{t['nome']} · {REDES.get(rede, rede)}",
            'roteiro': roteiro, 'legenda': legenda, 'hashtags': _hashtags(prod), 'sugestao_imagem': img, 'link': d['link'],
            'origem': origem}


def aprender_edicao(banco, peca, prod):
    """guarda a legenda editada como modelo: troca nome/preço/link do produto por marcadores para reutilizar."""
    d = _dados(prod, peca.get('link', ''))
    leg = peca.get('legenda', '')
    for k in ('link', 'preco_de', 'preco', 'produto', 'destaque', 'medidas'):
        v = str(d[k])
        if v and len(v) > 3 and v in leg:
            leg = leg.replace(v, '{' + k + '}')
    modelos = banco.cfg('mkt_modelos', []) or []
    ja = next((m for m in modelos if m['legenda'] == leg), None)
    if ja:
        ja['usos'] = ja.get('usos', 0) + 1
    else:
        modelos.append({'tatica': peca.get('tatica'), 'legenda': leg, 'usos': 1})
    banco.cfg_gravar('mkt_modelos', modelos[-60:])
    return len(modelos)
