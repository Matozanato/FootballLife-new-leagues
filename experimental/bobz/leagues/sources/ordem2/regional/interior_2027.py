"""Monta dois campos de bancada do Interior enquanto a AFA fecha as admissões."""
import argparse
from collections import defaultdict
from fractions import Fraction
import json
from pathlib import Path

from capacidade import check
from interface import DIR, REGIOES

FEDERAL = {77917:1, 77919:0, 77935:6, 77936:7}
PARES_FINAIS=((0,3),(1,2),(4,7),(5,6))
ZONAS=((0,1),(2,5),(3,4),(6,7))


def projetar(banco, alternativa=False):
    dados=json.loads((banco/'regional.json').read_bytes())
    desempenho=defaultdict(lambda:[0,0,0,0,0]);regiao={}
    grupos={(z['regiao'],z['zona']):z['inscritos'] for z in dados['zonas']}
    for (r,_),times in grupos.items():
        for t in times:regiao[t]=REGIOES.index(r)
    jogo=json.loads((DIR/'partidas_2026.json').read_bytes())['jogos']
    for r,z,_,i,j,a,b,_ in jogo:
        t,u=grupos[r,z][i],grupos[r,z][j]
        for k,x,y in ((t,a,b),(u,b,a)):
            d=desempenho[k];d[1]+=3*(x>y)+(x==y);d[2]+=1;d[3]+=x-y;d[4]+=x
    fases=json.loads((DIR/'eliminatorias_2026.json').read_bytes())
    for i,fase in enumerate(fases,1):
        for partidas in fase['partidas'].values():
            for _,a,b,*_ in partidas:
                desempenho[a][0]=desempenho[b][0]=i

    def campanha(t):
        fase,p,j,sg,gp=desempenho[t]
        return fase,Fraction(p,j),Fraction(sg,j),Fraction(gp,j),-t

    finalistas={}
    for r,nome in enumerate(REGIOES):
        ultima=fases[-1]['partidas'][nome]
        pares=[(a,b) for l,a,b,*_ in ultima if l=='Ida']
        if len(pares)==1:
            grupo=list(pares[0])
        else:
            check(len(pares)==2,'Semifinais regionais incompletas')
            grupo=[sorted(par,key=campanha,reverse=True)[int(alternativa)] for par in pares]
        finalistas[r]=sorted(grupo,key=campanha,reverse=True)
    c=[finalistas[r][int(alternativa)] for r in range(8)]
    acesso=[sorted((c[a],c[b]),key=campanha,reverse=True)[int(alternativa)] for a,b in PARES_FINAIS]
    direto={t for p in finalistas.values() for t in p}-set(acesso)
    check(len(acesso)==4 and len(direto)==12 and not set(FEDERAL)&regiao.keys(),'Identidades de transição inválidas')
    regioes={**regiao,**FEDERAL}
    base={r:[t for t in sorted(direto|FEDERAL.keys()) if regioes[t]==r] for r in range(8)}
    indicados={r:sorted((t for t,p in regiao.items() if p==r and t not in direto and t not in acesso),
                       key=campanha,reverse=True)[:8-len(base[r])] for r in range(8)}
    zonas=[[*base[a],*base[b],*indicados[a],*indicados[b]] for a,b in ZONAS]
    unicos={t for campo in zonas for t in campo}
    check(all(len(z)==16 for z in zonas) and len(unicos)==64 and not unicos&set(acesso) and
          all(len(base[r])+len(indicados[r])==8 for r in base),'Abertura do Interior inválida')
    return {'classificados_federal':acesso,'rebaixados_federal':list(FEDERAL),'classificados_interior':sorted(direto),
            'convidados_projetados':indicados,'zonas_projetadas':zonas,
            'regiao_por_clube':{t:regioes[t] for t in sorted(unicos)},
            'regra':'As vagas simuladas fecham oito clubes por região e seguem o desempenho em 2026. Habilitação e sorteio são da AFA.'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('bancada',type=Path);p.add_argument('saida',type=Path)
    a=p.parse_args();dados=[projetar(a.bancada,i) for i in (False,True)]
    check(not set(dados[0]['classificados_federal'])&set(dados[1]['classificados_federal']),'Alternativas coincidentes')
    a.saida.write_text(json.dumps(dados,ensure_ascii=False,indent=2)+'\n','utf8')
    print('Duas projeções de 64 clubes, quatro zonas de 16, 12 vagas do Regional, quatro do Federal e 48 convites.')
