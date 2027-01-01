"""Apuração dos artigos 78–85 da Segunda División do Chile."""
from collections import Counter
from itertools import product
import json
from pathlib import Path

from abertura import check

EDICAO = json.loads(Path(__file__).with_name('chile_segunda_2026.json').read_bytes())


def tabela(inscritos, partidas, ajustes):
    linhas = {c: [ajustes.get(str(c), 0), 0, 0, 0, 0, 0, 0, 0] for c in inscritos}
    for _, _, casa, fora, x, y in partidas:
        if x is None:
            continue
        for t, pró, contra in ((casa, x, y), (fora, y, x)):
            linha = linhas[t]
            linha[0] += 3 if pró > contra else int(pró == contra)
            linha[1] += 1
            linha[2] += pró > contra
            linha[3] += pró == contra
            linha[4] += pró < contra
            linha[5] += pró
            linha[6] += contra
            linha[7] += pró if t == fora else 0
    def criterio(r):
        return r[1], r[6] - r[7], r[3], r[6], r[8]
    return sorted(([c, *r] for c, r in linhas.items()), key=criterio, reverse=True)


def mandos(norte, sul, sorteio=None):
    a, b = norte[3], sul[3]
    if a[1] == b[1]:
        check(sorteio in (a[0], b[0]), 'O sorteio deve indicar o mandante da volta')
        return (b[0], a[0]) if sorteio == a[0] else (a[0], b[0])
    return (a[0], b[0]) if a[1] < b[1] else (b[0], a[0])


def liguillas(norte, sul, vencedor):
    check(vencedor in (norte[3][0], sul[3][0]), 'Vencedor fora da repescagem')
    derrotado = next(r[3][0] for r in (norte, sul) if r[3][0] != vencedor)
    return {'C': [r[0] for t in (norte, sul) for r in t[:3]] + [vencedor],
            'D': [r[0] for t in (norte, sul) for r in t[4:]] + [derrotado]}


def apurar():
    d = EDICAO
    all_results = {}
    for f, inscritos in d['campos'].items():
        partidas = d['partidas'][f]
        check(Counter((a, b) for _, _, a, b, *_ in partidas) == Counter(
            (a, b) for a, b in product(inscritos, repeat=2) if a != b), f'Faltam confrontos únicos em {f}')
        for i in range(1, 15):
            rodada = [v for v in partidas if v[0] == i]
            check(len(rodada) == 3 and len({t for j in rodada for t in j[2:4]}) == 6,
                  f'Rodada {i} não tem três jogos e uma folga em {f}')
        tab = tabela(inscritos, partidas, d['ajustes'].get(f, {}))
        check(d['tabelas'][f] == [r[:8] for r in tab], f'A tabela não reproduz a edição em {f}')
        all_results[f] = tab
    a, b = mandos(all_results['N'], all_results['S'])
    ida, volta = d['partidas']['R']
    check(ida[2:4] == [a, b] and volta[2:4] == [b, a], 'Os mandos da repescagem divergem')
    agregado = ida[4] + volta[5], ida[5] + volta[4]
    check(agregado[0] != agregado[1], 'A repescagem de referência não terminou empatada')
    vencedor = a if agregado[0] > agregado[1] else b
    campos = liguillas(all_results['N'], all_results['S'], vencedor)
    check(all(set(c) == set(d['campos'][f]) for f, c in campos.items()), 'Os classificados das liguillas divergem')
    high, second = all_results['C'][:2]
    check(high[1] > second[1]+3*(12-second[2]), 'O título ainda depende da última rodada')
    penult, last = all_results['D'][-2:]
    cutoff = all_results['D'][-3]
    check(max(r[1]+3*(12-r[2]) for r in (penult,last)) < cutoff[1], 'Descensos ainda em disputa')
    return {'classificados': campos, 'repescagem': [a,b], 'campeao': high[0], 'descensos': [penult[0],last[0]],
            'jogos': sum(map(len,d['partidas'].values())),
            'resultados': sum(j[4] is not None for g in d['partidas'].values() for j in g)}


if __name__ == '__main__':
    print(json.dumps(apurar(), ensure_ascii=False, indent=2))
