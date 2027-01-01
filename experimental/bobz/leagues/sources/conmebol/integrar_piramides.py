"""Atualiza as inscrições de abertura e os vínculos domésticos numa cópia da candidata."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from expandir import PROJECT, check, cid, index, table_dir, u32
from formato import load

ORIGEM = PROJECT / "entregas/Ordem 1 - Capacidade de competicoes"
RESERVAS = {73615, 73625, 77960}
ZONAS = ["lphase 333 334 3", "lpname 333 Zona A", "lpname 334 Zona B"]


def campo(entradas, comp):
    linhas = sorted((r for r in entradas if cid(r, 8, 11) == comp), key=lambda r: r[9])
    check([r[9] for r in linhas] == list(range(1, len(linhas) + 1)), f"Ordem inválida no CID {comp}")
    times = [u32(r, 0) for r in linhas]
    check(len(times) == len(set(times)), f"Inscrição repetida no CID {comp}")
    return linhas, times


def trocar(entradas, competicao, antes, depois):
    linhas, times = campo(entradas, competicao)
    if depois in times and antes not in times:
        return
    check(antes in times and depois not in times, f"Inscrição divergente: {competicao}, {antes}, {depois}")
    struct.pack_into("<I", linhas[times.index(antes)], 0, depois)


def registrar_campo(linhas, times):
    check(len(linhas) == len(times) == len(set(times)), "Campo de tamanho incompatível")
    for row, team in zip(linhas, times):
        struct.pack_into("<I", row, 0, team)


def serializar(path, rows):
    data = b"".join(rows)
    header = path.read_bytes()[:8]
    if header[3:8] != b"WESYS":
        return data
    packed = zlib.compress(data)
    return header + struct.pack("<II", len(packed), len(data)) + packed


def receita(original):
    resultado = []
    mudancas = {
        228: ("cupn=30", "cupn=28"),
        428: ("above=340 promote=0 demote=2", "promote=0 demote=0"),
        960: ("above=428 promote=2 demote=0", "promote=0 demote=0"),
    }
    copa_por_fases = b"lphase 546 20480 2" in original.splitlines()
    encontrados = set()
    for linha in original.decode("utf8").splitlines():
        palavras = linha.split()
        if palavras[:1] == ["league"] and int(palavras[1]) in mudancas:
            rid = int(palavras[1])
            antes, depois = mudancas[rid]
            if rid == 228 and copa_por_fases:
                check(" cup=546 " in linha and all(k not in linha for k in (" cuplow=", " cuptop=", " above=", " cupn=")),
                      "Inscrição genérica reapareceu na copa por fases")
                antes = depois = " cup=546 "
            check(antes in linha or depois in linha, f"Receita de origem inesperada para {rid}")
            check(rid not in encontrados, f"Receita duplicada para {rid}")
            encontrados.add(rid)
            linha = linha.replace(antes, depois)
        resultado.append(linha)
    check(encontrados == mudancas.keys(), "Falta uma liga da origem")
    for linha in ZONAS:
        chave = linha.rsplit(" ", 1)[0] if linha.startswith("lphase") else " ".join(linha.split()[:2])
        existentes = [l for l in resultado if l.startswith(chave + " ")]
        check(existentes in ([], [linha]), f"Fase ou nome já usado: {chave}")
        if not existentes:
            resultado.append(linha)
    sep = "\r\n" if b"\r\n" in original else "\n"
    return (sep.join(resultado) + sep).encode("utf8")


def integrar(alvo):
    alvo = alvo.resolve(strict=True)
    check(alvo.is_relative_to(PROJECT / ".work") or
          (alvo.parent == PROJECT / "entregas" and alvo.name.startswith("Ordem 2")),
          "Selecione uma cópia de desenvolvimento da ordem 2")
    sider = alvo / "SiderAddons"
    mundo = sider / "livecpk/_FL26Brasil"
    receitas = [mundo / "fl26world.txt", sider / "modules/fl26world.txt"]
    original = receitas[0].read_bytes()
    texto = receita(original)
    check(texto == receita(receitas[1].read_bytes()), "Receitas ativa e portátil divergem")
    db = table_dir(mundo)
    ent = db / "CompetitionEntry.bin"
    reg = db / "CompetitionRegulation.bin"
    entradas = [bytearray(r) for r in load(ent)]
    regs = {rid: bytearray(r) for rid, r in index(reg, "CompetitionRegulation").items()}
    teams = index(db / "Team.bin", "Team")
    for rid, comp in [(30, 22), (92, 79), (333, 218), (335, 220), (168, 122), (340, 226),
                      (428, 543), (960, 703), (228, 236), (346, 339), (546, 444)]:
        check(cid(regs[rid], 8, 2320) == comp, f"Regulamento {rid} mudou de dono")
    # As duas trocas têm ambos os sentidos documentados. As vagas ainda em disputa mantêm a referência.
    for comp, antes, depois in [(22, 5659, 71967), (218, 71967, 5659),
                                (218, 73353, 73379), (220, 73379, 73353),
                                (79, 1244, 1238), (79, 138, 2726)]:
        check(((u32(teams[depois], 0x46) >> 2) & 511) == 144, f"Clube argentino inválido {depois}")
        trocar(entradas, comp, antes, depois)
    for rid, offset, ligado in [(340, 0, 428), (428, 4, 340), (428, 0, 960), (960, 4, 428)]:
        check(struct.unpack_from("<H", regs[rid], offset)[0] in (ligado, 0), f"Vínculo {rid} alterado")
        struct.pack_into("<H", regs[rid], offset, 0)
    check(struct.unpack_from("<H", regs[168])[0] == 340 and
          struct.unpack_from("<H", regs[340], 4)[0] == 168, "Vínculo profissional A/B ausente")
    _, primeira = campo(entradas, 236)
    linhas, segunda = campo(entradas, 339)
    check(len(primeira) == 14 and len(segunda) == (17 if 77960 in segunda else 16) and {73615,73625} <= set(segunda) and
          set(primeira).isdisjoint(segunda), "Divisões venezuelanas divergentes")
    elegiveis = [t for t in segunda if t not in RESERVAS]
    registrar_campo(linhas, elegiveis + [t for t in segunda if t in RESERVAS])
    copa, antes = campo(entradas, 444)
    participantes = [t for dupla in zip(primeira, elegiveis) for t in dupla]
    if b"lphase 546 20480 2" in texto.splitlines():
        grupos = json.loads((HERE / "copa_futve_2026.json").read_bytes())["grupos"]
        check(antes == [c for g in grupos for c in g if c != 73623] and regs[546][11] & 63 == 19 and
              regs[546][9] == 4 and cid(regs[20480], 8, 2320) == 444, "A primeira fase da copa divergiu")
        participantes = antes
    else:
        check(len(antes) in (28, 30) and set(antes) - RESERVAS == set(participantes),
              "Participantes de origem inesperados na Copa Venezuela")
        remover = {u32(r, 4) for r in copa[len(participantes):]}
        registrar_campo(copa[:len(participantes)], participantes)
        entradas = [r for r in entradas if u32(r, 4) not in remover]
        check(regs[546][11] & 63 in (28, 30), "Tamanho de copa inesperado")
        regs[546][11] = regs[546][11] & 0xc0 | 28
    arquivos = {ent: serializar(ent, entradas), reg: serializar(reg, regs.values()),
                receitas[0]: texto, receitas[1]: texto}
    resumo = {"base_esportiva": "2027 com referência de 2026 nas vagas abertas",
              "clubes_por_cid": {str(c): campo(entradas, c)[1] for c in
                                 (22, 218, 219, 220, 49, 79, 122, 226, 543, 703, 123, 124, 236, 339, 444)},
              "copa_venezuela": {"rid": 546, "inscritos_no_rid_546": len(participantes), "reservas_excluidas_na_abertura": sorted(RESERVAS.intersection(segunda))},
              "sha256_apos_passe": {str(p.relative_to(alvo)): hashlib.sha256(data).hexdigest()
                                     for p, data in arquivos.items()}}
    rel = alvo / "Conferencia/argentina-colombia-venezuela.json"
    arquivos[rel] = (json.dumps(resumo, ensure_ascii=False, indent=2) + "\n").encode()
    rel.parent.mkdir(exist_ok=True)
    # Valide tudo antes da publicação. A repetição recupera uma execução interrompida.
    with tempfile.TemporaryDirectory(dir=alvo) as pasta:
        for i, (path, data) in enumerate(arquivos.items()):
            if path.is_file() and path.read_bytes() == data:
                continue
            temporario = Path(pasta) / str(i)
            temporario.write_bytes(data)
            temporario.replace(path)
    return resumo


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidata", type=Path)
    integrar(parser.parse_args().candidata)
