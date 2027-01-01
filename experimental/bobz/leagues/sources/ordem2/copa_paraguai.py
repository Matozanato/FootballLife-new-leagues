"""Confere o encadeamento da Copa Paraguay de 2026 a partir dos placares."""
from collections import Counter
import json
from pathlib import Path

from abertura import check

EDICAO=json.loads(Path(__file__).with_name('copa_paraguai_2026.json').read_bytes())
TRIANGULARES=(
    ('Atlético Colegiales','General Díaz','Oriental'),
    ('Naciones Unidas','10 de Julio','General Caballero (Fuerte Olimpo)'),
)


def vencedor(j):
    a,b,x,y,_,pa,pb,*_=j
    check(x is not None and y is not None,f'Partida pendente: {a} x {b}')
    if x==y:
        check(pa is not None and pb is not None and pa!=pb,'O jogo ainda não determinou um classificado')
        x,y=pa,pb
    return a if x>y else b


def triangular(grupo,jogos):
    check(len(jogos)==3 and len({frozenset(j[:2]) for j in jogos})==3,'Triangular incompleto')
    linhas={t:[0,0,0] for t in grupo}
    for a,b,x,y,*_ in jogos:
        check(a!=b and a in linhas and b in linhas,'Clube não inscrito no triangular')
        check(x is not None and y is not None,f'Partida pendente no triangular: {a} x {b}')
        for t,p,q in ((a,x,y),(b,y,x)):
            linha=linhas[t]
            linha[0]+=3*(p>q)+(p==q)
            linha[1]+=p-q
            linha[2]+=p
    fila=sorted(linhas,key=linhas.get,reverse=True)
    check(linhas[fila[0]]!=linhas[fila[1]] and linhas[fila[1]]!=linhas[fila[2]],'Desempate do triangular pendente')
    return fila


def apurar(edicao=EDICAO):
    fases=edicao['partidas']
    abertura=fases['abertura']
    inscritos={t for j in abertura for t in j[:2]}
    check(len(inscritos)==46 and len(abertura)==26,'Inscrição inicial divergente')
    tri=[]
    for grupo in TRIANGULARES:
        tri.append(triangular(grupo,[j for j in abertura if set(j[:2])<=set(grupo)]))
    eliminacao=[j for j in abertura if not any(set(j[:2])<=set(g) for g in TRIANGULARES)]
    classificados={vencedor(j) for j in eliminacao}|{t for g in tri for t in g[:2]}
    segunda=Counter(t for j in fases['segunda'] for t in j[:2])
    check(len(classificados)==24 and len(segunda)==40 and all(n==1 for n in segunda.values()),'Vagas da segunda fase divergentes')
    intermedia=set(segunda)-classificados
    check(len(intermedia)==16 and not intermedia&inscritos,'Entrada da Intermedia incompatível')
    aprovados={vencedor(j) for j in fases['segunda']}
    terceira={t for j in fases['16_avos'] for t in j[:2]}
    honor=terceira-aprovados
    check(len(terceira)==32 and len(honor)==12 and not honor&(inscritos|intermedia),'Entrada da Honor incompatível')
    check(len(inscritos|intermedia|honor)==74,'Inscrição final divergente')
    anterior='16_avos'
    for atual in ('oitavas','quartas','semis','final'):
        check({vencedor(j) for j in fases[anterior]}=={t for j in fases[atual] for t in j[:2]},f'Chave divergente em {atual}')
        anterior=atual
    bronze={t for j in fases['semis'] for t in j[:2]}-{t for j in fases['final'] for t in j[:2]}
    check(bronze==set(fases['terceiro'][0][:2]),'Terceiro lugar incompatível com as semifinais')
    final=fases['final'][0]
    return {'inscritos':74,'suplementares':sorted(intermedia),'entrada_honor':sorted(honor),
            'triangulares':tri,'finalistas':final[:2],'terceiro':vencedor(fases['terceiro'][0]),
            'jogos':sum(map(len,fases.values())),
            'campeao':vencedor(final) if None not in final[2:4] else None}


if __name__=='__main__':
    print(json.dumps(apurar(),ensure_ascii=False,indent=2))
