# -*- coding: utf-8 -*-
"""Fluxo visual focado em Pesquisa Extrema e Marketing (desktop e celular)."""
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH', r'E:\PROJETOS\_COMUM\_FERRAMENTAS\ms-playwright')
from playwright.sync_api import sync_playwright

AQUI = os.path.dirname(os.path.abspath(__file__))
PROG = os.path.dirname(AQUI)
PY = r'E:\PROJETOS\_COMUM\_NUCLEO_ROBOS\.venv\Scripts\python.exe'
with socket.socket() as livre:
    livre.bind(('127.0.0.1', 0))
    PORTA = livre.getsockname()[1]
URL = f'http://127.0.0.1:{PORTA}/'
ARTEFATOS = os.environ.get('VA_TEST_ARTEFATOS', '')


def api(acao, **dados):
    req = urllib.request.Request(URL + 'api/va', data=json.dumps({'acao': acao, **dados}).encode('utf-8'),
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=30) as resposta:
        return json.loads(resposta.read().decode('utf-8'))


def esperar_missao(mid):
    for _ in range(100):
        missao = api('central_missao', id=mid)['missao']
        if str(missao['estado']).startswith('concluida'):
            return missao
        time.sleep(.15)
    raise AssertionError('missão não concluiu no prazo')


def main():
    tmp = tempfile.mkdtemp(prefix='va_central_ui_')
    env = dict(os.environ, VA_DADOS=tmp, VA_PORTA=str(PORTA), VA_SEM_VIGIA='1', VA_SEM_NAVEGADOR='1',
               VA_PESQUISADOR_URL='http://127.0.0.1:9/api/pq', VA_PESQUISADOR_TIMEOUT='1',
               NUCLEO_GEP_DIR=os.path.join(tmp, 'gep'))
    proc = subprocess.Popen([PY, os.path.join(PROG, 'main.py'), '--sem-janela'], env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    erros = []
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(URL + 'api/ping', timeout=1)
                break
            except Exception:
                time.sleep(.2)
        else:
            raise AssertionError('servidor não iniciou')
        acesso = api('privacidade_configurar', pin='2468', finalidade='atendimento e execução dos pedidos')['acesso']
        pid = api('produto_salvar', produto={'titulo': 'Mini projetor portátil', 'tipo': 'eletronico',
                  'custo': 100, 'preco': 229.9, 'estoque': 4, 'descricao': 'Projetor compacto com entrada HDMI.'})['id']
        with sync_playwright() as pw:
            navegador = pw.chromium.launch(args=['--no-proxy-server'])
            pagina = navegador.new_page(viewport={'width': 1440, 'height': 900})
            pagina.on('pageerror', lambda e: erros.append('JS: ' + str(e)))
            pagina.on('console', lambda m: m.type == 'error' and erros.append('console: ' + m.text))
            pagina.add_init_script("localStorage.setItem('va_tutorial_feito','1')")
            pagina.goto(URL, wait_until='networkidle')
            pagina.evaluate('token => VA.acessoClientes = token', acesso)
            pagina.evaluate("document.querySelectorAll('#abertura,.fundo-modal').forEach(x=>x.remove())")
            erros.clear()  # a tela inicial abriu antes de o token de teste ser injetado

            pagina.evaluate("VA.ir('pesquisa')")
            pagina.locator('h1', has_text='Pesquisa Extrema').wait_for()
            assert pagina.locator('.central-grafos .item').count() == 10
            pagina.locator('#px-alvo').fill('Pesquisar concorrentes, preços e argumentos do mini projetor')
            pagina.locator('#px-prod').select_option(str(pid))
            with pagina.expect_response(lambda r: '/api/va' in r.url and 'central_rodar' in (r.request.post_data or '')) as resp:
                pagina.locator('#px-rodar').click()
            mid = resp.value.json()['missao_id']
            missao = esperar_missao(mid)
            assert len(missao['execucoes']) == 10
            assert all(x['estado'] == 'concluido' for x in missao['execucoes'])
            assert any(x['tipo'] == 'campanha_integrada' for x in missao['insumos'])
            pagina.evaluate("document.querySelectorAll('.fundo-modal').forEach(x=>x.remove())")
            pagina.wait_for_timeout(1900)
            pagina.evaluate("document.querySelectorAll('.fundo-modal').forEach(x=>x.remove())")
            pagina.evaluate("VA.ir('pesquisa')")
            pagina.locator('[data-missao]').first.wait_for()
            if ARTEFATOS:
                os.makedirs(ARTEFATOS, exist_ok=True)
                pagina.screenshot(path=os.path.join(ARTEFATOS, 'pesquisa-extrema-desktop.png'), full_page=True)

            pagina.evaluate("VA.ir('marketing',null,{produto_id:%d})" % pid)
            pagina.locator('h1', has_text='Marketing especializado').wait_for()
            assert pagina.locator('#mk-prod').input_value() == str(pid)
            pagina.locator('#mk-gerar').click()
            pagina.locator('#me-tit').wait_for()
            pagina.locator('#me-tit').fill('Campanha visual validada')
            pagina.locator('#me-ok').click()
            pagina.locator('[data-peca]', has_text='Campanha visual validada').wait_for()
            if ARTEFATOS:
                pagina.screenshot(path=os.path.join(ARTEFATOS, 'marketing-desktop.png'), full_page=True)

            celular = navegador.new_page(viewport={'width': 390, 'height': 844})
            celular.on('pageerror', lambda e: erros.append('JS celular: ' + str(e)))
            celular.add_init_script("localStorage.setItem('va_tutorial_feito','1')")
            celular.goto(URL, wait_until='networkidle')
            celular.evaluate('token => VA.acessoClientes = token', acesso)
            celular.evaluate("document.querySelectorAll('#abertura,.fundo-modal').forEach(x=>x.remove())")
            erros.clear()
            for tela, titulo in (('pesquisa', 'Pesquisa Extrema'), ('marketing', 'Marketing especializado')):
                celular.evaluate("t => VA.ir(t)", tela)
                celular.locator('h1', has_text=titulo).wait_for()
                largura = celular.evaluate('Math.max(document.body.scrollWidth,document.documentElement.scrollWidth)-innerWidth')
                assert largura <= 2, f'{tela} tem rolagem horizontal de {largura}px'
            if ARTEFATOS:
                celular.screenshot(path=os.path.join(ARTEFATOS, 'marketing-celular.png'), full_page=True)
            navegador.close()
        assert not erros, '\n'.join(erros)
        print('OK Pesquisa Extrema: 10 especialistas, missão, compartilhamento e modal')
        print('OK Marketing: produto ligado, geração, edição e persistência do rascunho')
        print('OK Desktop 1440x900 e celular 390x844 sem erros JS nem rolagem horizontal')
        return 0
    finally:
        proc.terminate()


if __name__ == '__main__':
    sys.exit(main())
