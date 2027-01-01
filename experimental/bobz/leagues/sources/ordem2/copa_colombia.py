"""Apura a Copa BetPlay, aplicando a revisão DIMAYOR de agosto de 2026."""
from collections import Counter
from itertools import combinations
import json
from pathlib import Path

from abertura import check
from chile_anfa import decidir

EDICAO=json.loads(Path(__file__).with_name('copa_colombia_2026.json').read_bytes())
LIGAS=json.loads((Path(__file__).parent.parent/'conmebol/betplay_2026.json').read_bytes())
PARES=((7,0),(5,2),(3,4),(1,6),(0,7),(2,5),(4,3),(6,1))
VAGAS=('D2','B2','D1','B1','A1','C1','A2','C2')
GRADE=(((1,4),(3,2)),((0,1),(4,3)),((3,0),(2,4)),((0,2),(1,3)),((4,0),(2,1)))


def apurar(ed=EDICAO):
    a,b=([r[0] for r in LIGAS[t]['tabela']] for t in ('A1','B1'))
    check(set(a+b)==set(map(int,ed['clubes'])) and len(set(a+b))==36,'Campo da Copa BetPlay inválido')
    vagas={}
    for i,(g,d) in enumerate(ed['grupos'].items()):
        ranking=d['ranking']
        check(ranking==[a[8+i],a[12+i],a[16+i],b[11-i],b[15-i]],'Campo da fase 1A difere do Art. 8')
        pares={(j,ranking[h],ranking[v]) for j,partidas in enumerate(GRADE,1) for h,v in partidas}
        check(pares=={(j,h,v) for j,_,h,v,*_ in d['jogos']} and len(d['jogos'])==10,'Mandos da fase 1A divergentes')
        linhas={i:[0]*9 for i in ranking}
        for _,_,h,v,x,y in d['jogos']:
            for t,gp,gc,fora in ((h,x,y,False),(v,y,x,True)):
                vals=(3 if gp>gc else int(gp==gc),1,int(gp>gc),int(gp==gc),int(gp<gc),gp,gc,gp*fora,gc*fora)
                linhas[t]=[u+w for u,w in zip(linhas[t],vals,strict=True)]
        ordem=sorted(linhas,key=lambda t:(linhas[t][0],linhas[t][5]-linhas[t][6],
                     linhas[t][5],linhas[t][7],-linhas[t][6],-linhas[t][8]),reverse=True)
        check([[t,*linhas[t][:7]] for t in ordem]==d['tabela'],'Tabela de '+g+' diverge')
        vagas.update({g+str(j):t for j,t in enumerate(ordem[:2],1)})
    e=ed['eliminatorias']
    pre={}
    for k,(i,j) in zip('ABCDEFGH',PARES,strict=True):
        jogos=e['fase1b'][k]
        check(jogos[0][1:3]==[a[i],b[j]],'Chave '+k+' difere do Art. 12')
        pre[k]=decidir(*jogos)[0]
    oitavas=[]
    for k,v in zip(pre,VAGAS,strict=True):
        adversarios={pre[k],vagas[v]}
        jogo,=[m for m in e['oitavas'] if set(m[1:3])==adversarios]
        oitavas.append(decidir(jogo)[0])
    q=[]
    for l,r in zip(oitavas[::2],oitavas[1::2],strict=True):
        jogo,=[m for m in e['quartas'] if set(m[1:3])=={l,r}]
        q.append(decidir(jogo)[0])
    s=[]
    for l,r in zip(q[::2],q[1::2],strict=True):
        ida,volta=[m for m in e['semis'] if set(m[1:3])=={l,r}]
        s.append(decidir(ida,volta)[0])
    check(set(s)==set(e['final'][0][1:3]) and set(s)==set(e['final'][1][1:3]),'Os finalistas divergem')
    check(len({frozenset(m[2:4]) for g in ed['grupos'].values() for m in g['jogos']})==
          sum(len(list(combinations(g['ranking'],2))) for g in ed['grupos'].values()),'Jogo duplicado na fase 1A')
    return {'grupos':vagas,'vencedores_1b':pre,'oitavas':oitavas,'quartas':q,'finalistas':s,
            'partidas_offline':sum(len(g['jogos']) for g in ed['grupos'].values())+
                sum(map(len,e['fase1b'].values()))+sum(len(e[k]) for k in ('oitavas','quartas','semis','final')),
            'placares_publicados':sum(len(g['jogos']) for g in ed['grupos'].values())+
                sum(map(len,e['fase1b'].values()))+sum(len(e[k]) for k in ('oitavas','quartas','semis'))}


if __name__=='__main__':
    print(json.dumps(apurar(),ensure_ascii=False,indent=2))
