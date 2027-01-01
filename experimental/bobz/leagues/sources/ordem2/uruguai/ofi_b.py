"""Abre a Divisional B com a preliminar e dez séries sob um único CID."""
from collections import Counter
from itertools import permutations

from ofi import OFI, classificar, equipes, exigir, vencedores
from torneios_ofi import B, CHAVE_B, CIDB, campo_a

B_SERIES_2=54272
JOGOS=OFI['jogos']['B']


def abertura_b(projetar=True):
    todos=equipes(JOGOS)
    campo_a_2027={t for grupo in campo_a(True).values() for t in grupo}
    catalogo={c['id']:c for c in OFI['clubes']}
    if not projetar:
        return {t:t for t in sorted(todos)}
    sai=sorted(todos&campo_a_2027)
    entra=sorted(catalogo.keys()-todos-campo_a_2027-{78820})
    exigir(len(sai)==len(entra)==6,'O campo provisório da OFI B mudou')
    def afinidade(t,u):
        a,b=catalogo[t],catalogo[u]
        return 2*(a['departamento_competitivo']==b['departamento_competitivo'])+(a['cidade']==b['cidade'])
    pareados=max(permutations(entra),key=lambda p:sum(afinidade(t,u) for t,u in zip(sai,p,strict=True)))
    novas={t:t for t in todos}
    novas.update(zip(sai,pareados,strict=True))
    exigir(len(set(novas.values()))==52 and not set(novas.values())&campo_a_2027,'Sobreposição entre as divisões da OFI')
    return novas


def configurar(projetar=True):
    troca=abertura_b(projetar)
    preliminar=[j for j in JOGOS if j['fase']=='preliminar']
    chaves=[(j['local'],j['visitante']) for j in preliminar if j['rodada']==1]
    jogos=[j for j in JOGOS if j['fase']=='grupos']
    r=classificar()['B']
    ids_pre=[t for chave in chaves for t in chave]
    vencem=vencedores(preliminar)
    promover={next(t for t in chave if t in vencem):52+i for i,chave in enumerate(chaves)}
    promover[r['melhor_perdedor_preliminar']]=65
    ids_diretos=set(troca)-set(ids_pre)
    cortes=[ids_pre]
    for letras in ('ABCDE','FGHIJ'):
        cortes.append([t for letra in letras for t in r['series'][letra] if t in ids_diretos])
    pos={t:i for i,t in enumerate(t for corte in cortes for t in corte)}
    pos.update(promover)
    exigir(len(chaves)==13 and len(set(ids_pre))==26 and sum(map(len,cortes))==52 and
           (set(cortes[1])|set(cortes[2]))==ids_diretos,'Cortes incompatíveis com a preliminar')
    campos=[[troca[t] for t in corte] for corte in cortes]
    grupos=[[pos[t] for t in r['series'][letra]] for letra in 'ABCDEFGHIJ']
    exigir(set(t for g in grupos for t in g)==set(range(26,66)),'A preliminar não produz 40 inscritos distintos')
    grades=[]
    for letras in ('ABCDE','FGHIJ'):
        grade=[(j['rodada'],pos[j['local']],pos[j['visitante']]) for j in jogos if j['serie'] in letras]
        exigir(Counter(x[0] for x in grade)==dict.fromkeys(range(1,7),10),'Rodada incompleta')
        grades.append(grade)
    return {'cid':CIDB,'cortes':list(zip((CHAVE_B,B,B_SERIES_2),campos,strict=True)),
            'grupos':grupos,'grades':grades,'classificados_2026':r,'trocas':{a:b for a,b in troca.items() if a!=b}}


if __name__=='__main__':
    for projecao in (False,True):
        c=configurar(projecao)
        print(projecao, [len(bloco) for _,bloco in c['cortes']], [len(g) for g in c['grades']],c['trocas'])
