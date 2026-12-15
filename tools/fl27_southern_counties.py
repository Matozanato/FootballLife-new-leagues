"""fl27_southern_counties.py --root <livecpk/_FL26Fusion> [--apply]

Southern Counties East 1 (league 36033) held South American clubs. It gets the 18 clubs of the
2026/27 First Division (scefl.com/league-constitution) and two generic ones for its 20 places.
The clubs are records that play nothing since the Peruvian merge (placeholder clubs with filler
squads): new name, abbreviation and crest, and players with English names and nationality.
Run after fl27_fusion_paises.py --pais peru. Backs up before writing; a second run does nothing.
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
import fl27_ligas_newlife as L  # noqa: E402
import fl27_native_swap as N  # noqa: E402
import fl27_paraguay_fusion as P  # noqa: E402
import mkleague as M  # noqa: E402
import pesdb  # noqa: E402
import playeredit as E  # noqa: E402

M.CID_WIDE = True
CID, ENGLAND = 4200, 204
CLUBS = ["Banstead Athletic", "Bridon Ropes", "Croydon", "FC Elmstead", "Greenways", "Halls Athletic", "Hythe Town",
         "Lewisham Borough", "Lordswood", "Lydd Town", "Minster", "Rochester United", "SC Thamesmead",
         "Sheppey Sports", "Stansfeld", "Staplehurst Monarchs", "Tooting Bec", "Welling Town",
         "Club Kent 01", "Club Kent 02"]
ABBRS = "BAN BRI CRO ELM GRE HAL HYT LEW LOR LYD MIN ROC THA SHE STA SMO TOB WEL KE1 KE2".split()
RECORDS = [66663, *range(66666, 66677), 66742, 66745, 66746, 66747, 66749, 66750, 66751, 66760]
PLACEHOLDER = re.compile(r"^(Liga 3|Copa) Peru \d\d$")


def rename(rec, name, abbr):
    """a Team record with the club's name in every field that had the old one, and its abbreviation"""
    rec = bytearray(rec)
    old = bytes(rec[L.T_EN:L.T_EN + L.NAME_LEN]).split(b"\0")[0]
    fields = {m.start() for m in re.finditer(re.escape(old + b"\0"), bytes(rec))
              if (m.start() == 0 or rec[m.start() - 1] == 0) and m.start() + L.NAME_LEN <= L.T_ABBR}
    enc = name.encode("utf-8")
    for f in fields | {L.T_ES, L.T_EN}:
        rec[f:f + L.NAME_LEN] = enc + bytes(L.NAME_LEN - len(enc))
    rec[L.T_ABBR:L.T_ABBR + 4] = abbr.encode("ascii") + b"\0"
    return rec


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    root = Path(a.root)
    db, flags, addons = root / "common/etc/pesdb", root / "common/render/symbol/flag", root.parent.parent
    names = ("Team", "Player", "CompetitionEntry")
    packed = {n: (db / (n + ".bin")).read_bytes() for n in names}
    team, player, ents = (bytearray(pesdb.wesys_unpack(packed[n])) for n in names)
    assign = pesdb.wesys_unpack((db / "PlayerAssignment.bin").read_bytes())
    team_at = {N.u32(team, o + L.T_ID): o for o in range(0, len(team), E.T_REC)}

    def tname(t):
        return pesdb.cstr(bytes(team[team_at[t] + L.T_EN:team_at[t] + L.T_EN + L.NAME_LEN]))

    rows = [(o, pesdb.entry_rows(bytes(ents[o:o + M.ENT]))[0]) for o in range(0, len(ents), M.ENT)]
    mine = sorted(((e["slot"], o, e) for o, e in rows if e["comp"] == CID), key=lambda x: x[0])
    if [e["team"] for _, _, e in mine] == RECORDS:
        print("nada que hacer")
        return
    playing = {e["team"] for _, e in rows if e["comp"] != CID}
    if len(mine) != len(CLUBS) or len(RECORDS) != len(CLUBS):
        raise SystemExit("la liga tiene %d clubes" % len(mine))
    for t in RECORDS:
        if t in playing or not PLACEHOLDER.match(tname(t)):
            raise SystemExit("%d %s no es un club libre" % (t, tname(t)))
    only_here = [e["team"] for _, _, e in mine if e["team"] not in playing]

    crests, new_names = {}, {}
    for (_, o, e), t, name, abbr in zip(mine, RECORDS, CLUBS, ABBRS):
        print("%-30s -> %-22s (%d, era %s)" % (tname(e["team"]), name, t, tname(t)))
        k = team_at[t]
        crests[t], new_names[t] = abbr, name
        team[k:k + E.T_REC] = rename(team[k:k + E.T_REC], name, crests[t])
        ents[o:o + M.ENT] = pesdb.entry_pack(t, e["rowid"], CID, e["slot"])

    chosen = set(RECORDS)
    pids = {N.u32(assign, o + E.A_PID) for o in range(0, len(assign), E.A_REC) if N.u32(assign, o + E.A_TID) in chosen}
    used, changed = set(), 0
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
        changed += 1
    print("jugadores: %d; salen de la liga: %s" % (changed, ", ".join(tname(t) for t in only_here)))
    labels = P.edit_labels(addons / "modules", new_names)
    if not a.apply:
        print("ensayo: no se ha escrito nada")
        return
    out = {}
    for n, b in zip(names, (team, player, ents)):
        out[db / (n + ".bin")] = pesdb.wesys_pack(bytes(b), packed[n][:3])
        if pesdb.wesys_unpack(out[db / (n + ".bin")]) != bytes(b):
            raise SystemExit("%s no sobrevive el empaquetado" % n)
    out.update(labels)
    images = {}
    for t, text in crests.items():
        im = L.draw_crest(None, text)
        for variant in ("_r", "_r_b", "_r_w"):
            for suffix, size in (("", 128), ("_l", 256), ("_ll", 512)):
                p = flags / ("e_%06d%s%s.png" % (t, variant, suffix))
                if variant == "_r" or p.exists():
                    images[p] = im.resize((size, size))
    bak = Path("D:/FL27-backups/southern-counties-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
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
