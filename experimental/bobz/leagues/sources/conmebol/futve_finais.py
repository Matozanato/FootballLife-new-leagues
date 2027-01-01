"""Apuração dos quadrangulares e da decisão da Liga FUTVE de 2026."""
from collections import Counter
from datetime import date
import json

from futve import DADOS, DIR, check

EDICAO=json.loads((DIR/'futve_finais_2026.json').read_bytes())
SEMESTRES=('apertura','clausura')
RIDS=(1252,2276,3300,4324,5348)


def dia(iso):
    return (date.fromisoformat(iso)-date(2026,1,1)).days


def configurar():
    turnos=[]
    for semestre in SEMESTRES:
        fase=EDICAO[semestre]
        ordem=list(map(int,DADOS[semestre]['tabela']))[:8]
        seeds=[]
        jogos=[]
        serie=[]
        for quadrangular in fase['cuadrangulares']:
            inscritos=[r[0] for r in quadrangular['tabla']]
            check(len(set(inscritos))==4 and set(inscritos)<=set(ordem),'Inscritos do quadrangular divergentes')
            seeds.extend(sorted(inscritos,key=ordem.index))
            tabela={t:[0]*8 for t in inscritos}
            duelos=Counter()
            for rd,data,a,b,x,y,_ in quadrangular['partidas']:
                check(a!=b and 1<=rd<=6 and a in tabela and b in tabela,'Partida fora do quadrangular')
                jogos.append((rd,dia(data),a,b,x,y))
                duelos[a,b]+=1
                for tid,gf,ga in ((a,x,y),(b,y,x)):
                    l=tabela[tid]
                    l[0]+=1
                    l[1+(gf==ga)+2*(gf<ga)]+=1
                    l[4]+=gf
                    l[5]+=ga
                    l[6]+=gf-ga
                    l[7]+=3*(gf>ga)+(gf==ga)
            check(duelos=={(a,b):1 for a in inscritos for b in inscritos if a!=b},'Mandos repetidos ou ausentes')
            check(tabela=={tid:v for tid,*v in quadrangular['tabla']},'A tabela publicada diverge do replay')
            fila=sorted(tabela,key=lambda t:tuple(tabela[t][k] for k in (7,6,4)),reverse=True)
            check(fila[0]==inscritos[0],'Líder do quadrangular divergente')
            serie.append(fila[0])
        sorteio=[ordem.index(t) for t in seeds]
        check(sorted(sorteio)==list(range(8)) and sorteio[0]==0 and sorteio[4]==1 and
              all(sorteio[k]//2==sorteio[k+4]//2==k for k in range(4)),'Potes do sorteio divergentes')
        final=fase['final']
        check(sorted(serie,key=ordem.index)==final[1:3],'O mando da final não corresponde à primeira fase')
        turnos.append((sorteio,seeds,sorted(jogos),final))
    return turnos


def apurar(clausura):
    a,c=configurar()
    apos=a[3][1]
    check(clausura in c[3][1:3],'Clube fora da final do Clausura')
    return {'apertura':apos,'clausura':clausura,'absoluto':apos if apos==clausura else None,
            'ida_volta':[71675,73604] if apos!=clausura else []}


if __name__=='__main__':
    print(json.dumps([apurar(t) for t in EDICAO['clausura']['final'][1:3]],ensure_ascii=False))
