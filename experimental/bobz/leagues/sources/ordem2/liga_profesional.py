"""Apura a Liga Profesional e monta o calendário anual anunciado para 2027."""
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path

DIR=Path(__file__).resolve().parent
EDICAO=json.loads((DIR/'liga_profesional_2026.json').read_bytes())
ZONAS={int(t):s for t,s in EDICAO['zonas'].items()}


def tabela(jogos, campo):
    rows={t:[t,0,0,0,0,0,0,0] for t in campo}
    for _,_,m,v,x,y in jogos:
        for t,g,c in ((m,x,y),(v,y,x)):
            if t not in rows:
                continue
            r=rows[t]
            r[1]+=3*(g>c)+(g==c)
            r[2]+=1
            r[3]+=g>c
            r[4]+=g==c
            r[5]+=g<c
            r[6]+=g
            r[7]+=c
    return sorted(rows.values(),key=lambda r:(r[1],r[6]-r[7],r[6]),reverse=True)


def descensos(anual, prom):
    medias=sorted((Fraction(sum(pontos),n),t) for t,*pontos,n in prom)
    if medias[0][0]==medias[1][0]:
        raise ValueError('O promedio exige desempate')
    primeiro=medias[0][1]
    pontos=sorted((p,t) for t,p,*_ in anual if t!=primeiro)
    if pontos[0][0]==pontos[1][0]:
        raise ValueError('A tabela anual exige desempate')
    return primeiro,pontos[0][1]


def calendarios(pares, inverter=False):
    """Cada semestre disputa todos os clássicos e 210 confrontos diferentes."""
    if len(pares)!=15 or len({t for p in pares for t in p})!=30:
        raise ValueError('São necessários 15 clássicos distintos para os 30 clubes')
    a,b=zip(*pares,strict=True)
    def mando(t,u,volta=False):
        return (u,t) if volta!=inverter else (t,u)
    ap,cl=[],[]
    for i in range(15):
        ap.append([mando(a[i],b[i],i%2!=0)])
        cl.append([mando(a[i],b[i],i%2==0)])
        for j in range(1,8):
            l,r=(i-j)%15,(i+j)%15
            ap[-1].extend((mando(a[l],a[r],(r-l)%15>7),mando(b[r],b[l],(r-l)%15>7)))
            cl[-1].extend((mando(a[l],b[r]),mando(b[l],a[r])))
    return ap,cl


def conferir():
    esperadas=EDICAO['tabelas']
    ap,cl=(EDICAO[k] for k in ('apertura','clausura'))
    for s,jogos in enumerate((ap,cl)):
        for k,z in enumerate('AB'):
            r=tabela(jogos,[t for t,v in ZONAS.items() if v==z])
            assert len(r)==15 and {tuple(x) for x in r}=={tuple(x) for x in esperadas[2*s+k]}
    anual=tabela(ap+cl,ZONAS)
    assert anual[0][0:3]==[139,63,32] and {tuple(x) for x in anual}=={tuple(x) for x in esperadas[4]}
    assert descensos(anual,EDICAO['promedio'])==(5659,2717)
    proj=[[{5659:71967,2717:73334}.get(t,t) for t in p] for p in EDICAO['clasicos']]
    campo={t for p in proj for t in p}
    a,b=calendarios(proj)
    assert len(a)==len(b)==15
    for jogos,sentido in ((a,0),(b,1)):
        for i,rodada in enumerate(jogos):
            p=proj[i]
            assert len(rodada)==15 and {t for j in rodada for t in j}==campo
            assert set(rodada[0])==set(p) and rodada[0][0]==p[(i+sentido)%2]
    total=Counter(frozenset(j) for r in a+b for j in r)
    assert len(total)==435 and sum(n==2 for n in total.values())==15
    assert Counter(j[0] for r in a+b for j in r)==dict.fromkeys(campo,15)
    x,y=calendarios(proj,True)
    assert all(t==u[::-1] for r,s in zip(a+b,x+y,strict=True) for t,u in zip(r,s,strict=True))
    return {'partidas_2026':len(ap+cl),'partidas_projetadas':sum(map(len,a+b)),
            'campeao_anual':anual[0][0],'descensos_2026':descensos(anual,EDICAO['promedio'])}


if __name__=='__main__':
    print(conferir())
