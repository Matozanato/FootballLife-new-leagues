"""Conferência offline das entradas públicas, inscrições e limites dos apuradores da candidata."""
import argparse
import ctypes
import json
import re
from pathlib import Path
from integrar_piramides import ORIGEM, RESERVAS, campo, cid, index, table_dir, u32
from test_conmebol import executar
from reducido import formato


def vetor(tipo, elementos):
    return (tipo * len(elementos))(*elementos)


def verificar(alvo):
    base = alvo / "SiderAddons/livecpk/_FL26Brasil"
    mod = alvo / "SiderAddons/modules"
    receita = mod / "fl26world.txt"
    assert receita.read_bytes() == (base / "fl26world.txt").read_bytes()
    db = table_dir(base)
    regs = index(db / "CompetitionRegulation.bin", "CompetitionRegulation")
    src = table_dir(ORIGEM / "SiderAddons/livecpk/_FL26Brasil")
    originais = index(src / "CompetitionRegulation.bin", "CompetitionRegulation")
    entries = list(index(db / "CompetitionEntry.bin", "CompetitionEntry").values())
    assert all(regs[i][o:o+2] == bytes(2) for i, o in [(340, 0), (428, 0), (428, 4), (960, 4)])
    assert regs[340][4:6] == (168).to_bytes(2, "little") and regs[168][0:2] == (340).to_bytes(2, "little")
    _, primeira = campo(entries, 236)
    _, segunda = campo(entries, 339)
    _, copa = campo(entries, 444)
    reservas=RESERVAS.intersection(segunda)
    assert set(segunda[-len(reservas):]) == reservas
    assert set(campo(entries, 79)[1]) == {2726, 1238}
    lines = receita.read_text("utf8").splitlines()
    texto = "\n".join(lines)
    if "lphase 546 20480 2" in lines:
        grupos=json.loads((Path(__file__).parent/'copa_futve_2026.json').read_bytes())['grupos']
        assert copa == [c for g in grupos for c in g if c!=73623] and len(copa) == regs[546][11] & 63 == 19
        assert regs[20480][9] == 3 and (regs[20480][11] & 63) == 16 and cid(regs[20480], 8, 2320) == 444
        assert all(v not in next(l for l in lines if l.startswith("league 228 ")) for v in (" cupn=", " cuplow=", " above="))
    else:
        assert len(copa) == regs[546][11] & 63 == 28 and copa == [t for dupla in zip(primeira, segunda[:14]) for t in dupla]
        assert re.search(r"^league 228 .*cupn=28 ", texto, re.M)
    assert all(" above=" not in next(l for l in lines if l.startswith(f"league {i} ")) for i in (428, 960))
    assert all(l in lines for l in ("lphase 333 334 3", "lpname 333 Zona A", "lpname 334 Zona B"))
    assert "season 98 1" in lines and "season 17 1" in lines

    # Só registradores de configuração da DLL pública. O Sider e o processo do jogo ficam fechados.
    layers = {name: ctypes.CDLL(str((mod / f"fl26{name}.dll").resolve())) for name in ("brasil", "chain", "swiss")}
    phases = [int(x) for l in lines if l.startswith("lphase ") for x in l.split()[1:]]
    out = layers["brasil"].fl26_swiss_lphase(vetor(ctypes.c_uint32, phases), len(phases))
    assert out == len(phases) // 3, f"Mapa de fases truncado: {out}/{len(phases) // 3}"
    nomeados = set()
    for l in lines:
        if l.startswith("lpname "):
            _, r, nome = l.split(maxsplit=2)
            nomeados.add(r)
            lidos = layers["brasil"].fl26_swiss_lphase_name(int(r), nome.encode())
            assert lidos == len(nomeados), f"Nomes de fases truncados no RID {r}: {lidos}/{len(nomeados)}"
    entradas = [335, 2, 335, 9, 335, 3, 335, 8, 335, 4, 335, 7, 335, 5, 335, 6]
    possivel = 335 + 1024
    teste = [possivel, 334, 335, 335, 2, 8, *entradas]
    chain = layers["chain"].fl26_chain_playoffs
    assert chain(vetor(ctypes.c_uint16, teste), len(teste)) == 1
    teste[3] = 0
    assert chain(vetor(ctypes.c_uint16, teste), len(teste)) == -1
    base_copa = [possivel, possivel, 0, 8, *entradas]
    swiss = layers["swiss"].fl26_swiss_ccup
    assert swiss(vetor(ctypes.c_uint16, base_copa), 1) == 1
    assert not hasattr(layers["swiss"], "fl26_swiss_tcup")
    assert not hasattr(layers["swiss"], "fl26_swiss_ccup_gdays")
    _, ids = campo(entries, 220)
    spec = formato(ids)
    regional = layers["brasil"].fl26_swiss_brregional
    aceita = regional(vetor(ctypes.c_uint32, spec), len(spec))
    assert aceita == (3 if "lphase 335 1359 2" in lines else 0)
    if aceita:
        assert "xline fl26_swiss_brregional "+" ".join(map(str,spec)) in lines
    # Cada controle altera apenas uma dimensão; o RID regular e a temporada são os mesmos.
    base_valida = spec.copy()
    base_valida[1] = 720
    base_valida[5] = 231
    assert regional(vetor(ctypes.c_uint32, base_valida), len(base_valida)) > 0
    for indice, valor in ((1, possivel), (5, 462)):
        variante = base_valida.copy()
        variante[indice] = valor
        assert regional(vetor(ctypes.c_uint32, variante), len(variante)) == 0
    for i in (30, 333, 334, 335, 119, 168, 169, 228, 346):
        if i==346 and 77960 in segunda:
            esperado=bytearray(originais[i]);esperado[11]=17
            assert regs[i]==esperado
        else: assert regs[i] == originais[i], i
    executar(base, receita)
    return {"fases_registradas_na_dll": out, "nomes_fases_registrados_na_dll": len(nomeados),
            "copa_venezuela": len(copa),
            "reducido_335": {"regra_acesso_8_com_titular": 1, "sem_titular": -1,
                             "ccup_com_oito_entradas": 1, "fases_335_1359_462_jogos": aceita,
                             "outra_copa_com_462_jogos": 0},
            "integracao_anual_arg_col_ven": "parcial",
            "provas": ["A/B profissional ligada, C e Especial fora da troca recorrente",
                       "Encadeamento e inscrições das 3 pirâmides lidos da candidata",
                       "Três ciclos de resultados dirigidos e quatro condições nativas do Reducido"]}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidata", type=Path)
    print(json.dumps(verificar(p.parse_args().candidata), ensure_ascii=False, indent=2))
