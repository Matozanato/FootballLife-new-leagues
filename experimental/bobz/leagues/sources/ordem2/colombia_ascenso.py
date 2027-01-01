"""Apura os acessos, os quadrangulares e o promedio da Colômbia em 2026."""
from collections import Counter
from fractions import Fraction
from itertools import permutations
import json
from pathlib import Path

from abertura import check
from chile_anfa import decidir
from copa_colombia import LIGAS

EDICAO=json.loads(Path(__file__).with_name('colombia_ascenso_2026.json').read_bytes())


def acumular(times, jogos):
    linhas={i:[0]*9 for i in times}
    for _,h,v,x,y,*_ in jogos:
        check(h in linhas and v in linhas and h!=v and min(x,y)>=0,'Resultado inválido')
        for t,gp,gc,fora in ((h,x,y,False),(v,y,x,True)):
            vals=(3 if gp>gc else int(gp==gc),1,int(gp>gc),int(gp==gc),int(gp<gc),gp,gc,gp*fora,gc*fora)
            linhas[t]=[a+b for a,b in zip(linhas[t],vals,strict=True)]
    return linhas


def campanha(l):
    p,_,_,_,_,gf,ga,af,aa=l
    return p,gf-ga,gf,af,-ga,-aa


def ordem_acesso(c1,c2,anual,resultado_gran=None):
    check(len(anual)==16 and len(set(anual))==16 and {c1,c2}<=set(anual),'Tabela anual inválida')
    candidatos=(c1,c2)
    if c1==c2:
        return {'direto':[c1],'repescagem':[t for t in anual if t!=c1][:2]}
    cabecas=[t for t in candidatos if t in anual[:2]]
    if len(cabecas)==2:
        return {'direto':sorted(cabecas,key=anual.index)}
    if len(cabecas)==1:
        outro=next(t for t in candidatos if t!=cabecas[0])
        return {'direto':cabecas,'repescagem':[outro,next(t for t in anual if t not in candidatos)]}
    if resultado_gran is None:
        return {'direto':[],'gran_final':list(candidatos)}
    check(resultado_gran in candidatos,'Vencedor da Gran Final inválido')
    return {'direto':[resultado_gran],
            'repescagem':[next(t for t in candidatos if t!=resultado_gran),anual[0]]}


def apurar(gols_volta=(0,0),penaltis=(0,0)):
    ordem=[];todos=[];campeoes=[]
    ed=EDICAO
    for fase in ('B1','B2'):
        data=LIGAS[fase]
        regular=[i for i,*_ in data['tabela']]
        quali=[];finalistas=[]
        jogos=[j[1:] for j in data['jogos']]
        for g in ed[fase]['grupos']:
            ids=[r[0] for r in g['tabela']]
            jogos_fase=[j[1:] for j in g['jogos']]
            check(Counter(tuple(j[1:3]) for j in jogos_fase)==Counter(permutations(ids,2)),'Quadrangular incompleto')
            q=acumular(ids,jogos_fase)
            ordenados=sorted(q,key=lambda i:(q[i][0],i in regular[:2],*campanha(q[i])[1:],-regular.index(i)),reverse=True)
            check([[i,*q[i][:7]] for i in ordenados]==g['tabela'],'Tabela do quadrangular diverge')
            quali.extend(ordenados);finalistas.append(ordenados[0])
            jogos.extend(jogos_fase)
        check(set(quali)==set(regular[:8]) and len(set(quali))==8,'Classificados fora do G8')
        envio=ed[fase]['final']
        if fase=='B2':
            ida,volta=envio;envio=[ida,[*volta[:3],*gols_volta,*penaltis]]
        check(set(envio[0][1:3])==set(finalistas),'Finalistas divergentes')
        campeoes.append(decidir(*envio)[0])
        jogos.extend(envio);todos.extend(jogos)
        ordem.append(regular)
    acumulada=acumular(ordem[0],todos)
    anual=sorted(acumulada,key=lambda i:campanha(acumulada[i]),reverse=True)
    prom={int(i):d for i,d in ed['promedio'].items()}
    atual=acumular(prom,[j[1:] for r in ('A1','A2') for j in LIGAS[r]['jogos']])
    check(all(prom[i][-2:]==[r[1],r[0]] for i,r in atual.items()),'Promedio: base de 2026 difere da publicação')
    classif=sorted(prom,key=lambda i:(Fraction(sum(prom[i][1::2]),sum(prom[i][::2])),
                                     *campanha(atual[i]),atual[i][2]),reverse=True)
    return {'campeoes':campeoes,'classificacao_b':anual,'acesso':ordem_acesso(*campeoes,anual),
            'descensos':classif[-2:][::-1],'classificacao_descenso':classif,'jogos':len(todos)}


if __name__=='__main__':
    print(json.dumps({'Quindio':apurar(),'Boca':apurar((0,3))},ensure_ascii=False,indent=2))
