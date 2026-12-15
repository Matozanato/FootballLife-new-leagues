# -*- coding: utf-8 -*-
"""Mayusculas de paises y selecciones: siglas intactas y ningun campo fuera de su sitio.

    python tools/test_nombres_mayusculas.py
"""

import struct

import fl27_nombres_mayusculas as M

CASOS = {
    "AFGHANISTAN": "Afghanistan", "Corea DEL SUR": "Corea del Sur", "SAN Marino": "San Marino",
    "REP. Democ. DE Congo SUB-15": "Rep. Democ. de Congo Sub-15", "CHINESE TAIPEI": "China Taipéi",
    "Costa D'Avorio": "Costa d'Avorio", "Côte D'ivoire": "Côte d'Ivoire", "BAHAMA'S": "Bahama's",
    "NO-FIFA": "No-FIFA", "CONIFA": "CONIFA", "USA": "USA", "Islas Vírgenes DE EUA": "Islas Vírgenes de EUA",
    "San Cristóbal Y Nieves": "San Cristóbal y Nieves", "FİLİSTİN": "Filistin", "ΑΦΓΑΝΙΣΤΑΝ": "Αφγανισταν",
}
for antes, despues in CASOS.items():
    assert M.normalizar(antes) == despues, (antes, M.normalizar(antes))
    assert M.normalizar(despues) == despues, despues
for sigla in ("APOEL Nicosia", "RKVV DEM", "CD FAS Santa Ana", "PAOK U17"):
    assert M.club(sigla) == sigla, sigla
assert M.club("FC TATRAN Prešov") == "FC Tatran Prešov"

team = bytearray(M.T_REC)
struct.pack_into("<I", team, M.T_ID, 82000)
for f in (M.T_EN, 0x35A, M.T_COPY):
    name = "COREA DEL SUR" if f == M.T_COPY else "Corea DEL SUR"
    team[f:f + len(name)] = name.encode()
team[M.T_ABBR:M.T_ABBR + 3] = b"COR"
M.equipos(team)
assert bytes(team[M.T_ABBR:M.T_ABBR + 10]) == b"COR" + bytes(7)
assert M.leer(team, M.T_EN) == M.leer(team, M.T_COPY) == "Corea del Sur"

rows = bytearray(M.C_REC * 316)
for f in M.C_LOW + M.C_HIGH:
    rows[f:f + 11] = b"AFGHANISTAN"
rows[M.C_CODE:M.C_CODE + 3] = b"AFG"
o = 315 * M.C_REC
for f in range(M.C_ES, M.C_REC - 12, M.SIZE):
    rows[o + f:o + f + 16] = b"Irish Travellers"
M.paises(rows)
assert M.leer(rows, M.C_HIGH[-1]) == "Afghanistan" and M.leer(rows, M.C_CODE, 10) == "AFG"
assert M.leer(rows, o + M.C_CODE, 10) == "IRI"
assert all(M.leer(rows, o + f) == "Irish Travellers" for f in M.C_LOW + M.C_HIGH)
assert not M.paises(rows)
print("todo bien")
