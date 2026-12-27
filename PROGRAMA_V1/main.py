# -*- coding: utf-8 -*-
"""VA · Vendedor Assistente (projeto 20) — a loja do doug num programa só (Shopee primeiro).
Escrito pelo Claude em 02/12/2026 a partir do feedback do doug de 02/12 sobre as telas de desenho (TELAS_V2).
Infraestrutura minha, não aprendizado do Nerael. Abre em janela própria (base comum _NUCLEO_ROBOS).

Uso:  VA.bat   |   python main.py --sem-janela   (só o servidor: http://127.0.0.1:47890/)
Dados: PROGRAMA_V1\\DADOS\\va.sqlite (clientes, pedidos, produtos…; nada sai do PC). Fotos: DADOS\\fotos.
Aprendizado (contrato GEP V1, nunca no cérebro): E:\\NERAEL_GEP\\va.gep.sqlite.
"""
"""Moldura Windows para a janela principal. Mantém cliente, eventos e menu do sistema."""
def janela_desktop(app):
    import sys
    if sys.platform != "win32":
        return app
    if hasattr(app, "winfo_id"):
        def attach():
            import ctypes as c
            root = c.windll.user32.GetAncestor(app.winfo_id(), 2)
            if root:
                _moldura_windows(root, app)
        app.bind("<Map>", lambda e: attach() if e.widget is app else None, add="+")
        app.after(60, attach)
    elif hasattr(app.events, "before_show"):
        def attach():
            if hasattr(app.native, "Handle"):
                _moldura_windows(int(app.native.Handle.ToInt64()), app)
        app.events.before_show += attach
    return app


def _moldura_windows(hwnd, owner):
    import ctypes as c
    from ctypes import wintypes as w
    import logging
    if getattr(owner, "_desktop_frame_hwnd", None) == hwnd:
        return
    u, g, cc = (c.WinDLL(x) for x in ("user32", "gdi32", "comctl32"))
    ptr, num, uint, rect = c.c_void_p, c.c_ssize_t, c.c_size_t, w.RECT
    callback = c.WINFUNCTYPE(num, ptr, w.UINT, uint, num, uint, uint)
    def api(lib, name, out, *types):
        fn = getattr(lib, name)
        fn.restype, fn.argtypes = out, types
        return fn
    forward = api(cc, "DefSubclassProc", num, ptr, w.UINT, uint, num)
    install = api(cc, "SetWindowSubclass", w.BOOL, ptr, callback, uint, uint)
    remove = api(cc, "RemoveWindowSubclass", w.BOOL, ptr, callback, uint)
    region = api(u, "SetWindowRgn", c.c_int, ptr, ptr, w.BOOL)
    rounded = api(g, "CreateRoundRectRgn", ptr, *([c.c_int] * 6))
    box = api(g, "CreateRectRgn", ptr, *([c.c_int] * 4))
    union = api(g, "CombineRgn", c.c_int, ptr, ptr, ptr, c.c_int)
    delete = api(g, "DeleteObject", w.BOOL, ptr)
    zoom = api(u, "IsZoomed", w.BOOL, ptr)
    iconic = api(u, "IsIconic", w.BOOL, ptr)
    bounds = api(u, "GetWindowRect", w.BOOL, ptr, c.POINTER(rect))
    dc_for = api(u, "GetWindowDC", ptr, ptr)
    release = api(u, "ReleaseDC", c.c_int, ptr, ptr)
    paint = api(u, "FillRect", c.c_int, ptr, c.POINTER(rect), ptr)
    brush = api(g, "CreateSolidBrush", ptr, w.DWORD)
    font = api(g, "GetStockObject", ptr, c.c_int)
    select = api(g, "SelectObject", ptr, ptr, ptr)
    text = api(u, "DrawTextW", c.c_int, ptr, w.LPCWSTR, c.c_int, c.POINTER(rect), w.UINT)
    color = api(g, "SetTextColor", w.DWORD, ptr, w.DWORD)
    mode = api(g, "SetBkMode", c.c_int, ptr, c.c_int)
    title = api(u, "GetWindowTextW", c.c_int, ptr, w.LPWSTR, c.c_int)
    post = api(u, "PostMessageW", w.BOOL, ptr, w.UINT, uint, num)
    style = api(u, "GetWindowLongW", w.LONG, ptr, c.c_int)
    position = api(u, "SetWindowPos", w.BOOL, ptr, ptr, *([c.c_int] * 5))
    dpi = api(u, "GetDpiForWindow", w.UINT, ptr) if hasattr(u, "GetDpiForWindow") else lambda h: 96
    adjust = api(u, "AdjustWindowRectExForDpi", w.BOOL, c.POINTER(rect), w.DWORD, w.BOOL, w.DWORD, w.UINT) if hasattr(u, "AdjustWindowRectExForDpi") else None
    classic = api(u, "AdjustWindowRectEx", w.BOOL, c.POINTER(rect), w.DWORD, w.BOOL, w.DWORD)
    last = None

    def frame(h, msg, wp, lp, ident, data):
        nonlocal last
        try:
            if msg == 0x82:  # WM_NCDESTROY
                remove(h, proc, ident)
            elif msg in (0x83, 5, 0x85, 0x86, 0x84, 0xa1, 0xae, 0xaf):
                flags = style(h, -16)
                if flags & 0xc00000 != 0xc00000 or iconic(h) or u.GetMenu(w.HWND(h)):
                    return forward(h, msg, wp, lp)
                scale = (dpi(h) or 96) / 96
                full = bool(zoom(h))
                edge = round((8 if full else 3) * scale)
                bar, button, radius = round(27*scale), round(42*scale), round(14*scale)
                # Preserve native client margins. WinForms uses these to recover RestoreBounds.
                if not full:
                    margins = rect()
                    args = (c.byref(margins), flags, False, style(h, -20))
                    valid = adjust(*args, dpi(h) or 96) if adjust else classic(*args)
                    if valid and margins.right > 0 and -margins.top > margins.right:
                        edge = margins.right
                        bar = -margins.top - edge
                if msg == 0x83 and lp:  # WM_NCCALCSIZE
                    r = c.cast(lp, c.POINTER(rect)).contents
                    r.left += edge
                    r.right -= edge
                    r.top += edge + bar
                    r.bottom -= edge
                    return 0
                r = rect()
                bounds(h, c.byref(r))
                width, height = r.right-r.left, r.bottom-r.top
                if msg == 5 and width > 60 and height > 60:
                    key = (width, height, full, radius)
                    if last != key:
                        last = key
                        if full:
                            region(h, None, True)
                        else:
                            top = rounded(0, 0, width+1, height+1, radius*2, radius*2)
                            bottom = box(0, radius, width, height)
                            if top and bottom and union(top, top, bottom, 2) and region(h, top, True):
                                top = None  # Windows owns the region after success.
                            if top:
                                delete(top)
                            if bottom:
                                delete(bottom)
                elif msg in (0x85, 0x86, 0xae, 0xaf):
                    dc = dc_for(h)
                    if dc:
                        bg = brush(0x261a10)
                        old = select(dc, font(17))
                        try:
                            for band in ((0,0,width,edge+bar),(0,edge+bar,edge,height),
                                         (width-edge,edge+bar,width,height),(edge,height-edge,width-edge,height)):
                                paint(dc, c.byref(rect(*band)), bg)
                            mode(dc, 1)
                            color(dc, 0xefe5da)
                            caption = c.create_unicode_buffer(300)
                            title(h, caption, len(caption))
                            right = width-edge
                            text(dc, caption.value, -1, c.byref(rect(radius,edge,right-3*button,edge+bar)), 0x8824)
                            for i, label in enumerate(("×", "❐" if full else "□", "–")):
                                x = right-(i+1)*button
                                text(dc, label, -1, c.byref(rect(x,edge,x+button,edge+bar)), 0x25)
                        finally:
                            select(dc, old)
                            delete(bg)
                            release(h, dc)
                    return 1 if msg == 0x86 else 0
                elif msg == 0x84:  # WM_NCHITTEST
                    x, y = c.c_short(lp).value-r.left, c.c_short(lp >> 16).value-r.top
                    if not full and flags & 0x40000:
                        side = -1 if x < edge else 1 if x >= width-edge else 0
                        if y < edge:
                            return 13 if side < 0 else 14 if side > 0 else 12
                        if y >= height-edge:
                            return 16 if side < 0 else 17 if side > 0 else 15
                        if side:
                            return 10 if side < 0 else 11
                    if y < edge + bar:
                        slot = (width-edge-1-x) // button
                        if slot == 0:
                            return 20
                        if slot == 1 and flags & 0x10000:
                            return 9
                        if slot == 2 and flags & 0x20000:
                            return 8
                        return 2
                    return 1
                elif msg == 0xa1 and wp in (8,9,20):
                    post(h, 0x112, {8:0xf020, 9:0xf120 if full else 0xf030, 20:0xf060}[wp], 0)
                    return 0
        except Exception:
            logging.exception("Falha na moldura da janela")
        return forward(h, msg, wp, lp)

    proc = callback(frame)
    if install(hwnd, proc, 311, 0):
        owner._desktop_frame_ref = proc
        owner._desktop_frame_hwnd = hwnd
        position(hwnd, None, 0, 0, 0, 0, 0x37)



def _rodar_com_topo(programa, sem_janela=False):
    import sys
    if sem_janela or sys.platform != "win32":
        return programa.rodar(sem_janela=sem_janela)
    try:
        import webview
    except ImportError:
        return programa.rodar(sem_janela=sem_janela)
    criar = webview.create_window
    def primeira(*args, **kwargs):
        # Só a janela inicial. Preservar pop-ups e o núcleo compartilhado.
        webview.create_window = criar
        return janela_desktop(criar(*args, **kwargs))
    webview.create_window = primeira
    try:
        return programa.rodar(sem_janela=sem_janela)
    finally:
        if webview.create_window is primeira:
            webview.create_window = criar


import base64
import hashlib
import hmac
import os
import secrets
import sys
import threading
import time
import traceback
import webbrowser

AQUI = os.path.dirname(os.path.abspath(__file__))
_aqui_real = os.path.realpath(AQUI)
_nucleos = [
    os.environ.get('NUCLEO_ROBOS_DIR', ''),
    os.path.abspath(os.path.join(_aqui_real, '..', '..', '_COMUM', '_NUCLEO_ROBOS')),
    os.path.abspath(os.path.join(_aqui_real, '..', '..', '..', 'PROJETOS', '_COMUM', '_NUCLEO_ROBOS')),
]
NUCLEO = next((p for p in _nucleos if p and os.path.isfile(os.path.join(p, 'nucleo_app.py'))), _nucleos[1])
sys.path.insert(0, NUCLEO)
sys.path.insert(0, AQUI)
from nucleo_app import Programa, preparar_saida_sem_console, ja_aberto, janela_edge  # noqa: E402,F401
from va import agentes as AG  # noqa: E402
from va import anatel as AN  # noqa: E402
from va import marketing as MK  # noqa: E402
from va import midia as MD  # noqa: E402
from va import respostas as RS  # noqa: E402
from va import shopee as SH  # noqa: E402
from va import catalogo as CT  # noqa: E402
from va.banco import Banco, agora, hoje  # noqa: E402
from va.central import CentralEspecialistas  # noqa: E402

PORTA = int(os.environ.get('VA_PORTA', '47890'))
VERSAO = '1.0'
CFG_LIVRE = {'texto_envio', 'saudacao', 'despedida', 'margem_alvo', 'cotacao_dolar', 'prazo_paraguai', 'prazo_aliexpress', 'saldo_inicial',
             'sites', 'shopee', 'nome_loja', 'link_loja', 'baixar_estoque_ao_vender', 'vigia_ocioso', 'anatel_url', 'visual'}
SEGREDOS = ('partner_key', 'access_token', 'refresh_token')
ACOES_CLIENTES_PROTEGIDAS = {
    'clientes', 'cliente', 'cliente_salvar', 'cliente_apagar', 'cliente_ficha',
    'pedido_salvar', 'pedido_apagar', 'brinde_salvar', 'brinde_apagar',
    'ocorrencia_salvar', 'ocorrencia_apagar', 'importar_pedidos', 'sentinela',
}
BASES_DADOS_PESSOAIS = {'execucao_pedido', 'consentimento', 'obrigacao_legal', 'interesse_legitimo'}
SESSAO_CLIENTES_SEGUNDOS = 30 * 60
ITERACOES_PIN = 200_000


class ProgramaVA(Programa):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        if os.environ.get('VA_DADOS'):                         # testes isolados: não sujam os dados reais
            self.dados = os.environ['VA_DADOS']
            self.saida = os.path.join(self.dados, 'SAIDA')
            os.makedirs(self.saida, exist_ok=True)
        self.fotos = os.path.join(self.dados, 'fotos')
        os.makedirs(self.fotos, exist_ok=True)
        self.b = self.b_real = Banco(os.path.join(self.dados, 'va.sqlite'))
        self.central = CentralEspecialistas(self)
        self.b_aula = None
        self.tarefa = {'anatel': None}
        self._acessos_clientes = {}
        self._tentativas_pin = []
        self._iniciar_padroes()
        if not os.environ.get('VA_SEM_VIGIA'):
            threading.Thread(target=self._vigia_ocioso, daemon=True).start()

    def _iniciar_padroes(self):
        b = self.b
        for k, v in (('saudacao', 'Olá! '), ('despedida', ' Qualquer dúvida, estou à disposição!'), ('margem_alvo', 30),
                     ('cotacao_dolar', 5.4), ('prazo_paraguai', 10), ('prazo_aliexpress', 30), ('saldo_inicial', 0),
                     ('texto_envio', 'Enviamos em até 2 dias úteis após a confirmação do pagamento; o prazo de entrega aparece na página do produto.'),
                     ('vigia_ocioso', True), ('baixar_estoque_ao_vender', True)):
            if b.cfg(k) is None:
                b.cfg_gravar(k, v)

    # ------------------------------------------------------------------ fotos e arquivos
    def criar_servidor(self):
        srv = super().criar_servidor()
        Base = srv.RequestHandlerClass
        prog = self

        class ComFotos(Base):
            def do_GET(self):
                from urllib.parse import unquote, urlparse
                p = unquote(urlparse(self.path).path)
                if p.startswith('/fotos/'):
                    alvo = os.path.realpath(os.path.join(prog.fotos, p[len('/fotos/'):]))
                    if not alvo.startswith(os.path.realpath(prog.fotos) + os.sep) or not os.path.isfile(alvo):
                        return self._responder(404, {'erro': 'arquivo não encontrado'})
                    ext = os.path.splitext(alvo)[1].lower()
                    tipo = {'.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.gif': 'image/gif',
                            '.mp4': 'video/mp4', '.webm': 'video/webm', '.mov': 'video/quicktime'}.get(ext, 'application/octet-stream')
                    with open(alvo, 'rb') as f:
                        return self._responder(200, f.read(), tipo)
                return super().do_GET()
        srv.RequestHandlerClass = ComFotos
        return srv

    # ------------------------------------------------------------------ aprendizado (GEP)
    def aprender(self, entrada, nos, arestas=(), origem='uso_programa'):
        try:
            self.gep.pedir({'acao': 'episodio', 'entrada': entrada, 'origem': origem,
                            'nos': [{'nome': n[0], 'texto': n[1], 'camada': n[2] if len(n) > 2 else 'loja'} for n in nos],
                            'arestas': [{'de': a[0], 'para': a[1], 'tipo': a[2] if len(a) > 2 else 'gera'} for a in arestas]}, espera=5)
        except Exception:
            pass                                    # sem o E: o programa segue, só não aprende

    # ------------------------------------------------------------------ vigia em segundo plano (momento ocioso)
    def _vigia_ocioso(self):
        time.sleep(40)
        while True:
            try:
                if self.b_real.cfg('vigia_ocioso', True):
                    for vid in AG.vigias_vencidos(self.b_real)[:3]:
                        AG.rodar_vigia(self.b_real, vid)
                        time.sleep(20)
                    cfg = self.b_real.cfg('shopee', {}) or {}
                    if SH.ShopeeAPI(cfg).pronto()[0] and cfg.get('puxar_auto'):
                        self._puxar_shopee()
            except Exception:
                traceback.print_exc()
            time.sleep(600)

    def _puxar_shopee(self):
        api = SH.ShopeeAPI(self.b.cfg('shopee', {}) or {})
        r = api.pedidos(7)
        lista = (r.get('response') or {}).get('order_list') or []
        self.b.evento('shopee', f'{len(lista)} pedidos lidos pela API')
        return {'pedidos_lidos': len(lista), 'resposta': r.get('response')}

    # ------------------------------------------------------------------ rotas
    def api(self, rota, d):
        if rota != '/api/va':
            return super().api(rota, d)
        acao = str(d.get('acao', ''))
        if acao in ACOES_CLIENTES_PROTEGIDAS:
            self._exigir_acesso_clientes(d.get('_acesso'))
        f = getattr(self, 'a_' + acao.replace('.', '_'), None)
        if not f:
            raise ValueError('ação desconhecida: ' + acao)
        return f(d)

    # ---- privacidade dos clientes (PIN local + sessão apenas em memória)
    @staticmethod
    def _hash_pin(pin, sal):
        return hashlib.pbkdf2_hmac('sha256', str(pin).encode('utf-8'), bytes.fromhex(sal), ITERACOES_PIN).hex()

    def _novo_acesso_clientes(self):
        agora_mono = time.monotonic()
        self._acessos_clientes = {k: v for k, v in self._acessos_clientes.items() if v > agora_mono}
        token = secrets.token_urlsafe(32)
        self._acessos_clientes[token] = agora_mono + SESSAO_CLIENTES_SEGUNDOS
        return token

    def _exigir_acesso_clientes(self, token):
        vence = self._acessos_clientes.get(str(token or ''))
        if not vence or vence <= time.monotonic():
            raise ValueError('dados pessoais bloqueados; desbloqueie a aba Clientes com o PIN local')
        self._acessos_clientes[str(token)] = time.monotonic() + SESSAO_CLIENTES_SEGUNDOS

    def a_privacidade_estado(self, d):
        cfg = self.b_real.cfg('_privacidade_clientes', {}) or {}
        return {'configurado': bool(cfg.get('hash')), 'sessao_minutos': SESSAO_CLIENTES_SEGUNDOS // 60,
                'finalidade_padrao': cfg.get('finalidade', 'atendimento e execução dos pedidos')}

    def a_privacidade_configurar(self, d):
        atual = self.b_real.cfg('_privacidade_clientes', {}) or {}
        if atual.get('hash'):
            raise ValueError('o PIN já foi configurado; use o PIN atual para desbloquear')
        pin = str(d.get('pin', '')).strip()
        finalidade = str(d.get('finalidade', '')).strip()
        if len(pin) < 4 or not pin.isdigit():
            raise ValueError('crie um PIN numérico com pelo menos 4 dígitos')
        if len(finalidade) < 5:
            raise ValueError('informe a finalidade legítima do uso dos dados')
        sal = secrets.token_hex(16)
        self.b_real.cfg_gravar('_privacidade_clientes', {'sal': sal, 'hash': self._hash_pin(pin, sal), 'finalidade': finalidade})
        self.b_real.evento('privacidade', 'proteção por PIN dos dados de clientes configurada')
        return {'acesso': self._novo_acesso_clientes(), 'sessao_minutos': SESSAO_CLIENTES_SEGUNDOS // 60}

    def a_privacidade_entrar(self, d):
        agora_mono = time.monotonic()
        self._tentativas_pin = [t for t in self._tentativas_pin if agora_mono - t < 60]
        if len(self._tentativas_pin) >= 5:
            raise ValueError('muitas tentativas; espere um minuto e tente de novo')
        cfg = self.b_real.cfg('_privacidade_clientes', {}) or {}
        if not cfg.get('hash'):
            raise ValueError('a proteção dos dados de clientes ainda não foi configurada')
        calculado = self._hash_pin(str(d.get('pin', '')).strip(), cfg['sal'])
        if not hmac.compare_digest(calculado, cfg['hash']):
            self._tentativas_pin.append(agora_mono)
            raise ValueError('PIN incorreto')
        self._tentativas_pin.clear()
        self.b_real.evento('privacidade', 'dados de clientes desbloqueados localmente')
        return {'acesso': self._novo_acesso_clientes(), 'sessao_minutos': SESSAO_CLIENTES_SEGUNDOS // 60}

    def a_privacidade_sair(self, d):
        self._acessos_clientes.pop(str(d.get('_acesso', '')), None)
        return {'ok': True}

    # ---- modo aula (jogo, dados fictícios em banco separado)
    def a_modo(self, d):
        from va import aula as AU
        if d.get('modo') == 'aula':
            if self.b_aula is None:
                self.b_aula = AU.abrir(self.dados)
            self.b = self.b_aula
        else:
            self.b = self.b_real
        return {'modo': 'aula' if self.b is self.b_aula else 'real'}

    def a_modo_atual(self, d):
        return {'modo': 'aula' if self.b_aula is not None and self.b is self.b_aula else 'real'}

    def a_aula(self, d):
        from va import aula as AU
        if self.b_aula is None:
            self.b_aula = AU.abrir(self.dados)
        return AU.estado(self.b_aula, self.b_real)

    def a_aula_conferir(self, d):
        from va import aula as AU
        if self.b_aula is None:
            raise ValueError('entre no modo aula primeiro')
        return AU.conferir(self.b_aula, self.b_real, d.get('id'))

    def a_aula_zerar(self, d):
        from va import aula as AU
        if self.b_aula is not None:
            self.b_aula.con.close()
        self.b_aula = AU.abrir(self.dados, recomecar=True)
        self.b = self.b_aula
        return {'ok': True}

    # ---- gerente
    def a_painel(self, d):
        r = AG.painel(self.b)
        r['shopee_ok'] = SH.ShopeeAPI(self.b.cfg('shopee', {}) or {}).pronto()[0]
        r['aprende'] = self.gep.ok
        return r

    def a_objetivo_salvar(self, d):
        o = {'texto': str(d.get('texto', '')).strip(), 'destino': d.get('destino', ''), 'data': d.get('data') or hoje()}
        if not o['texto']:
            raise ValueError('escreva o objetivo')
        if d.get('id'):
            return {'id': self.b.atualizar('objetivos', d['id'], o)}
        o['ordem'] = (self.b.um('SELECT MAX(ordem) m FROM objetivos WHERE data=?', (o['data'],)) or {}).get('m') or 0
        o['ordem'] += 1
        return {'id': self.b.inserir('objetivos', o)}

    def a_objetivo_feito(self, d):
        self.b.atualizar('objetivos', d['id'], {'feito': 1 if d.get('feito', True) else 0})
        return {'ok': True}

    def a_objetivo_apagar(self, d):
        self.b.apagar('objetivos', d['id'])
        return {'ok': True}

    def a_objetivo_ordem(self, d):
        for i, oid in enumerate(d.get('ids', [])):
            self.b.atualizar('objetivos', oid, {'ordem': i})
        return {'ok': True}

    # ---- catálogo e categorias
    def a_catalogo(self, d):
        return {'tipos': CT.TIPOS, 'campos_base': CT.CAMPOS_BASE, 'sites': AG.sites_cfg(self.b), 'categorias': CT.CATEGORIAS
                + [r['categoria'] for r in self.b.q('SELECT DISTINCT categoria FROM categorias_aprendidas') if r['categoria'] not in CT.CATEGORIAS],
                'origens': ['paraguai', 'aliexpress', 'nacional', 'shein/temu', 'outro']}

    def a_sugerir(self, d):
        apr = [(r['palavra'], r['categoria'], r['peso']) for r in self.b.q('SELECT * FROM categorias_aprendidas')]
        tipo, cats, anat, motivos = CT.sugerir(d.get('titulo', ''), apr)
        return {'tipo': tipo, 'categorias': cats, 'precisa_anatel': anat, 'motivos': motivos}

    def a_procurar_categoria(self, d):
        extras = [r['categoria'] for r in self.b.q('SELECT DISTINCT categoria FROM categorias_aprendidas')]
        return {'categorias': CT.procurar_categoria(d.get('texto', ''), extras)}

    def _aprender_categoria(self, titulo, categoria):
        if not categoria:
            return
        for w in set(RS.palavras(titulo)):
            if len(w) > 3:
                self.b.x('INSERT INTO categorias_aprendidas(palavra,categoria,peso) VALUES(?,?,1) '
                         'ON CONFLICT(palavra,categoria) DO UPDATE SET peso=peso+1', (w, categoria))

    # ---- produtos
    def a_estoque(self, d):
        return AG.estoque_resumo(self.b)

    def a_produto(self, d):
        p = self.b.pegar('produtos', d['id'])
        if not p:
            raise ValueError('produto não existe')
        p['calc'] = CT.lucro(p['preco'], p['custo'], 'shopee', AG.sites_cfg(self.b))
        return p

    def a_produto_salvar(self, d):
        dados = d.get('produto') or {}
        if not str(dados.get('titulo', '')).strip():
            raise ValueError('falta o nome do produto')
        if d.get('id'):
            pid = self.b.atualizar('produtos', d['id'], dados)
            novo = False
        else:
            dados.setdefault('status', 'ativo')
            pid = self.b.inserir('produtos', dados)
            novo = True
            ref = d.get('ref_fotos')
            if ref and ref != str(pid):                 # fotos subidas antes de ter id: troca a pasta
                ant = os.path.join(self.fotos, ref)
                if os.path.isdir(ant):
                    os.replace(ant, os.path.join(self.fotos, str(pid)))
                    p = self.b.pegar('produtos', pid)
                    conv = lambda x: x.replace(ref + '/', f'{pid}/', 1) if isinstance(x, str) else x
                    self.b.atualizar('produtos', pid, {'fotos': [conv(x) for x in p['fotos'] or []], 'video': conv(p['video']),
                                                       'gif': conv(p['gif'])})
        self._aprender_categoria(dados.get('titulo', ''), dados.get('categoria', ''))
        p = self.b.pegar('produtos', pid)
        self.aprender(f"cadastro: {p['titulo']}", [(f"produto:{pid}", p['titulo']), (f"categoria:{p['categoria']}", p['categoria']),
                                                   (f"tipo:{p['tipo']}", p['tipo'])], [(0, 1, 'eh'), (0, 2, 'eh')])
        self.b.evento('produto', ('novo: ' if novo else 'editado: ') + p['titulo'])
        cz = AN.cruzar(self.b, p['titulo'], p['modelo'], p['homologacao'], p['tipo'])
        return {'id': pid, 'novo': novo, 'anatel': cz}

    def a_produto_status(self, d):
        st = d.get('status')
        if st not in ('ativo', 'pausado', 'apagado', 'rascunho'):
            raise ValueError('situação inválida')
        p = self.b.pegar('produtos', d['id'])
        self.b.atualizar('produtos', d['id'], {'status': st})
        envio = self._mandar_loja('pausar' if st in ('pausado', 'apagado') else 'reativar', p)
        self.b.evento('produto', f"{p['titulo']}: {p['status']} → {st}")
        return {'ok': True, 'loja': envio}

    def a_produto_apagar_de_vez(self, d):
        p = self.b.pegar('produtos', d['id'])
        if not p or p['status'] != 'apagado':
            raise ValueError('só apaga de vez o que já está na lixeira')
        envio = self._mandar_loja('apagar', p)
        self.b.apagar('produtos', d['id'])
        self.b.evento('produto', f"apagado de vez: {p['titulo']}")
        return {'ok': True, 'loja': envio}

    def a_produto_duplicar(self, d):
        p = self.b.pegar('produtos', d['id'])
        p['titulo'] = p['titulo'] + ' (cópia)'
        p['status'] = 'rascunho'
        return {'id': self.b.inserir('produtos', p)}

    def a_produto_rapido(self, d):
        """muda só preço ou estoque direto na lista (sem abrir o cadastro)."""
        campos = {k: d[k] for k in ('preco', 'estoque', 'custo', 'preco_promo') if k in d}
        self.b.atualizar('produtos', d['id'], campos)
        p = self.b.pegar('produtos', d['id'])
        envio = self._mandar_loja('estoque' if 'estoque' in campos else 'preco', p)
        return {'ok': True, 'calc': CT.lucro(p['preco'], p['custo'], 'shopee', AG.sites_cfg(self.b)), 'loja': envio}

    def _mandar_loja(self, acao, p):
        """com a API ligada, manda à Shopee; sem ela, guarda na fila de saída para fazer na Central do Vendedor."""
        item = (p.get('links_anuncio') or {}).get('shopee_item_id')
        api = SH.ShopeeAPI(self.b.cfg('shopee', {}) or {})
        if api.pronto()[0] and item:
            try:
                if acao in ('pausar', 'reativar'):
                    api.pausar(item, acao == 'pausar')
                elif acao == 'apagar':
                    api.apagar(item)
                elif acao == 'estoque':
                    api.mudar_estoque(item, p['estoque'])
                elif acao == 'preco':
                    api.mudar_preco(item, p['preco'])
                return {'enviado': True}
            except Exception as e:
                erro = str(e)
        else:
            erro = 'Shopee ainda não conectada (Configurações)'
        self.b.x('INSERT INTO fila_saida(criado,site,acao,dados,status,resultado) VALUES(?,?,?,?,?,?)',
                 (agora(), 'shopee', acao, f"{p['id']}|{p['titulo']}", 'manual', erro))
        return {'enviado': False, 'motivo': erro}

    def a_arquivo(self, d):
        rel = MD.salvar_arquivo(self.fotos, d.get('ref') or 'novo', d.get('data_url', ''), d.get('nome', ''))
        if rel.lower().endswith(('.mov', '.webm')):
            rel = MD.converter_video(self.fotos, rel)
        return {'rel': rel, 'url': '/fotos/' + rel}

    def a_mini_video(self, d):
        r = MD.mini_video(self.fotos, d.get('fotos') or [], d.get('ref') or 'novo', float(d.get('segundos', 1.6)))
        return {**r, 'url_video': '/fotos/' + r['video'], 'url_gif': ('/fotos/' + r['gif']) if r['gif'] else ''}

    # ---- clientes
    def a_clientes(self, d):
        clientes = AG.lista_clientes(self.b, d.get('busca', ''), d.get('filtro', ''))
        # A grade precisa de métricas, não de CPF, endereço, telefone ou anotações.
        privados = {'cpf', 'telefone', 'email', 'endereco', 'cep', 'observacoes', 'anotacoes_internas'}
        return {'clientes': [{k: v for k, v in c.items() if k not in privados} for c in clientes]}

    def a_cliente(self, d):
        c = self.b.pegar('clientes', d['id'])
        if not c:
            raise ValueError('cliente não existe')
        self.b.evento('privacidade', f'ficha de cliente #{int(c["id"])} consultada')
        return {'ficha': AG.ficha_cliente(self.b, c),
                'pedidos': self.b.q('SELECT * FROM pedidos WHERE cliente_id=? ORDER BY data DESC', (c['id'],)),
                'brindes': self.b.q('SELECT * FROM brindes WHERE cliente_id=? ORDER BY data DESC', (c['id'],)),
                'ocorrencias': self.b.q('SELECT * FROM ocorrencias WHERE cliente_id=? ORDER BY data DESC', (c['id'],)),
                'alerta': AG.sentinela_golpe(self.b, c['id'])}

    def a_cliente_salvar(self, d):
        c = d.get('cliente') or {}
        if not (str(c.get('nome', '')).strip() or str(c.get('usuario', '')).strip()):
            raise ValueError('preencha o nome ou o usuário')
        base = str(c.get('base_legal', 'execucao_pedido')).strip()
        if base not in BASES_DADOS_PESSOAIS:
            raise ValueError('selecione uma base permitida para guardar os dados pessoais')
        tem_dado_pessoal = any(str(c.get(k, '')).strip() for k in ('cpf', 'telefone', 'email', 'endereco', 'cidade', 'uf', 'cep'))
        if tem_dado_pessoal and len(str(c.get('finalidade', '')).strip()) < 5:
            raise ValueError('informe por que estes dados pessoais são necessários')
        if tem_dado_pessoal and not c.get('dados_permitidos_em'):
            c['dados_permitidos_em'] = hoje()
        cid = self.b.atualizar('clientes', d['id'], c) if d.get('id') else self.b.inserir('clientes', c)
        self.b.evento('privacidade', f'dados do cliente #{int(cid)} salvos para {str(c.get("finalidade", ""))[:80]}')
        return {'id': cid, 'alerta': AG.sentinela_golpe(self.b, cid)}

    def a_cliente_apagar(self, d):
        for t in ('pedidos', 'brindes', 'ocorrencias'):
            self.b.x(f'DELETE FROM {t} WHERE cliente_id=?', (int(d['id']),))
        self.b.apagar('clientes', d['id'])
        return {'ok': True}

    def a_cliente_ficha(self, d):
        return AG.dossie(self.b, d['id'], self.saida)

    def a_pedido_salvar(self, d):
        p = d.get('pedido') or {}
        p.setdefault('data', agora()[:16])
        novo = not d.get('id')
        pid = self.b.atualizar('pedidos', d['id'], p) if not novo else self.b.inserir('pedidos', p)
        if novo and self.b.cfg('baixar_estoque_ao_vender', True) and 'cancel' not in CT.norm(p.get('status', '')):
            for i in p.get('itens') or []:
                if i.get('produto_id'):
                    self.b.x('UPDATE produtos SET estoque=MAX(0,estoque-?), vendidos=vendidos+? WHERE id=?',
                             (int(i.get('qtd') or 1), int(i.get('qtd') or 1), int(i['produto_id'])))
        AG.sincronizar_financeiro(self.b)
        alerta = AG.sentinela_golpe(self.b, p.get('cliente_id')) if p.get('cliente_id') else []
        return {'id': pid, 'alerta': alerta}

    def a_pedido_apagar(self, d):
        self.b.apagar('pedidos', d['id'])
        self.b.x('DELETE FROM financeiro WHERE pedido_id=?', (int(d['id']),))
        return {'ok': True}

    def a_brinde_salvar(self, d):
        br = d.get('brinde') or {}
        br.setdefault('data', hoje())
        bid = self.b.atualizar('brindes', d['id'], br) if d.get('id') else self.b.inserir('brindes', br)
        c = self.b.pegar('clientes', br.get('cliente_id')) if br.get('cliente_id') else None
        if c:
            f = AG.ficha_cliente(self.b, c)
            self.aprender(f"brinde para cliente com {f['pedidos_n']} compra(s): {br.get('descricao', '')}",
                          [(f"brinde_nivel:{f['nivel_brinde']}", f"nível {f['nivel_brinde']}"), (f"brinde:{br.get('descricao', '')[:60]}", br.get('anotacao', '') or br.get('descricao', ''))],
                          [(0, 1, 'usa')], 'douglas_feedback')
        return {'id': bid}

    def a_brinde_apagar(self, d):
        self.b.apagar('brindes', d['id'])
        return {'ok': True}

    def a_ocorrencia_salvar(self, d):
        o = d.get('ocorrencia') or {}
        o.setdefault('data', hoje())
        oid = self.b.atualizar('ocorrencias', d['id'], o) if d.get('id') else self.b.inserir('ocorrencias', o)
        if o.get('cliente_id'):
            self.b.atualizar('clientes', o['cliente_id'], {'problema': 1})
        return {'id': oid}

    def a_ocorrencia_apagar(self, d):
        self.b.apagar('ocorrencias', d['id'])
        return {'ok': True}

    def a_importar_pedidos(self, d):
        bruto = base64.b64decode(str(d.get('base64', '')).split(',')[-1])
        r = SH.importar_pedidos(self.b, str(d.get('nome', 'pedidos.csv')), bruto, d.get('site', 'shopee'))
        r['financeiro_novos'] = AG.sincronizar_financeiro(self.b)
        return r

    def a_sentinela(self, d):
        return {'batidas': AG.sentinela_golpe(self.b, d.get('cliente_id'), d.get('dados'))}

    # ---- perguntas e respostas
    def a_perguntas(self, d):
        ps = self.b.q("SELECT q.*, p.titulo produto_titulo FROM perguntas q LEFT JOIN produtos p ON p.id=q.produto_id "
                      "ORDER BY CASE WHEN q.enviado=0 AND q.status IN ('esperando','precisa_voce','rascunho') THEN 0 ELSE 1 END, q.recebida DESC LIMIT 300")
        pend = self.b.q("SELECT k.*, p.titulo produto_titulo FROM conhecimento k LEFT JOIN produtos p ON p.id=k.produto_id "
                        "WHERE k.status='pendente' ORDER BY k.id DESC")
        return {'perguntas': ps, 'pendentes': pend, 'shopee_ok': SH.ShopeeAPI(self.b.cfg('shopee', {}) or {}).pronto()[0]}

    def a_pergunta_nova(self, d):
        texto = str(d.get('texto', '')).strip()
        if not texto:
            raise ValueError('escreva a pergunta do cliente')
        pid = self.b.inserir('perguntas', {'texto': texto, 'produto_id': d.get('produto_id') or None, 'cliente_nome': d.get('cliente_nome', ''),
                                           'site': d.get('site', 'shopee'), 'recebida': agora(), 'status': 'esperando',
                                           'conversa_id': d.get('conversa_id', '')})
        r = RS.processar(self.b, pid)
        return {'id': pid, **r}

    def a_pergunta_sugerir(self, d):
        if 'produto_id' in d:
            self.b.atualizar('perguntas', d['id'], {'produto_id': d.get('produto_id') or None})
        return RS.processar(self.b, d['id'])

    def a_pergunta_produto(self, d):
        self.b.atualizar('perguntas', d['id'], {'produto_id': d.get('produto_id') or None})
        return RS.processar(self.b, d['id'])

    def a_pergunta_responder(self, d):
        q = self.b.pegar('perguntas', d['id'])
        texto = str(d.get('resposta', '')).strip()
        if not texto:
            raise ValueError('a resposta está vazia')
        envio = {'enviado': False, 'motivo': 'Shopee não conectada: copie e cole no chat'}
        api = SH.ShopeeAPI(self.b.cfg('shopee', {}) or {})
        if api.pronto()[0] and q.get('conversa_id'):
            try:
                api.enviar_mensagem(q['conversa_id'], texto)
                envio = {'enviado': True}
            except Exception as e:
                envio = {'enviado': False, 'motivo': str(e)}
        if not envio['enviado']:
            self.b.x('INSERT INTO fila_saida(criado,site,acao,dados,status,resultado) VALUES(?,?,?,?,?,?)',
                     (agora(), q['site'], 'responder', texto[:2000], 'manual', envio['motivo']))
        self.b.atualizar('perguntas', q['id'], {'resposta': texto, 'status': 'respondida', 'respondida_em': agora(),
                                                'enviado': 1 if envio['enviado'] else 0, 'envio_info': envio.get('motivo', 'enviado pela API')})
        if d.get('aprender', True):
            intent = RS.achar_intencao(q['texto'])
            self.b.inserir('respostas_aprovadas', {'produto_id': q['produto_id'] if not d.get('geral') else None,
                                                   'intencao': intent[0] if intent else '', 'pergunta_exemplo': q['texto'], 'texto': texto})
            self.aprender(f"pergunta: {q['texto']}", [(f"intencao:{intent[0] if intent else 'outra'}", q['texto'][:200]),
                                                      (f"resposta_aprovada:{q['id']}", texto[:300])], [(0, 1, 'gera')], 'douglas_feedback')
        return {'ok': True, 'envio': envio}

    def a_pergunta_marcar_enviada(self, d):
        self.b.atualizar('perguntas', d['id'], {'enviado': 1, 'envio_info': 'colado à mão no chat'})
        return {'ok': True}

    def a_pergunta_pular(self, d):
        self.b.atualizar('perguntas', d['id'], {'status': 'pulada', 'enviado': 1})
        return {'ok': True}

    def a_pergunta_apagar(self, d):
        self.b.apagar('perguntas', d['id'])
        return {'ok': True}

    def a_pergunta_pesquisar(self, d):
        return RS.pesquisar_online(self.b, d['id'], d.get('url', ''))

    def a_conhecimento_aprovar(self, d):
        return RS.aprovar_conhecimento(self.b, d['id'], d.get('valor'), d.get('campo'))

    def a_conhecimento_recusar(self, d):
        self.b.atualizar('conhecimento', d['id'], {'status': 'recusado', 'mesmo_produto': d.get('mesmo_produto', 'nao')})
        return {'ok': True}

    def a_respostas(self, d):
        return {'respostas': self.b.q('SELECT r.*, p.titulo produto_titulo FROM respostas_aprovadas r LEFT JOIN produtos p ON p.id=r.produto_id ORDER BY r.id DESC')}

    def a_resposta_salvar(self, d):
        self.b.atualizar('respostas_aprovadas', d['id'], {'texto': d.get('texto', '')})
        return {'ok': True}

    def a_resposta_apagar(self, d):
        self.b.apagar('respostas_aprovadas', d['id'])
        return {'ok': True}

    # ---- vigia de promoções
    def a_vigias(self, d):
        vs = self.b.q('SELECT * FROM vigias ORDER BY ativo DESC, id DESC')
        for v in vs:
            v['leituras'] = self.b.q('SELECT * FROM vigia_leituras WHERE vigia_id=? ORDER BY id DESC LIMIT 12', (v['id'],))
        return {'vigias': vs}

    def a_vigia_salvar(self, d):
        v = d.get('vigia') or {}
        if not str(v.get('url', '')).startswith(('http://', 'https://')):
            raise ValueError('cole o link completo do produto (começa com https://)')
        if not v.get('loja'):
            u = v['url'].lower()
            v['loja'] = 'AliExpress' if 'aliexpress' in u else 'Compras Paraguai' if 'paraguai' in u else 'Shopee' if 'shopee' in u else 'outra'
        vid = self.b.atualizar('vigias', d['id'], v) if d.get('id') else self.b.inserir('vigias', v)
        r = AG.rodar_vigia(self.b, vid) if d.get('ler_agora', True) else None
        return {'id': vid, 'leitura': r}

    def a_vigia_rodar(self, d):
        return AG.rodar_vigia(self.b, d['id'])

    def a_vigia_apagar(self, d):
        self.b.x('DELETE FROM vigia_leituras WHERE vigia_id=?', (int(d['id']),))
        self.b.apagar('vigias', d['id'])
        return {'ok': True}

    def a_vigia_visto(self, d):
        self.b.atualizar('vigias', d['id'], {'status': 'vigiando'})
        return {'ok': True}

    # ---- Anatel
    def a_anatel_status(self, d):
        return {'base': self.b.cfg('anatel_base', None), 'tarefa': self.tarefa['anatel'], 'consulta': AN.CONSULTA,
                'url': self.b.cfg('anatel_url', AN.URL_PADRAO)}

    def a_anatel_atualizar(self, d):
        if self.tarefa['anatel'] and self.tarefa['anatel'].get('rodando'):
            return {'ja_rodando': True}
        self.tarefa['anatel'] = {'rodando': True, 'etapa': 'baixando', 'feito': 0, 'total': 0}

        def trabalho():
            try:
                def prog(f, t):
                    self.tarefa['anatel'].update({'feito': f, 'total': t})
                arq = AN.baixar_base(os.path.join(self.dados, 'anatel'), self.b.cfg('anatel_url', AN.URL_PADRAO), prog)
                self.tarefa['anatel']['etapa'] = 'importando'
                r = AN.importar(self.b, arq)
                self.tarefa['anatel'] = {'rodando': False, 'etapa': 'pronto', **r}
            except Exception as e:
                self.tarefa['anatel'] = {'rodando': False, 'etapa': 'erro', 'erro': f'{type(e).__name__}: {e}'}
        threading.Thread(target=trabalho, daemon=True).start()
        return {'comecou': True}

    def a_anatel_importar_arquivo(self, d):
        nome = str(d.get('nome', 'base.csv'))
        if not nome.lower().endswith(('.zip', '.csv')):
            raise ValueError('use o .zip ou .csv da Anatel')
        pasta = os.path.join(self.dados, 'anatel')
        os.makedirs(pasta, exist_ok=True)
        arq = os.path.join(pasta, 'importado' + os.path.splitext(nome)[1].lower())
        with open(arq, 'wb') as f:
            f.write(base64.b64decode(str(d.get('base64', '')).split(',')[-1]))
        return AN.importar(self.b, arq)

    def a_anatel_cruzar(self, d):
        return AN.cruzar(self.b, d.get('nome', ''), d.get('modelo', ''), d.get('numero', ''), d.get('tipo', ''))

    # ---- mercado
    def a_mercado(self, d):
        return AG.mercado(self.b)

    def a_mercado_salvar(self, d):
        m = d.get('item') or {}
        if not str(m.get('nome', '')).strip():
            raise ValueError('escreva o nome do produto')
        cz = AN.cruzar(self.b, m['nome'], '', '', m.get('tipo', ''))
        m['anatel'], m['anatel_nota'] = cz['veredito'], cz['texto']
        mid = self.b.atualizar('mercado', d['id'], m) if d.get('id') else self.b.inserir('mercado', m)
        return {'id': mid, 'anatel': cz}

    def a_mercado_apagar(self, d):
        self.b.apagar('mercado', d['id'])
        return {'ok': True}

    def a_mercado_links(self, d):
        from va import rede
        return {'links': rede.links_de_busca(d.get('termo', ''))}

    def a_mercado_paraguai(self, d):
        from va import rede
        r = rede.compras_paraguai(d.get('termo', ''))
        cot = float(self.b.cfg('cotacao_dolar', 5.4))
        r['menor_brl'] = round(r['menor'] * cot, 2) if r['menor'] else None
        r['mediana_brl'] = round(r['mediana'] * cot, 2) if r['mediana'] else None
        return r

    def a_mercado_ler_link(self, d):
        from va import rede
        r = rede.ler_produto(d.get('url', ''))
        r.pop('texto', None)
        return r

    def a_mercado_virar_produto(self, d):
        m = self.b.pegar('mercado', d['id'])
        pid = self.b.inserir('produtos', {'titulo': m['nome'], 'tipo': m['tipo'], 'origem': m['origem'], 'custo': m['custo'],
                                          'preco': m['preco_shopee'], 'link_compra': m['link_fornecedor'], 'status': 'rascunho'})
        self.b.atualizar('mercado', m['id'], {'status': 'virou_produto'})
        return {'produto_id': pid}

    def a_abrir_link(self, d):
        u = str(d.get('url', ''))
        if not u.startswith(('https://', 'http://')):
            raise ValueError('link inválido')
        if not os.environ.get('VA_SEM_NAVEGADOR'):
            webbrowser.open(u)
        return {'ok': True}

    # ---- avisos de banimento
    def a_avisos(self, d):
        return {'avisos': self.b.q('SELECT a.*, p.titulo produto_titulo, p.homologacao FROM avisos a LEFT JOIN produtos p ON p.id=a.produto_id ORDER BY a.id DESC')}

    def a_aviso_ler(self, d):
        t = str(d.get('texto', '')).strip()
        if not t:
            raise ValueError('cole o texto do aviso da Shopee')
        return AG.ler_aviso_ban(self.b, t, d.get('produto_id'), d.get('site', 'shopee'))

    def a_aviso_status(self, d):
        st = d.get('status')
        a = self.b.pegar('avisos', d['id'])
        self.b.atualizar('avisos', d['id'], {'status': st})
        if st == 'resolvido' and a.get('produto_id'):
            self.b.atualizar('produtos', a['produto_id'], {'status': 'ativo'})
        return {'ok': True}

    # ---- dinheiro
    def a_financeiro(self, d):
        AG.sincronizar_financeiro(self.b)
        return AG.financeiro(self.b, d.get('mes'))

    def a_financeiro_lancar(self, d):
        l = d.get('lancamento') or {}
        l.setdefault('data', agora()[:16])
        if not l.get('valor'):
            raise ValueError('informe o valor')
        return {'id': self.b.inserir('financeiro', l)}

    def a_financeiro_apagar(self, d):
        self.b.apagar('financeiro', d['id'])
        return {'ok': True}

    def a_financeiro_liberar(self, d):
        self.b.atualizar('financeiro', d['id'], {'liberado': 1})
        return {'ok': True}

    # ---- marketing
    def a_marketing(self, d):
        return {'pecas': self.b.q('SELECT m.*, p.titulo produto_titulo FROM marketing m LEFT JOIN produtos p ON p.id=m.produto_id ORDER BY m.id DESC'),
                'redes': MK.REDES, 'taticas': MK.TATICAS, 'modelos_aprendidos': len(self.b.cfg('mkt_modelos', []) or [])}

    def a_marketing_gerar(self, d):
        p = self.b.pegar('produtos', d['produto_id'])
        if not p:
            raise ValueError('escolha o produto')
        return MK.gerar(self.b, p, d.get('rede', 'instagram_reels'), d.get('tatica', 'compra_aqui'), d.get('link', ''))

    def a_marketing_salvar(self, d):
        peca = d.get('peca') or {}
        mid = self.b.atualizar('marketing', d['id'], peca) if d.get('id') else self.b.inserir('marketing', peca)
        if peca.get('editado') and peca.get('produto_id'):
            MK.aprender_edicao(self.b, peca, self.b.pegar('produtos', peca['produto_id']))
        return {'id': mid}

    def a_marketing_apagar(self, d):
        self.b.apagar('marketing', d['id'])
        return {'ok': True}

    # ---- central cooperativa: telas e especialistas compartilham a mesma missão
    def a_central_rodar(self, d):
        mid = self.central.iniciar(d.get('objetivo', ''), d.get('produto_id') or None, d.get('origem', 'gerente'))
        return {'missao_id': mid}

    def a_central_estado(self, d):
        return {'missoes': self.central.estado(), 'especialistas': self.central.grafos_estado()}

    def a_central_missao(self, d):
        return {'missao': self.central.estado(d['id'])}

    def a_central_grafos(self, d):
        return {'grafos': self.central.grafos_estado(), 'gerente': {'ligado': self.gep.ok, 'arquivo': self.gep.caminho, 'erro': self.gep.erro}}

    # ---- agentes
    def a_agentes(self, d):
        b = self.b
        esp = b.q("SELECT COUNT(*) n FROM perguntas WHERE enviado=0 AND status IN ('esperando','precisa_voce','rascunho')")[0]['n']
        apr = b.q('SELECT COUNT(*) n FROM respostas_aprovadas')[0]['n']
        vig = b.q('SELECT COUNT(*) n FROM vigias WHERE ativo=1')[0]['n']
        base = b.cfg('anatel_base', None)
        api = SH.ShopeeAPI(b.cfg('shopee', {}) or {}).pronto()
        lista = [
            ('gerente', 'Gerente', 'Junta tudo, aponta as decisões do dia e o objetivo do dia.', 'ligado', 'gerente'),
            ('atendente', 'Atendente', f'Responde com os dados do anúncio · {apr} respostas aprovadas · {esp} esperando você.', 'ligado', 'perguntas'),
            ('clientes', 'Clientes e brindes', 'Calcula frequência, recompra e sugere o brinde certo.', 'ligado', 'clientes'),
            ('sentinela', 'Sentinela de golpe', 'Cruza todo cliente novo com as fichas de problemáticos (CPF, telefone, CEP).', 'ligado', 'clientes'),
            ('estoque', 'Guardião do estoque', 'Avisa estoque zerado e produto vendendo no prejuízo.', 'ligado', 'estoque'),
            ('reposicao', 'Reposição', 'Calcula quando comprar de novo no Paraguai/AliExpress pelo ritmo de venda.', 'ligado', 'agentes'),
            ('precificador', 'Precificador', 'Preço para a margem que você quer, já com as taxas de cada site.', 'ligado', 'agentes'),
            ('mercado', 'Pesquisa de mercado', 'O que vende mais na sua loja por origem + ideias novas com margem e Anatel.', 'ligado', 'mercado'),
            ('pesquisa', 'Pesquisa Extrema', 'Busca em profundidade e compartilha achados com os outros especialistas.', 'ligado', 'pesquisa'),
            ('vigia', 'Vigia de promoções', f'{vig} link(s) vigiados no momento ocioso.', 'ligado' if vig else 'parado', 'vigia'),
            ('anatel', 'Fiscal Anatel', f"Base local: {base['linhas'] if base else 0} produtos homologados.", 'ligado' if base else 'falta base', 'anatel'),
            ('banimento', 'Sentinela de banimento', 'Lê o aviso da Shopee, diz se pode ser engano e escreve a contestação.', 'ligado', 'avisos'),
            ('financeiro', 'Financeiro', 'Saldo líquido disponível, a liberar e lucro do mês.', 'ligado', 'dinheiro'),
            ('marketing', 'Marketing', 'Roteiro, legenda e capa por rede social e tática.', 'ligado', 'marketing'),
            ('calendario', 'Calendário de vendas', 'Datas fortes (11.11, 12.12, Dia das Mães…) com antecedência.', 'ligado', 'agentes'),
            ('shopee', 'Ponte com a Shopee', 'API oficial: ' + ('conectada' if api[0] else 'falta ' + ', '.join(api[1])), 'ligado' if api[0] else 'falta você', 'config'),
        ]
        return {'agentes': [{'id': a, 'nome': n, 'faz': f, 'estado': e, 'tela': t} for a, n, f, e, t in lista]}

    def a_agente_rodar(self, d):
        n = d.get('id')
        b = self.b
        if n == 'reposicao':
            return {'titulo': 'Reposição', 'itens': AG.reposicao(b)}
        if n == 'precificador':
            return {'titulo': 'Precificador', 'itens': AG.precificador(b, margem=d.get('margem'))}
        if n == 'calendario':
            return {'titulo': 'Calendário de vendas', 'itens': AG.calendario(120)}
        if n == 'vigia':
            return {'titulo': 'Vigia de promoções', 'itens': [AG.rodar_vigia(b, v['id']) for v in b.q('SELECT id FROM vigias WHERE ativo=1')]}
        if n == 'sentinela':
            out = []
            for c in b.q('SELECT id,nome FROM clientes WHERE problema=0'):
                bt = AG.sentinela_golpe(b, c['id'])
                if bt:
                    out.append({'cliente': c['nome'], 'cliente_id': c['id'], 'batidas': bt})
            return {'titulo': 'Sentinela de golpe', 'itens': out}
        if n == 'estoque':
            return {'titulo': 'Guardião do estoque', 'itens': AG.reposicao(b) + [p for p in AG.precificador(b) if p['atual']['lucro'] < 0]}
        if n == 'clientes':
            return {'titulo': 'Clientes que compraram de novo', 'itens': AG.lista_clientes(b, filtro='recompra')}
        if n == 'gerente':
            return {'titulo': 'Decisões do gerente', 'itens': AG.decisoes(b)}
        if n == 'anatel':
            itens = []
            for p in b.q("SELECT id,titulo,modelo,homologacao,tipo FROM produtos WHERE status<>'apagado'"):
                cz = AN.cruzar(b, p['titulo'], p['modelo'], p['homologacao'], p['tipo'])
                itens.append({'id': p['id'], 'titulo': p['titulo'], 'veredito': cz['veredito'], 'texto': cz['texto']})
            return {'titulo': 'Fiscal Anatel nos seus produtos', 'itens': itens}
        if n == 'financeiro':
            f = AG.financeiro(b)
            f.pop('lancamentos', None)
            return {'titulo': 'Financeiro', 'itens': [f]}
        if n == 'atendente':
            ps = b.q("SELECT id FROM perguntas WHERE enviado=0 AND status IN ('esperando','precisa_voce','rascunho')")
            return {'titulo': 'Atendente', 'itens': [{'pergunta': i['id'], **RS.processar(b, i['id'])} for i in ps]}
        if n == 'shopee':
            return {'titulo': 'Ponte com a Shopee', 'itens': [self.a_shopee_testar({})]}
        if n == 'mercado':
            m = AG.mercado(b)
            return {'titulo': 'Pesquisa de mercado', 'itens': m['mais_vendidos'] + m['ideias'][:10]}
        if n == 'pesquisa':
            return {'titulo': 'Pesquisa Extrema', 'itens': self.central.estado()[:10]}
        if n == 'marketing':
            return {'titulo': 'Marketing', 'itens': self.b.q('SELECT id,titulo,rede,tatica,status FROM marketing ORDER BY id DESC LIMIT 20')}
        if n == 'banimento':
            return {'titulo': 'Este agente trabalha na tela dele', 'itens': []}
        raise ValueError('agente desconhecido')

    # ---- configurações e Shopee
    def a_config(self, d):
        cfg = {k: self.b.cfg(k) for k in CFG_LIVRE}
        sh = dict(cfg.get('shopee') or {})
        for k in SEGREDOS:
            if sh.get(k):
                sh[k] = '••••' + str(sh[k])[-4:]
        cfg['shopee'] = sh
        cfg['sites'] = AG.sites_cfg(self.b)
        cfg['fila'] = self.b.q("SELECT * FROM fila_saida WHERE status IN ('manual','pendente') ORDER BY id DESC LIMIT 50")
        cfg['pastas'] = {'dados': self.dados, 'saida': self.saida}
        return cfg

    def a_config_gravar(self, d):
        for k, v in (d.get('valores') or {}).items():
            if k not in CFG_LIVRE:
                continue
            if k == 'shopee':
                atual = self.b.cfg('shopee', {}) or {}
                for kk, vv in (v or {}).items():
                    if kk in SEGREDOS and str(vv).startswith('••••'):
                        continue                         # campo mascarado: mantém o que já estava
                    atual[kk] = str(vv).strip()
                v = atual
            self.b.cfg_gravar(k, v)
        return {'ok': True}

    def a_fila_feito(self, d):
        self.b.x("UPDATE fila_saida SET status='feito' WHERE id=?", (int(d['id']),))
        return {'ok': True}

    def a_shopee_testar(self, d):
        api = SH.ShopeeAPI(self.b.cfg('shopee', {}) or {})
        ok, falta = api.pronto()
        if not ok:
            return {'ok': False, 'texto': 'Falta: ' + ', '.join(falta) + '. Veja o passo a passo em Configurações.'}
        try:
            r = api.loja()
            return {'ok': True, 'texto': 'Conectado: ' + str((r.get('shop_name') or r.get('response', {}).get('shop_name') or 'loja'))}
        except Exception as e:
            return {'ok': False, 'texto': f'A Shopee recusou: {e}'}

    def a_shopee_link(self, d):
        api = SH.ShopeeAPI(self.b.cfg('shopee', {}) or {})
        if not api.cfg.get('partner_id') or not api.cfg.get('partner_key'):
            raise ValueError('preencha Partner ID e Partner Key primeiro')
        return {'url': api.link_autorizacao(d.get('redirecionar') or 'https://open.shopee.com')}

    def a_shopee_codigo(self, d):
        cfg = self.b.cfg('shopee', {}) or {}
        if d.get('shop_id'):
            cfg['shop_id'] = str(d['shop_id'])
        r = SH.ShopeeAPI(cfg).trocar_codigo(str(d.get('code', '')).strip())
        if r.get('access_token'):
            cfg.update({'access_token': r['access_token'], 'refresh_token': r.get('refresh_token', ''), 'token_em': agora()})
            self.b.cfg_gravar('shopee', cfg)
            return {'ok': True}
        return {'ok': False, 'resposta': r}

    def a_shopee_puxar(self, d):
        return self._puxar_shopee()

    def a_abrir_pasta(self, d):
        qual = {'saida': self.saida, 'dados': self.dados, 'fichas': os.path.join(self.saida, 'fichas_de_clientes')}.get(d.get('qual'), self.saida)
        os.makedirs(qual, exist_ok=True)
        if os.name == 'nt' and not os.environ.get('VA_SEM_NAVEGADOR'):
            os.startfile(qual)
        return {'pasta': qual}

    def a_abrir_manual(self, d):
        c = os.path.abspath(os.path.join(AQUI, '..', 'MANUAL_VA.docx'))
        if not os.path.exists(c):
            raise ValueError('O manual ainda não foi gerado.')
        if not os.environ.get('VA_SEM_NAVEGADOR'):
            os.startfile(c)
        return {'arquivo': c}

    def a_backup(self, d):
        destino = os.path.join(self.saida, 'backups', f'va_{time.strftime("%Y%m%d_%H%M%S")}.sqlite')
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        import sqlite3
        with self.b.trava:
            alvo = sqlite3.connect(destino)
            self.b.con.backup(alvo)
            alvo.close()
        return {'arquivo': destino}


def main():
    sem_janela = '--sem-janela' in sys.argv
    if not sem_janela:
        preparar_saida_sem_console('va')
    if ja_aberto(PORTA, 'va'):
        janela_edge(f'http://127.0.0.1:{PORTA}/', 'va')
        return
    _rodar_com_topo(ProgramaVA('va', 'VA · Vendedor Assistente', AQUI, PORTA, VERSAO), sem_janela)


if __name__ == '__main__':
    main()
