"""Copa Nacional de Selecciones da OFI (22ª, Absoluta 2026): regulamento oficial D:\FL26Lab\regsel_ofi.txt, GUIA-URUGUAI-FL27.md 3.9.
As 9 séries das confederações são ligas (receita_paraguai.py: "Sel Sur A" ...); esta copa tem tudo o que vem depois, em ida e volta:
  R0 (14 e 18/02)  Sur 1A-2B, 1B-2C, 1C-2A | Este 1o-8o, 2o-7o, 3o-6o, 4o-5o (por mérito) | Litoral semis 1A-2B, 1B-2A | Litoral Norte semis 1o-4o, 2o-3o
  R1 (21 e 25/02)  Sur semis (melhor vencedor v melhor perdedor; 2o v 3o melhor vencedor) | Este semis G1-G4, G2-G3 | finais do Litoral e do Litoral Norte
  R2 (28/02 e 04/03) finais do Sur e do Este
  R3-R5 Fase Nacional (a partir de 07/03, só fins de semana): quartas (campeões x vices de outra confederação, os cruzamentos do regulamento),
        semis e final em ida e volta  [adaptacao: datas da fase nacional, o regulamento só diz "a partir de 7 de março"]
[adaptacao] a prorrogação de 30 minutos só vale nas finais (menos a do Sur): a copa tem um só flag, fica sem prorrogação (pênaltis);
            o mérito do Este (meio ponto a mais por ponto da série de três) e "não repetir série" não existem no motor: ordem pelos pontos."""

import os
import re

SERIES = {"SurA": "Sel Sur A", "SurB": "Sel Sur B", "SurC": "Sel Sur C", "LN": "Sel Litoral Norte", "LiA": "Sel Litoral A", "LiB": "Sel Litoral B",
          "EsA": "Sel Este A", "EsB": "Sel Este B", "EsC": "Sel Este C"}


def T(lg, pos): return ("t", lg, pos)
def Wn(k, cup=None): return ("w", k, cup)
def Ls(k, cup=None): return ("l", k, cup)
def Rk(g, n): return ("r", g, n)


def cups(by):
    """the cup, or [] when the world has no selections' series"""
    if not all(v in by for v in SERIES.values()):
        return []
    s = {k: v for k, v in SERIES.items()}
    ties = []
    # R0: Sur's 3 ties (0-2), Este's 4 (3-6), Litoral's semis (7-8), Litoral Norte's semis (9-10)
    ties += [(0, T(s["SurA"], 1), T(s["SurB"], 2)), (0, T(s["SurB"], 1), T(s["SurC"], 2)), (0, T(s["SurC"], 1), T(s["SurA"], 2))]
    ties += [(0, Rk(0, 1), Rk(0, 8)), (0, Rk(0, 2), Rk(0, 7)), (0, Rk(0, 3), Rk(0, 6)), (0, Rk(0, 4), Rk(0, 5))]
    ties += [(0, T(s["LiA"], 1), T(s["LiB"], 2)), (0, T(s["LiB"], 1), T(s["LiA"], 2))]
    ties += [(0, T(s["LN"], 1), T(s["LN"], 4)), (0, T(s["LN"], 2), T(s["LN"], 3))]
    # R1: Sur's semis (11-12), Este's semis (13-14), Litoral's final (15), Litoral Norte's final (16)
    ties += [(1, Rk(1, 1), Rk(2, 1)), (1, Rk(1, 2), Rk(1, 3))]
    ties += [(1, Wn(3), Wn(6)), (1, Wn(4), Wn(5))]
    ties += [(1, Wn(7), Wn(8)), (1, Wn(9), Wn(10))]
    # R2: Sur's final (17), Este's final (18)
    ties += [(2, Wn(11), Wn(12)), (2, Wn(13), Wn(14))]
    # R3: the quarter-finals of the Fase Nacional (19-22): champion of one confederation v runner-up of another (the regulation's bracket)
    ties += [(3, Wn(16), Ls(18)), (3, Wn(15), Ls(16)), (3, Wn(17), Ls(15)), (3, Wn(18), Ls(17))]
    # R4: the semi-finals (23-24), R5: the final (25)
    ties += [(4, Wn(19), Wn(20)), (4, Wn(21), Wn(22)), (5, Wn(23), Wn(24))]
    este = [T(s["EsA"], p) for p in (1, 2, 3)] + [T(s["EsB"], p) for p in (1, 2, 3)] + [T(s["EsC"], p) for p in (1, 2)]
    groups = [este, [Wn(0), Wn(1), Wn(2)], [Ls(0), Ls(1), Ls(2)]]     # 0: Este's 8 qualified; 1: Sur's 3 winners; 2: Sur's 3 losers (the best one)
    return [dict(code="SEL", name="Copa Nacional de Selecciones", own=True, item="Fase final", host=s["SurB"], et=False, pens=True, tier=5, fill="02-08",
                 flags=0, flags2=0,
                 rounds=[(2, 0, "02-14", "02-18"), (2, 0, "02-21", "02-25"), (2, 0, "02-28", "03-04"), (2, 0, "03-07", "03-14"),
                         (2, 0, "03-21", "03-28"), (2, 0, "04-04", "04-11")],
                 names=["Fase final das confederações", "Semifinais das confederações", "Finais do Sur e do Este", "Quartas de final",
                        "Semifinais", "Final"],
                 ties=ties, rtie=[], groups=groups)]


# ---- after the build: the 35 selections are national teams (Team.bin +0x53 bit 7: type 1) that call up their sector's best 40
def _norm(x):
    import unicodedata
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", x or "").encode("ascii", "ignore").decode().lower())


_OUT = ("Offensive Awareness", "Ball Control", "Low Pass", "Finishing", "Speed", "Stamina", "Defensive Awareness", "Physical Contact")
_GK = ("GK Awareness", "GK Catching", "GK Clearing", "GK Reflexes", "GK Reach")


def _rating(rec, pos):
    """no overall in the player table: the mean of the attributes that matter (goalkeepers: their five), enough to rank a sector's players"""
    import playeredit as PE
    ks = _GK if pos == 0 else _OUT
    return sum(PE.getf(rec, k) for k in ks) / len(ks)


def clubes(by):
    """29/11/2026: {selection team id: [club team ids]} -- the clubs of the sector's OFI leagues each selection calls up from, as post() picks its list
    (fl26selclubs.txt, read by fl26convhook.lua 0.4.2)"""
    sector = {}
    for n, L in by.items():
        m = re.match(r"^OFI (.+?)(?: (Capital|Interior))?(?: [AB])?$", n)
        if m:
            sector.setdefault((_norm(m.group(1)), m.group(2) or "Capital"), []).extend(L.get("teams") or [])
    out = {}
    for nm in SERIES.values():
        L = by.get(nm) or {}
        for cn, t in zip(L.get("club_names") or [], L.get("teams") or []):
            m = re.match(r"^Sel\. (.+) (Capital|Interior)$", cn)
            if m:
                out[t] = list(dict.fromkeys(sector.get((_norm(m.group(1)), m.group(2)), [])))
    return out


def post(by, root, log=print):
    """marks the selections as type 1 in Team.bin and writes root/fl26sellist.txt ("<team id> <player ids>", the best 40 of the clubs of the
    sector's leagues: 3 goalkeepers first); fl26convhook.lua reads that file (modules\fl26sellist.txt, copied with the world file)"""
    import struct
    import pesdb, playeredit as PE
    db = os.path.join(root, "common", "etc", "pesdb")
    sel = {}                                   # team id -> (dep, sector)
    for nm in SERIES.values():
        L = by.get(nm)
        if not L:
            return
        for cn, t in zip(L.get("club_names") or [], L.get("teams") or []):
            m = re.match(r"^Sel\. (.+) (Capital|Interior)$", cn)
            if m:
                sel[t] = (m.group(1), m.group(2))
    if len(sel) != 35:
        log("uruguai: selections found %d of 35: the type 1 and the lists are not written" % len(sel))
        return
    sector = {}                                # (dep, sector) -> [team ids of the clubs of its leagues]
    for n, L in by.items():
        m = re.match(r"^OFI (.+?)(?: (Capital|Interior))?(?: [AB])?$", n)
        if m:
            sector.setdefault((_norm(m.group(1)), m.group(2) or "Capital"), []).extend(L.get("teams") or [])
    tf = os.path.join(db, "Team.bin")
    tm = bytearray(pesdb.wesys_unpack(open(tf, "rb").read()))
    for i in range(len(tm) // 1532):
        if struct.unpack_from("<I", tm, i * 1532 + 8)[0] in sel:
            tm[i * 1532 + 0x53] |= 0x80
    open(tf, "wb").write(pesdb.wesys_pack(bytes(tm)))
    pa = pesdb.wesys_unpack(open(os.path.join(db, "PlayerAssignment.bin"), "rb").read())
    pl = pesdb.wesys_unpack(open(os.path.join(db, "Player.bin"), "rb").read())
    PR = 312
    pidx = {int.from_bytes(pl[i * PR + 8:i * PR + 12], "little"): i for i in range(len(pl) // PR)}
    by_team = {}
    for i in range(len(pa) // 16):
        _, p, t, _ = struct.unpack_from("<IIII", pa, i * 16)
        by_team.setdefault(t, []).append(p)
    out, short = [], []
    for t, (dep, sec) in sorted(sel.items()):
        cands = []
        for ct in sector.get((_norm(dep), sec), []):
            for p in by_team.get(ct, []):
                if p in pidx:
                    rec = bytes(pl[pidx[p] * PR:(pidx[p] + 1) * PR])
                    pos_ = PE.getf(rec, "Registered Position")
                    cands.append((_rating(rec, pos_), pos_, p))
        cands.sort(key=lambda x: (-x[0], x[2]))
        gk = [c for c in cands if c[1] == 0][:3]
        rest = [c for c in cands if c not in gk][:40 - len(gk)]
        pick = gk + rest
        if len(pick) < 23:
            short.append((dep, sec, len(pick)))
        out.append("%d %s" % (t, " ".join(str(c[2]) for c in pick)))
    open(os.path.join(root, "fl26sellist.txt"), "w", encoding="utf-8").write(chr(10).join(out) + chr(10))
    from paraguai import interligas as _pi
    _pi.write_clubes(root, clubes(by), log)
    log("uruguai: 35 selections as type 1; call-up lists written (%d players at most each)%s" %
        (40, "; under 23: %s" % short if short else ""))
