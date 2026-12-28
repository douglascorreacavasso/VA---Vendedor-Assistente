"""VA factual catalog draft fallback; no store, sales, contacts or customer data."""
import hashlib,json,os,sqlite3,subprocess
from contextlib import closing
from pathlib import Path
ENGINE=Path(__file__).parent/'cain24'
ALLOWED={'titulo':'Produto','descricao':'Descrição fornecida','categoria':'Categoria cadastrada','marca':'Marca','modelo':'Modelo'}
ATTR={'cor':'Cor','material':'Material','medidas_produto':'Medidas informadas','capacidade':'Capacidade informada'}
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def call(script,payload):
    p=subprocess.run([os.environ.get('CAIN_NODE','node'),str(ENGINE/script)],input=json.dumps(payload,ensure_ascii=False),text=True,encoding='utf8',capture_output=True,timeout=8,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if p.returncode:raise ValueError('CAIN indisponivel')
    x=json.loads(p.stdout)
    if not x.get('ok'):raise ValueError('CAIN recusou')
    return x
def connect(path):
    p=Path(path)/'cain24';p.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(p/'catalogo.sqlite')
    c.execute('CREATE TABLE IF NOT EXISTS receipts(receipt TEXT PRIMARY KEY,project TEXT,source TEXT,target TEXT,verdict INTEGER)')
    c.execute('CREATE TABLE IF NOT EXISTS graphs(project TEXT PRIMARY KEY,state TEXT)')
    return c
def state(c,project):
    row=c.execute('SELECT state FROM graphs WHERE project=?',(project,)).fetchone()
    return json.loads(row[0]) if row else None
def fields(p):
    out={}
    if not isinstance(p,dict):raise ValueError('Ficha invalida')
    if set(p)-set(ALLOWED)-{'atributos','sem_marca'}:raise ValueError('Somente campos factuais permitidos')
    for k,label in ALLOWED.items():
        v=p.get(k)
        if k=='marca' and p.get('sem_marca'):continue
        if isinstance(v,str) and v.strip() and len(v.strip())<=1500:out[label]=v.strip()
    attrs=p.get('atributos') or {}
    if not isinstance(attrs,dict) or set(attrs)-set(ATTR):raise ValueError('Atributos fora do escopo')
    for k,label in ATTR.items():
        v=attrs.get(k)
        if isinstance(v,str) and v.strip() and len(v.strip())<=300:out[label]=v.strip()
    return out
def propose(path,p,minimo,maximo):
    if type(minimo) is not int or type(maximo) is not int or not 1<=minimo<=maximo<=100000:raise ValueError('Limites locais invalidos')
    f=fields(p)
    desc=p.get('descricao','')
    if not isinstance(desc,str):raise ValueError('Descricao invalida')
    baseline={'estado':'sem_proposta','alternativas':[],'salvo':False}
    if len(desc)>=minimo:return baseline
    # A missing fact cannot be invented. Need additional supplied content.
    if 'Produto' not in f or len(f)<3 or sum(len(v) for v in f.values())<minimo*.45:return baseline
    n=len(f);project=digest(['VA',f['Produto'],f.get('Marca',''),f.get('Modelo','')]);source=f'descricao:{minimo}:{maximo}'
    styles=['ficha','qa','cartoes']
    try:
        with closing(connect(path)) as c,c:
            g=state(c,project)
            if g:
                rank=call('ccs-graph.cjs',{'action':'rank','project':project,'source':source,'state':g})['ranking']
                pref=[v['destino'] for v in rank if v['acertos']>v['erros']]
                styles.sort(key=lambda v:pref.index(v) if v in pref else 100)
        actions=[{'id':f'layout_{i}','role':f'layout_{i}','requires':[[0,0,0]],'delta':[],'assign':[[0,i+1]]} for i in range(3)]
        actions+=[{'id':f'field_{i}','role':f'field_{i}','requires':[[0,1,3],[i+1,0,0]],'delta':[],'assign':[[i+1,1]]} for i in range(n)]
        proposals=[]
        for i,style in enumerate(styles):
            q={'version':3,'goal':'plan','id':'va-'+digest([style,list(f)])[:16],'context':{'domain':'va-factual-draft','initial':[0]*(n+1),'limits':[3]+[1]*n,'target':[[0,i+1,i+1]]+[[j+1,1,1] for j in range(n)],'actions':actions,'horizon':16},'constraints':{'budget':2048,'alternatives':1}}
            r=call('bridge-r24.cjs',{'action':'request','request':q})['result']
            if type(r.get('used')) is not int or not 0<=r['used']<=2048:continue
            for a in r.get('alternatives',[]):
                steps=a.get('path',[])
                if len(steps)!=n+1 or steps[0]!=f'layout_{i}' or a.get('state')!=[i+1]+[1]*n:continue
                if any(not isinstance(v,str) or not v.startswith('field_') for v in steps[1:]):continue
                order=[int(v[6:]) for v in steps[1:]]
                if len(order)!=n or set(order)!=set(range(n)):continue
                pairs=[list(f.items())[j] for j in order]
                if style=='ficha':text='\n'.join(k+': '+v for k,v in pairs)
                elif style=='qa':text='\n\n'.join(k+'?\n'+v for k,v in pairs)
                else:text='\n\n'.join('['+k+']\n'+v for k,v in pairs)
                if not minimo<=len(text)<=maximo or not all(v in text for v in f.values()) or text==desc:continue
                receipt=digest([project,source,style,digest(f),steps])
                proposals.append({'receipt':receipt,'descricao':text,'campos':list(f),'comprimento':len(text),'estilo':style,'used':r['used'],'estado':'rascunho','salvo':False})
        if not proposals:return baseline
        with closing(connect(path)) as c,c:
            for a in proposals:c.execute('INSERT OR IGNORE INTO receipts VALUES (?,?,?,?,NULL)',(a['receipt'],project,source,a['estilo']))
        return {'estado':'proposta_caIN_r24','alternativas':proposals,'salvo':False,'aviso':'Fatos fornecidos, confira manualmente. Nenhum cadastro ou venda alterado.'}
    except (OSError,ValueError,sqlite3.Error,subprocess.TimeoutExpired):return baseline
def feedback(path,receipt,accepted):
    if type(accepted) is not bool:raise ValueError('Feedback explicito necessario')
    with closing(connect(path)) as c,c:
        row=c.execute('SELECT project,source,target,verdict FROM receipts WHERE receipt=?',(receipt,)).fetchone()
        if not row or row[3] is not None:raise ValueError('Recibo desconhecido ou avaliado')
        project,source,target,_=row
        g=call('ccs-graph.cjs',{'action':'learn','project':project,'state':state(c,project),'source':source,'target':target,'receipt':receipt,'accepted':accepted})
        c.execute('INSERT OR REPLACE INTO graphs VALUES (?,?)',(project,json.dumps(g['state'])))
        c.execute('UPDATE receipts SET verdict=? WHERE receipt=?',(int(accepted),receipt))
        return g['stats']
