"""Apure o fechamento DIMAYOR 2026 e as oito vagas nacionais na CONMEBOL 2027."""
import argparse
import json
from collections import Counter
from itertools import groupby
from pathlib import Path


PARTIDAS = {"I_regular": 190, "I_quartas": 8, "I_semifinais": 4, "I_final": 2,
            "II_regular": 190, "II_quadrangulares": 24, "II_final": 2}


def exigir(regra, mensagem):
    if not regra:
        raise ValueError(mensagem)


def clubes(ids, quantidade, campo):
    exigir(all(type(i) is int and 0 < i < 262143 for i in ids), campo)
    exigir(len(ids) == len(set(ids)) == quantidade, campo)
    return set(ids)


def campeao(final, penaltis):
    (a, b, ga, gb), (c, d, gc, gd) = final
    exigir((c, d) == (b, a), "Final sem mandos invertidos")
    saldo = ga + gd - gb - gc
    if saldo:
        exigir(penaltis is None, "Decisão por pênaltis com agregado desigual")
        return a if saldo > 0 else b
    exigir(penaltis in (a, b), "Vencedor da disputa por pênaltis ausente")
    return penaltis


def classificar(temporada):
    exigir(temporada["ano"] == 2026, "Regulamento DIMAYOR aplicável à edição de 2026")
    participantes = clubes(temporada["clubes"], 20, "Clubes da Liga 2026")
    elegiveis = clubes(temporada["primeira_2027"], 20, "Clubes da Liga 2027")
    tabela = {i: [0] * 6 for i in participantes}
    jogos = temporada["partidas"]
    exigir(set(jogos) == set(PARTIDAS), "Fases da Liga incompletas")
    for fase, quantidade in PARTIDAS.items():
        linhas = jogos[fase]
        exigir(len(linhas) == quantidade, f"Quantidade de partidas em {fase}")
        pares = Counter()
        mandos = set()
        for casa, fora, gc, gf in linhas:
            exigir(casa != fora and {casa, fora} <= participantes, f"Participantes em {fase}")
            exigir(all(type(i) is int and i >= 0 for i in (gc, gf)), f"Placar em {fase}")
            exigir((casa, fora) not in mandos, f"Confronto repetido em {fase}")
            mandos.add((casa, fora))
            pares[tuple(sorted((casa, fora)))] += 1
            for time, pro, contra, visitante in ((casa, gc, gf, False), (fora, gf, gc, True)):
                pontos = 3 if pro > contra else int(pro == contra)
                criterios = (pontos, pro-contra, pro, pro if visitante else 0,
                             -contra, -contra if visitante else 0)
                for k, valor in enumerate(criterios):
                    tabela[time][k] += valor
        esperado = 1 if fase.endswith("_regular") else 2
        exigir(set(pares.values()) == {esperado}, f"Confrontos incompletos em {fase}")

    sorteios = temporada.get("sorteios_dimayor", [])
    ordem = []
    for _, empatados in groupby(sorted(tabela, key=tabela.get, reverse=True), key=tabela.get):
        grupo = list(empatados)
        if len(grupo) > 1:
            cruzados = [lista for lista in sorteios if len(lista) == len(grupo) and set(lista) == set(grupo)]
            exigir(len(cruzados) == 1, f"Sorteio DIMAYOR necessário para {sorted(grupo)}")
            grupo = cruzados[0]
        ordem.extend(grupo)
    campeoes = [campeao(jogos[fase], temporada.get("penaltis", {}).get(fase))
                for fase in ("I_final", "II_final")]
    continentais = temporada["campeoes_continentais_colombianos"]
    clubes(continentais, len(continentais), "Campeões continentais colombianos")
    exigir(len(continentais) <= 2, "Mais de dois campeões continentais")
    usados = set(continentais)
    copa = temporada["campeao_copa"]
    exigir(type(copa) is int and 0 < copa < 262143, "Campeão da Copa BetPlay inválido")

    def escolher(fontes, n):
        escolhidos = []
        for time in fontes:
            if time in elegiveis and time not in usados:
                usados.add(time)
                escolhidos.append(time)
                if len(escolhidos) == n:
                    return escolhidos
        raise ValueError("Classificados elegíveis insuficientes")

    libertadores = escolher(campeoes + ordem, 4)
    return {"edicao": 2027, "classificacao_anual": ordem, "campeoes_liga": campeoes,
            "libertadores_grupos": libertadores[:2], "libertadores_fase_2": libertadores[2:],
            "sudamericana_preliminar": escolher([copa] + ordem, 4),
            "vagas_adicionais_de_campeao_continental": continentais}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("resultados", type=Path)
    dados = json.loads(parser.parse_args().resultados.read_bytes())
    print(json.dumps(classificar(dados), ensure_ascii=False, indent=2))
