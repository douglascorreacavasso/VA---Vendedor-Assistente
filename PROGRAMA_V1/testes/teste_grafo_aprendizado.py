# -*- coding: utf-8 -*-
"""Grafo de aprendizado do VA, sem abrir o programa. Uso: python testes/teste_grafo_aprendizado.py"""
import json, os, sys, tempfile, types, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if 'nucleo_app' not in sys.modules:          # a base comum das janelas fica fora deste repositório
    sys.modules['nucleo_app'] = types.SimpleNamespace(FioGEP=None)
from va import central


class BancoFalso:
    def um(self, *a): return {'id': 1}
    def atualizar(self, *a): pass
    def inserir(self, *a): return 1


class GrafoTest(unittest.TestCase):
    def test_equipe_ensina_reabre_sugere_e_exporta(self):
        with tempfile.TemporaryDirectory() as d:
            prog = types.SimpleNamespace(b_real=BancoFalso(), dados=d)
            c = central.CentralEspecialistas(prog)
            c._aprender = lambda *a: None

            def especialista(ident, contexto):
                if ident == 'pesquisa': raise TimeoutError('segredo do cliente')
                return {'texto': 'segredo'}
            c._especialista = especialista
            ctx = {'missao': {'id': 1, 'objetivo': 'segredo'}, 'produto': None}
            c._executar(1, 'estoque', ctx); c._executar(1, 'estoque', ctx)
            with self.assertRaises(TimeoutError): c._executar(1, 'pesquisa', ctx)
            c = central.CentralEspecialistas(prog)
            self.assertEqual([s['acao'] for s in c.uso.sugerir('missao')], ['especialista:estoque', 'especialista:pesquisa'])
            g = {i['id']: (i['acertos'], i['erros']) for i in c.grafos_estado()}
            self.assertEqual((g['estoque'], g['pesquisa'], g['marketing']), ((2, 0), (0, 1), (0, 0)))
            e = c.uso.exportar_mnemos()
            self.assertEqual({'project','task','schema_id','x','y','event_id','source'} - set(e[0]), set())
            self.assertNotIn('segredo', json.dumps(e))


if __name__ == '__main__': unittest.main()
