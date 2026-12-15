"""fl27_belgica_2627.py --root <livecpk/_FL26Fusion> [--apply]

Belgian levels 3-5 as in the 2026-27 season (Wikipedia, 2026-27 Belgian Division 1/2/3):
Division 1 VV (16) and FFA (12); Division 2 VV A/B (16) and FFA (18); Division 3 VV A (16),
VV B (17), FFA A/B (16). Clubs already in the world keep their rows. A club the world lacks
takes over a generic club of its province's 1st Provinciale ("Club <province> NNN"): renamed,
new abbreviation and crest. Clubs that left levels 3-5 go to their province's 1st Provinciale;
duplicate rows of a club already listed leave every league. The links follow the page where it
balances: Division 2 sends 2+2+3 down, Division 3 sends 2+2+2+1 up and 3 per group down, and the
provincial leagues send 12 up.
"""
import argparse
import collections
import datetime
import re
import shutil
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fl27_ligas_newlife as L  # noqa: E402
import mkleague as M  # noqa: E402
import pesdb  # noqa: E402

LEAGUES = {
    356: ("Belgian Division 1 VV", 1, 2),
    949: ("Belgian Division 1 FFA", 1, 1),
    1750: ("Belgian Division 2 VV A", 1, 2),
    1751: ("Belgian Division 2 VV B", 1, 2),
    1752: ("Belgian Division 2 FFA", 1, 3),
    1753: ("Belgian Division 3 VV A", 2, 3),
    1754: ("Belgian Division 3 VV B", 2, 3),
    1755: ("Belgian Division 3 FFA A", 2, 3),
    1756: ("Belgian Division 3 FFA B", 1, 3),
}
P1 = {"WVL": 3565, "OVL": 3575, "ANT": 3589, "LIM": 3601, "BRA": 3613, "HAI": 3632,
      "NAM": 3649, "LUX": 3659, "LIE": 3668}
P1_UP = {"WVL": 2, "OVL": 1, "ANT": 2, "LIM": 1, "BRA": 2, "HAI": 1, "NAM": 1, "LUX": 1, "LIE": 1}
GSETS = {
    47: "gset 47 up=356:2,949:1 low=1750:1:356,1751:1:356,1752:1:949",
    48: "gset 48 up=1750:2,1751:2,1752:3 low=1753:2:1750,1754:2:1751,1755:2:1752,1756:1:1752",
    78: "gset 78 up=1753:3,1754:3,1755:3,1756:3 low=" + ",".join(
        "%d:%d:%d" % (P1[p], P1_UP[p], a) for p, a in
        (("WVL", 1753), ("OVL", 1753), ("ANT", 1754), ("LIM", 1754), ("BRA", 1755),
         ("HAI", 1755), ("NAM", 1756), ("LUX", 1756), ("LIE", 1756))),
}
NAMED = {  # each club by the world's own spelling, or (province, name) for one the world lacks
    356: ["SK Roeselare", "Royal FC Mandel United", ("BRA", "OH Leuven U23"), "KVV Thes Sport",
          "SV Belisia Bilzen", "KFC Houtvenne", "Hoogstraten VV", "KFC Dessel Sport", "KSK Heist",
          "KFC Merelbeke", "K Lyra-Lierse", "R Knokke FC", "KVV Zelzate", "KVK Tienen",
          ("WVL", "Jong Cercle Brugge"), "Racing Club Harelbeke"],
    949: ["RAEC Mons", "RU Tubize-Braine", "RFC Meux", "RWDM Brussels", "Union Rochefortoise FC",
          ("BRA", "Union SG B"), "Olympic Club Charleroi", "RSC Habay-La-Neuve", "Cercle Sportif Onhaye",
          ("HAI", "Zébra Élites"), ("LIE", "SL16 FC"), "FC Flénu"],
    1750: ["Diksmuide-Oostende", "Voorde-Appelterre", "Eendracht Aalst Lede", "Petegem", "Oostkamp",
           "Jong KV Mechelen", "Torhout", "Lebbeke", "Jong Essevee", "Wetteren", "Hamme",
           "Londerzeel", "Racing Gent", "Ninove", "Kalken", "Oudenaarde"],
    1751: ["Overijse", "Young Reds Antwerp", "Wilrijk", "KRC Mechelen", "STVV Youth", "Bocholt",
           "Termien", "Nijlen", "De Kempen", "Rupel Boom", "Hades", "Wellen", "Diegem", "Rotselaar",
           "Tongeren", "Cappellen"],
    1752: ["Crossing Schaerbeek", "St-Ghislain Tertre Hautrage", "Eupen U-23", "Braine", "Ganshoren",
           "Stade Mouscronnois", "Jette", "Binche", "Verviers", "Ostiches-Ath", "La Calamine",
           "Richelle United", "Union Hutoise", "Acren-Lessines", "CSE Manageoise", "Stockay",
           "Aywaille", "Union Namur"],
    1753: ["Rumbeke", "Gullegem", ("WVL", "Ieper"), "Olsa Brakel", "City Pirates", "Lauwe",
           "Elene-Grotenberge", "Sint-Denijs Sport", ("WVL", "Zwevegem"), ("OVL", "Avanti Stekene"),
           "Blankenberge", "Drongen", "Berchem Sport", "Erpe-Mere", "Wambeek Ternat", "Elewijt"],
    1754: ["Wezel", "Turnhout", "Zepperen-Brustem", "Sint-Lenaarts", "Achel", ("LIM", "Bree-Beek"),
           "Berg en Dal", "Huldenberg", "Geel", "Betekom", "Schoonbeek-Beverst", "Pelt",
           ("LIM", "FC ATO"), ("BRA", "Linden"), ("ANT", "Nieuwmoer"), "Lommel SK B", "Lille United"],
    1755: ["Arquet", "Kosova Schaerbeek", "Evelette-Jallet", "Ciney", ("BRA", "Léopold"),
           ("HAI", "Molenbaix"), ("HAI", "Soignies"), "Buzet", ("HAI", "Néchin"), "Biesme",
           ("NAM", "Rochefort U23"), "Evere", "Sporting Bruxelles", ("HAI", "USC Jemappes"),
           "Monceau", "Saint-Michel"],
    1756: ["Elsautoise", ("LIE", "Verlaine"), "Aubel", "Libramont", ("LIE", "Malmedy"), "Sprimont",
           ("LIE", "FC Ans"), "Momalloise", "Messancy", ("LUX", "Habay-la-Neuve U23"), "Du Geer",
           ("LUX", "Meix-devant-Virton"), "Waremmien", "Mormont", ("LUX", "Longlier"), "Tilff"],
}
LEAVING = {  # province of each club that left levels 3-5; None: a duplicate row, out of every league
    "Westhoek": "WVL", "Sint-Eloois-Winkel": "WVL", "Boezinge": "WVL", "Berlare": "OVL",
    "Lede": "OVL", "Fenixx BeigHum": "BRA", "Tempo Overijse": "BRA", "Jodoigne": "BRA",
    "Bevel": "ANT", "Zwarte Leeuw": "ANT", "Raeren-Eynatten": "LIE", "Eupen 1963": "LIE",
    "Hamoir": "LIE", "Condruzien": "LIE", "Tournai": "HAI", "La Louviere Centre": "HAI",
    "La Louviere U23": "HAI", "Aische": "NAM", "Loyers": "NAM", "Gouvy": "LUX",
    "Harre-Manhay": "LUX", "Marloie Sport": "LUX", "Oppagne-Weris": "LUX",
    "Mandel United": None, "Jong STVV": None, "Eupen U23": None,
}
GENERIC = re.compile(r"^Club .+ \d{3}$")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    root = Path(a.root)
    db = root / "common/etc/pesdb"
    flags = root / "common/render/symbol/flag"
    wf = root / "fl26world.txt"
    mwf = root.parent.parent / "modules/fl26world.txt"
    if mwf.exists() and mwf.read_bytes() != wf.read_bytes():
        raise SystemExit("los dos fl26world.txt difieren")
    names = ("Team", "CompetitionRegulation", "CompetitionEntry")
    packed = {n: (db / (n + ".bin")).read_bytes() for n in names}
    team, regs, ents = (bytearray(pesdb.wesys_unpack(packed[n])) for n in names)
    team_at = {L.u32(team, o + L.T_ID): o for o in range(0, len(team), L.E.T_REC)}

    def tname(t):
        o = team_at[t]
        return pesdb.cstr(bytes(team[o + L.T_EN:o + L.T_EN + L.NAME_LEN]))

    before = wf.read_bytes()
    bom = before[:3] == b"\xef\xbb\xbf"
    eol = "\r\n" if b"\r\n" in before else "\n"
    lines = before.decode("utf-8-sig").splitlines()
    world = {int(l.split()[1]): (i, L.attrs(l)) for i, l in enumerate(lines) if l.startswith("league ")}
    cid_of = {r: int(world[r][1]["cid"]) for r in list(LEAGUES) + list(P1.values())}
    members = collections.defaultdict(list)
    rows = []
    for o in range(0, len(ents), M.ENT):
        t, rid, packedcid = struct.unpack_from("<III", ents, o)
        cid = (packedcid & 0xff) | ((packedcid >> 24) << 8)
        pos = (packedcid >> 8) & 0xffff
        rows.append((t, rid, cid, pos))
        members[cid].append(t)
    for c in members.values():
        c.sort()
    current = {r: [t for t, _, c, p in sorted(rows, key=lambda x: x[3]) if c == cid_of[r]] for r in cid_of}
    by_name = collections.defaultdict(list)
    for r in LEAGUES:
        for t in current[r]:
            by_name[tname(t)].append(t)

    plan = {}
    for r in LEAGUES:
        plan[r] = []
        for x in NAMED[r]:
            if isinstance(x, tuple):
                plan[r].append(x)
            elif by_name.get(x):
                plan[r].append(by_name[x][0])
            else:
                raise SystemExit("%s: %s no está en las ligas actuales" % (LEAGUES[r][0], x))
    listed = {t for p in plan.values() for t in p if isinstance(t, int)}
    if len(listed) != sum(1 for p in plan.values() for t in p if isinstance(t, int)):
        raise SystemExit("un club en dos ligas")
    leaving = [t for r in LEAGUES for t in current[r] if t not in listed]
    for t in leaving:
        if tname(t) not in LEAVING:
            raise SystemExit("sin provincia para %s (%d)" % (tname(t), t))

    p1 = {p: list(current[P1[p]]) for p in P1}
    donors = {p: [t for t in p1[p] if GENERIC.match(tname(t))] for p in P1}
    renames, crest_jobs, home = [], [], {}
    for r in LEAGUES:
        for k, x in enumerate(plan[r]):
            if isinstance(x, int):
                continue
            prov, name = x
            pool = donors[prov] or max(donors.values(), key=len)
            t = pool.pop()
            for q in p1.values():
                if t in q:
                    q.remove(t)
            renames.append((t, tname(t), name))
            home[t] = P1[prov]
            plan[r][k] = t
    for t in leaving:
        prov = LEAVING[tname(t)]
        if prov:
            p1[prov].append(t)

    abbrs = {bytes(team[o + L.T_ABBR:o + L.T_ABBR + 3]).decode("ascii", "replace") for o in team_at.values()}
    for t, old, new in renames:
        o = team_at[t]
        rec = bytes(team[o:o + L.E.T_REC])
        olde = old.encode("utf-8")
        fields = sorted({m.start() for m in re.finditer(re.escape(olde + b"\0"), rec)
                         if (m.start() == 0 or rec[m.start() - 1] == 0) and m.start() + L.NAME_LEN <= L.T_ABBR}
                        | {L.T_ES, L.T_EN})
        enc = L.fit(new, L.NAME_LEN).encode("utf-8")
        for f in fields:
            team[o + f:o + f + L.NAME_LEN] = enc + bytes(L.NAME_LEN - len(enc))
        letters = re.sub(r"[^A-Z]", "", L.norm(new).upper()) + "XXX"
        short = next((s for s in [letters[:3]] + [letters[:2] + c for c in letters[3:]] if s not in abbrs),
                     letters[:3])
        abbrs.add(short)
        team[o + L.T_ABBR:o + L.T_ABBR + 4] = short.encode("ascii") + b"\0"
        crest_jobs.append((t, short))

    final = dict(plan)
    final.update({P1[p]: p1[p] for p in P1})
    changed = {cid_of[r]: ts for r, ts in final.items()}
    keep = [x for x in rows if x[2] not in changed]
    rid = max(x[1] for x in rows)
    new_ents = bytearray()
    for t, i, c, p in keep:
        new_ents += struct.pack("<III", t, i, (c & 0xff) | (p << 8) | ((c >> 8) << 24))
    for c, ts in changed.items():
        for p, t in enumerate(ts, 1):
            rid += 1
            new_ents += struct.pack("<III", t, rid, (c & 0xff) | (p << 8) | ((c >> 8) << 24))

    for o in range(0, len(regs), M.REG):
        c = M.reg_cid(regs, o)
        if c in changed:
            regs[o + M.R_TEAMS] = (regs[o + M.R_TEAMS] & 0xc0) | (len(changed[c]) & 0x3f)
            r = next(r for r, cc in cid_of.items() if cc == c)
            if r in LEAGUES:
                g = bytearray(regs[o:o + M.REG])
                M.put_names(g, 0, LEAGUES[r][0])
                regs[o:o + M.REG] = g

    for r, ts in final.items():
        i, d = world[r]
        line = lines[i]
        line = re.sub(r" clubs=\d+", " clubs=%d" % len(ts), line)
        if r in LEAGUES:
            title, up, down = LEAGUES[r]
            line = re.sub(r" promote=\d+", " promote=%d" % up, line)
            line = re.sub(r" demote=\d+", " demote=%d" % down, line)
            line = line.split(" name=", 1)[0] + " name=" + title
        if r in P1.values():
            p = next(k for k, v in P1.items() if v == r)
            line = re.sub(r" promote=\d+", " promote=%d" % P1_UP[p], line)
        lines[i] = line
    for k, text in GSETS.items():
        i = next(i for i, l in enumerate(lines) if l.startswith("gset %d " % k))
        lines[i] = text
    sides = {47: (1750, 1751, 1752), 48: (1753, 1754, 1755, 1756), 4: (356, 949), 78: tuple(P1.values())}
    for side in sides.values():
        for r in side:
            i = next((i for i, l in enumerate(lines) if l.startswith("ghome %d " % r)), None)
            if i is None:
                continue
            others = {t for s in side if s != r for t in final[s]}
            old = [int(x) for x in lines[i].split()[2].split(",") if x]
            new = [t for t in old if t not in others and t in team_at]
            if r in P1.values():
                new = [t for t in new if home.get(t, r) == r] + [t for t in home if home[t] == r and t not in new]
            new += [t for t in final[r] if t not in new]
            lines[i] = "ghome %d %s" % (r, ",".join(map(str, new)))

    for r in LEAGUES:
        print("%-26s %2d clubes  %s" % (LEAGUES[r][0], len(final[r]), ", ".join(tname(t) for t in final[r])))
    print("renombrados:", "; ".join("%s -> %s" % (o, n) for _, o, n in renames))
    print("bajan a 1.ª Provincial:", "; ".join("%s (%s)" % (tname(t), LEAVING[tname(t)]) for t in leaving
                                               if LEAVING[tname(t)]))
    print("duplicados fuera de liga:", "; ".join(tname(t) for t in leaving if not LEAVING[tname(t)]))
    print("1.ª Provincial:", {p: len(v) for p, v in p1.items()})
    if not a.apply:
        print("ensayo: no se ha escrito nada")
        return
    bak = Path("D:/FL27-backups/belgica-2627-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
    bak.mkdir(parents=True)
    for n in names:
        shutil.copy2(db / (n + ".bin"), bak / (n + ".bin"))
    shutil.copy2(wf, bak / "fl26world.txt")
    for t, _ in crest_jobs:
        for suffix in ("_r", "_r_l", "_r_ll"):
            p = flags / ("e_%06d%s.png" % (t, suffix))
            if p.exists():
                shutil.copy2(p, bak / p.name)
    out = {}
    for n, raw in zip(names, (team, regs, new_ents)):
        out[n] = pesdb.wesys_pack(bytes(raw), packed[n][:3])
        if pesdb.wesys_unpack(out[n]) != bytes(raw):
            raise SystemExit("%s no sobrevive el empaquetado" % n)
    for t, short in crest_jobs:
        im = L.draw_crest(None, short)
        for suffix, size in (("_r", 128), ("_r_l", 256), ("_r_ll", 512)):
            im.resize((size, size)).save(flags / ("e_%06d%s.png" % (t, suffix)))
    for n in names:
        (db / (n + ".bin")).write_bytes(out[n])
    data = (eol.join(lines) + eol).encode("utf-8-sig" if bom else "utf-8")
    wf.write_bytes(data)
    if mwf.exists():
        mwf.write_bytes(data)
    print("escrito. respaldo:", bak)


if __name__ == "__main__":
    main()
