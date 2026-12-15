"""Gere uma cópia da fl26swiss.dll 0.4.1b com a distribuição de mandos da UEFA."""
import argparse
import hashlib
from pathlib import Path
import re
import struct

HERE = Path(__file__).resolve().parent
BETA = "a2480e0857177cc184ed5a48a95a9cd5eb63a502efcc388821aa74e500015fc9"
ANTIGA = "9cea47bf873eaf706cc084990774f4e422bc101633f5d41c77b7465fe9e1337c"
NOVA = "88395cc91da30ebb1f818babdc6ffd55bd254a9c34127748a367abe04c456f96"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def tabela():
    texto = (HERE / "fl26swiss_table.h").read_text(encoding="ascii")
    declaracao = texto.split("static const fl26_pair_t FL26_SWISS6[")[1]
    jogos = re.findall(r"\{\s*(\d+),\s*(\d+),\s*(\d+)\}", declaracao)
    return bytes(int(n) for jogo in jogos for n in jogo)


def montar(original, destino):
    dll = original.read_bytes()
    if sha(dll) != BETA:
        raise ValueError("esperada a fl26swiss.dll original do ZIP 0.4.1b")
    if destino.exists():
        raise FileExistsError(destino)
    nova = tabela()
    if len(nova) != 324 or sha(nova) != NOVA:
        raise ValueError("a tabela de 108 partidas diverge da versão validada")
    coff = struct.unpack_from("<I", dll, 0x3c)[0]
    nsecoes = struct.unpack_from("<H", dll, coff + 6)[0]
    tam_opcional = struct.unpack_from("<H", dll, coff + 20)[0]
    primeira = coff + 24 + tam_opcional
    for i in range(nsecoes):
        sec = primeira + 40*i
        if dll[sec:sec+8].rstrip(b"\0") == b".rdata":
            tam, inicio = struct.unpack_from("<II", dll, sec + 16)
            flags = struct.unpack_from("<I", dll, sec + 36)[0]
            if not flags & 0x40000000 or flags & 0xa0000000:
                raise ValueError("seção de dados com atributos inesperados")
            break
    else:
        raise ValueError("seção .rdata ausente")
    # Primeiras duas partidas do calendário da versão de origem.
    prefixo = bytes((0,))
    achados = []
    i = dll.find(prefixo, inicio, inicio+tam)
    while i >= 0:
        if i+324 <= inicio+tam and sha(dll[i:i+324]) == ANTIGA:
            achados.append(i)
        i = dll.find(prefixo, i+1, inicio+tam)
    if len(achados) != 1 or dll.count(dll[achados[0]:achados[0]+324]) != 1:
        raise ValueError("tabela original ausente ou ambígua")
    offset = achados[0]
    anterior = dll[offset:offset+324]
    if any(anterior[i] != nova[i] or set(anterior[i+1:i+3]) != set(nova[i+1:i+3])
           for i in range(0,324,3)):
        raise ValueError("alteração de adversários ou rodadas")
    derivada = dll[:offset] + nova + dll[offset+324:]
    with destino.open("xb") as f:
        f.write(derivada)
    return {"sha256": sha(derivada), "bytes_alterados": sum(a!=b for a,b in zip(anterior,nova)),
            "secao": ".rdata", "partidas": 108}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("original", type=Path)
    p.add_argument("destino", type=Path)
    a = p.parse_args()
    print(montar(a.original, a.destino))
