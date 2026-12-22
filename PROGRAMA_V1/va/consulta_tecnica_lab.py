"""Local laboratory for technical catalogue/stock questions only."""
from collections import defaultdict
import math,re
from . import catalogo

SCHEMA="va-consulta-tecnica-lab/1"
INTENTS={"estoque","catalogo"}
TOKEN=re.compile(r"[a-z0-9]{2,25}")
SKU=re.compile(r"LAB-[A-Z0-9]{2,16}\Z")

def _terms(x):
    return set(TOKEN.findall(catalogo.norm(re.sub(r"\bLAB-[A-Z0-9]+\b"," ",x,flags=re.I))))

def _intent(text,reviews):
    terms=_terms(text); vocab=defaultdict(lambda:[0,0]); counts=[0,0]
    exact=set();seen=set()
    for r in reviews:
        if not isinstance(r,dict) or r.get("revisado") is not True:continue
        intent=r.get("intencao");syntax=r.get("frase")
        if intent not in INTENTS or not isinstance(syntax,str) or not 1<=len(syntax.strip())<=220:
            raise ValueError("Frase técnica revisada inválida")
        key=(intent,catalogo.norm(syntax))
        if key in seen:continue
        seen.add(key)
        ix=int(intent=="estoque"); counts[ix]+=1
        if _terms(syntax)==terms:exact.add(intent)
        for w in _terms(syntax):vocab[w][ix]+=1
    if len(exact)>1:return None
    if len(exact)==1:return next(iter(exact))
    if min(counts)<3 or not terms:return None
    known=[w for w in terms if w in vocab]
    if len(known)<2:return None
    score=sum(math.log((vocab[w][1]+1)/(counts[1]+2))-math.log((vocab[w][0]+1)/(counts[0]+2)) for w in known)
    if abs(score)<.9:return None
    return "estoque" if score>0 else "catalogo"

def consulta(d):
    if d.get("estoque_ficticio") is not True:raise ValueError("Use somente catálogos fictícios no laboratório")
    rows=d.get("catalogo",[]);text=d.get("consulta"); reviews=d.get("revisoes",[])
    if not isinstance(rows,list) or len(rows)>200 or not isinstance(text,str) or not 1<=len(text.strip())<=220 or not isinstance(reviews,list) or len(reviews)>120:
        raise ValueError("Consulta ou catálogo inválido")
    entries=defaultdict(list)
    for x in rows:
        if not isinstance(x,dict) or not isinstance(x.get("sku"),str) or not SKU.fullmatch(x["sku"]) or not isinstance(x.get("titulo"),str) or not 1<=len(x["titulo"])<=160 or type(x.get("estoque")) is not int or not 0<=x["estoque"]<=10**6:
            raise ValueError("Linha fictícia inválida: use SKU LAB-, título e quantidade")
        entries[x["sku"]].append(x)
    def out(i=None,r=None,reason="sem_evidencia"):
        return {"schema":SCHEMA,"intencao":i,"registro":r,"abster":r is None,"criterio":reason,
                "ficticio":True,"nenhuma_operacao_executada":True}
    intent=_intent(text,reviews)
    if intent is None:return out(reason="intencao_ambigua_ou_dados_insuficientes")
    ids=set(re.findall(r"(?<![\w-])LAB-[A-Z0-9]+(?![\w-])",text.upper()))
    if len(ids)==1: pool=entries.get(next(iter(ids)),[])
    elif not ids and intent=="catalogo":
        q=_terms(text)
        ranked=[]
        for sk,el in entries.items():
            for x in el:
                t=_terms(x["titulo"])
                relevant=q&t
                if len(relevant)>=2:
                    ranked.append((len(relevant)/len(t),sk,x))
        ranked.sort(key=lambda z:-z[0])
        pool=[ranked[0][2]] if ranked and (len(ranked)==1 or ranked[0][0]-ranked[1][0]>.25) else []
    else:pool=[]
    if len(pool)!=1 or len(entries[pool[0]["sku"]])!=1:return out(intent,reason="sku_ausente_ou_ambiguo")
    p=pool[0]
    if intent=="estoque":return out(intent,{"sku":p["sku"],"estoque":p["estoque"]},"sku_exato_ficticio")
    cat=catalogo.sugerir(p["titulo"])[1]
    return out(intent,{"sku":p["sku"],"titulo":p["titulo"],"categorias_nativas":cat},"catalogo_ficticio")
