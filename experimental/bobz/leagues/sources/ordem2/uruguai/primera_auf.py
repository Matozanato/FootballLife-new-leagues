"""Edição de referência e apuração das fases da primeira divisão uruguaia."""
from collections import defaultdict
from fractions import Fraction
from itertools import groupby
import json
from pathlib import Path
import sys

DIR = Path(__file__).resolve().parent
sys.path[:0] = [str(DIR.parent), str(DIR.parents[1]), str(DIR.parents[1] / 'piramides')]
from regras import inscritos, intermedio_uruguai, titulo_uruguai

EDICAO = json.loads((DIR / 'primera_2026.json').read_text('utf8'))
REGULARES = ('apertura', 'intermedio_a', 'intermedio_b', 'clausura')


def tabela(jogos, deducoes=()):
    linhas = defaultdict(lambda: [0] * 7)
    for _, _, casa, fora, gc, gf, *_ in jogos:
        for clube, gols, sofridos in ((casa, gc, gf), (fora, gf, gc)):
            linha = linhas[clube]
            linha[0] += 3 * (gols > sofridos) + (gols == sofridos)
            linha[1] += 1
            linha[2] += gols > sofridos
            linha[3] += gols == sofridos
            linha[4] += gols < sofridos
            linha[5] += gols
            linha[6] += sofridos
    for clube, desconto in deducoes:
        linhas[clube][0] -= desconto

    def chave(clube):
        pontos, _, _, _, _, gf, ga = linhas[clube]
        return pontos, gf-ga, gf

    ordenada = []
    for _, times in groupby(sorted(linhas, key=chave, reverse=True), chave):
        grupo = tuple(times)
        direto = defaultdict(int)
        for _, _, a, b, ga, gb, *_ in jogos:
            if a in grupo and b in grupo:
                direto[a] += 3*(ga > gb)+(ga == gb)
                direto[b] += 3*(gb > ga)+(ga == gb)
        # shortcut: igualdade integral mantém a ordem de inscrição até homologar o sorteio.
        ordenada.extend([i, *linhas[i]] for i in sorted(grupo, key=direto.__getitem__, reverse=True))
    return ordenada


def descenso(anual, anterior):
    medias = []
    for time, pts, jogos, *_ in anual:
        pa, ja = anterior.get(time, (0, 0))
        medias.append((Fraction(pts+pa, jogos+ja), time))
    medias.sort()
    if medias[2][0] == medias[3][0]:
        return {'desempate': [time for m, time in medias if m == medias[2][0]]}
    return {'descensos': [time for _, time in medias[:3]]}


def inicial(anual, descem, sobem):
    ordem = inscritos(anual, 16)
    descem = inscritos(descem, 3)
    sobem = inscritos(sobem, 3)
    if not set(descem) <= set(ordem):
        raise ValueError('Rebaixados ausentes da classificação anual')
    sobreviventes = [i for i in ordem if i not in descem]
    return intermedio_uruguai(sobreviventes+sobem, sobreviventes[0])


def vencedor(jogo):
    _, _, a, b, ga, gb, pa, pb, _ = jogo
    if (ga, pa) == (gb, pb):
        raise ValueError('Eliminatória sem vencedor')
    return a if (ga, pa) > (gb, pb) else b


def apurar_2026():
    jogos = EDICAO['jogos']
    descontos = {k: [(int(i), d) for i, d in ds.items()] for k, ds in EDICAO['deducoes'].items()}
    regulares = [j for k in REGULARES for j in jogos[k]]
    anual = tabela(regulares, [v for ds in descontos.values() for v in ds])
    prim = [t[0] for t in tabela(jogos['apertura'])]
    claus = tabela(jogos['clausura'], descontos['clausura'])[0][0]
    grupos = intermedio_uruguai(prim, prim[0])
    final = []
    for chave, grupo in zip(REGULARES[1:3], grupos):
        classificados = tabela(jogos[chave], descontos.get(chave, ()))
        if {linha[0] for linha in classificados} != set(grupo):
            raise ValueError(f'Inscritos divergentes em {chave}')
        final.append(classificados[0][0])
    if set(jogos['intermedio_final'][0][2:4]) != set(final):
        raise ValueError('A final do Intermedio não corresponde aos líderes')
    anterior = {int(i): (p, 37) for i, p in EDICAO['pontos_2025'].items()}
    atuais = [linha[0] for linha in anual]
    return {'anual': anual, 'apertura': prim[0], 'clausura': claus,
            'intermedio': vencedor(jogos['intermedio_final'][0]),
            'decisao': titulo_uruguai(prim[0], claus, atuais), **descenso(anual, anterior)}
