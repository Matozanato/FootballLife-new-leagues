"""python tools/test_best_eleven.py

Best eleven (lbplayers.best_eleven): a player who can also play a place (position rated 1)
competes for it at his overall less SECOND_POS, so a strong midfielder starts at DMF over a
weak registered DMF, while a registered DMF close to him keeps the place; goalkeepers stay
in goal; a player who cannot play a place comes after everyone who can.
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lbplayers as L

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1


POS = ["GK", "CB", "LB", "RB", "DMF", "CMF", "RMF", "LMF", "AMF", "LWF", "RWF", "SS", "CF"]
ABIL = ["Low Pass", "Lofted Pass", "Ball Control", "Stamina", "Ball Winning", "Offensive Awareness",
        "Defensive Awareness", "Speed", "Physical Contact", "Heading", "Jump", "Dribbling", "Finishing",
        "Acceleration", "GK Awareness", "GK Catching", "GK Clearing", "GK Reflexes", "GK Reach"]


def player(name, reg, level, order, **also):
    r = {"player": name, "name": name, "Registered Position": reg, "order": str(order)}
    for p in POS:
        r[p] = "2" if p == reg else str(also.get(p, 0))
    for a in ABIL:
        r[a] = str(level)
    return r


def lineup(rows):
    o = L.best_eleven(rows)
    return [n for n, _ in sorted(o.items(), key=lambda kv: int(kv[1]))]


# Arsenal: Rice (CMF, DMF 1, 83) over Julienne (DMF, 62)
squad = [player("Raya", "GK", 91, 0), player("Gabriel", "CB", 91, 1), player("Saliba", "CB", 86, 2),
         player("Timber", "RB", 80, 3), player("Calafiori", "LB", 78, 4), player("Zubimendi", "DMF", 81, 5),
         player("Julienne", "DMF", 62, 6), player("Rice", "CMF", 83, 7, DMF=1), player("Merino", "CMF", 82, 8, DMF=1),
         player("Saka", "RWF", 85, 9, RMF=1), player("Martinelli", "LWF", 80, 10, LMF=1), player("Eze", "AMF", 82, 11),
         player("Gyokeres", "CF", 83, 12), player("Kepa", "GK", 78, 13), player("Havertz", "CF", 80, 14)]
xi = lineup(squad)[:11]
ok("Rice starts at DMF", xi[5:7] == ["Zubimendi", "Rice"])
ok("Julienne on the bench", "Julienne" not in xi)
ok("the wingers take the wide places", xi[7] == "Saka" and xi[8] == "Martinelli")
ok("one keeper, in goal", xi[0] == "Raya" and "Kepa" not in xi)

# the other places filled, two DMF places to fight for
base = [player("%s%d" % (p, i), p, 60, 20 + i) for i, p in enumerate(["GK", "CB", "CB", "RB", "LB", "RMF", "LMF", "AMF", "CF"])]
near = base + [player("A", "DMF", 80, 0), player("B", "CMF", 84, 1, DMF=1), player("C", "DMF", 70, 2)]
o = L.best_eleven(near)
ok("the real DMF within SECOND_POS keeps the place", o["A"] == "5" and o["B"] == "6" and o["C"] == "11")
far = base + [player("A", "DMF", 80, 0), player("B", "CMF", 90, 1, DMF=1), player("C", "DMF", 70, 2)]
o = L.best_eleven(far)
ok("a midfielder far better than the DMFs takes the first place", o["B"] == "5" and o["A"] == "6" and o["C"] == "11")

# a player who cannot play a place comes after everyone who can
cant = [player("%s%d" % (p, i), p, 60, 20 + i) for i, p in enumerate(["GK", "RB", "LB", "DMF", "DMF", "RMF", "LMF", "AMF", "CF"])]
cant += [player("D", "CB", 50, 1), player("M", "DMF", 65, 2, CB=1), player("S", "CF", 90, 3)]
o = L.best_eleven(cant)
ok("the CB and the DMF who can play there beat a striker who cannot", sorted((o["D"], o["M"])) == ["1", "2"] and o["S"] == "10")

# the bench (orders 11 on): the second keeper, then the best of each line, then by level
rest = lineup(squad)[11:]
ok("the bench: keeper, best midfielder, striker, then the rest", rest == ["Kepa", "Merino", "Havertz", "Julienne"])

# dylan182007 23.11.: a new club's prototype order is by position (keepers, centre backs ...
# strikers last); the game's bench (seven to twelve of orders 11 on) was keepers and defenders
LINES = ["GK"] * 3 + ["CB"] * 4 + ["RB", "RB", "LB", "LB"] + ["DMF"] * 3 + ["CMF"] * 3 + ["RMF", "LMF", "AMF", "AMF"]     + ["RWF", "LWF", "SS", "CF", "CF", "CF"]
proto = [player("p%02d" % i, pos, 60 + (i * 7) % 15, i) for i, pos in enumerate(LINES)]
order = lineup(proto)
bench = [next(r for r in proto if r["player"] == n) for n in order[11:]]
seven = [r["Registered Position"] for r in bench[:7]]
ok("seven on the bench: one keeper first", seven[0] == "GK" and seven.count("GK") == 1)
ok("seven on the bench: a defender, a midfielder and a forward",
   all(any(L.LINE_OF[p] == ln for p in seven) for ln in ("DEF", "MID", "FWD")))
ok("the last keeper is the last of the squad", bench[-1]["Registered Position"] == "GK")
fw = [r for r in bench if L.LINE_OF[r["Registered Position"]] == "FWD"]
ok("forwards are not all at the end", fw and order.index(fw[0]["player"]) < 11 + 7)
outf = [L.level(r) for r in bench[4:-1]]
ok("past the first four, outfield players by level", outf == sorted(outf, reverse=True))
ok("every player once", sorted(order) == sorted(r["player"] for r in proto))

print("ok: %d checks" % N)
