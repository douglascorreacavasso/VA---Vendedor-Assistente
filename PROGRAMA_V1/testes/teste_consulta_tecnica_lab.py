"""Actual VA route class, with only the absent shared shell substituted."""
import json,sys,types
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from va.catalogo import norm

def program():
    try: import nucleo_app
    except ModuleNotFoundError as exc:
        if exc.name!="nucleo_app":raise
        shell=types.ModuleType("nucleo_app")
        shell.Programa=type("Programa",(),{"api":lambda *a: {"fallback":True}})
        for k in ("preparar_saida_sem_console","ja_aberto","janela_edge","FioGEP"):setattr(shell,k,lambda *a,**kw:None)
        sys.modules["nucleo_app"]=shell
    from main import ProgramaVA
    app=ProgramaVA.__new__(ProgramaVA)
    # No superclass launch, SQLite, customers, providers, or current stock.
    return app

REV={
 "estoque":["saldo unidades disponíveis","quantidade estoque disponível","unidades restam no estoque","saldo disponível retirada"],
 "catalogo":["localizar ficha categoria modelo","consulta ficha produto catálogo","buscar categoria produto cadastrado","mostrar dados técnicos ficha"]
}
CAT=[("LAB-ALFA","Mouse técnico violeta",0),("LAB-BETA","Caderno escolar azul",3),("LAB-GAMA","Cabo de dados USB",22),("LAB-DELTA","Fone sem fio prata",7)]
ROWS=[{"intencao":i,"frase":msg,"revisado":True} for i,qs in REV.items() for msg in qs]

def baseline(q):
    s=norm(q)
    if any(w in s for w in ("estoque","saldo","quantidade","unidades")):return "estoque"
    if any(w in s for w in ("catalogo","ficha","categoria","produto")):return "catalogo"
    return None

def run():
    app=program();out=[]
    requested=[]
    def protected(token):
        requested.append(token)
        raise PermissionError("Acesso bloqueado pela guarda de clientes")
    app._exigir_acesso_clientes=protected
    try:app.api("/api/va",{"acao":"clientes"})
    except PermissionError:pass
    else:raise AssertionError("Guarda de clientes não chamada")
    assert requested==[None]
    for j,(sku,title,qty) in enumerate(CAT):
        inv=[dict(sku=sku,titulo=title,estoque=qty),dict(sku=f"LAB-OUTROS{j}",titulo="Referência secundária",estoque=qty+2)]
        def api(q,inventory=inv,**kw):
            return app.api("/api/va",dict({"acao":"consulta_tecnica_lab","estoque_ficticio":True,
                "consulta":q,"catalogo":inventory,"revisoes":ROWS},**kw))
        qr=[("estoque",f"saldo estoque disponível {sku}"),("catalogo",f"ficha modelo categoria {sku}")]
        for intent,q in qr:
            r=api(q)
            ok=r["intencao"]==intent and r["registro"]["sku"]==sku and (r["registro"]["estoque"]==qty if intent=="estoque" else r["registro"]["titulo"]==title)
            assert r["nenhuma_operacao_executada"] and r["ficticio"]
            out.append(dict(catalogo=j,intencao=intent,baseline=baseline(q)==intent,candidato=ok))
        assert api("dados gerais LAB-INEXISTENTE")["abster"]
        assert api(f"saldo estoque disponível {sku}",inv+inv[:1])["abster"]
        assert api(f"saldo estoque disponível {sku} LAB-OUTROS{j}")["abster"]
        assert api(f"saldo estoque disponível {sku}",revisoes=[])["abster"]
        try:api(f"saldo estoque disponível {sku}",estoque_ficticio=False)
        except ValueError:pass
        else:raise AssertionError("consulta sem ficção explícita")
    assert all(x["candidato"] for x in out)
    return dict(treino_frases=len(ROWS),holdout_catalogos=len(CAT),holdout_consultas=len(out),
                baseline_simples=sum(x["baseline"] for x in out),candidato=sum(x["candidato"] for x in out),
                linhas=out,sem_stock_real=True,sem_execucao=True,sem_cliente=True,guarda_nativa_cliente_preservada=True,sku_ambiguo_abstem=True,
                transport="dispatch ProgramaVA real, shell nucleo_app ausente substituído apenas no teste")
if __name__=="__main__":print(json.dumps(run(),ensure_ascii=False,indent=2))
