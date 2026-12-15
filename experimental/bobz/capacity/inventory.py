"""Inventory conventional parent/phase keys and extended host slots in a private export."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
from formato import read_world
from records import cid, index

RECIPE = "fl26world.txt"


def independent(key):
    return (0 < key <= 62*1024 and key % 1024 == 0) or any(
        start <= key < start + 128 for start in (62976, 63232, 64000, 64256))


def decodificar(raw):
    if type(raw) != int or not 0 <= raw < 65535 or not raw & 1023:
        raise ValueError(f'Referência nula, sentinela ou fora do campo: {raw}')
    return raw & 1023, raw >> 10


def codificar(pai, fase):
    if type(pai) != int or not 1 <= pai <= 1023 or type(fase) != int or not 0 <= fase <= 63:
        raise ValueError('Pai ou fase fora da faixa')
    raw = (fase << 10) | pai
    decodificar(raw)
    return raw


def diagnostico(base):
    db = base / "common/etc/pesdb"
    comp = index(db / 'Competition.bin', 'Competition')
    regs = index(db / 'CompetitionRegulation.bin', 'CompetitionRegulation')
    insc = index(db / 'CompetitionEntry.bin', 'CompetitionEntry')
    nclubes = Counter(cid(r,8,11) for r in insc.values())
    _, ligas, linhas = read_world(base / RECIPE)
    por_comp = defaultdict(list)
    familias = defaultdict(list)
    for raw, r in regs.items():
        pai, fase = (raw, 0) if independent(raw) else decodificar(raw)
        c = cid(r,8,2320)
        if c not in comp or pai not in regs or cid(regs[pai],8,2320) != c:
            raise ValueError(f'Titularidade divergente para a representação {raw}')
        por_comp[c].append(raw)
        familias[pai].append(fase)
    if set(nclubes) - comp.keys():
        raise ValueError('Inscrição aponta para CID inexistente')
    for rid, liga in ligas.items():
        if rid not in regs or (rid > 1023 and not independent(rid)) or cid(regs[rid],8,2320) != liga['cid']:
            raise ValueError(f'Liga da receita desvinculada do banco: {rid}')
    grades = []
    for linha in linhas:
        if linha.startswith('xline fl26_swiss_brgrid '):
            rid, flags, dias, jogos, *_ = map(int, linha.split()[2:])
            grades.append([rid,flags & 255,dias,jogos])
    return {
        'sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (
            db/'Competition.bin',db/'CompetitionRegulation.bin',db/'CompetitionEntry.bin',base/RECIPE)},
        'cids':{c:{'codigo':r[8:].split(b'\0')[0].decode('ascii'),
                   'inscricoes':nclubes[c],'regulamentos':sorted(por_comp[c])} for c,r in sorted(comp.items())},
        'rids':{raw:{'pai':raw if independent(raw) else raw & 1023,'fase':0 if independent(raw) else raw >> 10,'cid':cid(r,8,2320),'tipo':r[9]}
                for raw,r in sorted(regs.items())},
        'cids_lacunas_fisicas':sorted(set(range(1,4096)) - comp.keys()),
        'rids_principais_livres':sorted(set(range(1,1024)) - familias.keys()),
        'histograma_fase':dict(sorted(Counter(0 if independent(raw) else raw >> 10 for raw in regs).items())),
        'principais_com_fases':sum(len(v)>1 for v in familias.values()),
        'grades_configuradas':grades,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("export", type=Path)
    print(json.dumps(diagnostico(cli.parse_args().export), indent=2))
