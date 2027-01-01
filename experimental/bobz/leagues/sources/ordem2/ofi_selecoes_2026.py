"""Apura a referência completa da Copa Nacional de Selecciones Absoluta 2026."""
import argparse
from collections import defaultdict
import json
from pathlib import Path

from abertura import check


def pontos(a, b):
    return 3 if a > b else int(a == b)


def quadro(grupo):
    tabela = {e: [0, 0, 0] for e in grupo['setores']}
    for jogo in grupo['jogos']:
        a, b = jogo['mandante'], jogo['visitante']
        x, y = jogo['placar']
        for clube, fez, sofreu in ((a, x, y), (b, y, x)):
            linha = tabela[clube]
            linha[0] += pontos(fez, sofreu)
            linha[1] += fez-sofreu
            linha[2] += fez
    check({e: v[0] for e, v in tabela.items()} == grupo['pontos_por_setor'],
          'Tabela da OFI diverge dos resultados publicados')
    return tabela


def classificar(tabela):
    ordenada = sorted(tabela, key=tabela.get, reverse=True)
    check(len({tuple(tabela[e]) for e in ordenada}) == len(ordenada),
          'A igualdade exige Fair Play do COMET ou sorteio')
    return ordenada


def cruzar_este(mandantes, visitantes, origem):
    if not mandantes:
        return []
    a, *restantes = mandantes
    for i, b in enumerate(visitantes):
        if origem[a] == origem[b]:
            continue
        seguintes = cruzar_este(restantes, visitantes[:i]+visitantes[i+1:], origem)
        if seguintes is not None:
            return [(a, b), *seguintes]
    return None


def apurar_duelo(ida, volta, final=False, sul=False):
    a, b = ida['mandante'], ida['visitante']
    check((b, a) == (volta['mandante'], volta['visitante']), 'Mandos da série divergentes')
    x, y = ida['placar']
    h, v = volta.get('regulamentar') or volta['placar']
    p = (pontos(x, y)+pontos(v, h), pontos(y, x)+pontos(h, v))
    gols = (x+v, y+h)
    dif = (p[0]-p[1]) or (0 if sul else gols[0]-gols[1])
    if not dif and final:
        check(volta.get('regulamentar') is not None, 'A final aguarda o resultado da prorrogação')
        j, k = volta['placar']
        check(j >= h and k >= v, 'Placar da prorrogação inválido')
        dif = (k-v)-(j-h)
    elif volta.get('regulamentar') is not None:
        raise ValueError('Prorrogação fora do critério da OFI')
    penal = volta.get('penaltis')
    if not dif:
        check(penal and penal[0] != penal[1], 'A série aguarda pênaltis')
        dif = penal[1]-penal[0]
    else:
        check(not penal, 'Série decidida antes dos pênaltis')
    return (a, b, (p[1], gols[1]-gols[0], gols[1])) if dif > 0 else (
        b, a, (p[0], gols[0]-gols[1], gols[0]))


def chave(grupos, disputar):
    tabelas = {(g['confederacao'], g['serie']): quadro(g) for g in grupos}
    ordem = {k: classificar(t) for k, t in tabelas.items()}
    vagas = {}

    def fase(conf, etapa, pares):
        return [r[0] for r in disputar(conf, etapa, pares)]

    conf = 'litoral-norte'
    a, b, c, d = ordem[conf, 'única'][:4]
    vencedores = fase(conf, 'semifinais', [(a, d), (b, c)])
    vagas[conf] = disputar(conf, 'final', [tuple(vencedores)])[0][:2]

    conf = 'litoral'
    a, b = ordem[conf, 'A'][:2]
    c, d = ordem[conf, 'B'][:2]
    vencedores = fase(conf, 'semifinais', [(a, d), (c, b)])
    vagas[conf] = disputar(conf, 'final', [tuple(vencedores)])[0][:2]

    conf = 'sur'
    a, b, c = (ordem[conf, s][:2] for s in 'ABC')
    segunda = disputar(conf, 'segunda', [(a[0], b[1]), (b[0], c[1]), (c[0], a[1])])
    perdedor = classificar({p: merito for _, p, merito in segunda})[0]
    # A precedência entre líderes usa a pontuação normalizada por jogos na projeção.
    lideres = classificar({e[0]: (tabelas[conf, s][e[0]][0]*(3 if s == 'A' else 2),
                                  *tabelas[conf, s][e[0]][1:])
                           for s, e in zip('ABC', (a, b, c), strict=True)})
    vencedores = dict(zip((a[0],b[0],c[0]), (r[0] for r in segunda), strict=True))
    x, y, z = (vencedores[e] for e in lideres)
    finais = fase(conf, 'semifinais', [(x, perdedor), (y, z)])
    vagas[conf] = disputar(conf, 'final', [tuple(finais)])[0][:2]

    conf = 'este'
    origem, merito = {}, {}
    for s in 'ABC':
        for e in ordem[conf, s][:2 if s == 'C' else 3]:
            origem[e] = s
            p, saldo, gols = tabelas[conf, s][e]
            merito[e] = (p*(3 if s == 'C' else 2), saldo, gols)
    classificados = classificar(merito)
    pares = cruzar_este(classificados[:4], classificados[4:][::-1], origem)
    check(pares is not None, 'A fase do Este precisa de sorteio complementar')
    a, b, c, d = fase(conf, 'segunda', pares)
    finais = fase(conf, 'semifinais', [(a, d), (b, c)])
    vagas[conf] = disputar(conf, 'final', [tuple(finais)])[0][:2]

    norte, litoral, sur, este = (vagas[c] for c in ('litoral-norte','litoral','sur','este'))
    a,b,c,d = fase('nacional', 'quartas', [(norte[0],este[1]), (litoral[0],norte[1]),
                                         (sur[0],litoral[1]), (este[0],sur[1])])
    finalistas = fase('nacional', 'semifinais', [(a,b), (c,d)])
    vagas['nacional'] = disputar('nacional', 'final', [tuple(finalistas)])[0][:2]
    return vagas


def conferir(series, eliminatorias, registrar=None):
    jogos = defaultdict(list)
    fontes = set()
    for jogo in eliminatorias['jogos']:
        jogos[jogo['confederacao'], jogo['fase'], frozenset((jogo['mandante'], jogo['visitante']))].append(jogo)
        ofi = jogo['ofi']
        check(ofi['data'] == jogo['data'] and ofi['numero'] not in fontes, 'Boletim OFI divergente')
        fontes.add(ofi['numero'])

    def disputar(conf, fase, pares):
        resultados = []
        for par in pares:
            obj = jogos.pop((conf, fase, frozenset(par)), ())
            check(len(obj) == 2, f'Série da OFI ausente em {conf} {fase}: {par}')
            ida, volta = sorted(obj, key=lambda j: j['data'])
            if registrar is not None:
                registrar(conf, fase, ida, volta)
            resultados.append(apurar_duelo(ida, volta, fase == 'final', conf == 'sur' and fase == 'final'))
        return resultados

    vagas = chave(series['grupos'], disputar)
    check(len(fontes) == 52 and not jogos, 'Grade eliminatória da OFI incompleta')
    check(vagas['nacional'] == ('Maldonado Capital','Salto Capital'), 'Final nacional divergente')
    return vagas


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('conferencia',type=Path)
    a=p.parse_args()
    grupos=json.loads((a.conferencia/'ofi-fase-series-2026.json').read_bytes())
    eliminatorias=json.loads((a.conferencia/'ofi-eliminatorias-2026.json').read_bytes())
    print(json.dumps(conferir(grupos,eliminatorias),ensure_ascii=False,indent=2))
