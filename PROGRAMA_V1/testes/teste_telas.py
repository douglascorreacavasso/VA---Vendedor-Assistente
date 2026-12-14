# -*- coding: utf-8 -*-
"""Teste das telas do VA no navegador: abre cada tela, clica em TODOS os botões, confere erros de página e da API,
roda o passo a passo (Tour.verificar) e o modo aula. Dados temporários (não mexe na loja real). Claude, 02/12/2026.
Uso: C:\\Python314\\python.exe testes\\teste_telas.py   (precisa do playwright)"""
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH', r'E:\PROJETOS\_COMUM\_FERRAMENTAS\ms-playwright')
from playwright.sync_api import sync_playwright  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
PROG = os.path.dirname(AQUI)
with socket.socket() as _porta_livre:
    _porta_livre.bind(('127.0.0.1', 0))
    PORTA = _porta_livre.getsockname()[1]
PY = r'E:\PROJETOS\_COMUM\_NUCLEO_ROBOS\.venv\Scripts\python.exe'
URL = f'http://127.0.0.1:{PORTA}/'
TELAS = ['gerente', 'perguntas', 'clientes', 'estoque', 'cadastro', 'mercado', 'pesquisa', 'vigia', 'anatel', 'avisos', 'dinheiro', 'marketing', 'agentes', 'config']
# botões que abrem coisas fora (link/arquivo) ou rodam internet: o teste confere só que existem
PULAR = ('m-py', 'm-link', 'v-ok', 'an-baixar', 'sh-autorizar', 'sh-code', 'sh-testar', 'sh-puxar', 'bt-video', 'aula-sair')
ACESSO = None


def api(acao, **d):
    corpo = {'acao': acao, **d}
    if ACESSO:
        corpo['_acesso'] = ACESSO
    req = urllib.request.Request(URL + 'api/va', data=json.dumps(corpo).encode(), headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def main():
    global ACESSO
    tmp = tempfile.mkdtemp(prefix='va_telas_')
    env = dict(os.environ, VA_DADOS=tmp, VA_PORTA=str(PORTA), VA_SEM_VIGIA='1', VA_SEM_NAVEGADOR='1',
               VA_PESQUISADOR_URL='http://127.0.0.1:9/api/pq', VA_PESQUISADOR_TIMEOUT='1',
               NUCLEO_GEP_DIR=os.path.join(tmp, 'gep'))
    proc = subprocess.Popen([PY, os.path.join(PROG, 'main.py'), '--sem-janela'], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    erros, falhas_api, cliques = [], [], 0
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(URL + 'api/ping', timeout=1)
                break
            except Exception:
                time.sleep(0.5)
        # proteção local e dados de exemplo para as telas terem o que mostrar
        ACESSO = api('privacidade_configurar', pin='2468', finalidade='atendimento e envio dos pedidos')['acesso']
        pid = api('produto_salvar', produto={'titulo': 'Fone Bluetooth TWS', 'tipo': 'eletronico', 'custo': 30, 'preco': 79.9, 'estoque': 3,
                                             'descricao': 'Fone sem fio. Bateria 5 horas.', 'atributos': {'voltagem': 'Bateria/USB'}})['id']
        c = api('cliente_salvar', cliente={'nome': 'Ana', 'usuario': 'ana'})['id']
        api('pedido_salvar', pedido={'cliente_id': c, 'numero': 'X1', 'data': '2026-11-01 10:00', 'total': 79.9, 'status': 'concluído',
                                     'itens': [{'produto_id': pid, 'titulo': 'Fone', 'qtd': 1, 'preco': 79.9}]})
        api('pedido_salvar', pedido={'cliente_id': c, 'numero': 'X2', 'data': '2026-11-20 10:00', 'total': 79.9, 'status': 'pago',
                                     'itens': [{'produto_id': pid, 'titulo': 'Fone', 'qtd': 1, 'preco': 79.9}]})
        api('pergunta_nova', texto='Qual a voltagem?', produto_id=pid)
        api('pergunta_nova', texto='É à prova d’água?', produto_id=pid)
        api('objetivo_salvar', texto='Cadastrar produtos', destino='cadastro')
        api('mercado_salvar', item={'nome': 'Mini projetor', 'custo': 100, 'preco_shopee': 220})
        api('aviso_ler', texto='Anúncio Fone Bluetooth TWS removido por falta de homologação Anatel')
        with sync_playwright() as pw:
            nav = pw.chromium.launch(args=['--no-proxy-server'])
            pg = nav.new_page(viewport={'width': 1440, 'height': 900})
            pg.on('pageerror', lambda e: erros.append('erro JS: ' + str(e)))
            pg.on('console', lambda m: m.type == 'error' and erros.append('console: ' + m.text))
            pg.on('response', lambda r: '/api/va' in r.url and r.status >= 500 and falhas_api.append(f'{r.status} {r.request.post_data[:80]}'))
            pg.on('dialog', lambda d: d.dismiss())
            pg.on('filechooser', lambda f: None)
            pg.add_init_script("localStorage.setItem('va_tutorial_feito','1')")
            pg.goto(URL, wait_until='domcontentloaded', timeout=30000)
            pg.wait_for_timeout(2500)
            pg.evaluate("token => VA.acessoClientes = token", ACESSO)
            pg.keyboard.press('Escape')                                # fecha a tela inicial
            for t in TELAS:
                pg.evaluate(f"VA.ir('{t}')")
                pg.wait_for_timeout(700)
                n = pg.locator('#tela button').count()
                for i in range(n):
                    pg.evaluate(f"VA.atual!=='{t}' && VA.ir('{t}')")
                    pg.wait_for_timeout(150)
                    bts = pg.locator('#tela button')
                    if i >= bts.count():
                        break
                    b = bts.nth(i)
                    try:
                        bid = b.get_attribute('id') or ''
                        if bid in PULAR or not b.is_visible() or b.is_disabled():
                            continue
                        b.click(timeout=2000)
                        cliques += 1
                        pg.wait_for_timeout(250)
                        for _ in range(3):                             # fecha o que abriu (modal, confirmação)
                            if pg.locator('.fundo-modal').count():
                                pg.keyboard.press('Escape')
                                pg.wait_for_timeout(120)
                    except Exception as e:
                        erros.append(f'{t} botão {i}: {str(e)[:120]}')
                print(f'tela {t}: {n} botões')
            faltam = pg.evaluate("Tour.verificar('principal')")
            print('passo a passo, alvos que faltam:', faltam)
            erros += [f'tour passo {f["i"]} sem alvo: {f.get("alvo")}' for f in faltam if not f.get('semAlvo')]
            pg.keyboard.press('Escape')
            # modo aula
            try:
                pg.evaluate('VA.Aula.entrar()')
                pg.wait_for_timeout(1200)
                ok = pg.locator('#faixa-aula').count() == 1
                print('modo aula abre:', ok)
                if not ok:
                    erros.append('modo aula não abriu')
                pg.keyboard.press('Escape')
                pg.evaluate("VA.ir('estoque')")
                pg.wait_for_timeout(600)
                aula_prod = pg.locator('#tela tbody tr').count()
                print('produtos fictícios no estoque da aula:', aula_prod)
                pg.evaluate('VA.Aula.sair()')
                pg.wait_for_timeout(800)
            except Exception as e:
                erros.append('modo aula: ' + str(e).splitlines()[0])
            pg.screenshot(path=os.path.join(tmp, 'gerente.png'))
            nav.close()
    finally:
        proc.terminate()
    print(f'\ncliques: {cliques} · erros: {len(erros)} · falhas da API: {len(falhas_api)}')
    for e in erros[:40] + falhas_api[:20]:
        print(' -', e)
    return 1 if erros or falhas_api else 0


if __name__ == '__main__':
    sys.exit(main())
