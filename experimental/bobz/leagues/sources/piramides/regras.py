"""Rotas da edição 2026. As tabelas recebidas devem vir ordenadas após os desempates."""
from itertools import chain
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'conmebol'))
from continentais import inscritos, resultados


def grupos(tabelas, quantidade, tamanho):
    if len(tabelas) != quantidade or any(len(t) != tamanho for t in tabelas):
        raise ValueError('Quantidade ou tamanho de grupos incorreto')
    inscritos(chain.from_iterable(tabelas), quantidade * tamanho)


def simon_bolivar(tabelas, ordem_terceiros, *, regional, inscritos_associacoes=None):
    quantidade, adicionais = (9, 6) if regional else (6, 4)
    grupos(tabelas, quantidade, 4)
    terceiros = inscritos(ordem_terceiros, quantidade)
    if set(terceiros) != {g[2] for g in tabelas}:
        raise ValueError('Ranking dos terceiros não corresponde aos grupos')
    if regional:
        if inscritos_associacoes is None or sorted(inscritos_associacoes) != [7]*3+[8]*6:
            raise ValueError('A edição de 2026 exige o tamanho dos nove campos de abertura')
        habilitados = {grupo[2] for grupo, n in zip(tabelas, inscritos_associacoes) if n == 8}
        terceiros = [time for time in terceiros if time in habilitados]
    return [i for g in tabelas for i in g[:2]] + terceiros[:adicionais]


def vagas_bolivia(liga, campeao_copa, vice_copa):
    liga = inscritos(liga, 16)
    if not set(inscritos([campeao_copa, vice_copa], 2)) <= set(liga):
        raise ValueError('Finalistas da Copa fora da divisão profissional')
    lib = list(dict.fromkeys([*liga[:2], campeao_copa, *liga]))[:4]
    sul = [i for i in dict.fromkeys([vice_copa, *liga]) if i not in lib][:4]
    return {'libertadores': lib, 'sudamericana': sul}


def segunda_chile(norte, sul, vencedor_quartos):
    grupos([norte, sul], 2, 7)
    # Os quartos colocados disputam a sétima vaga em dois jogos.
    perdedor, = resultados([(norte[3], sul[3])], [vencedor_quartos])
    return {'titulo': [*norte[:3], *sul[:3], vencedor_quartos],
            'permanencia': [*norte[4:], *sul[4:], perdedor]}


def copa_liga_chile(tabelas, numeracao):
    grupos(tabelas, 4, 4)
    numeracao = inscritos(numeracao, 16)
    if set(numeracao) != set(chain.from_iterable(tabelas)):
        raise ValueError('Numeração das sementes não corresponde aos grupos')
    lideres = sorted((g[0] for g in tabelas), key=numeracao.index)
    # Cada tupla lista primeiro o mandante da ida. A melhor semente recebe a volta.
    return [(lideres[3], lideres[0]), (lideres[2], lideres[1])]


def chile_tres(tabela_liga, campeao_copa_liga, vice_copa_liga):
    liga = inscritos(tabela_liga, 16)
    finalistas = inscritos([campeao_copa_liga, vice_copa_liga], 2)
    if not set(finalistas) <= set(liga):
        raise ValueError('Finalista da Copa de la Liga ausente da elite')
    return next(i for i in [*finalistas, liga[2]] if i not in liga[:2])


def ligapro(tabela, serie):
    if serie == 'A':
        clubes = inscritos(tabela, 16)
        return {'titulo': clubes[:6], 'sudamericana': clubes[6:10], 'permanencia': clubes[10:]}
    if serie == 'B':
        clubes = inscritos(tabela, 12)
        return {'titulo': clubes[:6], 'permanencia': clubes[6:]}
    raise ValueError('Série da LigaPro desconhecida')


def ascenso_equador(tabelas):
    grupos(tabelas, 8, 6)
    # Quadro oficial do art. 52, página 23. Letras A-H correspondem às linhas de entrada.
    a,b,c,d,e,f,g,h = tabelas
    return [[a[0],b[1],e[0],f[1]], [b[0],a[1],f[0],e[1]],
            [c[0],d[1],g[0],h[1]], [d[0],c[1],h[0],g[1]]]


def final_equador(quadrangulares, classificados):
    grupos(quadrangulares, 4, 4)
    if len(classificados) != 4:
        raise ValueError('Quatro classificações de quadrangular esperadas')
    for campo, tabela in zip(quadrangulares, classificados):
        if set(inscritos(tabela, 4)) != set(campo):
            raise ValueError('Quadrangular devolveu clube de outro grupo')
    return [q[0] for q in classificados]


def paraguai(intermedia, metropolitana, nacional_b, primera_c):
    intermedia = inscritos(intermedia, 16)
    metropolitana = inscritos(metropolitana, 17)
    primera_c = inscritos(primera_c, 12)
    inscritos([*intermedia, *metropolitana, nacional_b, *primera_c], 46)
    return {'primera': intermedia[:2], 'intermedia': [*metropolitana[:2], nacional_b],
            'primera_b': primera_c[:2]}


def campo_copa(pais, categorias):
    cotas = {'paraguai': {'honor':12, 'intermedia':16, 'primera_b':17, 'primera_c':12, 'ufi':17},
             'uruguai': {'primeira':16, 'segunda':8, 'c':4, 'd':2, 'ofi':10}}
    if pais not in cotas or set(categorias) != set(cotas[pais]):
        raise ValueError('Origens da copa incompletas')
    completo = [i for nome, total in cotas[pais].items() for i in inscritos(categorias[nome], total)]
    return inscritos(completo, sum(cotas[pais].values()))


def copa_peru(campeao, vice, filiais_limitadas=()):
    inscritos([campeao, vice], 2)
    if campeao in filiais_limitadas:
        raise ValueError('Filial com teto de Liga3; aplicar resolução individual da FPF')
    return {'liga2': campeao, 'liga3': vice}


def semifinais_peru(campeonato, melhor_segundo, acumulada):
    grupos(campeonato, 3, 4)
    if melhor_segundo not in [g[1] for g in campeonato]:
        raise ValueError('Melhor segundo não pertence aos vices dos grupos')
    times = [g[0] for g in campeonato] + [melhor_segundo]
    ordem = inscritos(acumulada, len(acumulada))
    if not set(chain.from_iterable(campeonato)) <= set(ordem):
        raise ValueError('Acumulada incompleta')
    a,b,c,d = sorted(times, key=ordem.index)
    return [(d,a), (c,b)]


def segunda_peru(semifinais, vencedores, campeao, ganhador_repescagem, vice, terceiro_acumulado, liga1):
    if len(semifinais) != 2:
        raise ValueError('Duas semifinais esperadas')
    perdedores = resultados(semifinais, vencedores)
    finalista, = resultados([vencedores], [campeao])
    resultados([perdedores], [ganhador_repescagem])
    resultados([(finalista, ganhador_repescagem)], [vice])
    candidatos = [terceiro_acumulado if i in liga1 else i for i in (campeao, vice)]
    if any(i in liga1 for i in candidatos):
        raise ValueError('Terceiro da acumulada também está na elite')
    return inscritos(candidatos, 2)


def quartas_divisional_d(tabela):
    times = inscritos(tabela, 12)
    return list(zip(times[:4], times[4:8][::-1]))


def divisional_d(tabela, vencedor_playoffs, vencedor_final=None):
    times = inscritos(tabela, 12)
    if vencedor_playoffs not in times[:8]:
        raise ValueError('Clube fora dos playoffs')
    lider = times[0]
    if vencedor_playoffs == lider:
        if vencedor_final is not None:
            raise ValueError('Líder campeão dos playoffs já tem acesso')
        return {'acesso_c': lider}
    if vencedor_final is None:
        return {'final_ida_volta': [lider, vencedor_playoffs]}
    resultados([(lider, vencedor_playoffs)], [vencedor_final])
    return {'acesso_c': vencedor_final}


def titulo_uruguai(apertura, clausura, tabela_anual, vencedor_turnos=None, vencedor_final=None):
    anual = inscritos(tabela_anual, 16)
    if not {apertura, clausura} <= set(anual):
        raise ValueError('Campeão de turno ausente da Anual')
    if apertura == clausura:
        if vencedor_turnos is not None:
            raise ValueError('Campeão dos dois turnos dispensa a semifinal')
        classificado = apertura
    elif vencedor_turnos is None:
        if vencedor_final is not None:
            raise ValueError('Final informada antes da semifinal')
        return {'semifinal': [apertura, clausura]}
    else:
        resultados([(apertura, clausura)], [vencedor_turnos])
        classificado = vencedor_turnos
    if classificado == anual[0]:
        if vencedor_final is not None:
            raise ValueError('Anual e turnos resolvidos pelo mesmo campeão')
        return {'campeao': classificado, 'vice': anual[1]}
    if vencedor_final is None:
        return {'final_ida_volta': [classificado, anual[0]]}
    vice, = resultados([(classificado, anual[0])], [vencedor_final])
    return {'campeao': vencedor_final, 'vice': vice}


def intermedio_uruguai(tabela_apertura, campeao):
    tabela = inscritos(tabela_apertura, 16)
    if campeao not in tabela:
        raise ValueError('Campeão do Apertura ausente')
    ordem = [campeao, *(i for i in tabela if i != campeao)]
    serie_a = (0, 3, 4, 7, 8, 11, 12, 15)
    return [[ordem[i] for i in serie_a], [t for i, t in enumerate(ordem) if i not in serie_a]]
