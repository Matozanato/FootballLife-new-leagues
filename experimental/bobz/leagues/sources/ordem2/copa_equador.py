"""Reconstitui as entradas e os cruzamentos da Copa Ecuador 2026."""
import json
from pathlib import Path

DIR=Path(__file__).resolve().parent
EDICAO=json.loads((DIR/'copa_equador_2026.json').read_bytes())


def vencedor(jogo,volta=None):
    _,a,b,g,h,p,q,*_=jogo
    if volta:
        _,bv,av,x,y,q,p,*_=volta
        if (av,bv)!=(a,b):raise ValueError('Mandos da semifinal divergentes')
        g+=y;h+=x
    if g is None or (g,p)==(h,q):raise ValueError('Série sem placar decisivo')
    return a if (g,p)>(h,q) else b


def chave():
    p1,p2,previa,d,o,q,s,f=EDICAO['fases']
    preliminar=[c for j in p1 for c in j[1:3]]
    pre_final=[vencedor(j) for j in p1]
    if p2[0][1:3]==pre_final[::-1]:pre_final.reverse()
    if p2[0][1:3]!=pre_final:raise ValueError('Final classificatória divergente')
    transl=[c for j in previa for c in j[1:3]]
    livre=vencedor(p2[0])
    pos=transl.index(livre)
    previos=[c for c in transl if c!=livre]
    a=[j[2] for j in d]
    fases=[previa,d,o,q,s[::2],f]
    movimentos=[]
    for i,(origem,destino) in enumerate(zip(fases,fases[1:])):
        vindos=a+[vencedor(j) for j in origem] if i==0 else [
            vencedor(j,s[2*k+1] if i==4 else None) for k,j in enumerate(origem)]
        clubes=[c for j in destino for c in j[1:3]]
        if len(clubes)!=len(set(clubes)) or set(clubes)!=set(vindos):raise ValueError('Cruzamentos incompletos')
        movimentos.append([vindos.index(c) for c in clubes])
    assert len(set(preliminar+previos+a))==51
    return preliminar,previos,a,pos,movimentos


if __name__=='__main__':
    p1,prev,a,pos,m=chave()
    print(f'{len(p1)+len(prev)+len(a)} participantes, {sum(map(len,EDICAO["fases"]))} confrontos, índice da vaga preliminar {pos}')
