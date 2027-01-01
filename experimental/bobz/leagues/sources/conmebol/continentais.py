"""Roteamento esportivo entre fases com IDs permanentes dos clubes."""
from itertools import chain
import argparse
import json
from pathlib import Path


def inscritos(ids, quantidade):
    lista = list(ids)
    if (len(lista) != quantidade or len(set(lista)) != quantidade
            or any(type(i) is not int or i <= 0 for i in lista)):
        raise ValueError(f"Campo de {quantidade} clubes incompleto ou duplicado")
    return lista


def campos_de_grupos(diretos_lib, vencedores_f3, perdedores_f3, diretos_sul, vencedores_nacionais):
    lib = inscritos(diretos_lib, 28) + inscritos(vencedores_f3, 4)
    sul = inscritos(diretos_sul, 12) + inscritos(vencedores_nacionais, 16) + inscritos(perdedores_f3, 4)
    inscritos(lib + sul, 64)
    return {"libertadores": lib, "sudamericana": sul}


def resultados(chaves, vencedores):
    if len(vencedores) != len(chaves):
        raise ValueError("Fase com confrontos sem resultado")
    inscritos(chain.from_iterable(chaves), len(chaves) * 2)
    perdedores = []
    for dupla, venceu in zip(chaves, vencedores):
        if len(dupla) != 2 or venceu not in dupla:
            raise ValueError("Vencedor ausente do confronto")
        perdedores.append(next(time for time in dupla if time != venceu))
    return perdedores


def apurar_abertura_2026(placar, sementes):
    if placar["edicao"] != sementes["edicao"] or sementes["edicao"] != 2026:
        raise ValueError("Inscrições de abertura exclusivas de 2026")
    f1, f2, f3 = (placar[k] for k in ("lib_f1", "lib_f2", "lib_f3"))
    resultados(sementes["lib_f1"], f1)
    feeds = {f"F1-{i}": vencedor for i, vencedor in enumerate(f1, 1)}
    chaves2 = [[feeds.get(t, t) for t in chave] for chave in sementes["lib_f2"]]
    resultados(chaves2, f2)
    chaves3 = [[f2[a-1], f2[b-1]] for a, b in sementes["lib_f3"]]
    perdedores = resultados(chaves3, f3)
    resultados(sementes["sul_preliminar"], placar["sul_preliminar"])
    return campos_de_grupos(sementes["lib_diretos"], f3, perdedores,
                            sementes["sul_diretos"], placar["sul_preliminar"])


def playoffs(grupos_lib, grupos_sul, terceiros_por_desempenho, segundos_por_desempenho):
    for grupos in (grupos_lib, grupos_sul):
        if len(grupos) != 8:
            raise ValueError("Esperados oito grupos")
        for grupo in grupos:
            inscritos(grupo, 4)
    inscritos(chain.from_iterable([*grupos_lib, *grupos_sul]), 64)
    terceiros = inscritos(terceiros_por_desempenho, 8)
    segundos = inscritos(segundos_por_desempenho, 8)
    if set(terceiros) != {g[2] for g in grupos_lib} or set(segundos) != {g[1] for g in grupos_sul}:
        raise ValueError("Ordem de desempenho incompatível com as colocações dos grupos")
    return [{"ida_em": a, "volta_em": b} for a, b in zip(reversed(terceiros), segundos)]


def final_futve_2027(apertura, clausura, tabela_acumulada):
    anual = inscritos(tabela_acumulada, 14)
    if apertura not in anual or clausura not in anual:
        raise ValueError("Campeão sem participação na tabela acumulada")
    if apertura == clausura:
        return {"campeao": apertura, "partidas": []}
    melhor, outro = sorted((apertura, clausura), key=anual.index)
    return {"campeao": None, "partidas": [[outro, melhor], [melhor, outro]]}


def confrontos_futve_2027(chaveamento, classificacao_regular):
    """Recebe o chaveamento oficial ou os ganhadores das chaves anteriores."""
    ordem = inscritos(classificacao_regular, 14)
    times = inscritos(chain.from_iterable(chaveamento), 2 * len(chaveamento))
    if not chaveamento or any(len(dupla) != 2 for dupla in chaveamento) or not set(times) <= set(ordem):
        raise ValueError("Chave venezuelana inválida")
    saida = []
    for dupla in chaveamento:
        favorito, outro = sorted(dupla, key=ordem.index)
        saida.append({"ida_em": outro, "volta_em": favorito})
    return saida


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Leia os vencedores das preliminares da carreira de 2026.")
    parser.add_argument("resultados", type=Path)
    sementes = json.loads(Path(__file__).with_name("inscricoes_2026.json").read_bytes())
    print(json.dumps(apurar_abertura_2026(json.loads(parser.parse_args().resultados.read_bytes()), sementes),
                     ensure_ascii=False, indent=2))
