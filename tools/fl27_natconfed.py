# -*- coding: utf-8 -*-
"""fl26natrank's country -> confederation table: only FIFA members.

    python tools/fl27_natconfed.py <SiderAddons dir>   -> modules/fl26natrank.txt

The world file's confed line comes from Country.bin, which also puts No-FIFA territories
(Catalonia, Padania...) and some Caribbean departments under the AFC. FIFA's own members are the
senior teams of the world file's `nationals` lines (one per continent); Oceania has none, so its
members are the OFC countries of Country.bin less Palau, which is not in FIFA.
"""
import re
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import leaguebuilder as LB  # noqa: E402
import pesdb  # noqa: E402

CODE = {"Europa": 2, "África": 5, "Norte y Centroamérica": 6, "América del Sur": 4, "Asia": 3}
NOT_FIFA_OFC = {"Palaos", "Palau"}
T_COUNTRY = 0x46


def country_names(raw):
    out = {}
    for r in pesdb.rows(raw, 1420):
        fid = (int.from_bytes(r[:4], "little") >> 10) & 0x1ff
        found = re.findall(rb"[\x20-\x7e\xc0-\xff]{3,}", r[8:400])
        out[fid] = {x.decode("utf-8", "replace") for x in found}
    return out


def main():
    sider = Path(sys.argv[1])
    db = sider / "livecpk/_FL26Fusion/common/etc/pesdb"
    world = (sider / "modules/fl26world.txt").read_text(encoding="utf-8", errors="replace").splitlines()
    country = {}
    for r in pesdb.rows(pesdb.wesys_unpack((db / "Team.bin").read_bytes()), 1532):
        country[struct.unpack_from("<I", r, 8)[0]] = (struct.unpack_from("<I", r, T_COUNTRY)[0] >> 2) & 0x1ff
    table = {}
    for line in world:
        if not line.startswith("nationals "):
            continue
        code = CODE[line.split("name=", 1)[1].strip()]
        for team in map(int, re.search(r"teams=([\d,]+)", line)[1].split(",")):
            c = country[team]
            if table.get(c, code) != code:
                raise SystemExit("country %d is in two continents" % c)
            table[c] = code
    names = country_names(pesdb.wesys_unpack((db / "Country.bin").read_bytes()))
    for c, k in LB.confederations(str(db)).items():
        if k == 7 and not names.get(c, set()) & NOT_FIFA_OFC:
            table.setdefault(c, 7)
    per = {k: sum(v == k for v in table.values()) for k in range(2, 8)}
    out = sider / "modules/fl26natrank.txt"
    out.write_text("# FIFA members by confederation (tools/fl27_natconfed.py)\nnatconfed "
                   + ",".join("%d:%d" % kv for kv in sorted(table.items())) + "\n", encoding="utf-8")
    print("%d members %s -> %s" % (len(table), per, out))


if __name__ == "__main__":
    main()
