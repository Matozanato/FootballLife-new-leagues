"""Monta três BINs e a receita venezuelana em uma sobreposição de bancada."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'expansao'), str(ROOT / 'expansao/piramides')]
from expandir import check, cid, index, table_dir, u32, validate
from pacena import empacotar

CID, RID = 892, 64131
CAMPO_REFERENCIA = (73604, 71675)


def banco(mundo, palco):
    receita = mundo / 'fl26world.txt'
    raw = receita.read_bytes()
    db = table_dir(mundo)
    nomes = ('Competition', 'CompetitionRegulation', 'CompetitionEntry')
    tabelas = {nome:index(db / f'{nome}.bin', nome) for nome in nomes}
    co, regs, ent = tabelas.values()
    check(CID not in co and RID not in regs and set(CAMPO_REFERENCIA) <= index(db / 'Team.bin', 'Team').keys(),
          'CID ou RID ocupado, ou clube da abertura ausente')
    r = bytearray(co[443])
    r[3:5] = co[444][3:5]
    r[5], r[7] = CID & 255, CID >> 8
    r[8:] = b'VE_FUTVE_SUPERCOPA'.ljust(len(r)-8, b'\0')
    co[CID] = bytes(r)
    r = bytearray(regs[545])
    struct.pack_into('<H', r, 2, RID)
    r[8], r[2320] = CID & 255, CID >> 8
    r[20:135] = b'Supercopa de Venezuela'.ljust(115, b'\0')
    regs[RID] = bytes(r)
    modelo = next(r for r in ent.values() if cid(r, 8, 11) == 443)
    maior = max(ent)
    for pos, tid in enumerate(CAMPO_REFERENCIA, 1):
        r = bytearray(modelo)
        struct.pack_into('<II', r, 0, tid, maior + pos)
        r[8], r[9], r[11] = CID & 255, pos, CID >> 8
        ent[maior+pos] = bytes(r)
    destino = table_dir(palco)
    destino.mkdir(parents=True)
    for nome, tabela in tabelas.items():
        path = db / f'{nome}.bin'
        (destino / path.name).write_bytes(empacotar(path, [tabela[i] for i in sorted(tabela)]))
    nl = b'\r\n' if b'\r\n' in raw else b'\n'
    linhas = (b'lphase 64131 64131 2', b'lpname 64131 Supercopa de Venezuela')
    (palco / receita.name).write_bytes(raw.rstrip(b'\r\n') + nl + nl.join(linhas) + nl)
    rel = validate(mundo, palco)
    check([u32(r,0) for r in index(destino/'CompetitionEntry.bin','CompetitionEntry').values()
           if cid(r,8,11)==CID] == list(CAMPO_REFERENCIA), 'Campo físico não relido')
    return {'cid':CID, 'rid':RID, 'campo_2027_projetado': CAMPO_REFERENCIA, 'contagens':rel['registros'],
            'sha256_receita_origem':sha256(raw).hexdigest(),
            'sha256_receita_bancada':sha256((palco / receita.name).read_bytes()).hexdigest()}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('mundo', type=Path)
    p.add_argument('palco', type=Path)
    a = p.parse_args()
    print(json.dumps(banco(a.mundo.resolve(strict=True),a.palco.resolve()),ensure_ascii=False,indent=2))
