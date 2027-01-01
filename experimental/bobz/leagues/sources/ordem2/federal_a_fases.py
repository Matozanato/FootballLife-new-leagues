"""Reconstitui as classificações do Federal A de acordo com o boletim de abril de 2026."""
from fractions import Fraction
from itertools import groupby
import json

from federal_a import EDICAO, FONTE
from abertura import check

RESULTADOS=json.loads((FONTE/'desfechos.json').read_bytes())
ORIGEM={c['id']:c['zona'] for c in EDICAO['clubes']}


def pontos(jogos, campo):
    tab={i:[0,0,0,0,0] for i in campo}  # pontos, jogos, pró, contra, pró fora
    for _,a,b,x,y in jogos:
        if a not in tab or b not in tab:
            continue
        for i,g,f in ((a,x,y),(b,y,x)):
            linha=tab[i]
            linha[0]+=3*(g>f)+(g==f)
            linha[1]+=1
            linha[2]+=g
            linha[3]+=f
            linha[4]+=g if i==b else 0
    return tab


def desempate(linha):
    p,_,gf,ga,fora=linha
    return p,gf-ga,gf,fora


def ordenar_primeira(jogos, campo):
    geral=pontos(jogos,campo)

    def ordenar(indices):
        if len(indices)==1:
            return indices
        mini=pontos(jogos,indices)
        chave=lambda i:desempate(mini[i])
        if len({chave(i) for i in indices})==1:
            return sorted(indices,key=lambda i:(desempate(geral[i]),-i),reverse=True)
        return [t for _,times in groupby(sorted(indices,key=chave,reverse=True),chave)
                for t in ordenar(list(times))]

    ordem=[t for _,times in groupby(sorted(geral,key=lambda i:geral[i][0],reverse=True),lambda i:geral[i][0])
           for t in ordenar(list(times))]
    return ordem,geral


def campos(ordens, tabela):
    z1,z2,z3,z4=ordens
    quinto=max((z[4] for z in (z2,z3,z4)),key=lambda i:desempate(tabela[i]))
    return (z1[:5]+z2[:4], z3[:4]+z4[:4]+[quinto],
            z1[5:]+[i for i in z2[4:] if i!=quinto], [i for i in z3[4:]+z4[4:] if i!=quinto])


def segunda(jogos, campos_fase, iniciais):
    grade=[]
    acumuladas=[]
    for g, campo in enumerate(campos_fase):
        st=pontos(jogos,campo)
        check(all(t[1]==len(campo)-1 for t in st.values()),'Insumos de zona do Federal A incompletos')
        soma={i:Fraction(st[i][0]+iniciais[i][0],st[i][1]+iniciais[i][1] if g%2==0 else 1) for i in campo}
        ordem=sorted(st,key=lambda i:(*desempate(st[i])[:3],soma[i],-i),reverse=True)
        grade.append((ordem,st))
        acumuladas.append(soma)
    return grade,acumuladas


def descensos(acumuladas, jogos_extras):
    quedas=[]
    for medias in acumuladas[2:]:
        ordem=sorted(medias,key=medias.get)
        if medias[ordem[1]]!=medias[ordem[2]]:
            quedas.extend(ordem[:2])
            continue
        empatados=[i for i in ordem if medias[i]==medias[ordem[1]]]
        antes=[i for i in ordem if medias[i]<medias[ordem[1]]]
        chave=frozenset(empatados)
        if len(empatados)!=2 or len(antes)!=1 or chave not in jogos_extras:
            raise ValueError('Descenso depende da partida de desempate')
        quedas.extend(antes+[jogos_extras[chave]])
    return quedas


def ordenar_series(series, sementes):
    chave=[]
    for ida,volta in series:
        _,a,b,x,y=ida
        _,c,d,z,w=volta
        check((c,d)==(b,a),'Série do Federal A sem inversão de mandos')
        reg_a=(x>y)-(x<y)+(w>z)-(w<z)
        saldo=x+w-y-z
        ganha=(reg_a,saldo,-sementes.index(a))>(-reg_a,-saldo,-sementes.index(b))
        chave.append((a,b) if ganha else (b,a))
    return chave


def series_por_chave(jogos, chaves):
    por_mando={(j[1],j[2]):j for j in jogos}
    resultado=[(por_mando.pop((c,f)),por_mando.pop((f,c))) for c,f in chaves]
    check(not por_mando,'Jogo sem série no Federal A')
    return resultado


def cruzar(sementes):
    metade=len(sementes)//2
    return list(zip(sementes[:metade-1:-1],sementes[:metade],strict=True))


def eliminatorias(inicio, viradas=(0,0)):
    a,b,ra,rb=inicio['classificacoes']
    fase_titulo=RESULTADOS['fase_titulo']
    _,loc,vis,gl,gv=fase_titulo[-1]
    check(gl!=gv,'Final do título precisa de decisão por pênaltis')
    campeao,vice=(loc,vis) if gl>gv else (vis,loc)
    t=RESULTADOS['tabelas']
    dados={i:(int(r['Points']),int(r['Ratio']),int(r['Goals'].split(':')[0]),int(r['GamePlayed']))
           for tab in t.values() for i,r in tab}
    jogos_por_clube=pontos(RESULTADOS['segunda_e_revalida'],ORIGEM)

    def posicao_campeonato(i):
        return ((a if i in a else b).index(i),*(-v for v in dados[i][:3]),-jogos_por_clube[i][4])

    sementes=sorted(a+b,key=posicao_campeonato)
    quartas=ordenar_series(series_por_chave(fase_titulo[:8],inicio['quartas']),sementes)

    def ida_volta(a,b):
        return (b,a) if sementes.index(a)<sementes.index(b) else (a,b)

    semi=[ida_volta(quartas[i][0],quartas[i+1][0]) for i in (0,2)]
    duplas=ordenar_series(series_por_chave(fase_titulo[8:12],semi),sementes)
    check({x[0] for x in duplas}=={campeao,vice},'Final do Campeonato divergente')

    base=sorted((p for _,p in quartas),key=posicao_campeonato)
    for x,y in zip(a[4:],b[4:],strict=True):
        base.extend(sorted((x,y),key=lambda i:(*dados[i][:3],jogos_por_clube[i][4]),reverse=True))
    ra=[i for i in ra if i not in inicio['descensos']][:5]
    rb=[i for i in rb if i not in inicio['descensos']][:5]
    for x,y in zip(ra,rb,strict=True):
        base.extend(sorted((x,y),key=lambda i:(Fraction(dados[i][0],dados[i][3]),*dados[i][1:3],
                                              jogos_por_clube[i][4]),reverse=True))
    r2, r3, r4, r5, _ = RESULTADOS['revalida']

    def etapa(sementes,historico):
        confrontos=cruzar(sementes)
        jogos=series_por_chave([j for s in historico for j in s],confrontos)
        return sorted((x[0] for x in ordenar_series(jogos,sementes)),key=sementes.index), confrontos

    g2,c2=etapa(base,r2)
    g3,c3=etapa(sorted((perdeu for _,perdeu in duplas),key=posicao_campeonato)+g2,r3)
    g4,c4=etapa([vice]+g3,r4)
    idas=[serie[0] for serie in r5]
    voltas=[['2026-11-29',b,a,0,3*v] for (_,a,b,_,_),v in zip(idas,viradas,strict=True)]
    g5,c5=etapa(g4,[list(v) for v in zip(idas,voltas,strict=True)])
    check(len(g5)==2 and len(set(g5))==2,'Final da Reválida incompleta')
    return {'primeiro_acesso':campeao,'vice_campeonato':vice,'semis_campeonato':semi,
            'cruces_revalida':[c2,c3,c4,c5],'final_revalida':cruzar(g5)[0],'voltas_semis_projetadas':voltas}


def abertura():
    partes=[]
    iniciais={}
    for z in range(1,5):
        lista=[i for i,o in ORIGEM.items() if z==o]
        ordem,tab=ordenar_primeira(RESULTADOS['primeira_fase'],lista)
        partes.append(ordem)
        iniciais.update(tab)
    grupos=campos(partes,iniciais)
    grade,somas=segunda(RESULTADOS['segunda_e_revalida'],grupos,iniciais)
    ca,cb,ra,rb=grade
    a,b=ca[0],cb[0]
    quartas=[(b[3],a[0]),(b[2],a[1]),(a[3],b[0]),(a[2],b[1])]
    extras={frozenset((77930,77936)):77936}
    fora=descensos(somas,extras)
    return {'primeira':partes,'segunda_e_revalida':grupos,
            'classificacoes':[ord for ord,_ in grade],'quartas':quartas,'descensos':fora}


if __name__=='__main__':
    print(json.dumps(abertura(),indent=2))
