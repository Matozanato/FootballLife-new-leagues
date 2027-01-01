"""Regressões de bancada com clubes do mundo e resultados esportivos simulados."""
from itertools import combinations
import json
from pathlib import Path
from random import Random
import tempfile
from uuid import uuid4

from auditar import HERE, auditar
from argentina import primera_nacional
from colombia import PARTIDAS, campeao, classificar
from continentais import apurar_abertura_2026, campos_de_grupos, confrontos_futve_2027, final_futve_2027, playoffs
from fechamentos import recuperar, registrar
from expandir import index, table_dir


def falha(funcao, *args):
    try:
        funcao(*args)
    except ValueError:
        return
    raise AssertionError(f"{funcao.__name__} aceitou dados inválidos")


def colombiana(times, seed):
    rng = Random(seed)
    jogos, penaltis = {}, {}

    def partida(a, b):
        return [a, b, rng.randrange(5), rng.randrange(5)]

    def volta(fase, chaves):
        jogos[fase] = []
        passaram = []
        for a, b in chaves:
            p, q = partida(a, b), partida(b, a)
            jogos[fase].extend([p, q])
            penal = rng.choice([a, b]) if p[2] + q[3] == p[3] + q[2] else None
            passaram.append(campeao([p, q], penal))
            if fase.endswith("_final") and penal:
                penaltis[fase] = penal
        return passaram

    for sem in ("I", "II"):
        ordem = times.copy()
        rng.shuffle(ordem)
        jogos[sem+"_regular"] = [partida(a, b) for a, b in combinations(ordem, 2)]
        pontos = {t: 0 for t in times}
        for a, b, x, y in jogos[sem+"_regular"]:
            pontos[a] += 3 if x > y else int(x == y)
            pontos[b] += 3 if y > x else int(x == y)
        qual = sorted(ordem, key=pontos.get, reverse=True)[:8]
        if sem == "I":
            q = volta("I_quartas", zip(qual[:4], reversed(qual[4:])))
            f = volta("I_semifinais", (q[:2], q[2:]))
        else:
            f = []
            jogos["II_quadrangulares"] = []
            for grupo in (qual[::2], qual[1::2]):
                pontos = {t: 0 for t in grupo}
                for a in grupo:
                    for b in grupo:
                        if a != b:
                            jogo = partida(a, b)
                            jogos["II_quadrangulares"].append(jogo)
                            x, y = jogo[2:]
                            pontos[a] += 3 if x > y else int(x == y)
                            pontos[b] += 3 if y > x else int(x == y)
                f.append(max(grupo, key=pontos.get))
        volta(sem+"_final", [f])
    return dict(ano=2026, clubes=times, primeira_2027=times,
                partidas=jogos, penaltis=penaltis, campeao_copa=times[seed%20],
                campeoes_continentais_colombianos=[])


def executar(base, receita):
    a = auditar(base, receita)
    times = a["clubes_por_rid"][119]
    ven = a["clubes_por_rid"][228]
    primera_c = a["clubes_por_rid"].get(56320)
    for liga, zona, rid in (("primera_nacional","Zona A",333), ("primera_nacional","Zona B",334), ("primera_b","",335)):
        ids = []
        for clube in a["argentina_2026"]:
            if (clube["liga"], clube["zona"]) != (liga,zona):
                continue
            opcoes = set(clube["ids_por_ledger_nome_e_pais"] + clube["candidatos_por_nome_e_pais"])
            assert len(opcoes) == 1, clube
            ids.extend(opcoes)
        abertura = set(a["clubes_por_rid"][rid])
        if 71967 in a["clubes_por_rid"][30]:
            permutas = {333: {71967: 5659, 73353: 73379}, 335: {73379: 73353}}
            if 77900 in a["clubes_por_rid"][334]:
                permutas[334] = {73355: 77900}
            if primera_c:
                assert 73368 in primera_c and len(primera_c) == 28
                permutas[335][73368] = 78315
            ids = [permutas.get(rid, {}).get(t, t) for t in ids]
        assert set(ids) == abertura and len(ids) == len(abertura), (rid, set(ids)-abertura, abertura-set(ids))
    seed = json.loads((HERE/"inscricoes_2026.json").read_bytes())
    inscritos = seed["lib_diretos"] + seed["sul_diretos"] + [
        t for fase in ("lib_f1", "lib_f2", "sul_preliminar")
        for chave in seed[fase] for t in chave if isinstance(t, int)]
    banco_times = index(table_dir(base) / "Team.bin", "Team")
    assert len(inscritos) == len(set(inscritos)) == 91 and set(inscritos) <= banco_times.keys()
    replay = json.loads((HERE/"replay_qa_2026.json").read_bytes())
    grupos_qa = apurar_abertura_2026(replay, seed)
    for copa, ids in grupos_qa.items():
        assert set(ids) == set(replay["grupos_observados"][copa])
    f1 = [c[0] for c in seed["lib_f1"]]
    f2 = [(f1[int(x.removeprefix("F1-"))-1] if isinstance(x, str) else x) for x, _ in seed["lib_f2"]]
    f3 = [f2[i-1] for i, _ in seed["lib_f3"]]
    saida = apurar_abertura_2026(dict(edicao=2026, lib_f1=f1, lib_f2=f2, lib_f3=f3,
                                     sul_preliminar=[x[0] for x in seed["sul_preliminar"]]), seed)
    carreira, outra = uuid4(), uuid4()
    with tempfile.TemporaryDirectory() as pasta:
        banco, save = Path(pasta)/"resultados.sqlite", Path(pasta)/"slot"
        historicos = []
        for ciclo in range(3):
            # Os ciclos 2 e 3 exercitam persistência e alternância com a mesma política de teste.
            # A função colombiana só aceita o regulamento oficial da edição 2026.
            dados = colombiana(times, 1042+ciclo)
            za = [[t, 80-i*2, 30-i, 60-i] for i,t in enumerate(a["clubes_por_rid"][333])]
            zb = [[t, 81-i*2, 25-i, 57-i] for i,t in enumerate(a["clubes_por_rid"][334])]
            definicoes = {}
            while "pendente" in (pn := primera_nacional(za, zb, [], definicoes)):
                fase = pn["fases"][-1]
                empate = fase["nome"] in ("reduzido_1", "reduzido_2", "semifinais")
                if fase["nome"] == "reduzido_1":
                    assert fase["chaves"][-1] == (zb[4][0], za[4][0])
                if fase["nome"] == "reduzido_2":
                    assert fase["chaves"][0][0] == zb[0][0]
                placares = [[int(not empate),0]] * fase["jogos_por_chave"]
                definicoes[fase["nome"]] = [{"placares":placares} for _ in fase["chaves"]]
            assert pn["acessos"] == [za[0][0],zb[0][0]] and pn["descensos"] == [r[0] for r in za[-2:] + zb[-2:]]
            colombia = classificar(dados)
            assert sum(map(len, dados["partidas"].values())) == sum(PARTIDAS.values()) == 420
            ligas = colombia["libertadores_grupos"] + colombia["libertadores_fase_2"]
            sul = colombia["sudamericana_preliminar"]
            assert len(set(ligas+sul)) == 8 and set(colombia["campeoes_liga"]) <= set(ligas)
            aberto = classificar(dict(dados, campeoes_continentais_colombianos=[ligas[0]]))
            assert ligas[0] not in aberto["libertadores_grupos"] + aberto["libertadores_fase_2"] + aberto["sudamericana_preliminar"]
            lib, suda = saida["libertadores"].copy(), saida["sudamericana"].copy()
            rng = Random(874+ciclo)
            rng.shuffle(lib)
            rng.shuffle(suda)
            gl = [lib[i:i+4] for i in range(0,32,4)]
            gs = [suda[i:i+4] for i in range(0,32,4)]
            terceiros = [g[2] for g in gl]
            segundos = [g[1] for g in gs]
            cruzes = playoffs(gl, gs, terceiros, segundos)
            assert [(x["ida_em"], x["volta_em"]) for x in cruzes] == list(zip(terceiros[::-1], segundos))
            falha(playoffs, gl, gs, terceiros, terceiros)
            assert final_futve_2027(ven[1], ven[0], ven)["partidas"] == [[ven[1],ven[0]],[ven[0],ven[1]]]
            assert final_futve_2027(ven[1], ven[1], ven)["campeao"] == ven[1]
            assert confrontos_futve_2027([ven[:2]], ven)[0]["volta_em"] == ven[0]
            ano, payload = 2026+ciclo, bytes([ciclo+1])*80
            save.write_bytes(payload)
            registrar(banco, carreira, save, ano, "controle", colombia)
            registrar(banco, carreira, save, ano, "controle", colombia)
            falha(registrar, banco, carreira, save, ano, "controle", aberto)
            assert recuperar(banco, outra, save, ano, "controle") is None
            historicos.append((ano, payload, colombia))
        assert len({tuple(c["libertadores_grupos"]) for _,_,c in historicos}) > 1
        for ano, payload, apuracao in reversed(historicos):
            save.write_bytes(payload)
            assert recuperar(banco, carreira, save, ano, "controle") == apuracao
    falha(campos_de_grupos, seed["lib_diretos"], f3, f3, seed["sul_diretos"], saida["sudamericana"][:16])
    print("3 fechamentos simulados de 420 partidas, repescagem 8x8, duas finais FUTVE, 3 snapshots e duas carreiras: OK")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("receita", type=Path)
    args = parser.parse_args()
    executar(args.base, args.receita)
