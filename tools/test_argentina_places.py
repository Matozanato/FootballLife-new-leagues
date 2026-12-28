r"""python tools/test_argentina_places.py [<built fl26world.txt>]

The LPF's continental places in the CONMEBOL world (08/12/2026, Part 2 of nissin's #178 + the lab's Argentina; the user:
"lugares de Libertadores y Sudamericana desde mi formato, con la regla de 2028 de la prueba17, sin agregar lugares de más").
The recipe's places keep their count; tools/argentina only moves their ranks (lpf_ranks):

  - Libertadores groups: the Apertura's, the Clausura's and the Copa Argentina's champions, the annual table's 1st and 2nd
    with no place (uefa lines, as before);
  - Libertadores phase 2 (the lpre with feed=8): the annual table's 3rd, the next one when the 3rd has a place;
  - Copa Sudamericana (the modern one, ccup with 8 groups): from the 4th -- the six best with no Libertadores place.

Without an argument: the rewrite on nissin's own lines (the CONMEBOL world of #178). With a built world: its LPF places
counted (5 + 1 + 6, the recipe's) and the standings' zone strip asked of fl26swiss.c itself (zone_access, built natively
with zig): blue 1, 2 and 3, orange 4-9, nothing else.
28/12/2026: until 25/12/2026 the 9th and the 3rd, a rule the clubs voted down (tools/argentina LIBQ_FROM, SUD_FROM).
"""
import os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import argentina as A

LPF = 30
fails = 0


def check(ok, what):
    global fails
    print(("ok   " if ok else "FAIL ") + what)
    fails += not ok


def lpf_tokens(line):
    m = re.search(r"entry=([0-9:,]+)", line)
    return [e for e in m.group(1).split(",") if e.split(":")[0] == str(LPF)] if m else []


# ---- nissin's lines (the world of #178, its package's recipe: game_europe 30 = 1-5 groups, 6 phase 2, 7-12 Sudamericana)
SUD = ("ccup 256 ko=257 groups=8 entry=29:8,29:9,29:10,29:11,29:12,29:13,30:7,30:8,30:9,30:10,30:11,30:12,8:255,8:255,8:255,"
       "8:255,1279:0,2303:0,3327:0,4351:0,5375:0,6399:0,7423:0,8447:0,9471:0,10495:0,11519:0,12543:0,13567:0,14591:0,15615:0,"
       "16639:0 alt= fill=70 national=0 days= cal=1 comp=9 name=Copa Sudamericana")
LIBQ = ("lpre 261 cup=0 fill=42 days=48,55 entry=3332:0,314:0,2308:0,502:249,1284:0,513:250,598:0,529:0,600:0,76:3,30:6,"
        "593:250,29:7,119:3,29:6,119:4 po=1 feed=8 alt=2:11:1,4:49:1,6:60:1,8:61:1,12:94:1,7:67:1,9:67:1")
F1 = "lpre 260 cup=0 fill=2 days=34,41 entry=11:3,49:1,60:1,61:1,76:4,591:0 po=1 alt=6:94:1"
RECOPA = "ccup 258 ko=258 groups=0 entry=10:0,257:0 fill=42 national=1 days=49,50,51,52,53,54,55 cal=1 name=Recopa Sudamericana"

check(A.modern_suda(SUD) and not A.modern_suda(RECOPA) and not A.modern_suda(LIBQ), "the modern Sudamericana's line is told apart")
s2, k = A.lpf_ranks(SUD, A.SUD_FROM, LPF)
check(k == 6 and lpf_tokens(s2) == ["30:%d" % r for r in range(4, 10)], "Sudamericana: the LPF's six from the 4th (%s)" % lpf_tokens(s2))
check(s2.replace(",".join(lpf_tokens(s2)), "") == SUD.replace(",".join(lpf_tokens(SUD)), ""), "Sudamericana: nothing else of the line changed")
check(A.sud_holder(SUD, 139) == "sline fl26_swiss_fholder 257 2026 139", "the first season's champion on this world's knockout (ko=257)")
q2, k = A.lpf_ranks(LIBQ, A.LIBQ_FROM, LPF)
check(k == 1 and lpf_tokens(q2) == ["30:3"], "phase 2: ARG 6 the annual table's 3rd (%s)" % lpf_tokens(q2))
check(q2.replace("30:3", "30:6") == LIBQ, "phase 2: nothing else of the line changed (its order, the alt= indexes)")
check(A.lpf_ranks(F1, A.LIBQ_FROM, LPF) == (F1, 0), "phase 1 (no LPF place) left alone")
w, k = A.lpf_ranks("ccup 9 ko=9 groups=8 entry=30:0,30:250,30:255,30:4,300:1 fill=1", 1, LPF)
check(k == 1 and "30:0,30:250,30:255,30:1,300:1" in w, "a winner's 0 and the special ranks kept; another league's 300 is not the LPF")


# ---- a built world
def zones(world):
    """zone_access(LPF, 1..16) of fl26swiss.c built natively over the world's uefa / ccup / lpre lines, as the Lua loader
    hands them (tools/test_zone_conmebol.py's marshalling); (blue, orange) codes"""
    zig = os.environ.get("ZIG") or shutil.which("zig")
    if not zig:
        return None
    access, cups, pres, flags, singles, alts = [], [], [], [], [], []
    ncup = npre = 0
    for line in open(world, encoding="utf-8-sig").read().splitlines():
        w = line.split()
        if not w:
            continue
        if w[0] == "uefa":
            access += [int(x) for x in w[1:5]]
        if w[0] not in ("ccup", "lpre"):
            continue
        reg = int(w[1])
        f = dict(x.split("=", 1) for x in w[2:] if "=" in x)
        ent = [int(x) for e in f["entry"].split(",") for x in e.split(":")]
        if w[0] == "ccup":
            cups += [reg, int(f["ko"]), int(f["groups"]), len(ent) // 2] + ent
            ncup += 1
        else:
            pres += [reg, int(f["cup"]), int(f["fill"])] + [int(d) for d in f["days"].split(",")] + [len(ent) // 2] + ent
            npre += 1
            bits = (f.get("po") == "1") | (f.get("feed") == "8") << 1 | (f.get("poko") == "1") << 2
            if bits:
                flags += [reg, bits]
            if f.get("single") == "1":
                singles.append(reg)
            alts += [y for e in f.get("alt", "").split(",") if e for y in [reg] + [int(x) for x in e.split(":")]]
    native = os.path.join(HERE, "native")
    head = open(os.path.join(native, "test_zone_conmebol.c"), encoding="utf-8").read().split("#ifdef FL26_ZONE_WORLD_FIXTURE")[0]
    head = head.replace("reg == 94 || reg == 777 ? c : NULL", "reg == %d ? c : NULL" % LPF)
    body = ["int main(void) {"]
    for name, data, fn, count in (("wa", access, "access", len(access) // 4), ("wc", cups, "ccup", ncup), ("wp", pres, "lpre", npre),
                                  ("wf", flags, "lpre_flags", len(flags) // 2), ("ws", singles, "lpre_single", len(singles)),
                                  ("wb", alts, "lpre_alt", len(alts) // 4)):
        if data:
            body.append("static const uint16_t %s[] = {%s};" % (name, ",".join(map(str, data))))
            body.append("if (fl26_swiss_%s(%s, %d) != %d) { puts(\"loader refused %s\"); return 1; }" % (fn, name, count, count, fn))
    body.append('printf("%d %d", ZONE_CL, ZONE_EL); for (unsigned r = 1; r <= 16; r++) printf(" %d", zone_access(' + str(LPF) + ', r));')
    # lab 15/12/2026: the cup family of each place (zt_kind's key): Libertadores, its pre-round, Sudamericana
    body.append('printf(" %d %d %d", ZF_LIBERTADORES, ZF_LIBPRE, ZF_SUDAMERICANA); for (unsigned r = 1; r <= 16; r++) '
                '{ int f = 0; zone_access_f(' + str(LPF) + ', r, &f); printf(" %d", f); }')
    body.append('puts(""); return 0; }')
    with tempfile.TemporaryDirectory(prefix="fl26-argplaces-") as d:
        c, exe = os.path.join(d, "t.c"), os.path.join(d, "t.exe")
        open(c, "w", encoding="utf-8").write(head + "\n" + "\n".join(body) + "\n")
        subprocess.run([zig, "cc", "-O1", "-w", "-I", native, c, "-o", exe], check=True)
        out = subprocess.run([exe], capture_output=True, text=True, check=True).stdout.split()
    v = [int(x) for x in out]
    return v[0], v[1], v[2:18], v[18:21], v[21:37]


if len(sys.argv) > 1:
    world = sys.argv[1]
    L = open(world, encoding="utf-8-sig").read().splitlines()
    groups = [l for l in L if re.match(r"^uefa \d+ 0 3 %d$" % LPF, l) or re.match(r"^uefa %d [1-9]\d* 3 0$" % LPF, l)]
    check(len(groups) == 5, "Libertadores groups: 5 places of the LPF (3 champions, the table's 1st and 2nd): %s" % groups)
    check(not [l for l in L if re.match(r"^uefa %d \d+ 4 0$" % LPF, l)], "no classic qualifying line beside the modern phase 2")
    q = [t for l in L if l.startswith("lpre ") and re.search(r"\sfeed=8(\s|$)", l) for t in lpf_tokens(l)]
    s = [t for l in L if A.modern_suda(l) for t in lpf_tokens(l)]
    other = [t for l in L if (l.startswith("lpre ") or l.startswith("ccup ")) and not A.modern_suda(l)
             and not (l.startswith("lpre ") and re.search(r"\sfeed=8(\s|$)", l)) for t in lpf_tokens(l)]
    check(q == ["30:3"], "Libertadores phase 2: the 3rd (%s)" % q)
    check(s == ["30:%d" % r for r in range(4, 10)], "Copa Sudamericana: the six from the 4th (%s)" % s)
    check(not other, "no LPF place in another continental line (%s)" % other)
    check(len(groups) + len(q) + len(s) == 12, "12 places in all, the recipe's 5 + 1 + 6 (none added)")
    z = zones(world)
    if z is None:
        print("SKIPPED the zone strip: no zig")
    else:
        cl, el, v, (flib, fpre, fsud), fams = z
        want = [cl if r in (1, 2, 3) else el if 4 <= r <= 9 else -1 for r in range(1, 17)]
        show = lambda xs: " ".join("B" if x == cl else "O" if x == el else "-" if x == -1 else str(x) for x in xs)
        check(v == want, "the LPF's zone strip, rows 1-16: %s (wanted %s)" % (show(v), show(want)))
        wantf = [flib if r in (1, 2) else fpre if r == 3 else fsud if 4 <= r <= 9 else 0 for r in range(1, 17)]
        showf = lambda xs: " ".join("L" if x == flib else "P" if x == fpre else "S" if x == fsud else "-" if x == 0 else str(x) for x in xs)
        check(fams == wantf, "its cups, rows 1-16 (L Libertadores, P its pre-round, S Sudamericana): %s (wanted %s)" % (showf(fams), showf(wantf)))

print("%d FAILURE(S)" % fails if fails else "all checks passed")
sys.exit(1 if fails else 0)
