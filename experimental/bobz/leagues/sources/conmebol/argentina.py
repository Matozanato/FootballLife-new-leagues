"""Primera Nacional 2026. AFA, Boletim 6823, artigos 2, 5, 6 e 7."""
from itertools import groupby


def resolver(dupla, resultado, jogos, vantagem):
    placares = resultado["placares"]
    if len(placares) != jogos or any(len(p) != 2 or any(type(g) is not int or g < 0 for g in p) for p in placares):
        raise ValueError("Resultado incompleto")
    # Cada placar vem na ordem dos clubes da chave, independentemente do mando.
    saldo = sum(g1-g2 for g1, g2 in placares)
    penal = resultado.get("penaltis")
    if saldo or vantagem:
        if penal is not None:
            raise ValueError("Pênaltis fora do critério da fase")
        return dupla[0] if saldo >= 0 else dupla[1]
    if penal not in dupla:
        raise ValueError("Vencedor da disputa por pênaltis ausente")
    return penal


def primera_nacional(zona_a, zona_b, sorteios, resultados):
    """Linhas [Team ID, pontos, saldo, gols pró] na ordem final homologada da zona."""
    if len(zona_a) != 18 or len(zona_b) != 18:
        raise ValueError("Cada zona exige 18 equipes")
    criterios = {}
    for zona in (zona_a, zona_b):
        for pos, linha in enumerate(zona):
            if len(linha) != 4 or any(type(x) is not int for x in linha):
                raise ValueError("Linha da classificação inválida")
            t, pts, saldo, gols = linha
            if t <= 0 or t in criterios or pts < 0 or gols < 0 or (pos and zona[pos-1][1] < pts):
                raise ValueError("Classificação da zona inválida")
            criterios[t] = (pos, -pts, -saldo, -gols)
    def ordenar(campo):
        ordem = []
        for _, grupo in groupby(sorted(campo, key=criterios.get), key=criterios.get):
            ids = list(grupo)
            if len(ids) > 1:
                iguais = [s for s in sorteios if len(s) == len(ids) and set(s) == set(ids)]
                if len(iguais) != 1:
                    raise ValueError(f"Sorteio AFA ausente para {ids}")
                ids = iguais[0]
            ordem.extend(ids)
        return ordem
    a, b = ([linha[0] for linha in z] for z in (zona_a,zona_b))
    descenso = a[-2:] + b[-2:]
    primeira = [(a[0], b[0])]
    fases = []
    campeao, vice = None, None
    for nome, jogos, vantagem in (("final_primeiro_acesso",1,False),("reduzido_1",1,True),
                                  ("reduzido_2",2,True),("semifinais",2,True),("final",2,False)):
        if nome == "final_primeiro_acesso":
            duplas = primeira
        elif nome == "reduzido_1":
            duplas = [(a[1],b[7]),(b[1],a[7]),(a[2],b[6]),(b[2],a[6]),(a[3],b[5]),(b[3],a[5]),
                      tuple(ordenar((a[4],b[4])))]
        else:
            campo = ordenar(t for t in classificados if t != vice)
            if vice in classificados:
                campo.insert(0, vice)
            duplas = list(zip(campo[:len(campo)//2], reversed(campo)))
        fase = {"nome": nome, "jogos_por_chave": jogos, "chaves": duplas}
        fases.append(fase)
        if nome not in resultados:
            if set(resultados) - {f["nome"] for f in fases}:
                raise ValueError("Resultados de fases posteriores sem a fase anterior")
            return {"fases": fases, "pendente": nome, "descensos": descenso}
        if len(resultados[nome]) != len(duplas):
            raise ValueError("Quantidade de resultados incompatível com a fase")
        classificados = [resolver(d, r, jogos, vantagem) for d,r in zip(duplas,resultados[nome])]
        if nome == "final_primeiro_acesso":
            campeao = classificados[0]
            vice = next(t for t in primeira[0] if t != campeao)
        elif nome == "reduzido_1":
            classificados.append(vice)
    if len(resultados) != len(fases):
        raise ValueError("Fase desconhecida")
    return {"fases": fases, "acessos": [campeao, classificados[0]], "descensos": descenso}
