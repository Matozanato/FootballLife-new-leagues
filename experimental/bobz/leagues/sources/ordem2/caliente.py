"""Confere a Copa Caliente da LFPP pelo regulamento e placares de 2026."""
import json
from pathlib import Path

from abertura import check
from peru import pontos

EDICAO=json.loads(Path(__file__).with_name('caliente_2026.json').read_bytes())
ID_RANK=(2215,2216,2287,73553,73552,73546,73550,73545,73544,73547,73548,73556,73557,73551,73558,73555,
         73549,73554,73565,73569,73564,73560,73572,73559,73562,73563,78701,73568,73561,73570,73571,73566,73567,73573)
NOMES_RANK=('Universitario','Sporting Cristal','Alianza Lima','Melgar','Cusco FC','Cienciano','Sport Huancayo',
            'Alianza Atlético','ADT','Atlético Grau','Deportivo Garcilaso','Los Chankas','Sport Boys','Comerciantes Unidos',
            'UTC','Juan Pablo II College','CD Moquegua','FC Cajamarca','César Vallejo','Carlos A. Mannucci','Santos FC',
            'Alianza Universidad','Unión Comercio','Comerciantes FC','Ayacucho FC','Academia Cantolao','Deportivo Binacional',
            'Deportivo Llacuabamba','ADA Jaén','Pirata FC','Universidad San Martín','Bentín Tacna Heroica','Estudiantil CNI','Unión Minas')
IDS=dict(zip(NOMES_RANK,ID_RANK,strict=True))


def chaves_oitavas(t):
    curtos=sorted('BCDGHI',key=lambda g:t[g][1][1],reverse=True)[:2]
    a,b=curtos
    if a in 'BCD' and b in 'BCD':
        b,a=sorted(curtos,key='BCD'.index)
    elif a in 'GHI' and b in 'GHI':
        a,b=sorted(curtos,key='IGH'.index)
    elif a in 'GHI':
        a,b=b,a
    return [(t[g][i][0],t[v][j][0]) for g,i,v,j in
            [('A',0,a,1),('B',0,'C',0),('D',0,'A',1),('I',0,'J',1),
             ('J',0,b,1),('E',0,'G',0),('F',0,'E',1),('H',0,'F',1)]]


def vencedor(j):
    _,a,b,x,y,p1,p2,*_=j
    if x==y:
        check(p1 is not None and p2 is not None and p1!=p2,'Decisão de pênaltis ausente')
        x,y=p1,p2
    return a if x>y else b


def apurar():
    grupos={};mandos={n:0 for n in IDS};pos={}
    for g,grupo in EDICAO['grupos'].items():
        inscritos=[t[0] for t in grupo['tabela']]
        jogos=[(a,b,x,y) for _,_,a,b,x,y,_ in grupo['jogos']]
        check(len(jogos)==len(set(frozenset(j[:2]) for j in jogos))==len(inscritos)*(len(inscritos)-1)//2,
              'Partidas irregulares no grupo '+g)
        stats=pontos(inscritos,jogos,{})
        ordem=sorted(stats,key=stats.get,reverse=True)
        check(ordem==inscritos,'Classificação divergente no grupo '+g)
        check(all(tuple(stats[n])==(p,sg,pro) for n,p,_,_,_,_,pro,_,sg in grupo['tabela']),'Tabela de pontos divergente')
        grupos[g]=[(t,stats[t]) for t in ordem]
        pos.update({n:i for i,n in enumerate(ordem)})
        for a,_,_,_ in jogos:mandos[a]+=1
    check(len(pos)==34 and IDS.keys()==pos.keys(),'Os 34 inscritos precisam constar do ranking')
    chave=EDICAO['chaves'];oitavas=chaves_oitavas(grupos)
    ranking=NOMES_RANK.index
    def ler(fase,pareamentos,crit):
        jogos={frozenset(j[1:3]):j for j in chave[fase]}
        check(jogos.keys()=={frozenset(p) for p in pareamentos},'Fase divergente em '+fase)
        vencem=[]
        for p in pareamentos:
            j=jogos[frozenset(p)]
            esperado=min(p,key=crit)
            check(j[1]==esperado,f'Mando divergente para {j[1]} em {fase}. Esperado {esperado}.')
            mandos[j[1]]+=1
            vencem.append(vencedor(j))
        return vencem
    r16=ler('oitavas',oitavas,lambda t:(pos[t],ranking(t)))
    r8=ler('quartas',list(zip(r16[::2],r16[1::2],strict=True)),lambda t:(mandos[t],ranking(t)))
    finals=[]
    for i in (0,2):
        p=r8[i:i+2];p.sort(key=ranking,reverse=True)
        ida,volta=[next(j for j in chave['semis'] if j[1:3]==x) for x in (p,p[::-1])]
        a,b=ida[3]+volta[4],ida[4]+volta[3]
        check(a!=b,'A semifinal precisa de critério de desempate')
        finals.append(p[0] if a>b else p[1])
    final=chave['final'][0]
    check(set(final[1:3])==set(finals) and final[-1],'Final da edição divergente')
    ganhou=vencedor(final)
    return {'inscritos':34,'partidas':sum(mandos.values())+5,'oitavas':oitavas,'campeao':ganhou,
            'vice':next(t for t in finals if t!=ganhou),'recopa':ganhou,'bonus':dict(zip((ganhou,next(t for t in finals if t!=ganhou)),(2,1)))}


if __name__=='__main__':
    print(json.dumps(apurar(),ensure_ascii=False,indent=2))
