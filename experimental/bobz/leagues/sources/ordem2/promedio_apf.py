"""Artigos 10, 11 e 16 do Regulamento Geral da APF de abril de 2026."""
from collections import Counter
from fractions import Fraction
from itertools import groupby

from peru import pontos
from expandir import check


def apurar(historico,desempates=()):
    """Edições consecutivas da mesma divisão. Os jogos extras ficam fora do histórico."""
    check(1<=len(historico)<=3 and all(b['ano']==a['ano']+1 for a,b in zip(historico,historico[1:])),
          'São necessárias até três edições consecutivas')
    for ed in historico:
        ids=ed['inscritos']
        check(len(ids)==len(set(ids))>=2 and all(type(t) is int and t>0 for t in ids),'Inscritos inválidos')
        n=ed['jogos_previstos_por_clube']
        jogos=ed['jogos']
        check(type(n) is int and n>0 and set(ed['ajustes'])<=set(ids) and
              all(type(x) is int for x in ed['ajustes'].values()),'Ajuste ou previsão inválida')
        check(all(len(j)==4 and j[0] in ids and j[1] in ids and j[0]!=j[1] and
              all(type(g) is int and g>=0 for g in j[2:]) for j in jogos),'Partida fora da edição')
        check(Counter(t for j in jogos for t in j[:2])==dict.fromkeys(ids,n),'Edição regular incompleta')
    jogos_por_ano=[pontos(ed['inscritos'],ed['jogos'],ed['ajustes']) for ed in historico]
    atual=historico[-1]
    coef={}
    for t in atual['inscritos']:
        total=den=0
        for ed,tab in reversed(list(zip(historico,jogos_por_ano))):
            if t not in tab:
                break
            total+=tab[t][0]
            den+=ed['jogos_previstos_por_clube']
        coef[t]=Fraction(total,den)
    ordem=[]
    for _,empatados in groupby(sorted(coef,key=coef.get,reverse=True),key=coef.get):
        bloco=list(empatados)
        if len(bloco)==1:
            ordem.extend(bloco)
            continue
        diretos=[]
        for ed in reversed(historico):
            if not set(bloco)<=set(ed['inscritos']):
                break
            diretos+=ed['jogos']
        tab=pontos(bloco,diretos,{})
        anual=jogos_por_ano[-1]
        def criterio(t):
            return (tab[t][0],tab[t][1],anual[t][1],anual[t][2])
        for _,final in groupby(sorted(bloco,key=criterio,reverse=True),key=criterio):
            times=list(final)
            if len(times)>1:
                tipo='jogo_extra' if len(bloco)==2 else 'sorteio'
                registros=[d['ordem'] for d in desempates if d['tipo']==tipo and
                           len(d['ordem'])==len(times) and set(d['ordem'])==set(times)]
                check(len(registros)==1,f'Desempate pendente por {tipo} entre {sorted(times)}')
                times=registros[0]
            ordem.extend(times)
    return ordem,coef
