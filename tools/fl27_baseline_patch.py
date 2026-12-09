# -*- coding: utf-8 -*-
import sys, re, collections, shutil, time

sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
from pathlib import Path

BASE = Path(r"D:\FL27-backups\menus-fix-20261209-125618\fl26world.txt")
W = Path(
    r"D:\SP Football Life 2027 - copia (2)\SiderAddons\livecpk\_FL26Fusion\fl26world.txt"
)
M = Path(r"D:\SP Football Life 2027 - copia (2)\SiderAddons\modules\fl26world.txt")
stamp = time.strftime("%Y%m%d-%H%M%S")
bak = Path(r"D:\FL27-backups\pre-baseline-restore-" + stamp)
bak.mkdir(parents=True, exist_ok=True)
shutil.copy2(W, bak / "livecpk-fl26world.txt")
if M.exists():
    shutil.copy2(M, bak / "modules-fl26world.txt")
text = BASE.read_text(encoding="utf-8-sig")
nl = "\r\n" if "\r\n" in text else "\n"
lines = text.splitlines()


def pairs(s):
    return dict((int(a), int(b)) for a, b in re.findall(r"(\d+):(\d+)", s))


ci = next(i for i, L in enumerate(lines) if L.startswith("confgroups "))
cg = lines[ci]
slots = pairs(re.search(r"\bslots=(\S*)", cg).group(1))
countries = (
    pairs(re.search(r"\bcountries=(\S*)", cg).group(1))
    if re.search(r"\bcountries=(\S*)", cg)
    else {}
)
cni = next(i for i, L in enumerate(lines) if L.startswith("confnames "))
cnames = collections.OrderedDict(
    (int(c), v.strip())
    for c, v in re.findall(r"(\d+):([^|]+)", lines[cni].split(" ", 1)[1])
)
leagues = []
for x in lines:
    if x.startswith("league "):
        d = {
            "id": int(x.split()[1]),
            "name": x.split(" name=", 1)[1] if " name=" in x else "?",
        }
        for k, v in re.findall(r"\b(\w+)=(-?\d+)", x.split(" name=", 1)[0]):
            d[k] = int(v)
        leagues.append(d)
SUBRE = re.compile(r"Sub-?\d+|U-?\d\d")
# Fix A: subs de 1 equipo fuera del grupo 0
moved = 0
for d in leagues:
    if d.get("clubs") == 1 and slots.get(d["slot"]) == 0 and SUBRE.search(d["name"]):
        slots[d["slot"]] = 10
        moved += 1
print("subs grupo0->10:", moved)
# Fix B: Sub continentes 307-315 + slotname por pais (slots compartidos se quedan)
cont_id = {2: 307, 3: 310, 4: 308, 5: 309, 6: 314, 7: 315}
cont_es = {2: "UEFA", 3: "AFC", 4: "CONMEBOL", 5: "CAF", 6: "CONCACAF", 7: "OFC"}
for c, cid in cont_id.items():
    cnames[cid] = "%s/%s" % (cont_es[c], cont_es[c])
country_conf = {}
for d in leagues:
    if d.get("conf") in cont_id:
        country_conf.setdefault(d.get("country"), d["conf"])
byslot = collections.defaultdict(list)
for d in leagues:
    if slots.get(d["slot"]) == 10:
        byslot[d["slot"]].append(d)


def is_caps(s):
    ls = [c for c in s if c.isalpha()]
    return len(ls) > 3 and all(c.isupper() for c in ls)


def title(s):
    small = {"and", "of", "the", "de", "del", "y", "la"}
    out = []
    for k, w in enumerate(s.lower().split(" ")):
        out.append(w if k and w in small else w[:1].upper() + w[1:])
    return " ".join(out)


existing_sn = {
    int(m.group(1)) for m in (re.match(r"slotname (\d+) ", x) for x in lines) if m
}
new_sn = []
for s, ds in byslot.items():
    ds.sort(key=lambda d: d.get("cid", 0))
    conf = country_conf.get(ds[0].get("country"))
    if conf not in cont_id:
        conf = next((d.get("conf") for d in ds if d.get("conf") in cont_id), None)
    if conf is None:
        raise SystemExit("sin confederacion: %s" % ds[0]["name"])
    countries[s] = cont_id[conf]
    base = re.sub(r"\s+Sub-?\d+\s*$", "", ds[0]["name"]).strip()
    if is_caps(base):
        base = title(base)
    if s not in existing_sn:
        new_sn.append((s, base))
print("slots Sub:", len(byslot), "| slotnames nuevos:", len(new_sn))


def setp(line, key, d):
    m = re.search(r"\b%s=(\S*)" % key, line)
    v = ",".join("%d:%d" % p for p in sorted(d.items()))
    return (
        line[: m.start(1)] + v + line[m.end(1) :] if m else line + " %s=%s" % (key, v)
    )


cg = setp(cg, "slots", slots)
cg = setp(cg, "countries", countries)
lines[ci] = cg
lines[cni] = "confnames " + "|".join("%d:%s" % kv for kv in cnames.items())
had_nl = text.endswith("\n") or text.endswith("\r")
out = nl.join(lines + ["slotname %d %s" % kv for kv in sorted(new_sn)]) + (
    nl if had_nl else ""
)
W.write_text(out, encoding="utf-8")
if M.exists():
    M.write_text(out, encoding="utf-8")
# auditoria
g = collections.Counter(slots.get(d["slot"], -1) for d in leagues)
ones = collections.Counter(
    slots.get(d["slot"], -1) for d in leagues if d.get("clubs") == 1
)
print("grupos:", dict(sorted(g.items())))
print("1-club por grupo:", dict(sorted(ones.items())))
print("emblems en linea:", "emblems=" in cg)
print("backup previo:", bak)
