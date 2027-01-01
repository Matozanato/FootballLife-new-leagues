"""Confere a primeira rodada interdepartamental e a habilitação do clube na Intermedia."""
import argparse
from datetime import date
from itertools import combinations
import json
from pathlib import Path

from abertura import check

EDICAO = json.loads(Path(__file__).with_name('interligas_2026.json').read_bytes())


def vencedor(serie, volta, penaltis=None):
    _, a, b, _, _, i, j = serie
    x, y = volta
    check(all(isinstance(g, int) and g >= 0 for g in (i,j,x,y)), 'A série tem jogo pendente')
    # Cada mando é independente. Em igualdade de pontos, a margem não desempata a série.
    vitorias = (i > j) - (i < j) + (y > x) - (y < x)
    if vitorias:
        check(penaltis is None, 'A série terminou em pontos')
        return a if vitorias > 0 else b
    check(penaltis in (a,b), 'A série depende dos pênaltis')
    return penaltis


def clube_habilitado(edicao, campea, designacao, clubes, profissionais):
    ano, liga, clube, licenca = designacao
    check(ano == edicao['vaga_intermedia'] and campea == liga and
          licenca and len(licenca)==3 and licenca[:2]==(ano,clube) and licenca[2] and
          clubes.get(clube)==liga and clube not in profissionais,
          'O clube indicado precisa de filiação à liga campeã, licença válida e vaga livre')
    return clube


def linha_intermedia(edicao, campea, designacao, clubes, profissionais, rebaixados, inscritos):
    clube = clube_habilitado(edicao, campea, designacao, clubes, profissionais)
    ano = designacao[0]
    check(type(ano) is int and ano >= 2028 and ano % 2 == 0, 'Edição inválida da vaga UFI')
    rebaixados, inscritos = tuple(rebaixados), tuple(inscritos)
    check(all(type(t) is int and 0 < t < 0x40000 and not 80200 <= t <= 80266
              for t in (clube, *rebaixados, *inscritos)), 'A virada exige Team IDs de clubes')
    check(len(rebaixados) == len(set(rebaixados)) == 3 and
          len(inscritos) == len(set(inscritos)) == 14 and clube not in (*rebaixados, *inscritos),
          'Descensos ou inscrição da Nacional B inválidos')
    destinos = sum(1 << i for i, t in enumerate(rebaixados) if t in inscritos)
    return 'jline fl26_join_apf_interligas ' + ' '.join(map(str, (ano, clube, destinos, *rebaixados, *inscritos)))


def simular_edicao(voltas, complementares, disputar):
    """Cenário parametrizado de 2026/27, inspirado no campo de 18 de 2019/20."""
    series = EDICAO['series']
    check(len(voltas) == len(series), 'A primeira fase tem série pendente')
    primeiros = [vencedor(s, *v) for s, v in zip(series, voltas, strict=True)]
    reservas = {t for s in series for t in s[1:3]} - set(primeiros)
    check(len(complementares) == len(set(complementares)) == 2 and set(complementares) <= reservas,
          'O cenário exige duas vagas complementares distintas entre as ligas derrotadas')
    campo = primeiros + list(complementares)
    grades = {}

    def apurar(fase, jogos, duas_pernas=False):
        jogos = list(jogos)
        placares = disputar(fase, jogos)
        check(len(placares) == len(jogos), f'{fase} com confrontos pendentes')
        grades[fase] = jogos
        if duas_pernas:
            return [vencedor((0, a, b, None, None, *ida), volta, penaltis)
                    for (a, b), (ida, volta, penaltis) in zip(jogos, placares, strict=True)]
        check(all(len(p) in ((2, 3) if fase == 'final' else (2,)) and
                  all(isinstance(x, int) and x >= 0 for x in p[:2]) for p in placares),
              'Placar regulamentar do cenário inválido')
        return placares

    nove = apurar('fase_dezoito', zip(campo[:9], campo[9:][::-1], strict=True), True)
    grupos = [nove[i::3] for i in range(3)]
    jogos = [jogo for g in grupos for jogo in combinations(g, 2)]
    tabela = {t: [0, 0, 0] for t in nove}
    for (a, b), (x, y) in zip(jogos, apurar('grupos', jogos), strict=True):
        for t, pro, contra in ((a, x, y), (b, y, x)):
            tabela[t][0] += 3 if pro > contra else int(pro == contra)
            tabela[t][1] += pro - contra
            tabela[t][2] += pro
    ordem = [sorted(g, key=tabela.get, reverse=True) for g in grupos]
    a, b, c = (g[0] for g in ordem)
    d = max((g[1] for g in ordem), key=tabela.get)
    dupla = apurar('semifinais', [(a, d), (b, c)], True)
    (x, y, *penaltis), = apurar('final', [dupla])
    check((x != y and not penaltis) or (x == y and len(penaltis) == 1 and penaltis[0] in dupla),
          'O cenário da final aguarda a definição do vencedor')
    return {'edicao': EDICAO['edicao'], 'projecao': True, 'campo_dezoito': campo,
            'vagas_complementares_informadas': list(complementares), 'campo_nove': nove,
            'grupos': grupos, 'grades': grades, 'campea': penaltis[0] if penaltis else dupla[y > x]}


def conferir():
    series = EDICAO['series']
    check([s[0] for s in series] == list(range(1,17)), 'Série interdepartamental ausente')
    nomes = {t for s in series for t in s[1:3]}
    check(len(nomes) == 32 and all(date.fromisoformat(s[3]) < date.fromisoformat(s[4]) for s in series),
          'Os 32 participantes ou a ordem dos mandos divergem')
    cenarios = []
    for vira in (0,1):
        classificados = []
        for serie in series:
            _, a, b, _, _, ida, vis = serie
            alvo = (a,b)[vira]
            volta = (0,1) if alvo == a else (1,0)
            igualdade = (ida > vis and vira) or (ida < vis and not vira)
            classificados.append(vencedor(serie, volta, alvo if igualdade else None))
        check(len(set(classificados)) == 16, 'Classificado repetido')
        cenarios.append(classificados)
    check(not set(cenarios[0]) & set(cenarios[1]), 'As voltas simuladas não trocaram os vencedores')
    # Liberación venceu a ida por cinco gols. Uma derrota mínima na volta ainda exige pênaltis.
    check(vencedor(series[2], (0,1), 'Kanindeyú') == 'Kanindeyú', 'O saldo substituiu os pontos')
    # Cada liga venceu seu mando na repescagem de novembro.
    repescagem = (0,'Mbuyapeyense','Luqueña',None,None,3,2)
    check(vencedor(repescagem,(5,1),'Luqueña') == 'Luqueña' and
          vencedor(repescagem,(5,1),'Mbuyapeyense') == 'Mbuyapeyense',
          'O saldo da repescagem substituiu a decisão por pênaltis')
    for volta, pen in (((0,1),None), ((None,None),None), ((0,1),'Luqueña')):
        try:
            vencedor(series[2], volta, pen)
        except ValueError:
            continue
        raise ValueError('Série incompleta ou pênaltis de outro jogo foi aceita')
    # A indicação e a licença do cadastro são simuladas neste ensaio.
    liga = 'Regional Paraguarí'
    filiacao={73524:liga,77724:None}
    licenca=(2028,73524,'ensaio')
    check(clube_habilitado(EDICAO, liga, (2028,liga,73524,licenca), filiacao, set()) == 73524,
          'A indicação esportiva não chegou ao clube')
    for ato, ocupados in (((2027,liga,73524,licenca),set()), ((2028,liga,73524,None),set()),
                           ((2028,'outra liga',73524,licenca),set()), ((2028,liga,73524,licenca),{73524}),
                           ((2028,liga,77724,(2028,77724,'ensaio')),set()),
                           ((2028,liga,73524,(2028,77724,'ensaio')),set()),
                           ((2028,liga,73524,(2027,73524,'ensaio')),set())):
        try:
            clube_habilitado(EDICAO, liga, ato, filiacao, ocupados)
        except ValueError:
            continue
        raise ValueError('A indicação inválida foi aceita')
    return {**EDICAO, 'participantes': len(nomes), 'series_concluidas_na_bancada': len(series),
            'vencedores_simulados': cenarios, 'vagas_a_confirmar': EDICAO['vagas_fase_seguinte'] - len(series),
            'situacao': 'Dados e apuração offline. Campeão, indicação e licença de 2028 ainda pendentes.'}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--saida', type=Path)
    a = p.parse_args()
    rel = conferir()
    if a.saida:
        a.saida.write_text(json.dumps(rel, ensure_ascii=False, indent=2)+'\n', 'utf8')
    print('Interligas: 32 seleções, 16 séries de ida e volta, dois conjuntos de vencedores e habilitação separada do clube.')
