"""fl27_england_level8.py --root <livecpk/_FL26Fusion> [--apply]

The eight English divisions of level 8 (leagues 36000-36007) held copies of clubs of other
countries. They get their 176 clubs of 2026/27 (Wikipedia: 2026-27 Isthmian League, Northern
Premier League and Southern Football League). A copy with filler players whose real club plays in
its own country is renamed where it is; the other places go to placeholder records that play
nothing. The new clubs also take the places the old ones had in the FA Trophy. Each division goes
up to the level 7 league of its own area, two per league. Players are invented, with English names
and nationality, and crests are letters. Backs up before writing; a second run does nothing.
"""
import argparse
import datetime
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fillernames  # noqa: E402
import fl27_cup_parents as C  # noqa: E402
import fl27_ligas_newlife as L  # noqa: E402
import fl27_native_swap as N  # noqa: E402
import fl27_paraguay_fusion as P  # noqa: E402
import fl27_southern_counties as S  # noqa: E402
import mkleague as M  # noqa: E402
import pesdb  # noqa: E402
import playeredit as E  # noqa: E402

M.CID_WIDE = True
ENGLAND, FIRST_LEAGUE, FIRST_CID, TROPHY = 204, 36000, 4167, 1197
UEFA = 2
CLUBS = {r: names.split(";") for r, names in {
    36000: (
        "AFC Portchester;AFC Stoneham;Ascot United;Ashford Town (Middlesex);Bedfont Sports;Binfield;Bognor "
        "Regis Town;Cobham;Egham Town;Harrow Borough;Hartley Wintney;Hayes & Yeading United;Hendon;Jersey "
        "Bulls;Kingstonian;Littlehampton Town;Moneyfields;Raynes Park Vale;Southall;Westfield;Winchester "
        "City;Windsor & Eton"
    ),
    36001: (
        "AFC Sudbury;Bowers & Pitsea;Brightlingsea Regent;Buckhurst Hill;Cambridge City;Canvey Island;Concord"
        " Rangers;Fakenham Town;Felixstowe & Walton United;Gorleston;Grays Athletic;Hashtag United;Little "
        "Oakley;Lowestoft Town;Mulbarton Wanderers;Newmarket "
        "Town;Redbridge;Takeley;Tilbury;Walthamstow;Witham Town;Wroxham"
    ),
    36002: (
        "AFC Croydon Athletic;Ashford United;Broadbridge Heath;Cray Valley Paper Mills;Crowborough "
        "Athletic;Deal Town;Eastbourne Town;Erith Town;Faversham Town;Hastings United;Herne Bay;Horley "
        "Town;Margate;Merstham;Peacehaven & Telscombe;Punjab United;Sevenoaks Town;Sheppey "
        "United;Sittingbourne;South Park;Steyning Town;Whitstable Town"
    ),
    36003: (
        "Ashington;Beverley Town;Blyth Spartans;Bradford (Park Avenue);Bridlington "
        "Town;Consett;Dunston;Garforth Town;Grimsby Borough;Guisborough Town;Hallam;Heaton "
        "Stannington;Lincoln United;Liversedge;Matlock Town;Morpeth Town;North Ferriby;Ossett "
        "United;Pontefract Collieries;Silsden;Stocksbridge Park Steels;West Auckland Town"
    ),
    36004: (
        "1874 Northwich;Atherton Collieries;Bootle;Chasetown;Clitheroe;Congleton Town;Hanley Town;Kidsgrove "
        "Athletic;Lichfield City;Lower Breck;Mossley;Nantwich Town;Newcastle Town;Padiham;Prescot "
        "Cables;Runcorn Linnets;Shifnal Town;Stafford Rangers;Stalybridge Celtic;Vauxhall Motors;Witton "
        "Albion;Wythenshawe"
    ),
    36005: (
        "AFC Rushden & Diamonds;Barwell;Basford United;Bedworth United;Belper Town;Boldmere St "
        "Michaels;Boston Town;Bourne Town;Carlton Town;Coleshill Town;Corby Town;Coventry United;Grantham "
        "Town;Long Eaton United;Loughborough Students;Mickleover;Nuneaton Town;Rugby Borough;Shepshed "
        "Dynamo;St Ives Town;Sutton Coldfield Town;Wellingborough Town"
    ),
    36006: (
        "Aylesbury United;Barton Rovers;Beaconsfield Town;Biggleswade;Biggleswade Town;Didcot Town;Flackwell "
        "Heath;Hadley;Haringey Borough;Hertford Town;Leverstock Green;London Lions;Marlow;Milton Keynes "
        "Irish;Potters Bar Town;Royston Town;Stotfold;Thame United;Waltham Abbey;Ware;Welwyn Garden "
        "City;Winslow United"
    ),
    36007: (
        "Barnstaple Town;Bideford;Bishop's Cleeve;Bristol Manor Farm;Dorchester Town;Exmouth Town;Falmouth "
        "Town;Hartpury;Hungerford Town;Larkhall Athletic;Melksham Town;Paulton Rovers;Portland "
        "United;Shaftesbury;Slimbridge;Sporting Club Inkberrow;Swindon Supermarine;Tiverton Town;Westbury "
        "United;Weymouth;Willand Rovers;Worcester Raiders"
    ),
}.items()}
ABOVE = {36000: 1631, 36001: 1629, 36002: 1629, 36003: 1632, 36004: 1632, 36005: 1630, 36006: 1630, 36007: 1631}
COPIES = {*range(67869, 67876), 67877, 67878, *range(67885, 67897), 67898, 67899, 67900, 67902,
          *range(67912, 67916), 67917, 67918, *range(67920, 67923), 67925, 67926, *range(67928, 67933),
          68228, 68230, 68231, 68233, 68234, 68236, 68237, 68238, 68241, 68242, 68244, 68246, 68247,
          68256, 68257, 68259}
PLACEHOLDER = re.compile(r"^(Segunda Cat [A-H]|Copa Peru|Liga 2 Peru|Clasificado Copa) \d\d$")
VENEZUELA = range(83289, 83301)
PLAIN = re.compile(r"^(AFC|FC)\s+|[^A-Za-z0-9 ]")


def make_abbrs(clubs):
    """a distinct three-letter abbreviation for each club of a division"""
    out = []
    for club in clubs:
        words = PLAIN.sub("", PLAIN.sub("", club)).upper().split()
        first, last = words[0] if len(words[0]) > 2 else "".join(words), words[-1]
        tries = [first[:3]] + [first[:2] + c for c in last[:1] + first[3:] + last]
        tries += [first[:1] + a + b for a in first[1:] for b in first[2:] + last]
        out.append(next(t for t in tries if len(t) == 3 and t not in out))
    return out


def edit_world(lines, swap):
    """the promotion links, and the old clubs' places in the attendance lists"""
    ups = None
    for x in lines:
        if x.startswith("gset 59 "):
            ups = [int(u.split(":")[0]) for u in re.search(r" up=(\S+)", x).group(1).split(",")]
    if not ups or set(ups) != set(ABOVE.values()):
        raise SystemExit("gset 59 no es el del nivel 7")
    pat = re.compile(r"(?<![\d.])(%s)(?![\d.])" % "|".join(map(str, swap)))
    out = []
    for x in lines:
        p = x.split(" ", 2)
        if p[0] == "league" and int(p[1]) in ABOVE:
            x = re.sub(r" above=\d+", " above=%d" % ABOVE[int(p[1])], x, count=1)
        elif p[0] == "gset" and p[1] == "59":
            x = re.sub(r"(360\d\d):(\d+):\d+", lambda m: "%s:%s:%d" % (
                m.group(1), m.group(2), ups.index(ABOVE[int(m.group(1))])), x)
        elif p[0] == "fans":
            x = pat.sub(lambda m: str(swap[int(m.group(1))]), x)
        out.append(x)
    return out


def set_confederation(text, clubs):
    """the draws' list (club, confederation) with the given clubs in UEFA"""
    return re.sub(r"(?m)^(\d+) \d+(?=\r?$)", lambda m: "%s %d" % (m.group(1), UEFA) if int(m.group(1)) in clubs
                  else m.group(0), text)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    root = Path(a.root)
    db, flags, addons = root / "common/etc/pesdb", root / "common/render/symbol/flag", root.parent.parent
    wf, mwf = root / "fl26world.txt", addons / "modules/fl26world.txt"
    before = wf.read_bytes()
    if mwf.read_bytes() != before:
        raise SystemExit("los dos fl26world.txt difieren")
    bom, eol = before[:3] == b"\xef\xbb\xbf", "\r\n" if b"\r\n" in before else "\n"
    lines = before.decode("utf-8-sig").splitlines()
    for r in CLUBS:
        if not any(x.startswith("league %d cid=%d " % (r, FIRST_CID + r - FIRST_LEAGUE)) for x in lines):
            raise SystemExit("la liga %d no es la esperada" % r)
    names = ("Team", "Player", "CompetitionEntry")
    packed = {n: (db / (n + ".bin")).read_bytes() for n in names}
    team, player, ents = (bytearray(pesdb.wesys_unpack(packed[n])) for n in names)
    assign = pesdb.wesys_unpack((db / "PlayerAssignment.bin").read_bytes())
    if C.find_orphans(pesdb.wesys_unpack((db / "CompetitionRegulation.bin").read_bytes())):
        raise SystemExit("hay grupos de copa sin madre: tools/fl27_cup_parents.py")
    team_at = {N.u32(team, o + L.T_ID): o for o in range(0, len(team), E.T_REC)}

    def tname(t):
        return pesdb.cstr(bytes(team[team_at[t] + L.T_EN:team_at[t] + L.T_EN + L.NAME_LEN]))

    rows = [(o, pesdb.entry_rows(bytes(ents[o:o + M.ENT]))[0]) for o in range(0, len(ents), M.ENT)]
    cids = {FIRST_CID + r - FIRST_LEAGUE: r for r in CLUBS}
    fields = {r: [] for r in CLUBS}
    for o, e in rows:
        if e["comp"] in cids:
            fields[cids[e["comp"]]].append((e["slot"], o, e["team"]))
    olds = {t for f in fields.values() for _, _, t in f}
    draws = addons / "modules/fl26icclubs.txt"
    if all([tname(t) for _, _, t in sorted(f)] == CLUBS[r] for r, f in fields.items()):
        old = draws.read_bytes()
        new = set_confederation(old.decode("ascii"), olds | set(S.RECORDS)).encode("ascii")
        print("nada que hacer" if new == old else "faltaba la confederación en los sorteos")
        if new != old and a.apply:
            bak = Path("D:/FL27-backups/england8-conf-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
            bak.mkdir(parents=True)
            shutil.copy2(draws, bak / draws.name)
            draws.write_bytes(new)
            print("escrito. respaldo: %s" % bak)
        return
    playing = {e["team"] for _, e in rows}
    spare = iter(sorted((t for t in team_at if t not in playing and (PLACEHOLDER.match(tname(t)) or t in VENEZUELA)),
                        key=lambda t: (t < 83000, t)))
    for t in COPIES:
        if [e["comp"] in cids for _, e in rows if e["team"] == t] != [True]:
            raise SystemExit("%d %s juega algo más" % (t, tname(t)))
    new_names, abbrs, swap = {}, {}, {}
    for r, f in fields.items():
        if len(f) != len(CLUBS[r]):
            raise SystemExit("la liga %d tiene %d clubes" % (r, len(f)))
        print("== %d" % r)
        for (_, _, old), club, abbr in zip(sorted(f), CLUBS[r], make_abbrs(CLUBS[r])):
            t = old if old in COPIES else next(spare, None)
            if t is None:
                raise SystemExit("faltan fichas libres")
            if t != old:
                swap[old] = t
            print("%-30s -> %-26s %s (%d, era %s)" % (tname(old), club, abbr, t, tname(t)))
            new_names[t], abbrs[t] = club, abbr
    for t, club in new_names.items():
        k = team_at[t]
        team[k:k + E.T_REC] = S.rename(team[k:k + E.T_REC], club, abbrs[t])
    moved = {}
    for o, e in rows:
        if e["team"] in swap:
            if e["comp"] not in cids and e["comp"] != TROPHY:
                raise SystemExit("%d juega también la competición %d" % (e["team"], e["comp"]))
            ents[o:o + M.ENT] = pesdb.entry_pack(swap[e["team"]], e["rowid"], e["comp"], e["slot"])
            moved[e["comp"]] = moved.get(e["comp"], 0) + 1
    squads = {t: [] for t in new_names}
    for o in range(0, len(assign), E.A_REC):
        if N.u32(assign, o + E.A_TID) in squads:
            squads[N.u32(assign, o + E.A_TID)].append(N.u32(assign, o + E.A_PID))
    if min(map(len, squads.values())) < 18:
        raise SystemExit("hay un club con menos de 18 jugadores")
    pids, used = {p for s in squads.values() for p in s}, set()
    for o in range(0, len(assign), E.A_REC):
        if N.u32(assign, o + E.A_PID) in pids and N.u32(assign, o + E.A_TID) not in squads:
            raise SystemExit("el jugador %d juega en otro club" % N.u32(assign, o + E.A_PID))
    for o in range(0, len(player), E.P_REC):
        pid = N.u32(player, o + E.P_ID)
        if pid not in pids:
            continue
        name = next(n for n in fillernames.candidates(pid, "anglo") if n not in used)
        used.add(name)
        rec = bytearray(player[o:o + E.P_REC])
        rec[E.P_NAME:E.P_NAME + E.P_NAME_LEN * E.P_NAME_SLOTS] = E.name_slots(name)
        E.setf(rec, "Nationality", ENGLAND)
        player[o:o + E.P_REC] = rec
    world = edit_world(lines, swap)
    print("clubes: %d (%d renombrados en su sitio); jugadores: %d; plazas: %s; líneas del mundo: %d"
          % (len(new_names), len(new_names) - len(swap), len(used), moved, sum(x != y for x, y in zip(lines, world))))
    if len(olds) != 176 or len(new_names) != 176:
        raise SystemExit("no salen 176 clubes")
    labels = P.edit_labels(addons / "modules", new_names)
    if not a.apply:
        print("ensayo: no se ha escrito nada")
        return
    out = {}
    for n, b in zip(names, (team, player, ents)):
        out[db / (n + ".bin")] = pesdb.wesys_pack(bytes(b), packed[n][:3])
        if pesdb.wesys_unpack(out[db / (n + ".bin")]) != bytes(b):
            raise SystemExit("%s no sobrevive el empaquetado" % n)
    body = (eol.join(world) + eol).encode("utf-8-sig" if bom else "utf-8")
    out.update({wf: body, mwf: body})
    out.update(labels)
    out[draws] = set_confederation(draws.read_bytes().decode("ascii"), set(new_names) | set(S.RECORDS)).encode("ascii")
    images = {}
    for t, text in abbrs.items():
        im = L.draw_crest(None, text)
        for variant in ("_r", "_r_b", "_r_w"):
            for suffix, size in (("", 128), ("_l", 256), ("_ll", 512)):
                p = flags / ("e_%06d%s%s.png" % (t, variant, suffix))
                if variant == "_r" or p.exists():
                    images[p] = im.resize((size, size))
    bak = Path("D:/FL27-backups/england8-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
    for p in [*out, *images]:
        if p.exists():
            q = bak / p.relative_to(addons)
            q.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, q)
    for p, b in out.items():
        p.write_bytes(b)
    for p, im in images.items():
        im.save(p)
    print("escrito: %d ficheros. respaldo: %s" % (len(out) + len(images), bak))


if __name__ == "__main__":
    main()
