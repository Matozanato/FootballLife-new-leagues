"""02/12/2026 (the user's prints): the items of a competition's popup in the order they are played.

fl26swiss.dll puts a popup's own items as the group stages first, then the world file's lines (the halves last, the Apertura after
the finals).  This step, run on the finished world file, writes `sline fl26_swiss_lporder <host> <key...>` for every host:
the halves first, then the phase leagues, the group stages, the knockouts (a super cup first: it opens the year), and an explicit
order where a season interleaves them (Apertura -> its playoffs -> Clausura -> ...).  Keys as lpname's: 0xBE00+gid a group stage,
0xBF00+half a half, 0x8000|reg a phase league, reg a knockout."""
import os, re, struct, collections
import pesdb, mkleague as M

RANK = {"H": 0, "P": 1, "G": 2, "K": 3}
# host name -> the items' labels in order (a regex each, matched on the item's label); what is not matched goes after, in RANK order
EXPLICIT = {
    "Torneo BetPlay": ["^Apertura", "Quadrangulares I$", "Final do 1o", "^Finaliza", "Quadrangulares II", "Final do 2o", "Final anual", "Repechaje"],
    "Liga FUTVE": ["^Apertura$", "Cuadrangulares Apertura", "Final do Apertura", "^Clausura$", "Cuadrangulares Clausura", "Final do Clausura", "Gran Final"],
    "Primera División": ["^Apertura", "Intermedio Serie A", "Intermedio Serie B", "Intermedio - Final", "^Clausura", "Defini", "Desempate"],
    "Liga Profesional de Fútbol": ["^Apertura$", "Apertura - Playoffs", "^Clausura$", "Clausura - Playoffs", "desempate", "Trofeo de Campeones", "Clássicos"],
    "Primera Divisional C": ["Torneo Inicial", "^Final$", "Defini"],
    "Liga Esperancina": ["^Apertura - Zona A", "^Apertura - Zona B", "^Apertura - Fase final", "^Clausura - Zona A", "^Clausura - Zona B", "^Clausura - Fase final"],
    "Liga Regional del Sud": ["Supercopa", "^Apertura", "^Clausura"],
    "Liga Departamental San Martín": ["Supercopa", "^Apertura", "^Clausura"],
}


def _names(root):
    regs = pesdb.wesys_unpack(open(os.path.join(root, "common", "etc", "pesdb", "CompetitionRegulation.bin"), "rb").read())
    out = {}
    for i in range(len(regs) // M.REG):
        r = regs[i * M.REG:(i + 1) * M.REG]
        out[struct.unpack_from("<H", r, M.R_ID)[0]] = r[M.R_NAME:M.R_NAME + 48].split(bytes(1))[0].decode("utf-8", "ignore")
    return out


def apply(root, log=print):
    path = os.path.join(root, "fl26world.txt")
    lines = [l for l in open(path, encoding="utf-8").read().splitlines() if not l.startswith("sline fl26_swiss_lporder ")]
    name = _names(root)
    lpn, items = {}, collections.defaultdict(list)
    for l in lines:   # the names first: an lpname line comes after its lphase
        t = l.split()
        if len(t) > 2 and t[0] == "lpname":
            lpn[int(t[1])] = " ".join(t[2:])
    for l in lines:
        t = l.split()
        if not t:
            continue
        if t[0] == "lphase" and len(t) >= 4 and t[3] in ("1", "2", "4"):
            x, ty = int(t[2]), int(t[3])
            k = 0xBF00 + x if ty == 4 else (0x8000 | x) if ty == 2 else x
            lab = lpn.get(k, name.get(x, "") if ty != 4 else "")
            if ty != 4 and lab.startswith(name.get(int(t[1]), "\0") + " - "):
                lab = lab[len(name[int(t[1])]) + 3:]
            items[int(t[1])].append(({4: "H", 2: "P", 1: "K"}[ty], k, lab))
        elif l.startswith("sline fl26_swiss_gstage ") and len(t) > 3:
            g = int(t[2])
            items[int(t[3])].append(("G", 0xBE00 + g, lpn.get(0xBE00 + g, "")))
    new = []
    for h, it in items.items():
        if len(it) < 2:
            continue
        hn = name.get(h, "")
        ex = EXPLICIT.get(hn)

        def rank(a, i):
            if ex:
                for j, rx in enumerate(ex):
                    if re.search(rx, a[2]):
                        return (0, j, i)
            if a[0] == "K" and re.match("Supercopa", a[2]):
                return (1, -1, i)
            return (1, RANK[a[0]], i)
        srt = [a for i, a in sorted(enumerate(it), key=lambda p: rank(p[1], p[0]))]
        if [a[1] for a in srt] != [a[1] for a in it]:
            new.append("sline fl26_swiss_lporder %d %s" % (h, " ".join(str(a[1]) for a in srt)))
    open(path, "w", encoding="utf-8").write("\n".join(lines + new) + "\n")
    log("popup order: %d host(s) reordered (lporder)" % len(new))
    return len(new)
