# -*- coding: utf-8 -*-
"""Atendente do VA: responde perguntas de clientes usando SÓ os dados publicados do produto
(título, descrição, atributos, medidas, estoque) e as respostas que o doug já aprovou.
Quando não acha o dado, NÃO inventa: marca a pergunta para o doug e pode pesquisar online,
mas o que vier da internet fica pendente até o doug aprovar (pode ser um produto parecido e não o mesmo).
Escrito pelo Claude em 02/12/2026."""
import re

from .catalogo import norm

# intenção -> (palavras da pergunta, campos do produto que respondem)
INTENCOES = [
    ('voltagem', ['voltagem', 'volts', '110', '220', 'bivolt', 'tensao'], ['voltagem']),
    ('bateria', ['bateria', 'carga dura', 'dura quanto', 'autonomia', 'mah', 'horas de uso'], ['bateria']),
    ('garantia', ['garantia', 'defeito', 'troca'], ['garantia']),
    ('cor', ['cor', 'cores', 'preto', 'branco', 'azul', 'rosa', 'vermelho', 'verde'], ['cor']),
    ('tamanho', ['tamanho', 'veste', 'numeracao', 'numero', 'serve em mim', 'tabela de medida'], ['tamanho', 'numeracao']),
    ('medidas', ['medida', 'medidas', 'dimens', 'comprimento', 'largura', 'altura', 'cm', 'tamanho da caixa', 'grande', 'pequeno'], ['_medidas']),
    ('peso', ['peso', 'pesa', 'gramas', 'kg'], ['_peso']),
    ('compatibilidade', ['serve no', 'serve para', 'compativel', 'funciona no', 'funciona com', 'iphone', 'samsung', 'xiaomi', 'motorola'], ['compatibilidade']),
    ('conexao', ['bluetooth', 'wifi', 'wi-fi', 'sem fio', 'cabo', 'conecta', 'pareia', 'emparelha'], ['conexao']),
    ('material', ['material', 'feito de', 'tecido', 'plastico', 'metal', 'aco', 'silicone', 'couro'], ['material']),
    ('itens', ['vem com', 'acompanha', 'na caixa', 'inclui', 'incluso', 'vem o', 'vem a'], ['itens_caixa']),
    ('estoque', ['tem disponivel', 'tem estoque', 'ainda tem', 'pronta entrega', 'disponivel', 'acabou'], ['_estoque']),
    ('original', ['original', 'e original', 'replica', 'paralelo', 'marca'], ['_marca']),
    ('envio', ['prazo', 'envia', 'enviado', 'chega', 'entrega', 'postado', 'quando sai', 'frete'], ['_envio']),
    ('homologacao', ['anatel', 'homologado', 'homologacao', 'certificado'], ['_homologacao']),
    ('agua', ['agua', 'prova d', 'resistente a agua', 'ipx', 'ip67', 'ip68', 'molhar', 'chuva'], ['resistencia_agua']),
]

PARADAS = set('a o e de da do das dos que um uma para pra com sem por no na nos nas em ele ela esse essa isso tem ter ser e é '
              'qual quais como quanto quantos voce vc oi ola bom boa dia tarde noite obrigado obrigada favor pode posso'.split())


def palavras(t):
    return [w for w in re.findall(r'[a-z0-9]+', norm(t)) if w not in PARADAS and len(w) > 1]


def achar_intencao(pergunta):
    p = ' ' + norm(pergunta) + ' '
    melhor, pts = None, 0
    for nome, chaves, campos in INTENCOES:
        n = sum(len(c) for c in chaves if norm(c) in p)
        if n > pts:
            melhor, pts = (nome, campos), n
    return melhor


def achar_produto(banco, pergunta):
    """quando a pergunta chega sem o produto: escolhe o anúncio ativo com mais palavras em comum."""
    ps = set(palavras(pergunta))
    melhor, nota = None, 0
    for p in banco.q("SELECT id,titulo,modelo FROM produtos WHERE status IN ('ativo','pausado')"):
        n = len(ps & set(palavras(p['titulo'] + ' ' + (p['modelo'] or ''))))
        if n > nota:
            melhor, nota = p['id'], n
    return melhor if nota >= 1 else None


def _valor_campo(prod, campo, banco):
    at = prod.get('atributos') or {}
    if campo == '_medidas':
        c, l, a = prod.get('comp_cm') or 0, prod.get('larg_cm') or 0, prod.get('alt_cm') or 0
        if at.get('medidas_produto'):
            return f"O produto mede {at['medidas_produto']}."
        if c or l or a:
            return f'A embalagem mede {c:g} × {l:g} × {a:g} cm (comprimento × largura × altura).'
        return None
    if campo == '_peso':
        return f"Pesa cerca de {prod['peso_g']:g} g com a embalagem." if prod.get('peso_g') else None
    if campo == '_estoque':
        e = int(prod.get('estoque') or 0)
        if prod.get('status') != 'ativo' or e <= 0:
            return 'No momento está sem unidades disponíveis. Posso te avisar quando voltar!'
        return f'Sim, temos {"poucas unidades" if e <= 3 else "unidades"} a pronta entrega.'
    if campo == '_marca':
        if prod.get('sem_marca') or not prod.get('marca'):
            return 'É um produto sem marca registrada (genérico/importado), novo e testado, exatamente como nas fotos.'
        return f"É da marca {prod['marca']}{(' modelo ' + prod['modelo']) if prod.get('modelo') else ''}, novo, como nas fotos."
    if campo == '_envio':
        t = banco.cfg('texto_envio', '')
        return t or None
    if campo == '_homologacao':
        if prod.get('homologacao'):
            return f"Sim, o número de homologação Anatel é {prod['homologacao']}."
        return None
    v = at.get(campo)
    if v in (None, '', []):
        return None
    if isinstance(v, list):
        v = ', '.join(map(str, v))
    rot = {'voltagem': 'A voltagem é', 'bateria': 'A bateria:', 'garantia': 'Garantia:', 'cor': 'Cor:', 'tamanho': 'Tamanhos:',
           'numeracao': 'Numeração:', 'compatibilidade': 'É compatível com', 'conexao': 'A conexão é por', 'material': 'O material é',
           'itens_caixa': 'Na caixa vem:', 'resistencia_agua': 'Resistência à água:'}.get(campo, campo.capitalize() + ':')
    return f'{rot} {v}.'


def _frases(texto):
    return [f.strip() for f in re.split(r'(?<=[.!?\n])\s+|\n|•|;', texto or '') if len(f.strip()) > 8]


def responder(banco, pergunta, produto_id=None):
    """devolve {'sabe': bool, 'texto', 'fonte', 'confianca', 'intencao', 'produto_id'}"""
    pid = produto_id or achar_produto(banco, pergunta)
    prod = banco.pegar('produtos', pid) if pid else None
    intent = achar_intencao(pergunta)
    sauda = banco.cfg('saudacao', 'Olá! ')
    despede = banco.cfg('despedida', ' Qualquer dúvida, estou à disposição!')
    # 1) resposta que o doug já aprovou para pergunta parecida (mesmo produto ou geral)
    ps = set(palavras(pergunta))
    melhor, nota = None, 0.0
    for r in banco.q('SELECT * FROM respostas_aprovadas WHERE produto_id IS NULL OR produto_id=?', (pid or -1,)):
        ex = set(palavras(r['pergunta_exemplo']))
        if not ex:
            continue
        j = len(ps & ex) / len(ps | ex)
        if intent and r['intencao'] == intent[0]:
            j += 0.25
        if r['produto_id'] == pid:
            j += 0.1
        if j > nota:
            melhor, nota = r, j
    if melhor and nota >= 0.55:
        banco.x('UPDATE respostas_aprovadas SET usos=usos+1 WHERE id=?', (melhor['id'],))
        return {'sabe': True, 'texto': melhor['texto'], 'fonte': f"resposta aprovada nº {melhor['id']} (já usada {melhor['usos']}×)",
                'confianca': round(min(0.99, nota), 2), 'intencao': melhor['intencao'], 'produto_id': pid}
    if not prod:
        return {'sabe': False, 'texto': '', 'fonte': 'não descobri de qual produto é a pergunta', 'confianca': 0,
                'intencao': intent[0] if intent else '', 'produto_id': None}
    # 2) campo do anúncio que responde a intenção
    if intent:
        for campo in intent[1]:
            v = _valor_campo(prod, campo, banco)
            if v:
                return {'sabe': True, 'texto': f'{sauda}{v}{despede}', 'fonte': f'campo "{campo.strip("_")}" do anúncio',
                        'confianca': 0.85, 'intencao': intent[0], 'produto_id': pid}
    # 3) frase da descrição/título com mais palavras da pergunta
    base = (prod.get('descricao') or '') + '\n' + prod.get('titulo', '')
    melhor_f, pts = '', 0
    chaves = ps - set(palavras(prod.get('titulo', ''))) if intent is None else ps
    for f in _frases(base):
        n = len(set(palavras(f)) & (chaves or ps))
        if intent:
            n += sum(1 for c in INTENCOES if c[0] == intent[0] for k in c[1] if norm(k) in norm(f))
        if n > pts:
            melhor_f, pts = f, n
    if melhor_f and pts >= 2:
        return {'sabe': True, 'texto': f'{sauda}Conforme a descrição do anúncio: {melhor_f.rstrip(".")}.{despede}',
                'fonte': 'trecho da descrição do anúncio', 'confianca': round(min(0.75, 0.35 + 0.1 * pts), 2),
                'intencao': intent[0] if intent else '', 'produto_id': pid}
    return {'sabe': False, 'texto': '', 'fonte': 'o anúncio não tem esse dado', 'confianca': 0,
            'intencao': intent[0] if intent else '', 'produto_id': pid}


def processar(banco, pergunta_id):
    p = banco.pegar('perguntas', pergunta_id)
    r = responder(banco, p['texto'], p.get('produto_id'))
    status = p['status']
    if status in ('esperando', 'precisa_voce', 'rascunho'):
        status = 'rascunho' if r['sabe'] else 'precisa_voce'
    banco.atualizar('perguntas', pergunta_id, {'sugestao': r['texto'], 'fonte': r['fonte'], 'confianca': r['confianca'],
                                               'produto_id': r['produto_id'] or p.get('produto_id'), 'status': status})
    return r


def pesquisar_online(banco, pergunta_id, url_extra=''):
    """lê o link de compra do produto (e um link extra, se o doug der) e separa trechos que parecem responder.
    Tudo fica PENDENTE de aprovação, com o link de onde veio."""
    from . import rede
    p = banco.pegar('perguntas', pergunta_id)
    prod = banco.pegar('produtos', p['produto_id']) if p.get('produto_id') else None
    urls = [u for u in [url_extra, prod and prod.get('link_compra')] if u]
    if not urls:
        raise ValueError('Não tenho link para pesquisar: cole o link do produto (AliExpress, fornecedor, fabricante).')
    intent = achar_intencao(p['texto'])
    chaves = set(palavras(p['texto']))
    if intent:
        for c in INTENCOES:
            if c[0] == intent[0]:
                chaves |= set(norm(k) for k in c[1])
    novos, erros = [], []
    for u in urls[:2]:
        try:
            pag = rede.ler_produto(u)
        except Exception as e:
            erros.append(f'{u}: {type(e).__name__}: {e}')
            continue
        notas = []
        for f in _frases(pag['texto']):
            if len(f) > 300:
                f = f[:300]
            n = sum(1 for k in chaves if k in norm(f))
            if n:
                notas.append((n, f))
        for n, f in sorted(notas, key=lambda x: -x[0])[:4]:
            cid = banco.inserir('conhecimento', {'produto_id': p.get('produto_id'), 'pergunta_id': pergunta_id,
                                                 'campo': intent[1][0].strip('_') if intent else 'informacao', 'valor': f,
                                                 'trecho': f, 'fonte_url': pag['url'], 'mesmo_produto': 'nao_sei', 'status': 'pendente'})
            novos.append({'id': cid, 'trecho': f, 'fonte': pag['url'], 'titulo_pagina': pag['titulo']})
    banco.atualizar('perguntas', pergunta_id, {'status': 'precisa_voce'})
    return {'achados': novos, 'erros': erros}


def aprovar_conhecimento(banco, cid, valor=None, campo=None):
    """o doug confirmou que o dado é do MESMO produto: vira dado do anúncio (atributo) e a pergunta ganha resposta."""
    k = banco.pegar('conhecimento', cid)
    if not k:
        raise ValueError('não achei esse dado')
    valor = (valor if valor is not None else k['valor']).strip()
    campo = (campo or k['campo'] or 'informacao').strip()
    banco.atualizar('conhecimento', cid, {'status': 'aprovado', 'mesmo_produto': 'sim', 'valor': valor, 'campo': campo})
    if k.get('produto_id'):
        prod = banco.pegar('produtos', k['produto_id'])
        at = prod.get('atributos') or {}
        if campo in ('informacao', ''):
            desc = (prod.get('descricao') or '').rstrip() + '\n' + valor
            banco.atualizar('produtos', prod['id'], {'descricao': desc})
        else:
            at[campo] = valor
            banco.atualizar('produtos', prod['id'], {'atributos': at})
    if k.get('pergunta_id'):
        processar(banco, k['pergunta_id'])
    banco.evento('conhecimento', f'aprovado #{cid}: {campo} = {valor[:120]}')
    return {'ok': True}
