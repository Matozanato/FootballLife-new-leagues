"""Apura os cruzamentos zonais e as seis fases da Etapa Nacional de 2026."""
from collections import Counter
import json
from pathlib import Path

from abertura import check

EDICAO=json.loads(Path(__file__).with_name('copa_peru_2026.json').read_bytes())


def pontos(a,b):
    return 3 if a>b else int(a==b)


def zonal():
    campo=EDICAO['clubes']
    jogos=EDICAO['cruces']
    check(len(campo)==50 and len(jogos)==150 and set(Counter(d for d,_,_ in campo.values()).values())=={2},
          'A Etapa Nacional precisa de dois clubes por departamento e seis datas')
    t={n:[0,0,0,0,0,0,0,0] for n in campo}
    vistos=set()
    for r in range(1,7):
        rodadas=[(a,b,x,y) for rd,_,a,b,x,y,_ in jogos if rd==r]
        check(Counter(n for a,b,*_ in rodadas for n in (a,b))==dict.fromkeys(campo,1),
              'O clube deve jogar uma vez por rodada')
        for a,b,x,y in rodadas:
            check((a,b) not in vistos and campo[a][1]!=campo[b][1], 'Mando repetido ou equipes do mesmo pote')
            vistos.add((a,b))
            for c,m,n in ((a,x,y),(b,y,x)):
                f=t[c]
                f[0]+=pontos(m,n);f[2]+=m-n;f[3]+=m
    check(vistos=={(b,a) for a,b in vistos} and all(sum(a==n for a,b in vistos)==3 for n in campo),
          'Cada clube deve enfrentar três adversários em ida e volta')
    for _,_,a,b,x,y,_ in jogos:
        p,q=pontos(x,y),pontos(y,x)
        t[a][1]+=p*t[b][0];t[b][1]+=q*t[a][0]
        t[b][4]+=q;t[b][5]+=q*t[a][0];t[b][6]+=y-x;t[b][7]+=y
    fila=sorted(t,key=t.get,reverse=True)
    check(len({tuple(v) for v in t.values()})==50,'Empate precisa dos placares de intervalo ou sorteio')
    check(fila==[r[1] for r in EDICAO['tabela']],'Classificação zonal divergente')
    divergencias={}
    for _,n,_,_,_,_,gf,_,sg,pts,pr in EDICAO['tabela']:
        check((pts,gf)==(t[n][0],t[n][3]),'Totais divergentes de '+n)
        for titulo,publicado,recalculado in (('pontos_relativos',pr,t[n][1]),('saldo',sg,t[n][2])):
            if publicado!=recalculado:
                divergencias.setdefault(n,{})[titulo]={'publicado':publicado,'recalculado':recalculado}
    return fila,divergencias


def vencedor(jogos,excluido=None):
    _,a,b,x,y,p,q,_=jogos[0]
    if excluido in (a,b):return a if b==excluido else b
    diferencia=x-y
    pontos_eq=pontos(x,y)-pontos(y,x)
    if len(jogos)==2:
        _,c,d,x,y,q,p,_=jogos[1]
        check((a,b)==(d,c),'Volta com mandos inválidos')
        diferencia+=y-x
        pontos_eq+=pontos(y,x)-pontos(x,y)
    if not pontos_eq and not diferencia:
        check(p is not None and q is not None and p!=q,'Pênaltis ainda pendentes')
    valor=pontos_eq or diferencia or p-q
    return a if valor>0 else b


def chave():
    fila,divergencias=zonal()
    fases=EDICAO['chaves']
    pares=list(zip(fila[:16],fila[31:15:-1],strict=True))
    mandos=[];vencedores=[]
    for i,jogos in enumerate(fases[:-1]):
        placares=[];rodada=[]
        for a,b in pares:
            fase=sorted((g for g in jogos if {a,b}==set(g[1:3])),key=lambda g:g[0])
            check(len(fase)==(2 if i<2 else 1),'Partidas ausentes em '+a+' x '+b)
            rodada.append(fase)
            placares.append(vencedor(fase,EDICAO['desclassificado'] if i==0 else None))
        mandos.append(rodada)
        vencedores.append(placares)
        pares=list(zip(placares[:len(placares)//2],placares[:len(placares)//2-1:-1],strict=True)) if i<2 else list(zip(placares[::2],placares[1::2],strict=True))
    final=fases[-1][0]
    check(set(final[1:3])==set(vencedores[-1]),'Finalistas divergentes')
    return fila,divergencias,[*mandos,[[final]]]


def apurar():
    fila,divergencias,fases=chave()
    final=fases[-1][0][0]
    return {'clubes':len(fila),'partidas':len(EDICAO['cruces'])+sum(len(serie) for fase in fases for serie in fase),
            'classificados':fila[:32],'finalistas':list(final[1:3]),'final_em':final[0],
            'destinos':['Liga2','Liga3'],'divergencias_tabela':divergencias}


if __name__=='__main__':
    print(json.dumps(apurar(),ensure_ascii=False,indent=2))
