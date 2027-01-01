"""Reconstitui a Copa AUF Uruguay de 2026 e confere seus classificados."""
from itertools import combinations
import json
from pathlib import Path
import sys

DIR=Path(__file__).resolve().parent
sys.path.insert(0,str(DIR.parent))
from abertura import check

EDICAO=json.loads((DIR/'copa_auf_2026.json').read_bytes())


def vencedor(j):
    _,a,b,p,q,t,u,*_=j
    check(p is not None and q is not None and (p!=q or t!=u),'Partida sem vencedor')
    return a if (p-q or t-u)>0 else b


def campo():
    ed=EDICAO
    prof=[v[0] for g in ed['grupos'] for v in g['tabela']]
    c=[t for j in ed['chaves']['pre_c'] for t in j[1:3]]
    outros=[t for j in ed['chaves']['amador'] for t in j[1:3] if t not in c]
    check(len(prof)==24 and len(c)==8 and len(outros)==12 and
          len(set(prof+c+outros))==44 and set(prof+c+outros)==set(map(int,ed['clubes'])),
          'Campos da Copa AUF divergentes')
    return prof,c,outros


def apurar():
    ed=EDICAO;kw=ed['chaves']
    prof,c,outros=campo()
    ordem=[];terceiros=[]
    for g in ed['grupos']:
        times={r[0]:[0,0,0] for r in g['tabela']}
        check(len(g['jogos'])==6 and {frozenset(m[2:4]) for m in g['jogos']}=={frozenset(p) for p in combinations(times,2)},
              'Confrontos da fase de grupos divergentes')
        for _,_,a,b,x,y,*_ in g['jogos']:
            for i,pro,contra in ((a,x,y),(b,y,x)):
                l=times[i];l[0]+=3 if pro>contra else int(pro==contra);l[1]+=pro;l[2]+=contra
        for i,l in times.items():l[0]+=ed['ajustes_pontos'].get(str(i),0)
        t=sorted(((i,*v) for i,v in times.items()),key=lambda r:(r[1],r[2]-r[3],r[2]),reverse=True)
        check([list(r) for r in t]==g['tabela'],'Pontos ou saldo do grupo divergem da tabela publicada')
        ordem.extend(i for i,*_ in t[:2]);terceiros.append(t[2])
    terceiros.sort(key=lambda r:(r[1],r[2]-r[3],r[2]),reverse=True)
    prof_vagas=ordem+[v[0] for v in terceiros[:4]]
    check(len(set(prof_vagas))==16 and set(prof_vagas)=={t for j in kw['profissional'] for t in j[1:3]},'Corte profissional divergente')
    amador_vagas=[vencedor(j) for j in kw['pre_c']]+outros
    check(len(set(amador_vagas))==16 and set(amador_vagas)=={t for j in kw['amador'] for t in j[1:3]},'Corte amador divergente')
    profissionais={vencedor(j) for j in kw['profissional']}
    amadores={vencedor(j) for j in kw['amador']}
    check(all(j[1] in amadores and j[2] in profissionais for j in kw['oitavas']),'Oitavas sem mando amador ou inscrições')
    o=[vencedor(j) for j in kw['oitavas']]
    q=[vencedor(j) for j in kw['quartas']]
    check(set(o)=={t for j in kw['quartas'] for t in j[1:3]} and
          set(q)=={t for j in kw['semis'] for t in j[1:3]},'Cruzamentos finais divergentes')
    jogos=36+sum(map(len,kw.values()))+1
    publicados=36+sum(j[3] is not None for v in kw.values() for j in v)
    return {'inscritos':len(prof)+len(amador_vagas),'pre_c':c,'amador_vagas':amador_vagas,'profissional_vagas':prof_vagas,
            'terceiros':[r[0] for r in terceiros],'oitavas':o,'quartas':q,'finalista':vencedor(kw['semis'][0]),
            'pendente':kw['semis'][1][1:3],'partidas':jogos,'placares_publicados':publicados}


if __name__=='__main__':
    print(json.dumps(apurar(),ensure_ascii=False,indent=2))
