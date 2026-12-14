# -*- coding: utf-8 -*-
"""Teste da API do VA numa pasta de dados temporária (não mexe nos dados reais). Claude, 02/12/2026.
Uso: python testes\\teste_api.py"""
import base64
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__))
PROG = os.path.dirname(AQUI)
PORTA = 47996
falhas = []
ACESSO = None


def chamar(acao, **d):
    corpo = {'acao': acao, **d}
    if ACESSO:
        corpo['_acesso'] = ACESSO
    req = urllib.request.Request(f'http://127.0.0.1:{PORTA}/api/va', data=json.dumps(corpo).encode(),
                                 headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return {'_erro': e.code, **json.loads(e.read().decode() or '{}')}


def confere(nome, cond, extra=''):
    print(('OK   ' if cond else 'FALHA') + ' ' + nome + ('' if cond else f'  → {extra}'))
    if not cond:
        falhas.append(nome)


def main():
    global ACESSO
    tmp = tempfile.mkdtemp(prefix='va_teste_')
    env = dict(os.environ, VA_DADOS=tmp, VA_PORTA=str(PORTA), VA_SEM_VIGIA='1', VA_SEM_NAVEGADOR='1',
               VA_PESQUISADOR_URL='http://127.0.0.1:9/api/pq', VA_PESQUISADOR_TIMEOUT='1',
               NUCLEO_GEP_DIR=os.path.join(tmp, 'gep'))
    py = sys.executable
    proc = subprocess.Popen([py, os.path.join(PROG, 'main.py'), '--sem-janela'], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(f'http://127.0.0.1:{PORTA}/api/ping', timeout=1)
                break
            except Exception:
                time.sleep(0.5)
        r = chamar('painel')
        confere('painel abre', 'decisoes' in r, r)
        confere('clientes começam bloqueados', chamar('clientes').get('_erro') == 400)
        priv = chamar('privacidade_configurar', pin='2468', finalidade='atendimento, envio e pós-venda dos pedidos')
        ACESSO = priv.get('acesso')
        confere('PIN local protege e abre os clientes', bool(ACESSO), priv)
        # produto
        r = chamar('produto_salvar', produto={'titulo': 'Fone Bluetooth 5.3 TWS sem fio com case', 'tipo': 'eletronico', 'custo': '35,00',
                                               'preco': '89,90', 'estoque': 2, 'peso_g': 120, 'comp_cm': 10, 'larg_cm': 8, 'alt_cm': 4,
                                               'descricao': 'Fone sem fio com case carregador. A bateria dura até 5 horas por carga. Vem com cabo USB-C.',
                                               'atributos': {'voltagem': 'Bateria/USB', 'conexao': 'Bluetooth 5.3', 'cor': 'Preto e branco'},
                                               'origem': 'paraguai', 'categoria': 'Áudio > Fones de Ouvido > Fones sem fio'})
        pid = r.get('id')
        confere('cadastro salva', bool(pid), r)
        confere('cadastro cruza Anatel (precisa)', r.get('anatel', {}).get('motivos'), r)
        e = chamar('estoque')
        p = e['produtos'][0]
        confere('lucro calculado', abs(p['calc']['lucro'] - (89.9 - 89.9 * 0.2 - 4 - 35)) < 0.02, p['calc'])
        confere('pausar', chamar('produto_status', id=pid, status='pausado').get('ok'))
        confere('reativar', chamar('produto_status', id=pid, status='ativo').get('ok'))
        confere('mudar preço rápido', chamar('produto_rapido', id=pid, preco=99.9).get('calc', {}).get('preco') == 99.9)
        s = chamar('sugerir', titulo='Caixa de som bluetooth JBL')
        confere('sugere categoria', s['categorias'] and 'Caixas' in s['categorias'][0], s)
        confere('procura categoria escrita', chamar('procurar_categoria', texto='fone de ouvido')['categorias'], '')
        # perguntas
        q = chamar('pergunta_nova', texto='Qual a voltagem desse fone?', produto_id=pid, cliente_nome='maria')
        confere('responde voltagem pelo anúncio', q.get('sabe') and 'Bateria' in q.get('texto', ''), q)
        q2 = chamar('pergunta_nova', texto='Quanto tempo dura a bateria?', produto_id=pid)
        confere('responde pela descrição/atributo', q2.get('sabe'), q2)
        q3 = chamar('pergunta_nova', texto='Ele é à prova d\'água para nadar?', produto_id=pid)
        confere('não inventa quando não sabe', not q3.get('sabe'), q3)
        rr = chamar('pergunta_responder', id=q3['id'], resposta='Olá! Ele não é à prova d\'água, só resiste a suor.')
        confere('resposta sem API vai para a fila manual', rr.get('ok') and not rr['envio']['enviado'], rr)
        q4 = chamar('pergunta_nova', texto='ele é a prova d\'agua pra nadar?', produto_id=pid)
        confere('aprende a resposta aprovada', q4.get('sabe') and 'suor' in q4.get('texto', ''), q4)
        # clientes
        c = chamar('cliente_salvar', cliente={'nome': 'João Golpista', 'cpf': '123.456.789-00', 'telefone': '(11) 98888-7777', 'cep': '01000-000',
                                              'endereco': 'Rua A, 100', 'finalidade': 'registro do pedido e ocorrência',
                                              'base_legal': 'obrigacao_legal'})
        chamar('ocorrencia_salvar', ocorrencia={'cliente_id': c['id'], 'tipo': 'golpe', 'descricao': 'Pediu reembolso de produto entregue', 'prejuizo': 89.9})
        c2 = chamar('cliente_salvar', cliente={'nome': 'Outro Nome', 'telefone': '11988887777',
                                               'finalidade': 'atendimento do pedido', 'base_legal': 'execucao_pedido'})
        confere('sentinela acha o mesmo telefone', c2.get('alerta') and c2['alerta'][0]['forte'], c2)
        c3 = chamar('cliente_salvar', cliente={'nome': 'Ana Fiel', 'usuario': 'anafiel', 'telefone': '11999990000',
                                              'finalidade': 'atendimento e envio do pedido', 'base_legal': 'execucao_pedido',
                                              'anotacoes_internas': 'Prefere embalagem discreta'})
        chamar('pedido_salvar', pedido={'cliente_id': c3['id'], 'numero': 'A1', 'data': '2026-10-01 10:00', 'total': 99.9, 'taxa': 24,
                                        'status': 'concluído', 'itens': [{'produto_id': pid, 'titulo': 'Fone', 'qtd': 1, 'preco': 99.9}]})
        chamar('pedido_salvar', pedido={'cliente_id': c3['id'], 'numero': 'A2', 'data': '2026-11-01 10:00', 'total': 99.9, 'taxa': 24,
                                        'status': 'a enviar', 'itens': [{'produto_id': pid, 'titulo': 'Fone', 'qtd': 1, 'preco': 99.9}]})
        f = chamar('cliente', id=c3['id'])['ficha']
        confere('frequência e recompra', f['recompra'] and f['intervalo_dias'] == 31.0 and f['brinde_pendente'], f)
        lista_segura = chamar('clientes', busca='Fone')['clientes']
        confere('busca acha cliente pelo item comprado', any(x['id'] == c3['id'] for x in lista_segura), lista_segura)
        confere('lista não expõe telefone/CPF/anotações', all('telefone' not in x and 'cpf' not in x and 'anotacoes_internas' not in x for x in lista_segura), lista_segura)
        confere('estoque baixou ao vender', chamar('produto', id=pid)['estoque'] == 0)
        chamar('brinde_salvar', brinde={'cliente_id': c3['id'], 'descricao': 'Chaveiro', 'anotacao': 'mandei bilhete'})
        confere('ficha para denúncia', os.path.exists(chamar('cliente_ficha', id=c['id'])['arquivo']))
        fin = chamar('financeiro')
        confere('saldo líquido e a liberar', abs(fin['saldo_liquido'] - 75.9) < 0.01 and abs(fin['a_liberar'] - 75.9) < 0.01, fin)
        # importação de planilha da Shopee
        csv = ('ID do pedido;Status do pedido;Nome de usuário (comprador);Nome do destinatário;Telefone;CEP;Nome do Produto;'
               'Número de referência SKU;Preço acordado;Quantidade;Data de criação do pedido;Valor Total\n'
               '2512AAA;Concluído;bia22;Beatriz;11 97777-6666;02000-000;Fone;;89,90;1;05/11/2026 10:20;89,90\n'
               '2512BBB;Concluído;bia22;Beatriz;11 97777-6666;02000-000;Capinha;;19,90;2;20/11/2026 11:00;39,80\n')
        imp = chamar('importar_pedidos', nome='pedidos.csv', base64=base64.b64encode(csv.encode('utf-8')).decode())
        confere('importa planilha da Shopee', imp.get('pedidos_novos') == 2 and imp.get('clientes_novos') == 1, imp)
        # banimento
        av = chamar('aviso_ler', texto='Seu anúncio Fone Bluetooth 5.3 TWS foi removido por falta de certificação Anatel (homologação).')
        confere('lê aviso de banimento', av.get('motivo') == 'homologacao' and av.get('produto_id') == pid, av)
        # objetivo do dia
        o = chamar('objetivo_salvar', texto='Cadastrar produtos novos', destino='cadastro')
        confere('objetivo do dia', any(x['id'] == o['id'] for x in chamar('painel')['objetivos']))
        # marketing
        mk = chamar('marketing_gerar', produto_id=pid, rede='tiktok', tatica='compra_aqui', link='https://shopee.com.br/produto/1')
        confere('marketing gera legenda com link', 'https://shopee.com.br/produto/1' in mk.get('legenda', ''), mk)
        mk['legenda'] = 'MEU JEITO: ' + mk['legenda']
        chamar('marketing_salvar', peca={**mk, 'editado': 1})
        mk2 = chamar('marketing_gerar', produto_id=pid, rede='tiktok', tatica='compra_aqui', link='https://shopee.com.br/produto/1')
        confere('marketing aprende a edição', mk2.get('legenda', '').startswith('MEU JEITO'), mk2)
        # central cooperativa
        cm = chamar('central_rodar', objetivo='Pesquisar concorrentes e criar campanha integrada', produto_id=pid, origem='teste')
        missao = {}
        for _ in range(80):
            missao = chamar('central_missao', id=cm.get('missao_id')).get('missao', {})
            if str(missao.get('estado', '')).startswith('concluida'):
                break
            time.sleep(.25)
        confere('central executa dez especialistas', len(missao.get('execucoes', [])) == 10 and missao.get('progresso') == 100, missao)
        confere('especialistas compartilham resultados', len(missao.get('insumos', [])) >= 10 and missao.get('resumo', {}).get('compartilharam'), missao)
        confere('marketing recebe segunda passagem integrada', any(x.get('tipo') == 'campanha_integrada' for x in missao.get('insumos', [])), missao)
        grafos = chamar('central_grafos').get('grafos', [])
        confere('cada especialista tem grafo próprio', len(grafos) == 10 and all(g.get('arquivo', '').endswith('.gep.sqlite') for g in grafos), grafos)
        # anatel com base pequena
        amostra = os.path.join(tmp, 'anatel.csv')
        with open(amostra, 'w', encoding='latin-1') as fz:
            fz.write('Número de Homologação;Nome Comercial;Modelo;Fabricante;Tipo do Produto\n012345678901;Fone TWS;T13 ANC;QCY;Transceptor de Radiação Restrita\n')
        imp2 = chamar('anatel_importar_arquivo', nome='anatel.csv', base64=base64.b64encode(open(amostra, 'rb').read()).decode())
        confere('importa base Anatel', imp2.get('linhas') == 1, imp2)
        cz = chamar('anatel_cruzar', nome='Fone QCY', modelo='T13 ANC')
        confere('cruza Anatel pelo modelo', cz.get('veredito') == 'homologado', cz)
        # agentes rodam
        for a in chamar('agentes')['agentes']:
            rr = chamar('agente_rodar', id=a['id'])
            confere(f"agente {a['id']} roda", '_erro' not in rr, rr)
        # mercado e vigia (sem internet obrigatória)
        mm = chamar('mercado_salvar', item={'nome': 'Mini projetor LED', 'origem': 'paraguai', 'custo': 120, 'preco_shopee': 249, 'vendas_vistas': 300})
        confere('mercado salva com Anatel', 'anatel' in mm, mm)
        confere('mercado lista', chamar('mercado')['ideias'])
        confere('config lê', 'sites' in chamar('config'))
        confere('backup', os.path.exists(chamar('backup')['arquivo']))
    finally:
        proc.terminate()
        try:
            out = proc.communicate(timeout=5)[0].decode(errors='replace')
            if falhas:
                print(out[-3000:])
        except Exception:
            pass
    print(f'\n{len(falhas)} falha(s)')
    return 1 if falhas else 0


if __name__ == '__main__':
    sys.exit(main())

