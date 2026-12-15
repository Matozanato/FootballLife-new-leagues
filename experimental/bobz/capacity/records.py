import struct
from formato import load

def u32(row, offset):
    return struct.unpack_from('<I', row, offset)[0]


def cid(row, low, high):
    return row[low] | (row[high] << 8)


KEYS = {'Team': lambda r: u32(r, 8), 'Player': lambda r: u32(r, 8),
        'Coach': lambda r: u32(r, 0), 'Tactics': lambda r: u32(r, 0),
        'TacticsFormation': lambda r: (u32(r, 0) << 8) | r[10],
        'Derby': lambda r: u32(r, 8), 'Competition': lambda r: cid(r, 5, 7),
        'CompetitionRegulation': lambda r: int.from_bytes(r[2:4], 'little'),
        'PlayerAssignment': lambda r: u32(r, 0), 'CompetitionEntry': lambda r: u32(r, 4)}


def index(path, name):
    result = {}
    for row in load(path):
        key = KEYS[name](row)
        if key in result:
            raise ValueError(f'{name}: chave duplicada {key}')
        result[key] = row
    return result


def primeiro_par_livre(registros):
    if len(registros)+2>2000:
        raise ValueError('A tabela do perfil FL27 não comporta mais dois regulamentos')
    for grupo in range(1024, 62*1024, 2048):
        if grupo not in registros and grupo+1024 not in registros:
            return grupo, grupo+1024
    raise ValueError('Os 31 pares de regulamentos independentes estão ocupados')
