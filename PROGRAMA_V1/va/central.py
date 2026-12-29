# -*- coding: utf-8 -*-
"""Central cooperativa do VA.

Executa especialistas em paralelo sobre a mesma missão, guarda as saídas no
SQLite e registra aprendizado em um GEP por especialidade mais o GEP gerente.
Resultados da internet continuam marcados como pesquisa a conferir.
"""
import concurrent.futures
import json
import os
import threading
import time
import urllib.error
import urllib.request

from nucleo_app import FioGEP

from . import agentes as AG
from . import anatel as AN
from . import marketing as MK
from . import rede
from .banco import agora
from .uso_do_grafo import UsoDoGrafo


ESPECIALISTAS = {
    'pesquisa': ('Pesquisa Extrema', 'Busca fontes, produtos, imagens e vídeos; tudo chega como dado a conferir.'),
    'mercado': ('Pesquisa de mercado', 'Cruza procura, origem, custos, concorrência, margem e Anatel.'),
    'marketing': ('Marketing', 'Transforma dados confirmados em campanha, roteiro e legenda.'),
    'atendimento': ('Atendimento', 'Resume dúvidas abertas e conhecimento aprovado.'),
    'estoque': ('Estoque', 'Aponta falta, giro e risco de ruptura.'),
    'reposicao': ('Reposição', 'Calcula o que comprar e quando.'),
    'precificador': ('Precificador', 'Compara preço, taxas, lucro e margem.'),
    'clientes': ('Clientes', 'Resume recorrência e oportunidades sem expor dados pessoais.'),
    'financeiro': ('Financeiro', 'Entrega saldo, valores a liberar e lucro.'),
    'anatel': ('Fiscal Anatel', 'Confere risco de homologação dos produtos.'),
}
PESQUISADOR_URL = os.environ.get('VA_PESQUISADOR_URL', 'http://127.0.0.1:47910/api/pq')
PESQUISADOR_TIMEOUT = float(os.environ.get('VA_PESQUISADOR_TIMEOUT', '12'))
MAX_TRABALHADORES = 10


def _curto(valor, limite=12000):
    """Mantém o contrato JSON pequeno e previsível para banco, API e GEP."""
    bruto = json.dumps(valor, ensure_ascii=False, default=str)
    if len(bruto) <= limite:
        return valor
    return {'resumo_truncado': bruto[:limite], 'aviso': 'resultado maior que o limite; abra a tela especialista para o conteúdo completo'}


class CentralEspecialistas:
    def __init__(self, programa):
        self.programa = programa
        self.banco = programa.b_real
        self.grafos = {}
        self.trava_grafos = threading.RLock()
        # grafo local ao lado do banco da loja: vale em qualquer PC, com ou sem o disco E:
        self.uso = UsoDoGrafo(os.path.join(programa.dados, 'grafo-aprendizado.sqlite'), 'VA')

    def iniciar(self, objetivo, produto_id=None, origem='gerente'):
        objetivo = ' '.join(str(objetivo or '').split())[:300]
        if len(objetivo) < 3:
            raise ValueError('escreva o objetivo da equipe')
        if produto_id and not self.banco.pegar('produtos', produto_id):
            raise ValueError('produto não existe')
        mid = self.banco.inserir('missoes_especialistas', {
            'objetivo': objetivo, 'produto_id': produto_id or None, 'origem': origem,
            'estado': 'fila', 'progresso': 0, 'resumo': {},
        })
        entrada = {'objetivo': objetivo, 'produto_id': produto_id or None}
        for esp in ESPECIALISTAS:
            self.banco.inserir('execucoes_especialistas', {
                'missao_id': mid, 'especialista': esp, 'estado': 'fila', 'entrada': entrada, 'saida': {},
            })
        threading.Thread(target=self._rodar_missao, args=(mid,), daemon=True, name=f'va-missao-{mid}').start()
        return mid

    def estado(self, missao_id=None):
        if missao_id:
            m = self.banco.pegar('missoes_especialistas', missao_id)
            if not m:
                raise ValueError('missão não encontrada')
            m['execucoes'] = self.banco.q('SELECT * FROM execucoes_especialistas WHERE missao_id=? ORDER BY id', (missao_id,))
            m['insumos'] = self.banco.q('SELECT * FROM insumos_especialistas WHERE missao_id=? ORDER BY id', (missao_id,))
            return m
        return self.banco.q('SELECT * FROM missoes_especialistas ORDER BY id DESC LIMIT 20')

    def grafos_estado(self):
        out = []
        with self.trava_grafos:
            atuais = dict(self.grafos)
        try:
            local = {s['acao']: s for s in self.uso.sugerir('missao', len(ESPECIALISTAS))}
        except Exception:
            local = {}
        for ident, (nome, _) in ESPECIALISTAS.items():
            g = atuais.get(ident)
            feito = local.get('especialista:' + ident, {})
            item = {'id': ident, 'nome': nome, 'estado': 'aguardando primeira execução',
                    'arquivo': f'E:\\NERAEL_GEP\\va_{ident}.gep.sqlite', 'acertos': feito.get('acertos', 0), 'erros': feito.get('erros', 0)}
            if g:
                item.update({'estado': 'ligado' if g.ok else 'iniciando' if not g.erro else 'erro', 'erro': g.erro, 'arquivo': g.caminho})
                if g.ok:
                    try:
                        item.update(g.pedir({'acao': 'resumo'}, espera=3))
                    except Exception as e:
                        item.update({'estado': 'erro', 'erro': f'{type(e).__name__}: {e}'})
            out.append(item)
        return out

    def _grafo(self, ident):
        with self.trava_grafos:
            if ident not in self.grafos:
                g = FioGEP('va_' + ident, self.programa.versao)
                self.grafos[ident] = g
                g.start()
            return self.grafos[ident]

    def _aprender(self, ident, missao, saida):
        g = self._grafo(ident)
        for _ in range(20):
            if g.ok or g.erro:
                break
            time.sleep(.05)
        texto = json.dumps(_curto(saida, 2500), ensure_ascii=False, default=str)
        if not g.ok:
            return {'ok': False, 'erro': g.erro or 'grafo ainda iniciando'}
        r = g.pedir({'acao': 'episodio', 'entrada': missao['objetivo'], 'origem': 'uso_programa',
                     'nos': [{'nome': f'missao:{missao["id"]}', 'texto': missao['objetivo'], 'camada': 'missao'},
                             {'nome': f'especialista:{ident}', 'texto': ESPECIALISTAS[ident][0], 'camada': ident},
                             {'nome': f'resultado:{missao["id"]}', 'texto': texto, 'camada': ident}],
                     'arestas': [{'de': 0, 'para': 1, 'tipo': 'usa'}, {'de': 1, 'para': 2, 'tipo': 'gera'}]}, espera=5)
        self.programa.aprender('missão cooperativa: ' + missao['objetivo'],
                                [(f'missao:{missao["id"]}', missao['objetivo'], 'gerente'),
                                 (f'especialista:{ident}', ESPECIALISTAS[ident][0], 'equipe'),
                                 (f'resultado:{ident}:{missao["id"]}', texto, 'compartilhado')],
                                [(0, 1, 'usa'), (1, 2, 'gera')], 'uso_programa')
        return {'ok': True, 'episodio': r.get('episodio')}

    def _rodar_missao(self, mid):
        b = self.banco
        missao = b.pegar('missoes_especialistas', mid)
        b.atualizar('missoes_especialistas', mid, {'estado': 'rodando', 'iniciado': agora(), 'progresso': 1})
        produto = b.pegar('produtos', missao.get('produto_id')) if missao.get('produto_id') else None
        contexto = {'missao': missao, 'produto': produto}
        saidas, erros = {}, {}
        with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_TRABALHADORES, thread_name_prefix=f'va-{mid}') as pool:
            futuros = {pool.submit(self._executar, mid, ident, contexto): ident for ident in ESPECIALISTAS}
            total = len(futuros)
            for n, futuro in enumerate(concurrent.futures.as_completed(futuros), 1):
                ident = futuros[futuro]
                try:
                    saidas[ident] = futuro.result()
                except Exception as e:
                    erros[ident] = f'{type(e).__name__}: {e}'
                b.atualizar('missoes_especialistas', mid, {'progresso': round(75 * n / total)})

        # Segunda passagem: Marketing lê tudo que os outros especialistas produziram.
        if produto:
            try:
                revisao = self._marketing_integrado(produto, missao['objetivo'], saidas)
                saidas['marketing']['revisao_integrada'] = revisao
                ex = b.um('SELECT id FROM execucoes_especialistas WHERE missao_id=? AND especialista=?', (mid, 'marketing'))
                b.atualizar('execucoes_especialistas', ex['id'], {'saida': _curto(saidas['marketing']), 'concluido': agora()})
                self._guardar_insumo(mid, 'marketing', 'campanha_integrada', revisao.get('titulo', 'Campanha integrada'), revisao)
            except Exception as e:
                erros['marketing_integrado'] = f'{type(e).__name__}: {e}'

        resumo = {'especialistas': len(ESPECIALISTAS), 'concluidos': len(saidas), 'erros': erros,
                  'compartilharam': sorted(saidas), 'produto': (produto or {}).get('titulo', ''),
                  'texto': self._resumo_gerente(missao, saidas, erros)}
        estado = 'concluida' if not erros else 'concluida_com_avisos'
        b.atualizar('missoes_especialistas', mid, {'estado': estado, 'progresso': 100, 'resumo': resumo, 'concluido': agora()})
        b.evento('central', f'missão #{mid} {estado}: {missao["objetivo"]}')

    def _executar(self, mid, ident, contexto):
        b = self.banco
        ex = b.um('SELECT id FROM execucoes_especialistas WHERE missao_id=? AND especialista=?', (mid, ident))
        b.atualizar('execucoes_especialistas', ex['id'], {'estado': 'rodando', 'iniciado': agora()})
        try:
            saida = _curto(self._especialista(ident, contexto))
            b.atualizar('execucoes_especialistas', ex['id'], {'estado': 'concluido', 'saida': saida, 'concluido': agora()})
            self._guardar_insumo(mid, ident, 'resultado', ESPECIALISTAS[ident][0], saida)
            self.uso.passo('especialista:' + ident, True, origem='missao', destino='concluido')
            self._aprender(ident, contexto['missao'], saida)
            return saida
        except Exception as e:
            self.uso.passo('especialista:' + ident, False, origem='missao', destino=type(e).__name__)
            erro = f'{type(e).__name__}: {e}'
            b.atualizar('execucoes_especialistas', ex['id'], {'estado': 'erro', 'erro': erro, 'concluido': agora()})
            raise

    def _guardar_insumo(self, mid, ident, tipo, titulo, dados):
        self.banco.inserir('insumos_especialistas', {'missao_id': mid, 'especialista': ident, 'tipo': tipo,
                                                     'titulo': titulo, 'dados': _curto(dados)})

    def _especialista(self, ident, c):
        b, produto, objetivo = self.banco, c['produto'], c['missao']['objetivo']
        if ident == 'pesquisa':
            return self._pesquisar(objetivo + ((' ' + produto['titulo']) if produto else ''))
        if ident == 'mercado':
            return AG.mercado(b)
        if ident == 'marketing':
            if not produto:
                return {'estado': 'aguardando produto', 'texto': 'Escolha um produto para gerar campanha.'}
            return {'rascunho': MK.gerar(b, produto, 'instagram_reels', 'compra_aqui', '')}
        if ident == 'atendimento':
            return {'perguntas_abertas': b.q("SELECT id,texto,status,produto_id FROM perguntas WHERE status IN ('esperando','precisa_voce','rascunho') ORDER BY id DESC LIMIT 20"),
                    'respostas_aprovadas': (b.um('SELECT COUNT(*) n FROM respostas_aprovadas') or {}).get('n', 0)}
        if ident == 'estoque':
            return AG.estoque_resumo(b)
        if ident == 'reposicao':
            return {'itens': AG.reposicao(b)}
        if ident == 'precificador':
            return {'itens': AG.precificador(b, produto_id=produto['id'] if produto else None)}
        if ident == 'clientes':
            recorrentes = AG.lista_clientes(b, filtro='recompra')
            return {'recorrentes': len(recorrentes), 'pedidos_recorrentes': sum(x['pedidos_n'] for x in recorrentes),
                    'oportunidades_brinde': sum(1 for x in recorrentes if x['brinde_pendente'])}
        if ident == 'financeiro':
            f = AG.financeiro(b)
            f.pop('lancamentos', None)
            return f
        if ident == 'anatel':
            if produto:
                return AN.cruzar(b, produto['titulo'], produto['modelo'], produto['homologacao'], produto['tipo'])
            return {'estado': 'sem produto', 'texto': 'Escolha um produto para cruzar com a Anatel.'}
        raise ValueError('especialista desconhecido: ' + ident)

    def _pesquisar(self, alvo):
        payload = json.dumps({'acao': 'pesquisa_rapida', 'alvo': alvo, 'quem': 'VA', 'rodadas': 1,
                              'max_paginas': 8, 'max_segundos': 60, 'limite': 20,
                              'quero': ['texto', 'produto', 'imagem', 'video']}, ensure_ascii=False).encode('utf-8')
        req = urllib.request.Request(PESQUISADOR_URL, data=payload, headers={'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(req, timeout=PESQUISADOR_TIMEOUT) as resp:
                r = json.loads(resp.read().decode('utf-8'))
            r['ligacao'] = 'Pesquisador V4'
            r['achados'] = (r.get('achados') or [])[:20]
            return r
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            return {'ligacao': 'Pesquisador fechado', 'aviso': f'{type(e).__name__}: {e}',
                    'estado': 'buscas preparadas para abrir', 'links': rede.links_de_busca(alvo),
                    'texto': 'Abra o Pesquisador V4 para a busca profunda automática; a central continuou com os dados locais.'}

    def _marketing_integrado(self, produto, objetivo, saidas):
        peca = MK.gerar(self.banco, produto, 'instagram_reels', 'problema_solucao', '')
        pesquisa = saidas.get('pesquisa') or {}
        mercado = saidas.get('mercado') or {}
        peca['insumos_compartilhados'] = {
            'objetivo': objetivo,
            'pesquisa': {'ligacao': pesquisa.get('ligacao'), 'achados': len(pesquisa.get('achados') or [])},
            'mercado': {'ideias': len(mercado.get('ideias') or []), 'mais_vendidos': len(mercado.get('mais_vendidos') or [])},
            'estoque': saidas.get('estoque'), 'financeiro': saidas.get('financeiro'),
        }
        peca['aviso_pesquisa'] = 'Achados online são referências pendentes; a campanha usa apenas dados confirmados do cadastro.'
        peca['status'] = 'rascunho_integrado'
        mid = self.banco.inserir('marketing', {k: v for k, v in peca.items() if k in
                                               ('produto_id', 'rede', 'tatica', 'titulo', 'roteiro', 'legenda', 'hashtags',
                                                'sugestao_imagem', 'link', 'status')})
        peca['id'] = mid
        return peca

    @staticmethod
    def _resumo_gerente(missao, saidas, erros):
        partes = [f'Missão “{missao["objetivo"]}” executada por {len(saidas)} especialista(s).']
        if saidas.get('pesquisa', {}).get('ligacao') == 'Pesquisador fechado':
            partes.append('A Pesquisa Extrema ficou em modo local porque o Pesquisador V4 estava fechado.')
        if saidas.get('marketing', {}).get('revisao_integrada'):
            partes.append('O Marketing recebeu os resultados compartilhados e criou um rascunho integrado.')
        if erros:
            partes.append('Avisos: ' + ', '.join(sorted(erros)) + '.')
        return ' '.join(partes)
