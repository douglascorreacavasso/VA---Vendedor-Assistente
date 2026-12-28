import os,sys,tempfile,unittest,sqlite3,json,copy
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from va import cain_catalogo as cain

FACTS={'titulo':'Caneca artesanal azul','descricao':'Vidro transparente.','categoria':'Cozinha > Copos','marca':'Exemplo','modelo':'QA-300','sem_marca':0,'atributos':{'cor':'Azul','material':'Vidro','capacidade':'300 ml','medidas_produto':'12 x 8 cm'}}

class TesteCAINCatalogo(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.path=Path(self.tmp.name)
 def tearDown(self):self.tmp.cleanup()
 def test_suficiente_sem_cain(self):
  with patch('va.cain_catalogo.call',side_effect=AssertionError('CAIN not needed')):
   self.assertEqual(cain.propose(self.path,FACTS,5,1000)['estado'],'sem_proposta')
  self.assertFalse((self.path/'cain24').exists())
 def test_ficha_factual_e_memoria(self):
  p=copy.deepcopy(FACTS);r=cain.propose(self.path,p,100,1000);self.assertEqual(r['estado'],'proposta_caIN_r24');self.assertTrue(r['alternativas'])
  self.assertEqual(p,FACTS);self.assertFalse(r['salvo'])
  for a in r['alternativas']:
   self.assertTrue(100<=len(a['descricao'])<=1000)
   self.assertTrue(all(v in a['descricao'] for v in cain.fields(p).values()))
   self.assertFalse(a['salvo'])
  receipt=r['alternativas'][0]['receipt'];self.assertEqual(cain.feedback(self.path,receipt,True)['eventos'],1)
  with self.assertRaises(ValueError):cain.feedback(self.path,receipt,True)
  r2=cain.propose(self.path,p,100,1000);self.assertEqual(r2['alternativas'][0]['estilo'],r['alternativas'][0]['estilo'])
  self.assertFalse((self.path/'va.sqlite').exists())
  with closing(sqlite3.connect(self.path/'cain24'/'catalogo.sqlite')) as db:
   self.assertEqual(db.execute('pragma integrity_check').fetchone()[0],'ok')
   g=json.loads(db.execute('SELECT state FROM graphs').fetchone()[0]);self.assertEqual(sum(a['acertos'] for a in g['arestas'].values()),1)
 def test_abstencao_sem_fatos_ou_node(self):
  self.assertEqual(cain.propose(self.path,{'titulo':'Caneca','descricao':''},100,1000)['estado'],'sem_proposta')
  with patch.dict(os.environ,{'CAIN_NODE':'missing_node_va_qa'}):self.assertEqual(cain.propose(self.path,FACTS,100,1000)['estado'],'sem_proposta')
  forbidden={**FACTS,'preco':1}
  with self.assertRaises(ValueError):cain.propose(self.path,forbidden,100,1000)
if __name__=='__main__':unittest.main(verbosity=2)
