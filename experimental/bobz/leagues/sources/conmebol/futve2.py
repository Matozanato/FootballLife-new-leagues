"""Quatro turnos da Liga FUTVE 2, com a retirada administrativa do Marítimo em 2026."""
from collections import Counter, defaultdict
from datetime import date
import json
from pathlib import Path
from futve import DIR, check, mesclar_grade

DADOS=json.loads((DIR/'futve2_2026.json').read_bytes())
RID=346
ZAMORA=77960
MARITIMO=73623
# Correspondência entre as 28 jornadas do Oriente e as 36 janelas comuns.
ORIENTE=(2,3,4,5,7,8,9,11,12,13,14,16,17,18,19,21,22,23,24,25,27,28,30,31,33,34,35,36)


def ordinal(d):
    return (date.fromisoformat(d)-date(2026,1,1)).days


def formato():
    grupos=[set(DADOS[k]) for k in ('ocidental','oriental')]
    tabela=defaultdict(lambda:[0]*6)
    encontros=Counter()
    rodadas=defaultdict(list)
    for item in DADOS['jogos']+DADOS['administrativos']:
        n,d,h,v,x,y=item
        g,=[g for g in grupos if {h,v}<=g]
        check(h!=v and (d or (MARITIMO in (h,v) and n>14)),'Resultado sem origem na FUTVE 2')
        encontros[tuple(sorted((h,v)))]+=1
        for t,gf,ga in ((h,x,y),(v,y,x)):
            st=tabela[t]
            st[0]+=1
            st[1 if gf>ga else 2 if gf==ga else 3]+=1
            st[4]+=gf
            st[5]+=ga
        rodada=n if g==grupos[0] else ORIENTE[n-1]
        rodadas[rodada].append((ordinal(d) if d else None,h,v))
    check(len(DADOS['jogos'])==242 and len(DADOS['administrativos'])==14 and len(encontros)==64 and
          set(encontros.values())=={4},'Turnos, confrontos ou W.O. divergentes')
    check(dict(tabela)=={int(k):v for k,v in DADOS['classificacao'].items()},'Classificação final da FUTVE 2 divergente')
    grade=[RID,0xf00|17,36,256]
    dias=[RID,36]
    ajustes=[]
    for n in range(1,37):
        jogos=rodadas[n]
        usados=[t for _,h,v in jogos for t in (h,v)]
        check(len(usados)==len(set(usados)) and len(jogos)==(8 if n in ORIENTE else 4),'Jornada da FUTVE 2 divergente')
        historicas=sorted(d for d,_,_ in jogos if d is not None)
        base=historicas[len(historicas)//2]
        check(n==1 or base>dias[-1],'Jornada fora de ordem na FUTVE 2')
        dias.append(base)
        for d,h,v in jogos:
            grade.extend((n,h,v))
            if d is not None and d!=base:ajustes.extend((RID,h,v,base,d))
    return grade,dias,ajustes


def receita(raw):
    grade,dias,ajustes=formato()
    raw=mesclar_grade(raw,RID,grade,dias,ajustes,adaptar_rcal=True)
    linhas=raw.decode().splitlines()
    i,=[i for i,l in enumerate(linhas) if l.startswith('league 346 ')]
    old=' clubs=16 legs=2 kickoff=150 '
    new=' clubs=17 legs=4 kickoff='+str(dias[2])+' '
    check(old in linhas[i] or new in linhas[i],'Receita de origem da FUTVE 2 divergente')
    linhas[i]=linhas[i].replace(old,new)
    sep='\r\n' if b'\r\n' in raw else '\n'
    return (sep.join(linhas)+sep).encode()
