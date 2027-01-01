"""Reconstitui a Liga2 peruana pela grade, pelos bônus e pelas tabelas homologadas."""
from collections import Counter, defaultdict
import json
from pathlib import Path

from abertura import check

EDICAO=json.loads(Path(__file__).with_name('liga2_2026.json').read_bytes())
FONTE_RODADAS='https://liga2.pe/fixture-y-resultados-de-la-fase-regional-liga2-caliente-2026/'
RODADAS_SAN_MARCOS={
    ('San Marcos','Pirata FC'):3, ('Carlos A. Mannucci','San Marcos'):4,
    ('San Marcos','Deportivo Llacuabamba'):5, ('USMP','San Marcos'):6,
    ('San Marcos','ADA Jaén'):7, ('UCV','San Marcos'):9,
    ('Unión Comercio','San Marcos'):10, ('San Marcos','Academia Cantolao'):11,
    ('Pirata FC','San Marcos'):12, ('San Marcos','Carlos A. Mannucci'):13,
    ('Deportivo Llacuabamba','San Marcos'):14, ('San Marcos','USMP'):15,
    ('ADA Jaén','San Marcos'):16, ('San Marcos','UCV'):18,
}


def fase_regional(edicao=EDICAO):
    jogos=[dict(j) for j in edicao['jogos'] if j['fase'] in ('Grupo 1','Grupo 2')]
    dias={r:min(j['dia'] for j in jogos if j['rodada']==r) for r in range(1,19)}
    faltantes=0
    for j in jogos:
        if not j['rodada']:
            r=RODADAS_SAN_MARCOS[tuple(j['clubes'])]
            j.update(rodada=r,dia=dias[r],fonte_rodada=FONTE_RODADAS)
            faltantes+=1
    check(faltantes==14,'Quantidade de mandos administrativos divergente')
    for grupo in ('Grupo 1','Grupo 2'):
        mandos=[j for j in jogos if j['fase']==grupo]
        pares=Counter(tuple(j['clubes']) for j in mandos)
        check(len(pares)==72 and all(n==1 and (b,a) in pares for (a,b),n in pares.items()),'Mandos regionais incompletos')
        for r in range(1,19):
            clubes=[t for j in mandos if j['rodada']==r for t in j['clubes']]
            check(len(set(clubes))==len(clubes)==8,f'Duplicata no {grupo}, rodada {r}')
    return jogos


def tabela(jogos):
    dados=defaultdict(lambda:[0,0,0,0,0,0,0,0])
    for j in jogos:
        a,b=j['clubes']
        x,y=j['gols']
        check(x is not None and y is not None and a!=b,'Partida regular sem apuração')
        for t,g,c in ((a,x,y),(b,y,x)):
            r=dados[t]
            r[0]+=1
            r[1]+=g>c
            r[2]+=g==c
            r[3]+=g<c
            r[4]+=g
            r[5]+=c
            r[6]+=g-c
            r[7]+=3*(g>c)+(g==c)
    return dados


def apurar(edicao=EDICAO):
    presididos=edicao['tabelas']
    fases=defaultdict(list)
    for j in edicao['jogos']:
        fases[j['fase']].append(j)
    grupos=list(presididos)
    check([len(fases[k]) for k in grupos]==[72,72,12,12,12,6,6],'Quantidade de partidas divergente')
    divergencias={}
    for k in grupos:
        calc=tabela(fases[k])
        check(set(calc)=={r[0] for r in presididos[k]},f'Clubes divergentes em {k}')
        ids={tuple(j['clubes']) for j in fases[k]}
        check(len(ids)==len(fases[k]) and all((b,a) in ids for a,b in ids),'Pares da fase incompletos')
        divergencias[k]=[]
        for nome,*r,bonus in presididos[k]:
            base=calc[nome]
            base[-1]+=bonus
            if base!=r:
                divergencias[k].append({'clube':nome,'placares_com_bonus':base,'tabela':r})
    g1,g2=([r[0] for r in presididos[g]] for g in ('Grupo 1','Grupo 2'))
    grupos_esperados=[
        {g1[0],g2[2],g1[3],g2[5]},
        {g2[0],g1[2],g2[3],g1[5]},
        {g1[1],g2[1],g1[4],g2[4]},
        {g1[6],g2[7],g1[8]},
        {g2[6],g1[7],g2[8]},
    ]
    check(grupos_esperados==[{r[0] for r in presididos[k]} for k in grupos[2:]],'Distribuição após a Fase Regional mudou')
    campeonato=[presididos[k] for k in grupos[2:5]]
    melhores=[t[0][0] for t in campeonato]
    segundo=max((t[1] for t in campeonato),key=lambda r:(r[-2],r[-3],r[-5]))
    melhores.append(segundo[0])
    semi=fases['Semifinal ida']
    check(len(semi)==2 and set(melhores)=={x for j in semi for x in j['clubes']},'Os semifinalistas publicados divergiram')
    acumulada={nome:[*r] for k in grupos[:2] for nome,*r,_ in presididos[k]}
    for t in campeonato:
        for nome,*r,bonus in t:
            r[-1]-=bonus
            acumulada[nome]=[x+y for x,y in zip(acumulada[nome],r,strict=True)]
    ordem=sorted(melhores,key=lambda n:(acumulada[n][-1],acumulada[n][-2],acumulada[n][-4]),reverse=True)
    check([j['clubes'] for j in semi]==[[ordem[3],ordem[0]],[ordem[2],ordem[1]]],
          'Os mandos de semifinal divergem da acumulada')
    vencedores=[]
    perdedores=[]
    for j in semi:
        a,b=j['clubes']
        (volta,)=[v for v in fases['Semifinal vuelta'] if v['clubes']==[b,a]]
        dif=j['gols'][0]-j['gols'][1]+volta['gols'][1]-volta['gols'][0]
        check(dif!=0,'Faltam os pênaltis da semifinal')
        vencedores.append(a if dif>0 else b)
        perdedores.append(b if dif>0 else a)
    check(set(vencedores)==set(fases['Final ida'][0]['clubes']) and
          set(perdedores)==set(fases['Repechaje ida'][0]['clubes']),'Cruzamentos de acesso divergentes')
    return {'partidas_regulares':144,'partidas_fase_final':48,'ordenacao_acumulada_dos_semifinalistas':ordem,
            'finalistas':vencedores,'repescagem':perdedores,
            'descensos':[presididos[k][-1][0] for k in grupos[-2:]],
            'divergencias':divergencias,'final_e_repescagem_em_aberto':True}


if __name__=='__main__':
    print(json.dumps(apurar(),ensure_ascii=False,indent=2))
