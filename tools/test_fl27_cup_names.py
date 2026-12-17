"""tools/fl27_cup_names.py: every new name fits (38 letters) and the game's fonts draw it, the
regulation records take it in their 20 slots, the lpname and fl26cups.txt lines take it and nothing
else changes."""
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fl27_cup_names as N
import pesdb

for rid, name in N.NAMES.items():
    assert len(name) <= N.MAXLEN, (rid, name, len(name))
    assert pesdb.game_text(name) == name, (rid, name)
print("nombres OK: %d, todos de %d letras o menos y con letras que el juego dibuja" % (len(N.NAMES), N.MAXLEN))


def record(rid, name):
    r = bytearray(N.REC)
    struct.pack_into("<H", r, 2, rid)
    pesdb.reg_set_name(r, name)
    return bytes(r)


long_name = "Copa Africana de Naciones Sub-17 - Fase de grupos"
raw = record(258, long_name) + record(999, "Otra copa con un nombre largo de verdad, sin tocar") + record(2190, "Supercopa de Taiwán")
plan = N.reg_plan(raw, N.NAMES)
assert [(o, rid) for o, rid, _old, _new in plan] == [(0, 258)], plan
new = N.reg_apply(raw, plan)
assert N.names_of(new[:N.REC]) == [N.NAMES[258]] * 20
assert new[N.REC:] == raw[N.REC:]
assert N.too_long(new, {258, 999, 2190}) == [(999, "Otra copa con un nombre largo de verdad, sin tocar")]
print("registros OK: la 258 con su nombre corto en los 20 idiomas; la 999 y la 2190 (ya corta) intactas")

old = {258: long_name, 303: "Segunda División - Playoff do 3º acesso", 602: "Segunda Profesional Chile Norte - Repechaje"}
world = ("lpname 258 %s\r\nlpname 303 Playoff do 3º acesso\r\nlpname 602 Repechaje\r\nlpname 51312 Octavos de final\r\n"
         "league 258 x\r\n" % long_name)
out, n = N.lines_apply(world, N.NAMES, "lpname", old)
assert n == 2 and out == ("lpname 258 %s\r\nlpname 303 Playoff 3º ascenso\r\nlpname 602 Repechaje\r\n"
                          "lpname 51312 Octavos de final\r\nleague 258 x\r\n" % N.NAMES[258]), out
cups = "cup 4088 258 name=%s\ncup 4074 272 name=Carabao Cup\n" % long_name
out, n = N.lines_apply(cups, N.NAMES, "cup")
assert n == 1 and out == "cup 4088 258 name=%s\ncup 4074 272 name=Carabao Cup\n" % N.NAMES[258], out
assert N.menu_regs(cups) == {258, 272}
print("líneas OK: lpname con el nombre entero o solo la fase nueva, name= en las regs de la lista, fines de línea igual")
print("OK")
