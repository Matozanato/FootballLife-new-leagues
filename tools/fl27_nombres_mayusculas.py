# -*- coding: utf-8 -*-
"""Nombres con mayuscula inicial en paises, selecciones, clubes y menus; las siglas se conservan.

    python tools/fl27_nombres_mayusculas.py --addons <SiderAddons> [--lista <txt>] [--apply]

Ningun campo crece mas alla de su sitio en la tabla: fl27_case_names.py escribia fuera y cerraba el juego.
Copia de seguridad en D:\\FL27-backups\\nombres-mayusculas-<fecha>.
"""

import argparse
import re
import shutil
import struct
import sys
import time
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pesdb

C_REC, T_REC, SIZE = 1420, 1532, 70
C_LOW = [0x4E + SIZE * i for i in range(9)]
C_HIGH = [0x2CE + SIZE * i for i in range(9)]
C_ES, C_EN, C_PT, C_CODE, C_TAIL = 0x94, 0x120, 0x238, 0x2C4, 0x544
T_ID, T_ES, T_EN, T_ABBR, T_RU, T_COPY = 0x08, 0x9E, 0x170, 0x372, 0x4DA, 0x4FE
T_NAMES = [T_ES + SIZE * i for i in range(9)]
T_ALL = sorted(set(T_NAMES + [0x314, 0x32C, 0x35A, 0x37C, 0x3A0, 0x3C2, 0x3E6, 0x408, 0x42C, 0x44E, 0x472,
                              0x494, 0x4B8, 0x4DA, 0x4FE, 0x520, 0x544, 0x566, 0x58A, 0x5B6]))

SIGLAS = set("UEFA FIFA CONMEBOL CONCACAF CONIFA WUFA ASEAN SNBM ΗΠΑ НБА".split())
CORTAS = set("""DEL SUR SUD SUL SAN SAO SÃO ΣΑΟ САН SRI SRİ ΣΡΙ ШРИ REP RÉP DEM DÉM ΔΗΜ NEW NUI NYA ΝΕΑ ALL TWO LOS LAS LA EL
 ΕΛ ST СТ DE DU DO DOS DA DAS DES UND AND OCH THE ET EN VE ΚΑΙ ΤΗΣ ΤΟΥ ΣΑΝ ÇİN ÇAD ЧАД OMÃ NAM EST CAP KAP КОТ FAS WIT RUM
 ÇEK BAS IS И""".split())
MENORES = set("""de del y e do da dos das du des of the and und och et ve en di och και της του и""".split())
CLUBES = """SETIA SELLYE PÉCSVÁRADI SPARTACUS SZAJKI LÁNYCSÓK TATRAN SALTO EXCEL IRIS KOSSA NEOM PERSIB TÜMOSAN ASPIS
 APSNY""".split()
ESPANOL = {"CHINESE TAIPEI": "China Taipéi", "SOUTH SUDAN": "Sudán del Sur"}
PALABRA = re.compile(r"[^\W\d_]+")


def capital(word):
    low = word.replace("İ", "i").lower()
    return low[:1].upper() + low[1:]


def normalizar(text):
    """El nombre de un pais o seleccion, con mayuscula inicial y las particulas en minuscula."""
    if text in ESPANOL:
        return ESPANOL[text]

    def fix(m):
        w, i = m.group(), m.start()
        if w in SIGLAS:
            return w
        if w.isupper() and (len(w) > 3 or w in CORTAS) or w == "SUB":
            w = capital(w)
        inside = i > 0 and text[i - 1] == " " and text[m.end():m.end() + 1] in (" ", "'", "’")
        if inside and w.lower() in MENORES:
            return w.lower()
        if w == "D" and text[m.end():m.end() + 1] in ("'", "’"):
            return "d" if i else w
        if w == "S" and i > 1 and text[i - 1] in "'’":
            return "s"
        if i > 2 and text[i - 2:i] in ("d'", "D'", "d’", "D’"):
            return w[:1].upper() + w[1:]
        return w
    return PALABRA.sub(fix, text).replace("NO-FIFA", "No-FIFA")


def club(text):
    """Solo palabras conocidas: en un club, casi toda mayuscula sostenida es una sigla."""
    text = re.sub(r"\b(%s)\b" % "|".join(CLUBES), lambda m: capital(m.group()), text)
    text = re.sub(r"\bIPARK\b", "IPark", text)
    return re.sub(r"^VV GOES\b", "VV Goes", text)


def leer(buf, off, size=SIZE):
    return bytes(buf[off:off + size]).split(b"\0")[0].decode("utf-8", "replace")


def poner(buf, off, text, size=SIZE):
    data = text.encode("utf-8")
    while len(data) >= size:
        text = text[:-1]
        data = text.encode("utf-8")
    buf[off:off + size] = data + bytes(size - len(data))


def en_su_sitio(buf, off, new):
    """Cambia una cadena sin pasar de sus bytes ni del hueco vacio que la sigue. Falso si no cabe."""
    end = buf.index(b"\0", off)
    data = new.encode("utf-8")
    if len(data) > end - off and any(buf[end:off + len(data) + 1]):
        return False
    buf[off:off + max(end - off, len(data))] = data + bytes(max(0, end - off - len(data)))
    return True


def codigo(name):
    plain = unicodedata.normalize("NFD", name).encode("ascii", "ignore").decode()
    return (re.sub(r"[^A-Za-z]", "", plain).upper() + "XXX")[:3]


def paises(buf):
    out = []
    for row, o in enumerate(range(0, len(buf), C_REC)):
        old = bytes(buf[o:o + C_REC])
        es, en = normalizar(leer(buf, o + C_ES)), normalizar(leer(buf, o + C_EN))
        creado = row >= 214 or (row and leer(buf, o + C_LOW[0]) == leer(buf, C_LOW[0]))
        if creado and es:
            for f in C_LOW[1:]:
                poner(buf, o + f, normalizar(leer(buf, o + f)) or es)
            poner(buf, o + C_LOW[0], es)
            if len(leer(buf, o + C_CODE, 80)) > 3 or not buf[o + C_CODE]:
                poner(buf, o + C_CODE, codigo(es), 10)
            for f in C_HIGH:
                poner(buf, o + f, en or es if f == C_HIGH[-1] else es)
            buf[o + C_TAIL:o + C_REC] = bytes(C_REC - C_TAIL)
        elif not creado:
            for f in C_LOW + C_HIGH:
                s = leer(buf, o + f)
                if normalizar(s) != s:
                    poner(buf, o + f, normalizar(s))
            if not buf[o + C_HIGH[0]]:
                poner(buf, o + C_HIGH[0], leer(buf, o + C_PT))
        for f in C_LOW + C_HIGH:
            a, b = leer(old, f), leer(buf, o + f)
            if a != b:
                out.append(("pais %d +%03x" % (row, f), a, b))
    return out


def equipos(buf):
    out = []
    for o in range(0, len(buf), T_REC):
        tid = struct.unpack_from("<I", buf, o + T_ID)[0]
        copia = leer(buf, o + T_COPY)
        creada = len(copia) > 3 and copia.upper() == copia and copia.lower() != copia
        fix = normalizar if creada or buf[o + T_RU] else club
        abbr = bytes(buf[o + T_ABBR:o + T_ABBR + 10])
        for f in T_ALL:
            if f > 0 and buf[o + f - 1] and f not in T_NAMES:
                continue
            end = buf.index(b"\0", o + f)
            s = bytes(buf[o + f:end]).decode("utf-8", "replace")
            new = fix(s)
            if new != s and "\ufffd" not in s:
                if not en_su_sitio(buf, o + f, new):
                    print("no cabe:", tid, hex(f), s)
                    continue
                out.append(("equipo %d +%03x" % (tid, f), s, new))
        assert bytes(buf[o + T_ABBR:o + T_ABBR + 10]) == abbr, tid
    return out


def textos(text):
    """Menus y ligas: los clubes conocidos y SUB-15."""
    out = []

    def line(l):
        fix = normalizar if re.search(r"\bSUB-\d", l) else club
        new = l if l.startswith("#") else fix(l).replace("NO-FIFA", "No-FIFA")
        if new != l:
            out.append(("texto", l[-90:], new[-90:]))
        return new
    return re.sub(r"[^\r\n]+", lambda m: line(m.group()), text), out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--addons", required=True)
    ap.add_argument("--lista")
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    addons = Path(a.addons)
    db = addons / "livecpk/_FL26Fusion/common/etc/pesdb"
    nuevos, todo = {}, []
    for name, fix in (("Country.bin", paises), ("Team.bin", equipos)):
        raw = (db / name).read_bytes()
        buf = bytearray(pesdb.wesys_unpack(raw))
        size = len(buf)
        cambios = fix(buf)
        assert len(buf) == size
        print(name, len(cambios), "campos")
        todo += cambios
        if cambios:
            nuevos[db / name] = pesdb.wesys_pack(bytes(buf))
    for p in [addons / "livecpk/_FL26Fusion/fl26world.txt"] + [addons / "modules" / n for n in (
            "fl26world.txt", "fl26cups.txt", "fl26cupfolders.txt", "fl26cupnations.txt", "fl26cupconf.txt",
            "fl27icteams.txt", "fl27acleteams.txt")]:
        if p.exists():
            text, cambios = textos(p.read_bytes().decode("utf-8"))
            print(p.name, len(cambios), "lineas")
            todo += cambios
            if cambios:
                nuevos[p] = text.encode("utf-8")
    if a.lista:
        Path(a.lista).write_text("\n".join("\t".join(x) for x in todo) + "\n", encoding="utf-8")
    if a.apply and nuevos:
        bak = Path("D:/FL27-backups/nombres-mayusculas-" + time.strftime("%Y%m%d-%H%M%S"))
        for p in nuevos:
            q = bak / p.relative_to(addons)
            q.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, q)
        for p, data in nuevos.items():
            p.write_bytes(data)
        print("hecho, copia en", bak)


if __name__ == "__main__":
    main()
