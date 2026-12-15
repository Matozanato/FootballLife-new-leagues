"""Subset adapted from Matozanato's pesdb and fl26world, commit 6501935 (MIT)."""
from pathlib import Path
import struct
import zlib

# Byte widths of the native tables carried in this world.
REC = {"Competition": 36, "CompetitionEntry": 12, "CompetitionRegulation": 2352,
       "Coach": 100, "Derby": 12, "Player": 312, "PlayerAssignment": 16,
       "Tactics": 12, "TacticsFormation": 12, "Team": 1532}


def load(path):
    data = Path(path).read_bytes()
    if data[3:8] == b"WESYS":
        if len(data) < 16:
            raise ValueError(f"{path.name}: cabeçalho WESYS incompleto")
        compressed, unpacked = struct.unpack_from("<II", data, 8)
        if compressed != len(data) - 16:
            raise ValueError(f"{path.name}: tamanho compactado inválido")
        stream = zlib.decompressobj()
        data = stream.decompress(data[16:])
        if not stream.eof or stream.unused_data or unpacked != len(data):
            raise ValueError(f"{path.name}: conteúdo WESYS inválido")
    size = REC[path.stem]
    if not data or len(data) % size:
        raise ValueError(f"{path.name}: tabela vazia ou registro incompleto")
    return [data[i:i + size] for i in range(0, len(data), size)]


def read_world(path):
    names, leagues, lines = [], {}, path.read_text('utf-8-sig').splitlines()
    if not lines or lines[0].strip() != '# fl26world 1':
        raise ValueError(f"{path}: receita fl26world 1 esperada")
    for line in lines:
        line = line.strip()
        if line.startswith('world '):
            names.append(line[6:].strip())
        if line.startswith('league '):
            head, _, name = line.partition(' name=')
            bits = head.split()
            rid = int(bits[1])
            if rid in leagues:
                raise ValueError(f"fl26world: league {rid} repetida")
            fields = dict(token.split('=', 1) for token in bits[2:])
            leagues[rid] = {k: int(v) for k, v in fields.items() if v.lstrip('-').isdigit()}
            leagues[rid]['name'] = name
    if len(names) != 1 or not names[0]:
        raise ValueError('fl26world: esperado um identificador de mundo')
    return names[0], leagues, lines
