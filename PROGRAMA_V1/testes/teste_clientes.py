# -*- coding: utf-8 -*-
"""Fluxo real da aba Clientes em PC e celular, com dados temporários."""
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request

os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH', r'E:\PROJETOS\_COMUM\_FERRAMENTAS\ms-playwright')
from playwright.sync_api import sync_playwright  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
PROG = os.path.dirname(AQUI)
PY = r'E:\PROJETOS\_COMUM\_NUCLEO_ROBOS\.venv\Scripts\python.exe'
PORTA = 47998
URL = f'http://127.0.0.1:{PORTA}/'
RELATORIO = os.path.join(os.path.dirname(PROG), 'RELATORIOS', '2026-12-02_clientes')


def main():
    tmp = tempfile.mkdtemp(prefix='va_clientes_')
    os.makedirs(RELATORIO, exist_ok=True)
    env = dict(os.environ, VA_DADOS=tmp, VA_PORTA=str(PORTA), VA_SEM_VIGIA='1', VA_SEM_NAVEGADOR='1',
               NUCLEO_GEP_DIR=os.path.join(tmp, 'gep'))
    proc = subprocess.Popen([PY, os.path.join(PROG, 'main.py'), '--sem-janela'], env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    falhas = []

    def ok(nome, cond):
        print(('OK   ' if cond else 'FALHA') + ' ' + nome)
        if not cond:
            falhas.append(nome)

    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(URL + 'api/ping', timeout=1)
                break
            except Exception:
                time.sleep(.5)
        with sync_playwright() as pw:
            nav = pw.chromium.launch(args=['--no-proxy-server'])
            pg = nav.new_page(viewport={'width': 1440, 'height': 900})
            erros = []
            pg.on('pageerror', lambda e: erros.append(str(e)))
            pg.add_init_script("localStorage.setItem('va_tutorial_feito','1')")
            pg.goto(URL, wait_until='domcontentloaded', timeout=30000)
            pg.wait_for_timeout(1800)
            pg.keyboard.press('Escape')
            pg.evaluate("VA.ir('clientes'); undefined")
            pg.wait_for_selector('#pr-pin')
            ok('clientes pedem PIN antes de mostrar dados', pg.locator('#pr-pin').is_visible())
            pg.fill('#pr-finalidade', 'atendimento, envio e pós-venda dos pedidos')
            pg.fill('#pr-pin', '2468')
            pg.fill('#pr-pin2', '2468')
            pg.click('#pr-ok')
            pg.wait_for_selector('#cli-novo')
            token = pg.evaluate('VA.acessoClientes')
            ok('sessão local foi criada', bool(token))
            # A tentativa bloqueada anterior é o comportamento esperado; daqui em diante,
            # qualquer pageerror é defeito do fluxo já autorizado.
            erros.clear()

            def api(acao, **dados):
                corpo = {'acao': acao, '_acesso': token, **dados}
                req = urllib.request.Request(URL + 'api/va', data=json.dumps(corpo).encode(),
                                             headers={'Content-Type': 'application/json'})
                with urllib.request.urlopen(req, timeout=30) as resposta:
                    return json.loads(resposta.read().decode())

            pid = api('produto_salvar', produto={'titulo': 'Fone confortável', 'preco': 89.9, 'estoque': 5})['id']
            cid = api('cliente_salvar', cliente={'nome': 'Ana Cliente', 'usuario': 'ana', 'telefone': '11999990000',
                                                 'finalidade': 'atendimento e envio do pedido', 'base_legal': 'execucao_pedido',
                                                 'anotacoes_internas': 'Prefere embalagem discreta'})['id']
            for numero, data in [('A1', '2026-10-01 10:00'), ('A2', '2026-11-01 10:00')]:
                api('pedido_salvar', pedido={'cliente_id': cid, 'numero': numero, 'data': data, 'total': 89.9,
                                             'status': 'concluído', 'itens': [{'produto_id': pid, 'titulo': 'Fone confortável', 'qtd': 1, 'preco': 89.9}]})
            api('brinde_salvar', brinde={'cliente_id': cid, 'descricao': 'Chaveiro', 'anotacao': 'Enviado no pedido A2'})
            pg.evaluate("VA.ir('clientes')")
            pg.wait_for_selector('#cli-' + str(cid))
            ok('lista indica recompra', pg.locator('#cli-' + str(cid) + ' .et.ok').count() == 1)
            ok('lista mostra última compra e item', 'Fone confortável' in pg.locator('#cli-' + str(cid)).inner_text())
            pg.screenshot(path=os.path.join(RELATORIO, 'clientes_pc.png'), full_page=True)

            pg.click('#cli-' + str(cid))
            pg.wait_for_selector('[data-ab="pedidos"]')
            ok('ficha abre histórico, brindes e ocorrência', all(pg.locator('[data-ab="' + x + '"]').count() == 1 for x in ('pedidos', 'brindes', 'ocorr')))
            ok('anotação interna persistiu', pg.locator('[data-c="anotacoes_internas"]').input_value() == 'Prefere embalagem discreta')
            pg.screenshot(path=os.path.join(RELATORIO, 'ficha_cliente_pc.png'), full_page=True)
            pg.keyboard.press('Escape')

            pg.set_viewport_size({'width': 375, 'height': 812})
            pg.evaluate("VA.ir('clientes')")
            pg.wait_for_selector('#cli-' + str(cid))
            sem_horizontal = pg.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth')
            ok('celular sem rolagem horizontal', sem_horizontal)
            alturas = pg.locator('#tela button:visible').evaluate_all('(xs) => xs.map(x => x.getBoundingClientRect().height)')
            ok('alvos de toque da tela têm pelo menos 44 px', bool(alturas) and min(alturas) >= 43.5)
            pg.screenshot(path=os.path.join(RELATORIO, 'clientes_celular.png'), full_page=True)
            ok('sem erro JavaScript no fluxo', not erros)
            if erros:
                print('Erros JavaScript:', erros)
            if not sem_horizontal:
                print('Larguras:', pg.evaluate("({pagina:document.documentElement.scrollWidth, janela:document.documentElement.clientWidth, tela:document.querySelector('#tela').scrollWidth})"))
            nav.close()
    finally:
        proc.terminate()
    print(f'\n{len(falhas)} falha(s) · imagens em {RELATORIO}')
    return 1 if falhas else 0


if __name__ == '__main__':
    sys.exit(main())
