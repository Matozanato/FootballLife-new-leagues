"""Quadro da Copa Argentina e as cinco origens da fase final."""
import json
from pathlib import Path
from random import Random

DIR=Path(__file__).resolve().parent
COPA=json.loads((DIR/'copa_argentina_2026.json').read_bytes())


def vencedor(jogo):
    _,a,b,g,h,p,q,_=jogo
    if g is None or (g,p)==(h,q):
        raise ValueError('Resultado de mata-mata ainda sem decisão')
    return a if (g,p)>(h,q) else b


def chaves():
    fases=COPA['fases']
    campo=[t for j in fases[0] for t in j[1:3]]
    if len(campo)!=64 or len(set(campo))!=64:
        raise ValueError('Campo oficial da Copa Argentina divergente')
    ordens=[]
    for anterior,atual in zip(fases,fases[1:]):
        classificados=[vencedor(j) for j in anterior]
        proximos=[t for j in atual for t in j[1:3]]
        if set(classificados)!=set(proximos) or len(classificados)!=len(proximos):
            raise ValueError('Chave incompleta na Copa Argentina')
        ordens.append([classificados.index(i) for i in proximos])
    return campo,ordens


def inscritos(elite,nacional,metropolitana,c,federal,promovidos,ano):
    s=(elite,nacional,metropolitana,c,federal)
    if list(map(len,s))!=[30,15,5,4,10] or len(set(i for grupo in s for i in grupo))!=64:
        raise ValueError('Vagas duplicadas ou incompletas na Copa Argentina')
    if len(set(promovidos))!=2 or not set(promovidos)<=set(nacional):
        raise ValueError('Os dois cabeças da Nacional precisam de vaga na Copa Argentina')
    potes=[list(elite)+list(promovidos),[i for grupo in s[1:] for i in grupo if i not in promovidos]]
    rng=Random(ano)
    for pote in potes:rng.shuffle(pote)
    return list(zip(*potes,strict=True))


def preliminar_b(ordem,campeao,segundo):
    if campeao==segundo or not {campeao,segundo}<=set(ordem):
        raise ValueError('Vencedores da Primera B incompletos')
    return [campeao,segundo,*[i for i in ordem if i not in (campeao,segundo)][:3]]


def preliminar_c(zonas,campeao,segundo):
    if campeao==segundo or not {campeao,segundo}<={i for z in zonas for i in z}:
        raise ValueError('Vencedores da Primera C incompletos')
    return [campeao,segundo,*[next(i for i in z if i not in (campeao,segundo)) for z in zonas]]
