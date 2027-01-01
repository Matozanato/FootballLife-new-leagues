"""Verifica os campos e as vagas da Liga3 peruana de 2026."""
from collections import Counter
import json
from pathlib import Path

from abertura import check
from peru import pontos

EDICAO=json.loads(Path(__file__).with_name('liga3_2026.json').read_bytes())


def rodada(tabela,jogos,bonus,divergencias):
    ids=[t[0] for t in tabela]
    grade=Counter((a,b) for a,b,_,_ in jogos)
    check(grade=={(a,b):1 for a in ids for b in ids if a!=b},'Uma volta regional está incompleta')
    escriturados=[(a,b,x,y) for a,b,x,y in jogos if x is not None]
    t=pontos(ids,escriturados,bonus)
    for n,pts,pj,_,_,_,gp,_,sg in tabela:
        check(t[n][0]==pts and sum(n in par[:2] for par in escriturados)==pj,'Pontuação ou jogos divergentes')
        if tuple(t[n][1:])!=(sg,gp):
            divergencias[n]={'soma_de_placares':t[n][1:],'tabela':(sg,gp)}
    fila=sorted(t,key=t.get,reverse=True)
    check(fila==ids,'A ordem do grupo mudou')
    return fila,t


def apurar():
    regio=EDICAO['regional']
    final=EDICAO['final']
    check(list(map(len,regio['tabelas']))==[9,10,9,9] and sum(map(len,regio['tabelas']))==len(EDICAO['clubes'])==37,
          'O número de inscritos diverge do artigo 7')
    grupos=[];descensos=[];bonificacoes={};divergencias={}
    campos={'regional':{},'final':{}}
    for fase,letras in (('regional','1234'),('final','ABCD')):
        for g,tab in zip(letras,EDICAO[fase]['tabelas'],strict=True):
            jogos=[(a,b,x,y) for _,l,_,a,b,x,y,*_ in EDICAO[fase]['partidas'] if l==g]
            ordem,stats=rodada(tab,jogos,bonificacoes if fase=='final' else {},divergencias.setdefault(g,{}))
            campos[fase][g]=ordem
            if fase=='regional':
                grupos.append(ordem[:4])
                descensos.extend(ordem[-2:])
                bonificacoes.update(zip(ordem[:2],(2,1),strict=True))
    for i,p in enumerate('ABCD'):
        outro=i^1
        campo={grupos[i][0],grupos[outro][1],grupos[i][2],grupos[outro][3]}
        check(campo==set(campos['final'][p]),'O cruzamento da segunda fase diverge do artigo 7')
    k=campos['final']
    quartas=[(k['ABCD'[i^1]][1],k[p][0]) for i,p in enumerate('ABCD')]
    jog=regio['partidas']
    return {'regulares':len(jog),'cancelados':[j[3:5] for j in jog if j[5] is None],
            'sem_mando_programado':sum(j[2] is None and j[5] is not None for j in jog),
            'descensos':descensos,'grupos_finais':campos['final'],'quartas_mando_de_ida':quartas,
            'jogos_finais':len(final['partidas']),'bonus':bonificacoes,'divergencias':{k:v for k,v in divergencias.items() if v}}


if __name__=='__main__':
    print(json.dumps(apurar(),ensure_ascii=False,indent=2))
