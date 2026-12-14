# -*- coding: utf-8 -*-
"""Cruzamento com a base pública de produtos homologados da Anatel (dados abertos).
Escrito pelo Claude em 02/12/2026.

- "Atualizar base da Anatel" baixa o arquivo público (ZIP com CSV) para DADOS\\anatel e importa para o banco local.
- A busca é local e rápida (por modelo, número de homologação ou palavras do nome).
- O veredito é uma AJUDA, não uma certeza: a base pode estar incompleta, e a Shopee usa um banco próprio que às vezes
  está desatualizado (bloqueia produto que está homologado). Por isso guardamos o número e a página da Anatel para contestar.
"""
import csv
import io
import os
import re
import time
import urllib.request
import zipfile

from .catalogo import PRECISA_ANATEL, norm

URL_PADRAO = 'https://www.anatel.gov.br/dadosabertos/paineis_de_dados/certificacao_de_produtos/produtos_certificados.zip'
CONSULTA = 'https://sistemas.anatel.gov.br/mosaico/sch/publicView/consultarProdutoHomologado.xhtml'

MAPA = [('numero', ['numero de homologacao', 'n homologacao', 'numero_homologacao', 'homologacao', 'certificado']),
        ('nome', ['nome comercial', 'nome_comercial', 'produto', 'tipo de produto', 'descricao']),
        ('modelo', ['modelo']), ('fabricante', ['fabricante', 'nome do fabricante', 'solicitante']),
        ('tipo', ['tipo do produto', 'tipo_produto', 'categoria', 'tipo']), ('situacao', ['situacao', 'status']),
        ('data', ['data da homologacao', 'data_homologacao', 'data'])]


def baixar_base(pasta, url=None, progresso=None):
    os.makedirs(pasta, exist_ok=True)
    destino = os.path.join(pasta, 'produtos_certificados.zip')
    req = urllib.request.Request(url or URL_PADRAO, headers={'User-Agent': 'Mozilla/5.0 VA-Vendedor-Assistente'})
    with urllib.request.urlopen(req, timeout=60) as r, open(destino + '.tmp', 'wb') as f:
        total = int(r.headers.get('Content-Length') or 0)
        feito = 0
        while True:
            b = r.read(1024 * 256)
            if not b:
                break
            f.write(b)
            feito += len(b)
            if progresso:
                progresso(feito, total)
    os.replace(destino + '.tmp', destino)
    return destino


def _colunas(cab):
    idx = {}
    n = [norm(c).replace('º', '').replace('°', '').strip() for c in cab]
    for campo, nomes in MAPA:
        for nome in nomes:
            for i, c in enumerate(n):
                if i not in idx.values() and (c == nome or nome in c):
                    idx[campo] = i
                    break
            if campo in idx:
                break
    return idx


def importar(banco, caminho):
    """aceita o ZIP oficial ou um CSV solto. Troca a base inteira (é uma cópia da Anatel, não dado do doug)."""
    def abrir_textos():
        if caminho.lower().endswith('.zip'):
            with zipfile.ZipFile(caminho) as z:
                for n in z.namelist():
                    if n.lower().endswith('.csv'):
                        yield n, z.read(n)
        else:
            with open(caminho, 'rb') as f:
                yield os.path.basename(caminho), f.read()
    total = 0
    with banco.trava:
        banco.con.execute('DELETE FROM anatel')
        for nome, bruto in abrir_textos():
            for cod in ('utf-8-sig', 'latin-1'):
                try:
                    txt = bruto.decode(cod)
                    break
                except UnicodeDecodeError:
                    continue
            amostra = txt[:5000]
            sep = ';' if amostra.count(';') > amostra.count(',') else ','
            leitor = csv.reader(io.StringIO(txt), delimiter=sep)
            cab = next(leitor, [])
            idx = _colunas(cab)
            if 'numero' not in idx and 'modelo' not in idx:
                continue
            lote = []
            for linha in leitor:
                g = lambda k: (linha[idx[k]].strip() if k in idx and idx[k] < len(linha) else '')
                lote.append((g('numero'), g('nome'), g('modelo'), g('fabricante'), g('tipo'), g('situacao'), g('data')))
                if len(lote) >= 5000:
                    banco.con.executemany('INSERT INTO anatel VALUES(?,?,?,?,?,?,?)', lote)
                    total += len(lote)
                    lote = []
            if lote:
                banco.con.executemany('INSERT INTO anatel VALUES(?,?,?,?,?,?,?)', lote)
                total += len(lote)
        banco.con.commit()
    banco.cfg_gravar('anatel_base', {'linhas': total, 'arquivo': caminho, 'importado': time.strftime('%Y-%m-%d %H:%M')})
    return {'linhas': total}


def buscar(banco, termo='', modelo='', numero='', limite=30):
    if numero:
        num = re.sub(r'\D', '', numero)
        return banco.q('SELECT * FROM anatel WHERE replace(replace(numero,"-",""),".","") LIKE ? LIMIT ?', (f'%{num}%', limite)), 'numero'
    if modelo and len(modelo.strip()) >= 3:
        r = banco.q('SELECT * FROM anatel WHERE modelo LIKE ? LIMIT ?', (f'%{modelo.strip()}%', limite))
        if r:
            return r, 'modelo'
    ws = [w for w in re.findall(r'[A-Za-z0-9\-]{3,}', termo or '') if norm(w) not in ('com', 'sem', 'para', 'fio', 'cor')][:5]
    if not ws:
        return [], 'nada'
    cond = ' AND '.join('(nome LIKE ? OR modelo LIKE ? OR fabricante LIKE ? OR tipo LIKE ?)' for _ in ws)
    args = []
    for w in ws:
        args += [f'%{w}%'] * 4
    return banco.q(f'SELECT * FROM anatel WHERE {cond} LIMIT ?', args + [limite]), 'palavras'


def precisa(nome, tipo=''):
    t = norm(nome + ' ' + tipo)
    return [p for p in PRECISA_ANATEL if norm(p) in t]


def cruzar(banco, nome, modelo='', numero='', tipo=''):
    motivos = precisa(nome, tipo)
    base = banco.cfg('anatel_base', None)
    achados, como = ([], 'sem_base')
    if base and base.get('linhas'):
        achados, como = buscar(banco, nome, modelo, numero)
    if achados and como in ('numero', 'modelo'):
        veredito, texto = 'homologado', f'Achei {len(achados)} registro(s) pelo {como}. Guarde o número para contestar bloqueio da Shopee.'
    elif not motivos and not numero:
        veredito, texto = 'nao_precisa', 'Pelo nome, não parece transmitir rádio nem ligar em rede/telefone: normalmente não pede homologação.'
    elif not base or not base.get('linhas'):
        veredito, texto = 'sem_base', 'Base da Anatel ainda não foi baixada: clique em "Atualizar base da Anatel" ou consulte no site.'
    elif achados:
        veredito, texto = 'parecidos', f'Achei {len(achados)} produto(s) parecido(s) pelo nome, mas não o modelo exato: confira antes de anunciar.'
    else:
        veredito, texto = 'sem_registro', 'Precisa de homologação (' + ', '.join(motivos[:3]) + ') e não achei registro: risco de bloqueio na Shopee.'
    return {'veredito': veredito, 'texto': texto, 'motivos': motivos, 'achados': achados[:15], 'consulta': CONSULTA,
            'aviso_shopee': 'Mesmo homologado, a Shopee pode bloquear quando o banco dela está desatualizado: '
                            'nesse caso conteste com o número e o print da consulta pública da Anatel.'}
