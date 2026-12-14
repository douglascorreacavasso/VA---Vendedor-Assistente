# -*- coding: utf-8 -*-
"""Tipos de produto, campos que aparecem para cada tipo, categorias, limites de cada site e taxas.
Escrito pelo Claude em 02/12/2026. Os números de cada site são o ponto de partida: o doug ajusta em Configurações
(as regras dos sites mudam; o programa nunca trava por causa deles, só avisa)."""
import re
import unicodedata

# limites por site (o doug edita em Configurações; "conferir" = valor que precisa ser confirmado na central do vendedor)
SITES = {
    'shopee': {'nome': 'Shopee', 'fotos_max': 9, 'fotos_min': 1, 'video': True, 'video_seg': [10, 60], 'titulo_max': 120,
               'titulo_min': 20, 'desc_min': 100, 'desc_max': 3000, 'formato_foto': '1:1 (quadrada), mínimo 500×500',
               'obrigatorios': ['titulo', 'categoria', 'preco', 'estoque', 'peso_g', 'descricao', 'fotos'],
               'comissao_pct': 20.0, 'taxa_fixa': 4.0, 'conferir': True},
    'mercadolivre': {'nome': 'Mercado Livre', 'fotos_max': 10, 'fotos_min': 1, 'video': True, 'video_seg': [10, 60], 'titulo_max': 60,
                     'titulo_min': 10, 'desc_min': 0, 'desc_max': 50000, 'formato_foto': 'fundo branco na principal, mínimo 500×500',
                     'obrigatorios': ['titulo', 'categoria', 'preco', 'estoque', 'fotos', 'marca', 'modelo'],
                     'comissao_pct': 14.0, 'taxa_fixa': 6.0, 'conferir': True},
    'amazon': {'nome': 'Amazon', 'fotos_max': 9, 'fotos_min': 1, 'video': False, 'video_seg': [0, 0], 'titulo_max': 200,
               'titulo_min': 10, 'desc_min': 0, 'desc_max': 2000, 'formato_foto': 'principal com fundo branco puro, 1000×1000',
               'obrigatorios': ['titulo', 'categoria', 'preco', 'estoque', 'fotos', 'marca', 'peso_g'],
               'comissao_pct': 15.0, 'taxa_fixa': 0.0, 'conferir': True},
    'site': {'nome': 'Site próprio', 'fotos_max': 20, 'fotos_min': 1, 'video': True, 'video_seg': [0, 180], 'titulo_max': 150,
             'titulo_min': 3, 'desc_min': 0, 'desc_max': 100000, 'formato_foto': 'livre',
             'obrigatorios': ['titulo', 'preco', 'fotos'], 'comissao_pct': 0.0, 'taxa_fixa': 0.0, 'conferir': False},
}

# campos extras por tipo de produto (aparecem e somem no cadastro conforme o tipo)
CAMPOS_BASE = [
    {'id': 'titulo', 'rotulo': 'Nome do produto (título)', 'tipo': 'texto', 'obrig': True, 'dica': 'Produto + marca/modelo + 2 ou 3 características. Ex.: "Fone Bluetooth 5.3 sem fio com case, cor preta"'},
    {'id': 'categoria', 'rotulo': 'Categoria', 'tipo': 'categoria', 'obrig': True, 'dica': 'O VA sugere pelo nome; se não achar, escreva o que quer e ele procura a mais parecida.'},
    {'id': 'descricao', 'rotulo': 'Descrição', 'tipo': 'area', 'obrig': True, 'dica': 'O que é, para que serve, o que vem na caixa, medidas. O atendente usa este texto para responder clientes.'},
    {'id': 'marca', 'rotulo': 'Marca', 'tipo': 'marca', 'obrig': False, 'dica': 'Marque "sem marca" quando não quiser vincular a marca (veja o aviso da Anatel).'},
    {'id': 'modelo', 'rotulo': 'Modelo', 'tipo': 'texto', 'obrig': False, 'dica': 'Código do modelo na caixa. Ajuda a achar o produto na Anatel.'},
    {'id': 'preco', 'rotulo': 'Preço de venda (R$)', 'tipo': 'dinheiro', 'obrig': True, 'dica': 'O lucro aparece embaixo na hora.'},
    {'id': 'custo', 'rotulo': 'Quanto custou (R$)', 'tipo': 'dinheiro', 'obrig': True, 'dica': 'Custo por unidade já com frete da compra (Paraguai/AliExpress).'},
    {'id': 'estoque', 'rotulo': 'Estoque', 'tipo': 'inteiro', 'obrig': True, 'dica': 'Quantas unidades você tem agora.'},
    {'id': 'peso_g', 'rotulo': 'Peso com embalagem (g)', 'tipo': 'inteiro', 'obrig': True, 'dica': 'Usado para o frete.'},
    {'id': 'medidas', 'rotulo': 'Pacote: comprimento × largura × altura (cm)', 'tipo': 'medidas', 'obrig': True, 'dica': 'Medidas da caixa de envio.'},
    {'id': 'origem', 'rotulo': 'De onde vem', 'tipo': 'origem', 'obrig': False, 'dica': 'Paraguai, AliExpress, nacional… A pesquisa de mercado usa isto.'},
    {'id': 'link_compra', 'rotulo': 'Link de onde você compra', 'tipo': 'texto', 'obrig': False, 'dica': 'O vigia de promoções e a pesquisa online usam este link.'},
]

TIPOS = {
    'eletronico': {'nome': 'Eletrônico (fone, caixa de som, carregador…)', 'anatel': True,
                   'campos': [('voltagem', 'Voltagem', ['Bivolt', '110 V', '220 V', 'Bateria/USB'], True),
                              ('conexao', 'Conexão', ['Bluetooth', 'Wi-Fi', 'Cabo', 'Bluetooth + cabo', 'Nenhuma'], True),
                              ('bateria', 'Bateria (mAh ou horas)', None, False), ('garantia', 'Garantia', ['Sem garantia', '30 dias', '90 dias', '6 meses', '1 ano'], True),
                              ('cor', 'Cor', None, False), ('itens_caixa', 'O que vem na caixa', None, True)]},
    'celular_acessorio': {'nome': 'Acessório de celular (capinha, película, suporte)', 'anatel': False,
                          'campos': [('compatibilidade', 'Compatível com (modelos)', None, True), ('material', 'Material', None, True),
                                     ('cor', 'Cor', None, False)]},
    'roupa': {'nome': 'Roupa', 'anatel': False,
              'campos': [('tamanho', 'Tamanhos', ['PP', 'P', 'M', 'G', 'GG', 'XG', 'Único'], True), ('cor', 'Cor', None, True),
                         ('material', 'Tecido', None, True), ('genero', 'Para', ['Feminino', 'Masculino', 'Unissex', 'Infantil'], True)]},
    'calcado': {'nome': 'Calçado', 'anatel': False,
                'campos': [('numeracao', 'Numeração', None, True), ('cor', 'Cor', None, True), ('material', 'Material', None, False)]},
    'casa': {'nome': 'Casa e cozinha', 'anatel': False,
             'campos': [('material', 'Material', None, True), ('cor', 'Cor', None, False), ('capacidade', 'Capacidade/volume', None, False)]},
    'beleza': {'nome': 'Beleza e cuidado pessoal', 'anatel': False,
               'campos': [('volume', 'Volume/peso líquido', None, True), ('validade', 'Validade', None, True),
                          ('anvisa', 'Registro/notificação ANVISA', None, False)]},
    'brinquedo': {'nome': 'Brinquedo', 'anatel': False,
                  'campos': [('idade', 'Idade recomendada', ['0+', '3+', '6+', '8+', '12+', '14+'], True),
                             ('inmetro', 'Selo INMETRO (número)', None, True), ('pilhas', 'Usa pilhas?', ['Não', 'Sim, inclusas', 'Sim, não inclusas'], False)]},
    'ferramenta': {'nome': 'Ferramenta', 'anatel': False,
                   'campos': [('voltagem', 'Voltagem', ['Bivolt', '110 V', '220 V', 'Bateria', 'Manual'], True), ('potencia', 'Potência (W)', None, False)]},
    'automotivo': {'nome': 'Automotivo', 'anatel': False,
                   'campos': [('compatibilidade', 'Serve em (veículos)', None, False), ('voltagem', 'Voltagem', ['12 V', '24 V', '12/24 V', 'Não elétrico'], True)]},
    'outro': {'nome': 'Outro', 'anatel': False, 'campos': [('cor', 'Cor', None, False), ('material', 'Material', None, False)]},
}

CATEGORIAS = [
    'Celulares e Dispositivos > Acessórios de Celular > Capinhas', 'Celulares e Dispositivos > Acessórios de Celular > Películas',
    'Celulares e Dispositivos > Acessórios de Celular > Carregadores e Cabos', 'Celulares e Dispositivos > Acessórios de Celular > Suportes',
    'Celulares e Dispositivos > Acessórios de Celular > Power Banks', 'Áudio > Fones de Ouvido > Fones sem fio',
    'Áudio > Fones de Ouvido > Fones com fio', 'Áudio > Caixas de Som > Caixas Bluetooth', 'Áudio > Microfones',
    'Computadores e Acessórios > Mouses e Teclados', 'Computadores e Acessórios > Armazenamento (pendrive, cartão de memória)',
    'Computadores e Acessórios > Cabos e Adaptadores', 'Eletrônicos > Câmeras de Segurança', 'Eletrônicos > Smartwatches e Pulseiras',
    'Eletrônicos > Iluminação LED', 'Eletrônicos > Controles e Videogame', 'Casa e Construção > Cozinha > Utensílios',
    'Casa e Construção > Organização', 'Casa e Construção > Decoração', 'Casa e Construção > Ferramentas',
    'Beleza > Maquiagem', 'Beleza > Cabelo', 'Beleza > Cuidados com a Pele', 'Saúde > Massageadores',
    'Moda Feminina > Roupas', 'Moda Masculina > Roupas', 'Moda > Calçados', 'Moda > Bolsas e Mochilas', 'Moda > Relógios',
    'Moda > Bijuterias e Acessórios', 'Brinquedos e Hobbies > Brinquedos', 'Brinquedos e Hobbies > Colecionáveis',
    'Automotivo > Acessórios para Carro', 'Automotivo > Suportes veiculares', 'Esportes e Lazer > Academia', 'Esportes e Lazer > Ciclismo',
    'Pet Shop > Acessórios', 'Papelaria > Escritório', 'Bebês > Acessórios',
]

PALAVRAS = {
    'capinha': 0, 'capa': 0, 'case iphone': 0, 'pelicula': 1, 'película': 1, 'carregador': 2, 'cabo usb': 2, 'cabo': 11, 'tipo c': 2,
    'suporte celular': 3, 'power bank': 4, 'carregador portatil': 4, 'fone': 5, 'tws': 5, 'airdots': 5, 'earbuds': 5, 'headset': 5,
    'fone com fio': 6, 'caixa de som': 7, 'jbl': 7, 'speaker': 7, 'microfone': 8, 'lapela': 8, 'mouse': 9, 'teclado': 9,
    'pendrive': 10, 'cartao de memoria': 10, 'micro sd': 10, 'adaptador': 11, 'hdmi': 11, 'camera': 12, 'câmera': 12, 'ip cam': 12,
    'smartwatch': 13, 'relogio inteligente': 13, 'pulseira inteligente': 13, 'led': 14, 'lampada': 14, 'fita led': 14,
    'controle': 15, 'joystick': 15, 'gamepad': 15, 'utensilio': 16, 'cozinha': 16, 'organizador': 17, 'decoracao': 18,
    'chave': 19, 'furadeira': 19, 'ferramenta': 19, 'maquiagem': 20, 'batom': 20, 'cabelo': 21, 'chapinha': 21, 'secador': 21,
    'skin care': 22, 'serum': 22, 'massageador': 23, 'blusa': 24, 'vestido': 24, 'camiseta': 25, 'bermuda': 25, 'tenis': 26,
    'tênis': 26, 'chinelo': 26, 'mochila': 27, 'bolsa': 27, 'relogio': 28, 'relógio': 28, 'colar': 29, 'brinco': 29, 'anel': 29,
    'brinquedo': 30, 'boneco': 31, 'colecionavel': 31, 'carro': 32, 'veicular': 33, 'suporte veicular': 33, 'academia': 34,
    'bicicleta': 35, 'pet': 36, 'cachorro': 36, 'gato': 36, 'caneta': 37, 'bebe': 38,
}

TIPO_POR_PALAVRA = {'fone': 'eletronico', 'caixa de som': 'eletronico', 'carregador': 'eletronico', 'power bank': 'eletronico',
                    'smartwatch': 'eletronico', 'camera': 'eletronico', 'câmera': 'eletronico', 'microfone': 'eletronico',
                    'controle': 'eletronico', 'roteador': 'eletronico', 'capinha': 'celular_acessorio', 'pelicula': 'celular_acessorio',
                    'suporte': 'celular_acessorio', 'camiseta': 'roupa', 'blusa': 'roupa', 'vestido': 'roupa', 'tenis': 'calcado',
                    'tênis': 'calcado', 'chinelo': 'calcado', 'batom': 'beleza', 'maquiagem': 'beleza', 'brinquedo': 'brinquedo',
                    'boneco': 'brinquedo', 'furadeira': 'ferramenta', 'chave': 'ferramenta', 'cozinha': 'casa', 'organizador': 'casa',
                    'veicular': 'automotivo', 'carro': 'automotivo'}

# produtos que, pela regra da Anatel, normalmente PRECISAM de homologação (transmitem rádio ou ligam na rede/telefone)
PRECISA_ANATEL = ['bluetooth', 'wi-fi', 'wifi', 'sem fio', 'wireless', 'tws', 'fone bluetooth', 'caixa de som bluetooth', 'smartwatch',
                  'roteador', 'repetidor', 'carregador', 'fonte', 'power bank', 'celular', 'radio', 'rádio', 'walkie', 'camera ip',
                  'câmera wi-fi', 'controle sem fio', 'drone', 'antena', 'modem', 'chip', 'rastreador', 'gps tracker']


def norm(s):
    s = unicodedata.normalize('NFKD', str(s or '').lower())
    return ''.join(c for c in s if not unicodedata.combining(c))


def sugerir(titulo, aprendidas=None):
    """devolve (tipo, [categorias por ordem de chance], precisa_anatel, motivos)"""
    t = norm(titulo)
    pontos = {}
    for pal, idx in PALAVRAS.items():
        if norm(pal) in t:
            pontos[CATEGORIAS[idx]] = pontos.get(CATEGORIAS[idx], 0) + len(pal)
    for pal, cat, peso in (aprendidas or []):
        if pal and pal in t:
            pontos[cat] = pontos.get(cat, 0) + 6 * float(peso)
    cats = [c for c, _ in sorted(pontos.items(), key=lambda kv: -kv[1])][:5]
    tipo = 'outro'
    for pal, tp in TIPO_POR_PALAVRA.items():
        if norm(pal) in t:
            tipo = tp
            break
    motivos = [p for p in PRECISA_ANATEL if norm(p) in t]
    return tipo, cats, bool(motivos), motivos


def procurar_categoria(texto, extras=()):
    """quando o doug escreve a categoria que quer e ela não existe igual: acha as mais parecidas (palavras em comum)."""
    palavras = set(w for w in re.findall(r'[a-z0-9]+', norm(texto)) if len(w) > 2)
    if not palavras:
        return []
    notas = []
    for c in list(CATEGORIAS) + list(extras):
        cw = set(re.findall(r'[a-z0-9]+', norm(c)))
        comum = sum(1 for w in palavras for x in cw if x.startswith(w[:5]) or w.startswith(x[:5]))
        if comum:
            notas.append((comum, c))
    return [c for _, c in sorted(notas, key=lambda n: -n[0])][:6]


def lucro(preco, custo, site='shopee', sites=None):
    s = (sites or SITES).get(site) or SITES['shopee']
    preco, custo = float(preco or 0), float(custo or 0)
    taxa = preco * float(s.get('comissao_pct', 0)) / 100 + float(s.get('taxa_fixa', 0))
    liquido = preco - taxa
    l = liquido - custo
    return {'preco': round(preco, 2), 'taxa': round(taxa, 2), 'recebe': round(liquido, 2), 'custo': round(custo, 2),
            'lucro': round(l, 2), 'margem_pct': round(100 * l / preco, 1) if preco else 0.0}


def preco_para_margem(custo, margem_pct, site='shopee', sites=None):
    """preço que dá a margem pedida depois das taxas do site."""
    s = (sites or SITES).get(site) or SITES['shopee']
    pct = float(s.get('comissao_pct', 0)) / 100
    fixa = float(s.get('taxa_fixa', 0))
    m = float(margem_pct) / 100
    den = 1 - pct - m
    if den <= 0.05:
        return None
    return round((float(custo) + fixa) / den, 2)
