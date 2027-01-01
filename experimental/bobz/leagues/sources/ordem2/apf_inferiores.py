"""Concilia as grades da Intermedia e da B com as inscrições da candidata."""
import argparse
from collections import defaultdict
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from abertura import PROJECT, check, cid, index, table_dir, u32
from caliente_integrar import ZIG, dia
from caliente_publicar import conferir, gravar

DIR=Path(__file__).resolve().parent
EDICAO=json.loads((DIR/'apf_inferiores_2026.json').read_bytes())


def conferir_placares():
    resultado={}
    for nome in ('intermedia','b'):
        ed=EDICAO[nome];campo=ed['campo'];coef={x[0]:x[1:] for x in ed['promedios']}
        calculo=defaultdict(lambda:[0,0])
        for _,a,b,_,x,y in ed['jogos']:
            calculo[a][0]+=3*(x>y)+(x==y);calculo[b][0]+=3*(y>x)+(y==x)
            calculo[a][1]+=1;calculo[b][1]+=1
        ordenados={t:Fraction(sum(coef[t][2:4])+calculo[t][0],coef[t][1]) for t in campo}
        check(all(coef[t][0]==sum(coef[t][2:]) and calculo[t]==[coef[t][4],2*(len(campo)-1)] for t in campo),
              'Campanha anual ou média histórica divergente')
        rebaixados=sorted(campo,key=ordenados.get)[:3 if nome=='intermedia' else 2]
        check(campo[:2]==([73516,73518] if nome=='intermedia' else [73527,73531]) and
              rebaixados==([73512,73517,73526] if nome=='intermedia' else [73540,73537]),'Desfecho APF incompatível')
        resultado[nome]={'promovidos':campo[:2],'rebaixados':rebaixados,
                         'promedios':{t:str(f) for t,f in ordenados.items()}}
    return resultado


def grade(rid,dados,novo_campo=None):
    campo=dados['campo'];grupos=defaultdict(list)
    for r,a,b,d,*_ in dados['jogos']:grupos[r].append((a,b,dia(d)))
    dias=[];ajustes=[];jogos=[]
    for r,items in sorted(grupos.items()):
        d=dia('2026-06-19') if rid==343 and r==12 else min(t[2] for t in items)
        dias.append(d)
        for a,b,data in items:
            jogos.append((r,a,b))
            if data!=d:ajustes.append((rid,a,b,d,data))
    if novo_campo:
        incluido=sorted(set(novo_campo)-set(campo));removido=[i for i in campo if i not in novo_campo]
        check(len(novo_campo)==18 and len(incluido)==len(removido)+1,'Número de vagas da B projetada divergente')
        mapa=dict(zip(removido,incluido[:-1],strict=True));extra=incluido[-1]
        for r,items in grupos.items():
            ausente,=set(campo)-{t for a,b,_ in items for t in (a,b)}
            a,b=ausente,extra
            if (campo.index(a)%2==0)!=(r<=17):a,b=b,a
            jogos.append((r,a,b))
        jogos=[(r,mapa.get(a,a),mapa.get(b,b)) for r,a,b in sorted(jogos)]
        campo=novo_campo
    check(dias==sorted(set(dias)) and len(jogos)==len(campo)*(len(campo)-1),'Rodadas ou mandos divergentes')
    vetor=[rid,len(campo)|0x300|(0x400 if len(campo)%2 else 0),len(dias),len(jogos)]
    vetor.extend(x for p in jogos for x in p)
    return vetor,dias,ajustes


def receita(raw,b):
    regs=(grade(342,EDICAO['intermedia']),grade(343,EDICAO['b']),grade(343,EDICAO['b'],b))
    ls=raw.decode().splitlines()
    i,=[i for i,l in enumerate(ls) if l.startswith('xline fl26_swiss_br_dates ')]
    j,=[j for j,l in enumerate(ls) if l.startswith('xline fl26_swiss_br_fixture_days ')]
    for g,d,a in regs[:2]:
        ls[i]+=' '+' '.join(map(str,(g[0],len(d),*d)))
        ls[j]+=' '+' '.join(str(x) for p in a for x in p)
    ls.extend('xline fl26_swiss_brgrid '+' '.join(map(str,g)) for g,_,_ in regs)
    nl='\r\n' if b'\r\n' in raw else '\n'
    return (nl.join(ls)+nl).encode(),[g for g,_,_ in regs]


def publicar(candidata,fonte):
    check(candidata.parent==PROJECT/'entregas' and candidata.name.startswith('Ordem 2'),'Use a candidata de desenvolvimento')
    s=candidata/'SiderAddons';m=s/'livecpk/_FL26Brasil';cfg=(s/'modules/fl26world.txt',m/'fl26world.txt')
    raw=cfg[0].read_bytes();dll=fonte/'fl26brasil.dll'
    check(cfg[1].read_bytes()==raw and (s/'modules/fl26brasil.dll').read_bytes()==dll.read_bytes(),'Composição anterior divergente')
    e=index(table_dir(m)/'CompetitionEntry.bin','CompetitionEntry')
    b=[u32(r,0) for r in e.values() if cid(r,8,11)==231]
    check(len(b)==len(set(b))==18 and set(b)==(set(EDICAO['b']['campo'])-{73527,73531,73540,73537})|
          {73512,73517,73526,77725,77726},'Campo de abertura da B incompatível')
    novos,grades=receita(raw,b)
    with TemporaryDirectory(dir=fonte.parent) as tmp:
        exe=Path(tmp)/'mandos.exe'
        subprocess.run([ZIG,'cc','-O2','-I',fonte,DIR/'prova_peru.c','-o',exe],check=True)
        ensaios=[subprocess.run([exe,str(g[0])],input=' '.join(map(str,g)),capture_output=True,text=True,
                                encoding='utf8',check=True).stdout.strip() for g in grades]
    rel={'fontes':[*EDICAO['fontes'],'https://www.apf.org.py/noticias/los-jueces-para-la-fecha-de-adelanto'],
         'resultados':conferir_placares(),'ensaios':ensaios,
         'controles':conferir(dll,novos),'sha256':sha256(novos).hexdigest(),
         'limites':['A 12ª rodada da B usa 19/06 nominalmente e mantém as oito partidas reais de 08/07 pela remarcação.',
                    'Manuais de 2027 ainda precisam de publicação. A B de 18 posições preenche a folga histórica com o clube adicional.',
                    'Os registros existentes de virada ainda precisam consumir os promedios e as vagas da Nacional B.']}
    dados=dict.fromkeys(cfg,novos)
    dados[candidata/'Conferencia/ordem2/apf-inferiores.json']=(json.dumps(rel,ensure_ascii=False,indent=1)+'\n').encode()
    return len(gravar(dados,{p:p.read_bytes() if p.exists() else None for p in dados}))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('candidata','fonte'):p.add_argument(n,type=Path)
    a=p.parse_args()
    print(publicar(a.candidata.resolve(strict=True),a.fonte.resolve(strict=True)))
