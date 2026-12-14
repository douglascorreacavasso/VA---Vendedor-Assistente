# -*- coding: utf-8 -*-
"""Modo aula (estilo jogo) do VA: um banco SEPARADO com dados fictícios (DADOS\\aula\\va_aula.sqlite).
Tudo que o doug faz no modo aula fica nesse banco; ao sair, o programa volta para a loja de verdade.
Lições com pontos, em qualquer ordem; o progresso (pontos) fica guardado no banco real e não some ao recomeçar a aula.
Escrito pelo Claude em 02/12/2026 (padrão comum dos programas pedido pelo doug)."""
import os

from .banco import Banco, agora, hoje

LICOES = [
    ('responder', 'Responder um cliente', 'Na tela Perguntas, confira a resposta preparada da pergunta da Maria e clique em Responder.', 'perguntas', 10,
     lambda b: b.um("SELECT 1 FROM perguntas WHERE status='respondida'"), 'Ainda não há pergunta respondida.'),
    ('aprovar', 'Aprovar um dado da internet', 'Em Perguntas > Aprovar dados pesquisados, confira se é o mesmo produto e aprove ou recuse.', 'perguntas', 15,
     lambda b: b.um("SELECT 1 FROM conhecimento WHERE status<>'pendente'"), 'O dado pesquisado ainda está pendente.'),
    ('pausar', 'Pausar um produto', 'No Estoque, clique no Carregador turbo e escolha Pausar.', 'estoque', 10,
     lambda b: b.um("SELECT 1 FROM produtos WHERE status='pausado'"), 'Nenhum produto pausado ainda.'),
    ('preco', 'Mudar um preço', 'No Estoque, clique no preço de um produto e mude o valor. Veja quanto passa a ganhar.', 'estoque', 10,
     lambda b: b.um("SELECT 1 FROM eventos WHERE tipo='aula_preco'") or b.um("SELECT 1 FROM produtos WHERE preco NOT IN (49.9, 89.9, 24.9, 119.9)"), 'Nenhum preço mudou ainda.'),
    ('cadastrar', 'Cadastrar um produto', 'Em Cadastrar, preencha nome, preço, custo e estoque e salve (pode ser rascunho).', 'cadastro', 15,
     lambda b: b.um('SELECT 1 FROM produtos WHERE id>4'), 'Nenhum produto novo cadastrado.'),
    ('brinde', 'Anotar um brinde', 'Em Clientes, a Ana comprou de novo: clique em 🎁 e anote o brinde.', 'clientes', 10,
     lambda b: b.um('SELECT 1 FROM brindes'), 'Nenhum brinde anotado.'),
    ('ocorrencia', 'Ficha de cliente problemático', 'Abra o cliente Carlos, vá em Ficha de problema e registre o golpe.', 'clientes', 10,
     lambda b: b.um('SELECT 1 FROM ocorrencias'), 'Nenhuma ocorrência registrada.'),
    ('objetivo', 'Objetivo do dia', 'No Gerente, escreva um objetivo e marque como feito.', 'gerente', 10,
     lambda b: b.um('SELECT 1 FROM objetivos WHERE feito=1'), 'Nenhum objetivo marcado como feito.'),
    ('banimento', 'Ler um aviso de bloqueio', 'Em Banimentos, cole: "Seu anúncio Fone Bluetooth TWS foi removido por falta de homologação Anatel" e clique em Ler o aviso.', 'avisos', 15,
     lambda b: b.um('SELECT 1 FROM avisos'), 'Nenhum aviso lido.'),
    ('dinheiro', 'Lançar um gasto', 'Em Dinheiro, lance uma saída (ex.: embalagens R$ 30).', 'dinheiro', 10,
     lambda b: b.um("SELECT 1 FROM financeiro WHERE tipo='saida'"), 'Nenhuma saída lançada.'),
    ('mercado', 'Guardar uma ideia de produto', 'Em Mercado, clique em ➕ Ideia, preencha custo e preço na Shopee e salve.', 'mercado', 10,
     lambda b: b.um('SELECT 1 FROM mercado'), 'Nenhuma ideia guardada.'),
]
NIVEIS = [(0, 'aprendiz'), (40, 'vendedor'), (90, 'gerente'), (125, 'mestre da loja')]


def semear(b):
    """loja fictícia: 4 produtos, 3 clientes (um que voltou, um golpista), pedidos, 2 perguntas e 1 dado pesquisado pendente."""
    ps = [('Fone Bluetooth TWS com case', 'eletronico', 35, 89.9, 6, {'voltagem': 'Bateria/USB', 'conexao': 'Bluetooth 5.3', 'bateria': '5 horas por carga'},
           'Fone sem fio com case carregador. Bateria de 5 horas. Vem com cabo USB-C.'),
          ('Carregador turbo 20W USB-C', 'eletronico', 18, 49.9, 10, {'voltagem': 'Bivolt'}, 'Carregador rápido 20 W, bivolt, com cabo de 1 metro.'),
          ('Capinha anti-impacto iPhone 13', 'celular_acessorio', 6, 24.9, 25, {'compatibilidade': 'iPhone 13', 'material': 'silicone'}, 'Capinha transparente de silicone com cantos reforçados.'),
          ('Mini projetor portátil', 'eletronico', 210, 119.9, 0, {'voltagem': 'Bivolt'}, 'Projetor de bolso, HDMI e USB.')]
    ids = []
    for t, tp, c, p, e, at, d in ps:
        ids.append(b.inserir('produtos', {'titulo': t, 'tipo': tp, 'custo': c, 'preco': p, 'estoque': e, 'atributos': at, 'descricao': d, 'origem': 'paraguai',
                                          'peso_g': 150, 'comp_cm': 12, 'larg_cm': 8, 'alt_cm': 5, 'categoria': 'Celulares e Dispositivos', 'status': 'ativo'}))
    ana = b.inserir('clientes', {'nome': 'Ana Fictícia', 'usuario': 'ana_teste', 'cidade': 'Curitiba', 'uf': 'PR'})
    b.inserir('clientes', {'nome': 'Maria Exemplo', 'usuario': 'maria_ex'})
    b.inserir('clientes', {'nome': 'Carlos Golpe (fictício)', 'usuario': 'carlos_x', 'telefone': '(11) 90000-0000', 'cep': '00000-000'})
    for n, dt in (('AULA-1', '2026-10-02 10:00'), ('AULA-2', '2026-11-03 10:00')):
        b.inserir('pedidos', {'cliente_id': ana, 'numero': n, 'data': dt, 'total': 89.9, 'taxa': 22, 'status': 'concluído',
                              'itens': [{'produto_id': ids[0], 'titulo': ps[0][0], 'qtd': 1, 'preco': 89.9}]})
    q1 = b.inserir('perguntas', {'texto': 'Qual a voltagem do carregador?', 'produto_id': ids[1], 'cliente_nome': 'maria_ex', 'recebida': agora(), 'status': 'esperando'})
    q2 = b.inserir('perguntas', {'texto': 'O fone é à prova d\'água?', 'produto_id': ids[0], 'cliente_nome': 'ana_teste', 'recebida': agora(), 'status': 'precisa_voce'})
    b.inserir('conhecimento', {'produto_id': ids[0], 'pergunta_id': q2, 'campo': 'resistencia_agua', 'valor': 'IPX4: resiste a suor e respingos, não pode molhar',
                               'trecho': 'IPX4 waterproof', 'fonte_url': 'https://exemplo.invalid/fone', 'status': 'pendente'})
    from . import respostas
    respostas.processar(b, q1)
    b.evento('aula', 'loja fictícia criada')
    b.cfg_gravar('aula_semeada', hoje())


def abrir(pasta_dados, recomecar=False):
    pasta = os.path.join(pasta_dados, 'aula')
    os.makedirs(pasta, exist_ok=True)
    arq = os.path.join(pasta, 'va_aula.sqlite')
    if recomecar:
        for s in ('', '-wal', '-shm'):
            try:
                os.remove(arq + s)
            except OSError:
                pass
    b = Banco(arq)
    if not b.cfg('aula_semeada'):
        semear(b)
    return b


def estado(b_aula, b_real):
    prog = b_real.cfg('aula_progresso', {}) or {}
    pontos = sum(p for (i, _, _, _, p, _, _) in LICOES if prog.get(i))
    nivel = [n for lim, n in NIVEIS if pontos >= lim][-1]
    return {'pontos': pontos, 'nivel': nivel, 'licoes': [{'id': i, 'titulo': t, 'texto': x, 'tela': tela, 'pontos': p, 'feita': bool(prog.get(i))}
                                                         for i, t, x, tela, p, _, _ in LICOES]}


def conferir(b_aula, b_real, lid):
    for i, t, x, tela, p, teste, dica in LICOES:
        if i == lid:
            if teste(b_aula):
                prog = b_real.cfg('aula_progresso', {}) or {}
                novo = not prog.get(i)
                prog[i] = agora()
                b_real.cfg_gravar('aula_progresso', prog)
                return {'ok': True, 'pontos': p if novo else 0}
            return {'ok': False, 'dica': dica + ' ' + x}
    raise ValueError('lição desconhecida')
