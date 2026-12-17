# -*- coding: utf-8 -*-
"""Reestructura Selecciones Sub: continente -> carpeta Sub-XX (con icono) -> ligas por pais.
Un slot por liga (852), como el estable. Requiere fl26slots250 de 2304 (fl27_add_emblems no toca esto).
Uso: python tools/fl27_sub843.py --world <livecpk world> [--apply]
"""

import sys, re, collections, shutil, time, argparse

sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
from pathlib import Path


def pairs(s):
    return dict((int(a), int(b)) for a, b in re.findall(r"(\d+):(\d+)", s))


ap = argparse.ArgumentParser()
ap.add_argument("--world", required=True)
ap.add_argument("--apply", action="store_true")
a = ap.parse_args()
W = Path(a.world) / "fl26world.txt"
text = W.read_text(encoding="utf-8-sig")
nl = "\r\n" if "\r\n" in text else "\n"
lines = text.splitlines()
ci = next(i for i, L in enumerate(lines) if L.startswith("confgroups "))
cg = lines[ci]
slots = pairs(re.search(r"\bslots=(\S*)", cg).group(1))
countries = (
    pairs(re.search(r"\bcountries=(\S*)", cg).group(1))
    if re.search(r"\bcountries=(\S*)", cg)
    else {}
)
leagues = []
for i, x in enumerate(lines):
    if x.startswith("league "):
        d = {
            "id": int(x.split()[1]),
            "name": x.split(" name=", 1)[1] if " name=" in x else "?",
            "i": i,
        }
        for k, v in re.findall(r"\b(\w+)=(-?\d+)", x.split(" name=", 1)[0]):
            d[k] = int(v)
        leagues.append(d)
cont_id = {2: 307, 3: 310, 4: 308, 5: 309, 6: 314, 7: 315}
CATS = [("Sub-15", 9912), ("Sub-17", 9913), ("Sub-20", 9914), ("Sub-23", 9915)]


def catof(name):
    m = re.search(r"Sub-?\s*(15|17|20|23)\b", name)
    return (
        ("Sub-" + m.group(1), 9912 + ["15", "17", "20", "23"].index(m.group(1)))
        if m
        else None
    )


sub = [d for d in leagues if slots.get(d["slot"]) == 10]
print("ligas Sub:", len(sub), "slots distintos:", len({d["slot"] for d in sub}))
country_conf = {}
for d in leagues:
    if d.get("conf") in cont_id:
        country_conf.setdefault(d.get("country"), d["conf"])
for d in sub:
    if d.get("conf") in cont_id:
        country_conf.setdefault(d.get("country"), d["conf"])
used = {d["slot"] for d in leagues}
pool = [s for s in range(362, 2304) if s not in used]
need = sum(1 for d in sub) - len({d["slot"] for d in sub})
print("slots nuevos necesarios:", need, "libres:", len(pool))
if need > len(pool):
    raise SystemExit("no hay slots libres suficientes")
# un slot por liga: la primera (por cid) conserva el slot del pais
byslot = collections.defaultdict(list)
for d in sub:
    byslot[d["slot"]].append(d)
for s, ds in byslot.items():
    if len(ds) <= 1:
        continue
    ds.sort(key=lambda d: d.get("cid", 0))
    for d in ds[1:]:
        ns = pool.pop(0)
        d["slot"] = ns
        slots[ns] = 10
print("slots asignados, max:", max(slots))
# continentes por slot
slot_league = {d["slot"]: d for d in sub}
# tras reasignar, reconstruir mapa slot->liga sub
sub_now = [d for d in leagues if slots.get(d["slot"]) == 10]
for d in sub_now:
    conf = country_conf.get(d.get("country"))
    if conf not in cont_id:
        conf = d.get("conf") if d.get("conf") in cont_id else None
    if conf is None:
        raise SystemExit("sin confederacion: %s" % d["name"])
    countries[d["slot"]] = cont_id[conf]
    d["_cont"] = conf
# carpetas por continente x categoria (ids libres)
cs_i = next((i for i, L in enumerate(lines) if L.startswith("confsub ")), None)
cns_i = next((i for i, L in enumerate(lines) if L.startswith("confsubnames ")), None)
folders = {}
fname = {}
su = set()
if cs_i is not None:
    su = {int(m.group(1)) for m in re.finditer(r"(\d+):(\d+)", lines[cs_i])}
if cns_i is not None:
    for part in lines[cns_i][len("confsubnames ") :].split("|"):
        b = part.split(":", 3)
        if len(b) >= 4 and b[0].isdigit():
            su.add(int(b[0]))
            fname[int(b[0])] = (int(b[1]), int(b[2]), b[3])


def free_id():
    x = 1
    while x in su:
        x += 1
    su.add(x)
    return x


folder_of = {}
for conf in sorted(cont_id):
    for cat, cemb in CATS:
        f = free_id()
        folder_of[(conf, cat)] = f
        folders[f] = (0, cemb, cat)
print("carpetas creadas:", len(folders))
# asignaciones confsub para slots sub (conserva las demas)
member = {}
if cs_i is not None:
    for s, f in pairs(re.search(r"\bslots=(\S*)", lines[cs_i]).group(1)).items():
        member[s] = f
subslots = {d["slot"] for d in sub_now}
for s in list(member):
    if s in subslots:
        del member[s]
# Regionales e historicas: fuera la carpeta Regionales Europa de todas las entradas
reg_folder = next(
    (fid for fid, (par, cid, nm) in fname.items() if nm == "Regionales Europa"), None
)
if reg_folder is not None:
    g9slots = {d["slot"] for d in leagues if slots.get(d["slot"]) == 9}
    for s in list(member):
        if s in g9slots or member[s] == reg_folder:
            del member[s]
    fname = {
        fid: [0 if par == reg_folder else par, cid, nm]
        for fid, (par, cid, nm) in fname.items()
        if fid != reg_folder
    }
    print(
        "carpeta Regionales Europa eliminada:",
        reg_folder,
        "slots grupo 9:",
        len(g9slots),
    )
badcat = 0
for d in sub_now:
    c = catof(d["name"])
    if not c:
        badcat += 1
        continue
    member[d["slot"]] = folder_of[(d["_cont"], c[0])]
print("sin categoria reconocible:", badcat)
# quitar slotname de slots sub
kept = []
removed = 0
for x in lines:
    m = re.match(r"slotname (\d+) ", x)
    if m and int(m.group(1)) in subslots:
        removed += 1
        continue
    kept.append(x)
lines = kept
print("slotname sub eliminados:", removed)
# reescribir lineas
ci = next(i for i, L in enumerate(lines) if L.startswith("confgroups "))


def setp(line, key, d):
    m = re.search(r"\b%s=(\S*)" % key, line)
    v = ",".join("%d:%d" % p for p in sorted(d.items()))
    return (
        line[: m.start(1)] + v + line[m.end(1) :] if m else line + " %s=%s" % (key, v)
    )


cg = setp(lines[ci], "slots", slots)
cg = setp(cg, "countries", countries)
lines[ci] = cg
# escribir slot= en ligas
for d in sub_now:
    i = d["i"]
    # i puede haber cambiado tras quitar slotnames posteriores? slotname van al final; las ligas estan antes: seguro si slotname estaban tras ellas. Recalcular por seguridad:
    pass
# recalcular indices de ligas sub por orden de aparicion
idxs = [
    i
    for i, L in enumerate(lines)
    if L.startswith("league ")
    and slots.get(int(re.search(r"\bslot=(\d+)", L).group(1))) == 10
]
# mapear por id de liga (primer token) -> nuevo slot
newslot = {}
for d in sub_now:
    newslot[d["id"]] = d["slot"]
for i in idxs:
    L = lines[i]
    lid = int(L.split()[1])
    if lid in newslot:
        lines[i] = re.sub(r"\bslot=\d+", "slot=%d" % newslot[lid], L, count=1)
# confsub / confsubnames
member_s = ",".join("%d:%d" % kv for kv in sorted(member.items()))
allf = dict(fname)
for f, v in folders.items():
    allf[f] = v
newfolders = "|".join(
    "%d:%d:%d:%s" % (f, v[0], v[1], v[2]) for f, v in sorted(allf.items())
)
cs_i = next((i for i, L in enumerate(lines) if L.startswith("confsub ")), None)
cns_i = next((i for i, L in enumerate(lines) if L.startswith("confsubnames ")), None)
if cs_i is not None:
    lines[cs_i] = "confsub slots=" + member_s
    lines[cns_i] = "confsubnames " + newfolders
else:
    lines.append("confsub slots=" + member_s)
    lines.append("confsubnames " + newfolders)
print("confsub asignaciones:", len(member))
g = collections.Counter(slots.get(d["slot"], -1) for d in leagues)
print("grupos:", dict(sorted(g.items())))
if not a.apply:
    print("dry run: nada escrito")
    sys.exit(0)
stamp = time.strftime("%Y%m%d-%H%M%S")
bak = Path(r"D:\FL27-backups\sub-cont-cat-" + stamp)
bak.mkdir(parents=True, exist_ok=True)
shutil.copy2(W, bak / "fl26world.txt")
modw = W.parent.parent.parent / "modules" / "fl26world.txt"
if modw.exists():
    shutil.copy2(modw, bak / "modules-fl26world.txt")
W.write_text(nl.join(lines) + nl, encoding="utf-8")
if modw.exists():
    modw.write_text(nl.join(lines) + nl, encoding="utf-8")
print("escrito; backup:", bak)
