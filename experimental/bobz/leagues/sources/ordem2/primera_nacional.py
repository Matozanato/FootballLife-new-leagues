"""Replay das duas zonas e do Reducido da Primera Nacional 2026."""
from collections import defaultdict
import json
from pathlib import Path
import sys

DIR=Path(__file__).resolve().parent
sys.path.insert(0,str(DIR.parent/'conmebol'))
from argentina import primera_nacional

EDICAO=json.loads((DIR/'primera_nacional_2026.json').read_bytes())


def tabela():
    st=defaultdict(lambda:[0]*7)
    for jogos in EDICAO['jogos'].values():
        for _,_,a,b,g,h,_ in jogos:
            for i,pro,contra in ((a,g,h),(b,h,g)):
                z=st[i];z[0]+=3*(pro>contra)+(pro==contra);z[1]+=1
                z[2]+=pro>contra;z[3]+=pro==contra;z[4]+=pro<contra
                z[5]+=pro;z[6]+=contra
    chaves=lambda linha:(linha[1],linha[6]-linha[7],linha[6])
    return [sorted(([i,*st[i]] for i,*_ in tab),key=chaves,reverse=True) for tab in EDICAO['tabelas']]


def replay(variante=0):
    raw=tabela()
    dados=[[[i,p,gf-ga,gf] for i,p,_,_,_,_,gf,ga in t] for t in raw]
    finais=EDICAO['final'];reduc=EDICAO['reduzido']
    hist=[{(i[1],i[2]):i[3:5] for i in fase} for fase in ([finais],*reduc)]
    resultados={}
    corte=[]
    while (pendente:=primera_nacional(*dados,[],resultados)).get('pendente'):
        fase=pendente['fases'][-1];indice=len(resultados)
        obrigatorios=hist[indice] if indice<len(hist) else {}
        for chave in fase['chaves']:
            a,b=chave;ida=(a,b) if (a,b) in obrigatorios else (b,a)
            placares=[]
            for i in range(fase['jogos_por_chave']):
                h,v=ida if i==0 else ida[::-1]
                x,y=obrigatorios.get((h,v),(None,None))
                if x is None:
                    corte.append((fase['nome'],h,v))
                    if fase['nome']=='final' and not variante:
                        x,y=(1,0) if h==a else (0,1)
                    else:
                        x,y=(1,0) if variante else (0,1)
                placares.append((x,y) if h==a else (y,x))
            empate=sum(x-y for x,y in placares)==0
            resultado={'placares':placares}
            if empate and fase['nome'] in ('final','final_primeiro_acesso'):
                resultado['penaltis']=b if variante else a
            resultados.setdefault(fase['nome'],[]).append(resultado)
    copa=[i for tab in raw for i,*_ in tab[:7]]
    melhor=max((z[7] for z in raw),key=lambda l:(l[1],l[6]-l[7],l[6]))
    return {**pendente,'copa_2027':copa+[melhor[0]],'resultados_simulados':corte,'placares':resultados}


if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
