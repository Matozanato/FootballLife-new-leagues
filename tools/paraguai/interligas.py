r"""The Interligas' 36 league selections as national teams that call players up (28/11/2026), as uruguai/selecciones.py does for the OFI's 35.

After the build (tools/conmebol calls post last): the 36 teams of "Interligas Zona A/B" get Team.bin +0x53 bit 7 (type 1) and a line each in fl26sellist.txt
("<team id> <player ids>"), which modules\fl26convhook.lua reads (a type 1 team's squad is empty when the career is made, the hook fills it with the clubs'
own players, one record each, no clone).

Who is called up: the clubs the world has of the selection's department -- the "Pre Copa <department>" leagues' clubs (3-5 each) -- best first, 3 goalkeepers at
the head, at most 40, a player in one selection only. The world has no clubs of the leagues themselves (GUIA-PARAGUAI-FL27.md: no local leagues below the
Interligas), so a department with several leagues, or none, shares/borrows: a selection that falls short of 23 is made up from the best players left of the
other departments' clubs (listed in the log: the numbers are small by design, not a find).
DEPT is the league's department by its name (the towns the leagues are named for); the ones marked ? are a best guess and use the shared pool only.
"""
import os, re, struct

DEPT = {
    "concepcionera": "concepcion", "socialculturalyliberac": "sanpedro", "generalaquino": "sanpedro", "atyrena": "cordillera",
    "independencia": "guaira", "campo9": "caaguazu", "sanjosiana": "caaguazu", "ignaciana": "misiones", "regionalparaguari": "paraguari",
    "santarritena": "altoparana", "paranaense": "altoparana", "ypane": "central", "alberdena": "neembucu", "yasycany": "canindeyu",
    "nuevaesperanza": "canindeyu", "lomaplatense": "boqueron",
    "arroyense": "cordillera", "caacupena": "cordillera", "mauriciojosetroche": "guaira",
    "caaguazu": "caaguazu", "nuevaalborada": "itapua", "santamariadefe": "misiones", "acahaiense": "paraguari", "minguera": "altoparana",
    "itena": "central", "limpena": "central", "amambay": "amambay", "curuguatena": "canindeyu", "villahayense": "presidentehayes",
    "sastrena": "altoparaguay",
    # ?: sosena, domingorobledo, itacuena, guajayvi, buenavistena, agricola
}


def _norm(x):
    import unicodedata
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", x or "").encode("ascii", "ignore").decode().lower())


def _key(club):
    k = _norm(re.sub(r"^Liga\s+(de\s+(la\s+)?|del\s+)?", "", club or "", flags=re.I))
    return k


def clubes(pl):
    """29/11/2026: {selection team id: [club team ids]} -- the clubs each Interligas selection calls up from, as post() picks its list: the league's own
    club (Clubes de las Ligas A/B), its 4 local clubs (Clubes locales NN) and its department's Pre Copa clubs. fl26convhook.lua 0.4.2 reads it
    (fl26selclubs.txt): a list player sold out of these clubs leaves the selection, and the vacancies are filled from these clubs"""
    lg = {L["name"]: L for L in pl["leagues"]}
    sel, dept_clubs = {}, {}
    for L in pl["leagues"]:
        if L["name"].startswith("Interligas"):
            for cn, t in zip(L.get("club_names") or [], L.get("teams") or []):
                sel[t] = cn
        elif L["name"].startswith("Pre Copa "):
            dept_clubs.setdefault(_norm(L["name"][9:]), []).extend(L.get("teams") or [])
    out = {}
    for zn, cn, base in (("Interligas Zona A", "Clubes de las Ligas A", 0), ("Interligas Zona B", "Clubes de las Ligas B", 6)):
        za, ca = lg.get(zn) or {}, lg.get(cn) or {}
        for i, (t, c) in enumerate(zip(za.get("teams") or [], ca.get("teams") or [])):
            loc = lg.get("Clubes locales %02d" % (base + i // 3 + 1)) or {}
            cs = [c] + ((loc.get("teams") or [])[(i % 3) * 4:(i % 3) * 4 + 4])
            d = DEPT.get(_key(sel.get(t, "")))
            cs += [x for x in dept_clubs.get(d, []) if x not in cs] if d else []
            out[t] = cs
    return out


def write_clubes(root, sc, log=print):
    """merges {selection: [clubs]} into root/fl26selclubs.txt ("<team id> <club team ids>"), keeping the other countries' lines"""
    path = os.path.join(root, "fl26selclubs.txt")
    keep = []
    if os.path.isfile(path):
        keep = [l for l in open(path, encoding="utf-8").read().splitlines() if l.split()[:1] and int(l.split()[0]) not in sc]
    keep += ["%d %s" % (t, " ".join(str(c) for c in cs)) for t, cs in sorted(sc.items())]
    open(path, "w", encoding="utf-8").write(chr(10).join(keep) + chr(10))
    log("fl26selclubs.txt: %d selections' clubs written (%d lines in all)" % (len(sc), len(keep)))


def post(pl, root, log=print):
    from uruguai import selecciones as US
    import pesdb, playeredit as PE
    db = os.path.join(root, "common", "etc", "pesdb")
    sel, dept_clubs = {}, {}
    for L in pl["leagues"]:
        if L["name"].startswith("Interligas"):
            for cn, t in zip(L.get("club_names") or [], L.get("teams") or []):
                sel[t] = cn
        elif L["name"].startswith("Pre Copa "):
            dept_clubs.setdefault(_norm(L["name"][9:]), []).extend(L.get("teams") or [])
    if len(sel) != 36:
        log("paraguai: Interligas selections found %d of 36: the type 1 and the lists are not written" % len(sel))
        return
    tf = os.path.join(db, "Team.bin")
    tm = bytearray(pesdb.wesys_unpack(open(tf, "rb").read()))
    for i in range(len(tm) // 1532):
        if struct.unpack_from("<I", tm, i * 1532 + 8)[0] in sel:
            tm[i * 1532 + 0x53] |= 0x80
    open(tf, "wb").write(pesdb.wesys_pack(bytes(tm)))
    pa = pesdb.wesys_unpack(open(os.path.join(db, "PlayerAssignment.bin"), "rb").read())
    pb = pesdb.wesys_unpack(open(os.path.join(db, "Player.bin"), "rb").read())
    PR = 312
    pidx = {int.from_bytes(pb[i * PR + 8:i * PR + 12], "little"): i for i in range(len(pb) // PR)}
    by_team = {}
    for i in range(len(pa) // 16):
        _, p, t, _ = struct.unpack_from("<IIII", pa, i * 16)
        by_team.setdefault(t, []).append(p)

    def players(tids):
        out = []
        for ct in tids:
            for p in by_team.get(ct, []):
                if p in pidx:
                    rec = bytes(pb[pidx[p] * PR:pidx[p] * PR + PR])
                    pos = PE.getf(rec, "Registered Position")
                    out.append((US._rating(rec, pos), pos, p))
        out.sort(key=lambda x: (-x[0], x[2]))
        return out

    pool = {d: players(ts) for d, ts in dept_clubs.items()}
    # the league's own club (Clubes de las Ligas A/B, same order): its players are the selection's first (they are the league's best, and they stay
    # with the club when it goes up: the selection and the club share them, one record each)
    slot = {}
    for zn, cn in (("Interligas Zona A", "Clubes de las Ligas A"), ("Interligas Zona B", "Clubes de las Ligas B")):
        za = next((L for L in pl["leagues"] if L["name"] == zn), None); ca = next((L for L in pl["leagues"] if L["name"] == cn), None)
        if za and ca:
            slot.update(dict(zip(za.get("teams") or [], ca.get("teams") or [])))
    # 28/11/2026: and the league's 4 local clubs ("Clubes locales 01..12", 3 leagues of 4 clubs each, in the order of the lists A then B): the selection
    # calls up from these 5 clubs first (the league's own); the department's clubs only complete it
    locs, nloc = {}, 0
    for zn in ("Interligas Zona A", "Interligas Zona B"):
        za = next((L for L in pl["leagues"] if L["name"] == zn), None)
        for i, t in enumerate((za or {}).get("teams") or []):
            lg = next((L for L in pl["leagues"] if L["name"] == "Clubes locales %02d" % ((0 if zn.endswith("A") else 6) + i // 3 + 1)), None)
            ts = ((lg or {}).get("teams") or [])[(i % 3) * 4:(i % 3) * 4 + 4]
            if ts:
                locs[t] = ts; nloc += 1
    taken, lines, borrowed = set(), [], []
    order = sorted(sel.items())
    # a department's own clubs first, one selection after the other; the shortfall from what is left of every department
    picks = {}
    for t, cn in order:
        d = DEPT.get(_key(cn))
        cands = players(([slot[t]] if t in slot else []) + locs.get(t, []))
        cands += [c for c in pool.get(d, []) if c[2] not in taken and c not in cands] if d else []
        gk = [c for c in cands if c[1] == 0][:3]
        pick = gk + [c for c in cands if c not in gk][:40 - len(gk)]
        taken.update(c[2] for c in pick)
        picks[t] = pick
    rest = sorted((c for ps in pool.values() for c in ps if c[2] not in taken), key=lambda x: (-x[0], x[2]))
    for t, cn in order:
        pick = picks[t]
        if len(pick) < 23:
            need = 26 - len(pick)
            if sum(1 for c in pick if c[1] == 0) < 2:
                g = [c for c in rest if c[1] == 0][:2]
                pick += g
                rest = [c for c in rest if c not in g]
                need = 26 - len(pick)
            add, rest = rest[:need], rest[need:]
            pick += add
            borrowed.append((cn, len(pick) - len(add), len(add)))
        taken.update(c[2] for c in pick)
        lines.append((t, [c[2] for c in pick]))
    path = os.path.join(root, "fl26sellist.txt")
    keep = []
    if os.path.isfile(path):
        keep = [l for l in open(path, encoding="utf-8").read().splitlines() if l.split()[:1] and int(l.split()[0]) not in sel]
    keep += ["%d %s" % (t, " ".join(str(p) for p in ids)) for t, ids in lines]
    open(path, "w", encoding="utf-8").write(chr(10).join(keep) + chr(10))
    write_clubes(root, clubes(pl), log)
    log("paraguai: 36 Interligas selections as type 1; call-up lists written (%d with their league's own clubs / department's, %d made up from other departments; "
        "%d selections with 4 local clubs; %d to %d players each, %d in all)"
        % (36 - len(borrowed), len(borrowed), nloc, min(len(i) for _, i in lines), max(len(i) for _, i in lines), sum(len(i) for _, i in lines)))
    for t, ids in lines:
        log("paraguai: selection %d: %d called up (from %d own clubs%s)" % (t, len(ids), 1 + len(locs.get(t, [])), "" if t in locs else ", NO local clubs"))
    return lines
