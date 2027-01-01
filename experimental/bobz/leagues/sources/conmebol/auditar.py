"""Cruze o mundo brasileiro com os clubes do PR 171 e os espaços do mundo de teste do PR 155."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys
import unicodedata

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from expandir import cid, index, table_dir, u32
from formato import read_world


def normalizar(nome):
    ascii_nome = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", ascii_nome.lower())


def zonas_argentinas(dados):
    for liga in ("primera_nacional", "primera_c", "federal_a", "promocional"):
        for zona, times in dados[liga]["zonas"].items():
            yield liga, zona, times
    yield "primera_b", "", dados["primera_b"]["clubes"]
    for regiao, zonas in dados["regional"]["regioes"].items():
        for zona, times in zonas.items():
            yield "regional", f"{regiao} / {zona}", times


def auditar(base, receita):
    db = table_dir(base)
    mundo, ligas, linhas = read_world(receita)
    regs = index(db / "CompetitionRegulation.bin", "CompetitionRegulation")
    comps = index(db / "Competition.bin", "Competition")
    entradas = index(db / "CompetitionEntry.bin", "CompetitionEntry")
    times = index(db / "Team.bin", "Team")
    por_nome = defaultdict(set)
    for tid, row in times.items():
        if u32(row, 0x46) >> 2 & 511 == 144 and not row[0x53] & 128:
            nome = row[0x170:0x1B6].split(b"\0")[0].decode("utf-8")
            por_nome[normalizar(nome)].add(tid)
    vinculos = []
    dados = json.loads((HERE / "argentina2026.json").read_bytes())
    ledger = json.loads((HERE / "argentina_gigapack_ids.json").read_bytes())
    for liga, zona, clubes in zonas_argentinas(dados):
        for clube in clubes:
            candidatos = set()
            for alias in (clube["nome"], clube.get("nl_nome")):
                if alias:
                    candidatos.update(por_nome.get(normalizar(alias), ()))
            ledger_validado = [item["id"] for item in ledger.get(str(clube.get("nl")), [])
                               if item["id"] in por_nome[normalizar(item["nome"])]]
            vinculos.append({"liga": liga, "zona": zona, "nome": clube["nome"],
                             "candidatos_por_nome_e_pais": sorted(candidatos),
                             "ids_por_ledger_nome_e_pais": ledger_validado})
    ids_ve = json.loads((HERE / "futve-ids-pr155.json").read_bytes())["cup_ids"]
    colisao = {}
    for nome, espacos in ids_ve.items():
        ocupados = {}
        for tipo, chave in espacos.items():
            if tipo == "cid":
                if chave in comps:
                    ocupados[tipo] = [chave, comps[chave][8:].split(b"\0")[0].decode("utf-8", "replace")]
            elif chave in regs:
                ocupados[tipo] = [chave, regs[chave][20:135].split(b"\0")[0].decode("utf-8", "replace")]
        if ocupados:
            colisao[nome] = ocupados
    donos = {n: cid(regs[n], 8, 2320) for n in [30, 333, 334, 335, 119, 168, 169, 340, 428, 960, 228, 346]}
    if 56320 in ligas:
        donos[56320] = cid(regs[56320], 8, 2320)
    associados = {c: [] for c in donos.values()}
    for row in entradas.values():
        c = cid(row, 8, 11)
        if c in associados:
            associados[c].append((row[9], u32(row, 0)))
    termos = {"lphase", "lpname", "sline", "jline", "confsub", "confsubnames"}
    apagadas = Counter(l.split()[0] for l in linhas if l.split() and
                       (l.split()[0] in termos or re.fullmatch(r"uefa \d+ \d+ [34] \d+", l)))
    return {"mundo": mundo, "receita_sha256": hashlib.sha256(receita.read_bytes()).hexdigest(),
            "rids_principais_disponiveis": sorted(set(range(1, 1024))-regs.keys()),
            "clubes_por_rid": {n: [t for _, t in sorted(associados[c])] for n, c in donos.items()},
            "ligas_adicionadas": {n: liga for n, liga in ligas.items() if liga["country"] in (144, 148, 153)},
            "linhas_removidas_pelo_filtro_original_171": dict(apagadas),
            "colisoes_ids_mundo_referencia_155": colisao, "argentina_2026": vinculos,
            "fontes_continentais_ativas": [l for l in linhas if re.match(
                r"^(seasonsum 119 |uefa (?:119|168|169|126) |(?:ccup|lpre) (?:614|621|628|630|632|634) )", l)]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("receita", type=Path)
    args = parser.parse_args()
    print(json.dumps(auditar(args.base, args.receita), ensure_ascii=False, indent=2))
