# -*- coding: utf-8 -*-
"""Banco de dados local do VA (SQLite, um arquivo só: DADOS\\va.sqlite).
Escrito pelo Claude em 02/12/2026 a pedido do doug (feedback de 02/12). Infraestrutura, não é aprendizado do Nerael.

Tudo que a loja precisa guardar: produtos, clientes, pedidos, brindes, fichas de problema, perguntas,
conhecimento esperando aprovação, objetivos do dia, vigias de promoção, avisos de banimento, dinheiro e base da Anatel.
Nada sai do computador: os dados pessoais dos clientes ficam só aqui.
"""
import json
import os
import sqlite3
import threading
import time

ESQUEMA = """
CREATE TABLE IF NOT EXISTS produtos(
  id INTEGER PRIMARY KEY AUTOINCREMENT, sku TEXT, titulo TEXT NOT NULL, tipo TEXT DEFAULT 'outro', categoria TEXT DEFAULT '',
  marca TEXT DEFAULT '', sem_marca INTEGER DEFAULT 1, modelo TEXT DEFAULT '', homologacao TEXT DEFAULT '',
  origem TEXT DEFAULT 'paraguai', custo REAL DEFAULT 0, preco REAL DEFAULT 0, preco_promo REAL DEFAULT 0,
  estoque INTEGER DEFAULT 0, estoque_min INTEGER DEFAULT 1, peso_g REAL DEFAULT 0, comp_cm REAL DEFAULT 0,
  larg_cm REAL DEFAULT 0, alt_cm REAL DEFAULT 0, descricao TEXT DEFAULT '', atributos TEXT DEFAULT '{}',
  fotos TEXT DEFAULT '[]', video TEXT DEFAULT '', gif TEXT DEFAULT '', link_compra TEXT DEFAULT '', sites TEXT DEFAULT '["shopee"]',
  links_anuncio TEXT DEFAULT '{}', status TEXT DEFAULT 'ativo', vendidos INTEGER DEFAULT 0,
  criado TEXT, atualizado TEXT);
CREATE TABLE IF NOT EXISTS clientes(
  id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT DEFAULT '', usuario TEXT DEFAULT '', site TEXT DEFAULT 'shopee',
  telefone TEXT DEFAULT '', email TEXT DEFAULT '', cpf TEXT DEFAULT '', endereco TEXT DEFAULT '', cidade TEXT DEFAULT '',
  uf TEXT DEFAULT '', cep TEXT DEFAULT '', observacoes TEXT DEFAULT '', anotacoes_internas TEXT DEFAULT '',
  finalidade TEXT DEFAULT 'atendimento e execução do pedido', base_legal TEXT DEFAULT 'execucao_pedido',
  dados_permitidos_em TEXT DEFAULT '', problema INTEGER DEFAULT 0, criado TEXT, atualizado TEXT);
CREATE TABLE IF NOT EXISTS pedidos(
  id INTEGER PRIMARY KEY AUTOINCREMENT, cliente_id INTEGER, numero TEXT DEFAULT '', site TEXT DEFAULT 'shopee',
  data TEXT, total REAL DEFAULT 0, frete REAL DEFAULT 0, taxa REAL DEFAULT 0, status TEXT DEFAULT 'pago',
  itens TEXT DEFAULT '[]', rastreio TEXT DEFAULT '', observacao TEXT DEFAULT '', criado TEXT);
CREATE TABLE IF NOT EXISTS brindes(
  id INTEGER PRIMARY KEY AUTOINCREMENT, cliente_id INTEGER, pedido_id INTEGER, data TEXT, descricao TEXT DEFAULT '',
  valor REAL DEFAULT 0, anotacao TEXT DEFAULT '', criado TEXT);
CREATE TABLE IF NOT EXISTS ocorrencias(
  id INTEGER PRIMARY KEY AUTOINCREMENT, cliente_id INTEGER, pedido_id INTEGER, data TEXT, tipo TEXT DEFAULT 'golpe',
  descricao TEXT DEFAULT '', provas TEXT DEFAULT '', boletim TEXT DEFAULT '', prejuizo REAL DEFAULT 0,
  status TEXT DEFAULT 'aberta', criado TEXT);
CREATE TABLE IF NOT EXISTS perguntas(
  id INTEGER PRIMARY KEY AUTOINCREMENT, site TEXT DEFAULT 'shopee', cliente_nome TEXT DEFAULT '', cliente_id INTEGER,
  produto_id INTEGER, texto TEXT NOT NULL, recebida TEXT, status TEXT DEFAULT 'esperando', sugestao TEXT DEFAULT '',
  fonte TEXT DEFAULT '', confianca REAL DEFAULT 0, resposta TEXT DEFAULT '', respondida_em TEXT, enviado INTEGER DEFAULT 0,
  envio_info TEXT DEFAULT '', conversa_id TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS conhecimento(
  id INTEGER PRIMARY KEY AUTOINCREMENT, produto_id INTEGER, pergunta_id INTEGER, campo TEXT DEFAULT '', valor TEXT DEFAULT '',
  trecho TEXT DEFAULT '', fonte_url TEXT DEFAULT '', mesmo_produto TEXT DEFAULT 'nao_sei', status TEXT DEFAULT 'pendente', criado TEXT);
CREATE TABLE IF NOT EXISTS respostas_aprovadas(
  id INTEGER PRIMARY KEY AUTOINCREMENT, produto_id INTEGER, intencao TEXT DEFAULT '', pergunta_exemplo TEXT DEFAULT '',
  texto TEXT NOT NULL, usos INTEGER DEFAULT 0, criado TEXT);
CREATE TABLE IF NOT EXISTS objetivos(
  id INTEGER PRIMARY KEY AUTOINCREMENT, data TEXT, texto TEXT NOT NULL, destino TEXT DEFAULT '', feito INTEGER DEFAULT 0,
  ordem INTEGER DEFAULT 0, criado TEXT);
CREATE TABLE IF NOT EXISTS vigias(
  id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT DEFAULT '', url TEXT NOT NULL, loja TEXT DEFAULT '', preco_alvo REAL DEFAULT 0,
  ultimo_preco REAL, menor_preco REAL, moeda TEXT DEFAULT '', ultima_leitura TEXT, intervalo_h REAL DEFAULT 6,
  ativo INTEGER DEFAULT 1, status TEXT DEFAULT 'novo', nota TEXT DEFAULT '', criado TEXT);
CREATE TABLE IF NOT EXISTS vigia_leituras(
  id INTEGER PRIMARY KEY AUTOINCREMENT, vigia_id INTEGER, data TEXT, preco REAL, ok INTEGER DEFAULT 1, nota TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS avisos(
  id INTEGER PRIMARY KEY AUTOINCREMENT, data TEXT, tipo TEXT DEFAULT 'banido', produto_id INTEGER, site TEXT DEFAULT 'shopee',
  texto TEXT DEFAULT '', motivo TEXT DEFAULT '', pode_ser_engano INTEGER DEFAULT 0, status TEXT DEFAULT 'aberto',
  contestacao TEXT DEFAULT '', criado TEXT);
CREATE TABLE IF NOT EXISTS financeiro(
  id INTEGER PRIMARY KEY AUTOINCREMENT, data TEXT, tipo TEXT DEFAULT 'entrada', categoria TEXT DEFAULT 'venda',
  valor REAL DEFAULT 0, descricao TEXT DEFAULT '', site TEXT DEFAULT '', pedido_id INTEGER, liberado INTEGER DEFAULT 1, criado TEXT);
CREATE TABLE IF NOT EXISTS mercado(
  id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT NOT NULL, origem TEXT DEFAULT 'paraguai', custo REAL DEFAULT 0,
  preco_shopee REAL DEFAULT 0, vendas_vistas INTEGER DEFAULT 0, link_fornecedor TEXT DEFAULT '', link_shopee TEXT DEFAULT '',
  tipo TEXT DEFAULT 'outro', anatel TEXT DEFAULT 'nao_conferido', anatel_nota TEXT DEFAULT '', nota TEXT DEFAULT '',
  status TEXT DEFAULT 'ideia', criado TEXT);
CREATE TABLE IF NOT EXISTS marketing(
  id INTEGER PRIMARY KEY AUTOINCREMENT, produto_id INTEGER, rede TEXT DEFAULT '', tatica TEXT DEFAULT '', titulo TEXT DEFAULT '',
  roteiro TEXT DEFAULT '', legenda TEXT DEFAULT '', hashtags TEXT DEFAULT '', sugestao_imagem TEXT DEFAULT '',
  link TEXT DEFAULT '', status TEXT DEFAULT 'rascunho', editado INTEGER DEFAULT 0, criado TEXT, atualizado TEXT);
CREATE TABLE IF NOT EXISTS missoes_especialistas(
  id INTEGER PRIMARY KEY AUTOINCREMENT, objetivo TEXT NOT NULL, produto_id INTEGER, origem TEXT DEFAULT 'gerente',
  estado TEXT DEFAULT 'fila', progresso INTEGER DEFAULT 0, resumo TEXT DEFAULT '{}', criado TEXT, iniciado TEXT, concluido TEXT);
CREATE TABLE IF NOT EXISTS execucoes_especialistas(
  id INTEGER PRIMARY KEY AUTOINCREMENT, missao_id INTEGER, especialista TEXT, estado TEXT DEFAULT 'fila',
  entrada TEXT DEFAULT '{}', saida TEXT DEFAULT '{}', erro TEXT DEFAULT '', iniciado TEXT, concluido TEXT,
  UNIQUE(missao_id, especialista));
CREATE TABLE IF NOT EXISTS insumos_especialistas(
  id INTEGER PRIMARY KEY AUTOINCREMENT, missao_id INTEGER, especialista TEXT, tipo TEXT DEFAULT 'achado',
  titulo TEXT DEFAULT '', dados TEXT DEFAULT '{}', criado TEXT);
CREATE INDEX IF NOT EXISTS ix_exec_missao ON execucoes_especialistas(missao_id);
CREATE INDEX IF NOT EXISTS ix_insumo_missao ON insumos_especialistas(missao_id);
CREATE TABLE IF NOT EXISTS anatel(
  numero TEXT, nome TEXT, modelo TEXT, fabricante TEXT, tipo TEXT, situacao TEXT, data TEXT);
CREATE INDEX IF NOT EXISTS ix_anatel_num ON anatel(numero);
CREATE TABLE IF NOT EXISTS categorias_aprendidas(palavra TEXT, categoria TEXT, peso REAL DEFAULT 1, PRIMARY KEY(palavra, categoria));
CREATE TABLE IF NOT EXISTS config(chave TEXT PRIMARY KEY, valor TEXT);
CREATE TABLE IF NOT EXISTS eventos(id INTEGER PRIMARY KEY AUTOINCREMENT, data TEXT, tipo TEXT, texto TEXT);
CREATE TABLE IF NOT EXISTS fila_saida(
  id INTEGER PRIMARY KEY AUTOINCREMENT, criado TEXT, site TEXT, acao TEXT, dados TEXT, status TEXT DEFAULT 'pendente',
  tentativas INTEGER DEFAULT 0, resultado TEXT DEFAULT '');
"""

# colunas que a interface pode gravar em cada tabela (o resto é do programa)
COLUNAS = {
    'produtos': ['sku', 'titulo', 'tipo', 'categoria', 'marca', 'sem_marca', 'modelo', 'homologacao', 'origem', 'custo', 'preco',
                 'preco_promo', 'estoque', 'estoque_min', 'peso_g', 'comp_cm', 'larg_cm', 'alt_cm', 'descricao', 'atributos', 'fotos',
                 'video', 'gif', 'link_compra', 'sites', 'links_anuncio', 'status', 'vendidos'],
    'clientes': ['nome', 'usuario', 'site', 'telefone', 'email', 'cpf', 'endereco', 'cidade', 'uf', 'cep', 'observacoes',
                 'anotacoes_internas', 'finalidade', 'base_legal', 'dados_permitidos_em', 'problema'],
    'pedidos': ['cliente_id', 'numero', 'site', 'data', 'total', 'frete', 'taxa', 'status', 'itens', 'rastreio', 'observacao'],
    'brindes': ['cliente_id', 'pedido_id', 'data', 'descricao', 'valor', 'anotacao'],
    'ocorrencias': ['cliente_id', 'pedido_id', 'data', 'tipo', 'descricao', 'provas', 'boletim', 'prejuizo', 'status'],
    'perguntas': ['site', 'cliente_nome', 'cliente_id', 'produto_id', 'texto', 'recebida', 'status', 'sugestao', 'fonte', 'confianca',
                  'resposta', 'respondida_em', 'enviado', 'envio_info', 'conversa_id'],
    'conhecimento': ['produto_id', 'pergunta_id', 'campo', 'valor', 'trecho', 'fonte_url', 'mesmo_produto', 'status'],
    'respostas_aprovadas': ['produto_id', 'intencao', 'pergunta_exemplo', 'texto', 'usos'],
    'objetivos': ['data', 'texto', 'destino', 'feito', 'ordem'],
    'vigias': ['nome', 'url', 'loja', 'preco_alvo', 'intervalo_h', 'ativo', 'status', 'nota'],
    'avisos': ['data', 'tipo', 'produto_id', 'site', 'texto', 'motivo', 'pode_ser_engano', 'status', 'contestacao'],
    'financeiro': ['data', 'tipo', 'categoria', 'valor', 'descricao', 'site', 'pedido_id', 'liberado'],
    'mercado': ['nome', 'origem', 'custo', 'preco_shopee', 'vendas_vistas', 'link_fornecedor', 'link_shopee', 'tipo', 'anatel',
                'anatel_nota', 'nota', 'status'],
    'marketing': ['produto_id', 'rede', 'tatica', 'titulo', 'roteiro', 'legenda', 'hashtags', 'sugestao_imagem', 'link', 'status', 'editado'],
    'missoes_especialistas': ['objetivo', 'produto_id', 'origem', 'estado', 'progresso', 'resumo', 'iniciado', 'concluido'],
    'execucoes_especialistas': ['missao_id', 'especialista', 'estado', 'entrada', 'saida', 'erro', 'iniciado', 'concluido'],
    'insumos_especialistas': ['missao_id', 'especialista', 'tipo', 'titulo', 'dados'],
}
JSON_COLS = {'atributos', 'fotos', 'sites', 'links_anuncio', 'itens', 'resumo', 'entrada', 'saida', 'dados'}
NUMEROS = {'sem_marca', 'estoque', 'estoque_min', 'problema', 'cliente_id', 'pedido_id', 'produto_id', 'pergunta_id', 'enviado', 'usos',
           'feito', 'ordem', 'ativo', 'pode_ser_engano', 'liberado', 'vendas_vistas', 'editado', 'vendidos', 'missao_id', 'progresso'}
REAIS = {'custo', 'preco', 'preco_promo', 'peso_g', 'comp_cm', 'larg_cm', 'alt_cm', 'total', 'frete', 'taxa', 'valor', 'prejuizo',
         'confianca', 'preco_alvo', 'intervalo_h', 'preco_shopee'}
COM_DATAS = {'produtos': ('criado', 'atualizado'), 'clientes': ('criado', 'atualizado'), 'marketing': ('criado', 'atualizado')}

# SQLite não acrescenta colunas novas com CREATE TABLE IF NOT EXISTS. Estas migrações
# são idempotentes e preservam os cadastros já existentes do Douglas.
MIGRACOES = {
    'clientes': {
        'anotacoes_internas': "TEXT DEFAULT ''",
        'finalidade': "TEXT DEFAULT 'atendimento e execução do pedido'",
        'base_legal': "TEXT DEFAULT 'execucao_pedido'",
        'dados_permitidos_em': "TEXT DEFAULT ''",
    },
}


def agora():
    return time.strftime('%Y-%m-%d %H:%M:%S')


def hoje():
    return time.strftime('%Y-%m-%d')


def _num(v, inteiro):
    if v in (None, ''):
        return None if not inteiro else 0
    if isinstance(v, bool):
        return int(v)
    s = str(v).strip().replace('R$', '').replace(' ', '')
    if ',' in s and '.' in s:
        s = s.replace('.', '').replace(',', '.')
    elif ',' in s:
        s = s.replace(',', '.')
    try:
        return int(float(s)) if inteiro else round(float(s), 2)
    except ValueError:
        raise ValueError(f'número inválido: {v!r}')


class Banco:
    def __init__(self, caminho):
        self.caminho = caminho
        os.makedirs(os.path.dirname(caminho), exist_ok=True)
        self.con = sqlite3.connect(caminho, check_same_thread=False, timeout=30)
        self.con.row_factory = sqlite3.Row
        self.con.execute('PRAGMA journal_mode=WAL')
        self.con.execute('PRAGMA foreign_keys=OFF')
        self.trava = threading.RLock()
        with self.trava:
            self.con.executescript(ESQUEMA)
            self._migrar()
            self.con.commit()

    def _migrar(self):
        for tabela, colunas in MIGRACOES.items():
            atuais = {r['name'] for r in self.con.execute(f'PRAGMA table_info({tabela})').fetchall()}
            for nome, definicao in colunas.items():
                if nome not in atuais:
                    self.con.execute(f'ALTER TABLE {tabela} ADD COLUMN {nome} {definicao}')

    # ------------------------------------------------------------------ básico
    def q(self, sql, args=()):
        with self.trava:
            return [self._dict(r) for r in self.con.execute(sql, args).fetchall()]

    def um(self, sql, args=()):
        r = self.q(sql, args)
        return r[0] if r else None

    def x(self, sql, args=()):
        with self.trava:
            c = self.con.execute(sql, args)
            self.con.commit()
            return c.lastrowid

    def _dict(self, r):
        d = dict(r)
        for k in JSON_COLS:
            if k in d and isinstance(d[k], str):
                try:
                    d[k] = json.loads(d[k] or 'null')
                except Exception:
                    pass
        return d

    def _limpar(self, tabela, dados):
        if tabela not in COLUNAS:
            raise ValueError('tabela não permitida: ' + str(tabela))
        out = {}
        for k, v in (dados or {}).items():
            if k not in COLUNAS[tabela]:
                continue
            if k in JSON_COLS and not isinstance(v, str):
                v = json.dumps(v, ensure_ascii=False)
            elif k in NUMEROS:
                v = _num(v, True)
            elif k in REAIS and not (tabela == 'conhecimento' and k == 'valor'):   # em "conhecimento" o valor é texto
                v = _num(v, False)
            elif v is not None and not isinstance(v, str):
                v = str(v)
            if isinstance(v, str):
                v = v[:20000]
            out[k] = v
        return out

    def inserir(self, tabela, dados):
        d = self._limpar(tabela, dados)
        cols = set(r[1] for r in self.con.execute(f'PRAGMA table_info({tabela})'))
        if 'criado' in cols:
            d['criado'] = agora()
        if 'atualizado' in cols:
            d['atualizado'] = agora()
        ks = list(d)
        return self.x(f'INSERT INTO {tabela}({",".join(ks)}) VALUES({",".join("?" * len(ks))})', [d[k] for k in ks])

    def atualizar(self, tabela, id_, dados):
        d = self._limpar(tabela, dados)
        if tabela in COM_DATAS:
            d['atualizado'] = agora()
        if not d:
            return 0
        ks = list(d)
        self.x(f'UPDATE {tabela} SET {",".join(k + "=?" for k in ks)} WHERE id=?', [d[k] for k in ks] + [int(id_)])
        return int(id_)

    def apagar(self, tabela, id_):
        if tabela not in COLUNAS:
            raise ValueError('tabela não permitida')
        self.x(f'DELETE FROM {tabela} WHERE id=?', (int(id_),))

    def pegar(self, tabela, id_):
        if tabela not in COLUNAS:
            raise ValueError('tabela não permitida')
        return self.um(f'SELECT * FROM {tabela} WHERE id=?', (int(id_),))

    def evento(self, tipo, texto):
        self.x('INSERT INTO eventos(data,tipo,texto) VALUES(?,?,?)', (agora(), tipo, str(texto)[:2000]))

    # ------------------------------------------------------------------ configuração
    def cfg(self, chave, padrao=None):
        r = self.um('SELECT valor FROM config WHERE chave=?', (chave,))
        if not r:
            return padrao
        try:
            return json.loads(r['valor'])
        except Exception:
            return r['valor']

    def cfg_gravar(self, chave, valor):
        self.x('INSERT INTO config(chave,valor) VALUES(?,?) ON CONFLICT(chave) DO UPDATE SET valor=excluded.valor',
               (chave, json.dumps(valor, ensure_ascii=False)))
