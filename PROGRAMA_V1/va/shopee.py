# -*- coding: utf-8 -*-
"""Ligação com a Shopee.
Escrito pelo Claude em 02/12/2026.

Dois caminhos, porque a Shopee só libera a API para quem tem conta de desenvolvedor aprovada:
1) API oficial (Open Platform v2): PREPARADA aqui (assinatura, renovação de token, pedidos, produtos, pausar, chat).
   Falta o doug: criar o app em https://open.shopee.com, receber Partner ID + Partner Key e autorizar a loja (shop_id).
   O chat (sellerchat) é liberado só para alguns vendedores; sem ele, a resposta sai pela fila de saída (copiar + abrir o chat).
2) Planilha exportada da Central do Vendedor (Meus pedidos > Exportar): funciona HOJE, sem API.
   Lê .xlsx ou .csv, cria/atualiza clientes, pedidos e o dinheiro a receber.
"""
import csv
import hashlib
import hmac
import io
import json
import re
import time
import urllib.parse
import urllib.request
import zipfile
import xml.etree.ElementTree as ET

from .catalogo import norm

HOST = {'producao': 'https://partner.shopeemobile.com', 'teste': 'https://partner.test-stable.shopeemobile.com'}


# ====================================================================== API oficial
class ShopeeAPI:
    def __init__(self, cfg):
        self.cfg = cfg or {}
        self.host = HOST.get(self.cfg.get('ambiente', 'producao'), HOST['producao'])

    def pronto(self):
        falta = [k for k, n in (('partner_id', 'Partner ID'), ('partner_key', 'Partner Key'), ('shop_id', 'Shop ID'),
                                ('access_token', 'token de acesso')) if not str(self.cfg.get(k) or '').strip()]
        return (not falta), falta

    def assinar(self, caminho, ts, com_loja=True):
        base = f"{self.cfg.get('partner_id')}{caminho}{ts}"
        if com_loja:
            base += f"{self.cfg.get('access_token', '')}{self.cfg.get('shop_id', '')}"
        return hmac.new(str(self.cfg.get('partner_key', '')).encode(), base.encode(), hashlib.sha256).hexdigest()

    def link_autorizacao(self, redirecionar='https://open.shopee.com'):
        caminho = '/api/v2/shop/auth_partner'
        ts = int(time.time())
        q = {'partner_id': self.cfg.get('partner_id'), 'timestamp': ts, 'sign': self.assinar(caminho, ts, False),
             'redirect': redirecionar}
        return f'{self.host}{caminho}?{urllib.parse.urlencode(q)}'

    def chamar(self, caminho, params=None, corpo=None, com_loja=True):
        ok, falta = self.pronto() if com_loja else (bool(self.cfg.get('partner_id') and self.cfg.get('partner_key')), [])
        if not ok:
            raise RuntimeError('Shopee ainda não conectada. Falta: ' + ', '.join(falta))
        ts = int(time.time())
        q = {'partner_id': int(self.cfg['partner_id']), 'timestamp': ts, 'sign': self.assinar(caminho, ts, com_loja)}
        if com_loja:
            q.update({'access_token': self.cfg['access_token'], 'shop_id': int(self.cfg['shop_id'])})
        q.update(params or {})
        url = f'{self.host}{caminho}?{urllib.parse.urlencode(q, doseq=True)}'
        dados = json.dumps(corpo).encode() if corpo is not None else None
        req = urllib.request.Request(url, data=dados, method='POST' if dados else 'GET',
                                     headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=25) as r:
            resp = json.loads(r.read().decode('utf-8'))
        if resp.get('error'):
            raise RuntimeError(f"Shopee respondeu erro: {resp.get('error')} {resp.get('message', '')}")
        return resp

    def trocar_codigo(self, code):
        """depois de autorizar a loja, a Shopee devolve ?code=...&shop_id=...: troca por access_token + refresh_token."""
        caminho = '/api/v2/auth/token/get'
        ts = int(time.time())
        q = {'partner_id': int(self.cfg['partner_id']), 'timestamp': ts, 'sign': self.assinar(caminho, ts, False)}
        corpo = {'code': code, 'shop_id': int(self.cfg['shop_id']), 'partner_id': int(self.cfg['partner_id'])}
        req = urllib.request.Request(f'{self.host}{caminho}?{urllib.parse.urlencode(q)}', data=json.dumps(corpo).encode(),
                                     method='POST', headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=25) as r:
            return json.loads(r.read().decode('utf-8'))

    def renovar(self):
        caminho = '/api/v2/auth/access_token/get'
        ts = int(time.time())
        q = {'partner_id': int(self.cfg['partner_id']), 'timestamp': ts, 'sign': self.assinar(caminho, ts, False)}
        corpo = {'refresh_token': self.cfg.get('refresh_token'), 'shop_id': int(self.cfg['shop_id']), 'partner_id': int(self.cfg['partner_id'])}
        req = urllib.request.Request(f'{self.host}{caminho}?{urllib.parse.urlencode(q)}', data=json.dumps(corpo).encode(),
                                     method='POST', headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=25) as r:
            return json.loads(r.read().decode('utf-8'))

    # chamadas usadas pelo VA
    def loja(self):
        return self.chamar('/api/v2/shop/get_shop_info')

    def pedidos(self, dias=7):
        fim = int(time.time())
        return self.chamar('/api/v2/order/get_order_list', {'time_range_field': 'create_time', 'time_from': fim - dias * 86400,
                                                             'time_to': fim, 'page_size': 50})

    def pausar(self, item_id, pausar=True):
        return self.chamar('/api/v2/product/unlist_item', corpo={'item_list': [{'item_id': int(item_id), 'unlist': bool(pausar)}]})

    def apagar(self, item_id):
        return self.chamar('/api/v2/product/delete_item', corpo={'item_id': int(item_id)})

    def mudar_estoque(self, item_id, estoque):
        return self.chamar('/api/v2/product/update_stock', corpo={'item_id': int(item_id),
                                                                   'stock_list': [{'model_id': 0, 'seller_stock': [{'stock': int(estoque)}]}]})

    def mudar_preco(self, item_id, preco):
        return self.chamar('/api/v2/product/update_price', corpo={'item_id': int(item_id), 'price_list': [{'model_id': 0, 'original_price': float(preco)}]})

    def conversas(self):
        return self.chamar('/api/v2/sellerchat/get_conversation_list', {'direction': 'latest', 'type': 'unread', 'page_size': 25})

    def enviar_mensagem(self, to_id, texto):
        return self.chamar('/api/v2/sellerchat/send_message', corpo={'to_id': int(to_id), 'message_type': 'text',
                                                                      'content': {'text': texto}})


# ====================================================================== planilha exportada
def ler_xlsx(bruto):
    """lê a primeira aba de um .xlsx só com a biblioteca padrão (sem instalar nada)."""
    ns = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    with zipfile.ZipFile(io.BytesIO(bruto)) as z:
        comp = []
        if 'xl/sharedStrings.xml' in z.namelist():
            for si in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si', ns):
                comp.append(''.join(t.text or '' for t in si.iter('{%s}t' % ns['m'])))
        abas = sorted(n for n in z.namelist() if n.startswith('xl/worksheets/sheet') and n.endswith('.xml'))
        raiz = ET.fromstring(z.read(abas[0]))
        linhas = []
        for row in raiz.iter('{%s}row' % ns['m']):
            vals = {}
            for c in row.findall('m:c', ns):
                ref = c.get('r', '')
                col = 0
                for ch in re.sub(r'\d', '', ref):
                    col = col * 26 + (ord(ch) - 64)
                v = c.find('m:v', ns)
                t = c.get('t')
                if t == 's' and v is not None:
                    val = comp[int(v.text)]
                elif t == 'inlineStr':
                    val = ''.join(x.text or '' for x in c.iter('{%s}t' % ns['m']))
                else:
                    val = v.text if v is not None else ''
                vals[col - 1] = val
            if vals:
                linhas.append([vals.get(i, '') for i in range(max(vals) + 1)])
        return linhas


def ler_planilha(nome, bruto):
    if nome.lower().endswith('.xlsx'):
        return ler_xlsx(bruto)
    for cod in ('utf-8-sig', 'latin-1'):
        try:
            txt = bruto.decode(cod)
            break
        except UnicodeDecodeError:
            continue
    sep = ';' if txt[:3000].count(';') > txt[:3000].count(',') else ','
    return list(csv.reader(io.StringIO(txt), delimiter=sep))


CAMPOS_PEDIDO = {
    'numero': ['id do pedido', 'numero do pedido', 'order id', 'pedido'],
    'status': ['status do pedido', 'status'],
    'usuario': ['nome de usuario (comprador)', 'nome de usuario', 'comprador', 'username (buyer)'],
    'nome': ['nome do destinatario', 'destinatario', 'nome do comprador', 'cliente', 'nome'],
    'telefone': ['telefone', 'celular', 'phone'],
    'cpf': ['cpf', 'documento'],
    'endereco': ['endereco de entrega', 'endereco', 'address'],
    'cidade': ['cidade', 'city'], 'uf': ['uf', 'estado', 'state'], 'cep': ['cep', 'codigo postal', 'zip'],
    'produto': ['nome do produto', 'produto', 'product name'],
    'sku': ['numero de referencia sku', 'sku principal', 'sku'],
    'variacao': ['nome da variacao', 'variacao'],
    'preco': ['preco acordado', 'preco original', 'preco', 'price'],
    'qtd': ['quantidade', 'qtd', 'quantity'],
    'data': ['data de criacao do pedido', 'data do pedido', 'data', 'create time'],
    'total': ['valor total', 'total global', 'total do pedido', 'total'],
    'frete': ['taxa de envio pagas pelo comprador', 'frete', 'valor do frete'],
    'taxa': ['taxa de comissao', 'taxa de servico', 'taxa de transacao', 'taxas'],
    'rastreio': ['numero de rastreamento', 'rastreio', 'codigo de rastreio'],
}


def _mapear(cab):
    n = [norm(c).strip() for c in cab]
    idx = {}
    for campo, nomes in CAMPOS_PEDIDO.items():
        for nome in nomes:
            hit = next((i for i, c in enumerate(n) if c == nome), None)
            if hit is None:
                hit = next((i for i, c in enumerate(n) if nome in c and i not in idx.values()), None)
            if hit is not None:
                idx[campo] = hit
                break
    return idx


def _data(s):
    s = str(s or '').strip()
    if re.match(r'^\d{5}(\.\d+)?$', s):                       # número de data do Excel
        return time.strftime('%Y-%m-%d %H:%M', time.gmtime((float(s) - 25569) * 86400))
    m = re.match(r'(\d{2})/(\d{2})/(\d{4})(?:\s+(\d{2}:\d{2}))?', s)
    if m:
        return f'{m.group(3)}-{m.group(2)}-{m.group(1)} {m.group(4) or "00:00"}'
    m = re.match(r'(\d{4})-(\d{2})-(\d{2})(?:[ T](\d{2}:\d{2}))?', s)
    if m:
        return f'{m.group(1)}-{m.group(2)}-{m.group(3)} {m.group(4) or "00:00"}'
    return time.strftime('%Y-%m-%d %H:%M')


def importar_pedidos(banco, nome, bruto, site='shopee'):
    from .banco import _num
    linhas = ler_planilha(nome, bruto)
    if not linhas:
        raise ValueError('planilha vazia')
    cab_i = next((i for i, l in enumerate(linhas[:10]) if len([c for c in l if str(c).strip()]) >= 3), 0)
    idx = _mapear(linhas[cab_i])
    if 'numero' not in idx:
        raise ValueError('não achei a coluna do número do pedido (ex.: "ID do pedido")')
    g = lambda l, k: (str(l[idx[k]]).strip() if k in idx and idx[k] < len(l) else '')
    novos_c = novos_p = atual = 0
    pedidos = {}
    for l in linhas[cab_i + 1:]:
        num = g(l, 'numero')
        if not num:
            continue
        p = pedidos.setdefault(num, {'linhas': [], 'l': l})
        p['linhas'].append(l)
    for num, p in pedidos.items():
        l = p['l']
        usuario, nomec = g(l, 'usuario'), g(l, 'nome')
        cli = None
        if usuario:
            cli = banco.um('SELECT * FROM clientes WHERE usuario=? AND site=?', (usuario, site))
        if not cli and nomec:
            cli = banco.um('SELECT * FROM clientes WHERE nome=? AND site=?', (nomec, site))
        dados_c = {k: g(l, k) for k in ('telefone', 'cpf', 'endereco', 'cidade', 'uf', 'cep') if g(l, k)}
        if cli:
            banco.atualizar('clientes', cli['id'], {**{k: v for k, v in dados_c.items() if not cli.get(k)}})
            cid = cli['id']
        else:
            cid = banco.inserir('clientes', {'nome': nomec or usuario, 'usuario': usuario, 'site': site, **dados_c})
            novos_c += 1
        itens = []
        for li in p['linhas']:
            sku = g(li, 'sku')
            prod = banco.um('SELECT id FROM produtos WHERE sku=? AND sku<>""', (sku,)) if sku else None
            try:
                preco = _num(g(li, 'preco'), False) or 0
                qtd = _num(g(li, 'qtd'), True) or 1
            except ValueError:
                preco, qtd = 0, 1
            itens.append({'produto_id': prod['id'] if prod else None, 'sku': sku, 'titulo': g(li, 'produto'),
                          'variacao': g(li, 'variacao'), 'qtd': qtd, 'preco': preco})
        try:
            total = _num(g(l, 'total'), False) or sum(i['preco'] * i['qtd'] for i in itens)
            frete = _num(g(l, 'frete'), False) or 0
            taxa = _num(g(l, 'taxa'), False) or 0
        except ValueError:
            total, frete, taxa = sum(i['preco'] * i['qtd'] for i in itens), 0, 0
        ja = banco.um('SELECT id FROM pedidos WHERE numero=? AND site=?', (num, site))
        dados_p = {'cliente_id': cid, 'numero': num, 'site': site, 'data': _data(g(l, 'data')), 'total': total, 'frete': frete,
                   'taxa': taxa, 'status': g(l, 'status') or 'importado', 'itens': itens, 'rastreio': g(l, 'rastreio')}
        if ja:
            banco.atualizar('pedidos', ja['id'], dados_p)
            atual += 1
        else:
            banco.inserir('pedidos', dados_p)
            novos_p += 1
    banco.evento('importacao', f'{nome}: {novos_p} pedidos novos, {atual} atualizados, {novos_c} clientes novos')
    return {'pedidos_novos': novos_p, 'pedidos_atualizados': atual, 'clientes_novos': novos_c, 'colunas_entendidas': sorted(idx)}
