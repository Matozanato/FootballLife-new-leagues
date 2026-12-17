"""Paraguay's competition emblems (01/12/2026): the APF's logos (Copa de Primera, Intermedia, Primera B, Primera C, Copa Paraguay, Supercopa),
cleaned in data/logos (originals in data/logos/orig), into the world's emblemLc with the Argentine writer.  Run last (tools/conmebol), when every
competition has its record.  Only Paraguay's competitions are touched: the leagues of country 150 in the plan and the cups coded FL_PAR_*; each
gets the logo whose name its regulation's name starts with (the Repechaje and the promedio's play-off wear their league's).

SCALE: the share of the frame each logo fills, so that all look the same size -- fitted by the longer side a wide logo (Intermedia) looked
much bigger than a tall narrow one (Copa Paraguay); the shares make sqrt(covered area) x share about 0.58 for each (the Supercopa, a thin
open drawing, at the 0.95 cap)."""
import os, math
from PIL import Image
import pesdb, mkleague as M
from argentina import emblems

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "logos")
# regulation name (its start) -> logo; the longer starts first
BY_NAME = [("Primera B Nacional", "py_ufi.png"), ("B Nacional", "py_ufi.png"), ("Pre Copa", "py_ufi.png"), ("Copa San Isidro", "py_san_isidro.png"), ("Primera B Metropolitana", "py_primera_b.png"), ("Primera División Paraguay", "py_primera.png"),
           ("División Intermedia", "py_intermedia.png"), ("Primera C", "py_primera_c.png"), ("Supercopa Paraguay", "py_supercopa.png"),
           ("Copa Paraguay", "py_copa_paraguay.png"), ("Campeonato Nacional de Interligas", "py_interligas.png"),
           ("Interligas Zona", "py_interligas.png")]
SCALE = {"py_copa_paraguay.png": 0.95, "py_intermedia.png": 0.81, "py_primera.png": 0.82, "py_primera_b.png": 0.95, "py_primera_c.png": 0.88,
         "py_supercopa.png": 0.95, "py_interligas.png": 0.86, "py_san_isidro.png": 0.86, "py_ufi.png": 0.76}


def apply(pl, root, base, log=print):
    d = os.path.join(root, "common", "etc", "pesdb")
    regs = pesdb.wesys_unpack(open(os.path.join(d, "CompetitionRegulation.bin"), "rb").read())
    comp = pesdb.wesys_unpack(open(os.path.join(d, "Competition.bin"), "rb").read())
    ours = {L["cid"] for L in pl["leagues"] if L.get("country") == 150}
    for i in range(len(comp) // M.COMP):
        x = comp[i * M.COMP:(i + 1) * M.COMP]
        if x[M.CODE_OFF:M.COMP].startswith(b"FL_PAR_"):
            ours.add(M.comp_cid(x))
    emb = {}
    for i in range(len(regs) // M.REG):
        r = regs[i * M.REG:(i + 1) * M.REG]
        c = M.reg_cid(r)
        if c not in ours or c in emb:
            continue
        n = r[M.R_NAME:M.R_NAME + 48].split(bytes([0]))[0].decode("utf-8", "ignore")
        f = next((f for k, f in BY_NAME if n.startswith(k)), None)
        dep = n[len("Pre Copa "):] if n.startswith("Pre Copa ") else ""   # 01/12/2026: a department's league wears its federation's crest
        if dep and os.path.isfile(os.path.join(HERE, "federacoes", dep + ".png")):
            f = "federacoes/" + dep + ".png"
        if f and os.path.isfile(os.path.join(HERE, f)):
            emb[c] = f
    emblems.SCALE.update(SCALE)
    for f in set(emb.values()) - set(SCALE):   # the federations' crests: the same visible size as the rest (sqrt(area) x share ~ 0.58)
        im = emblems.square(emblems.clear(Image.open(os.path.join(HERE, f)).convert("RGBA")))
        a = im.getchannel("A").tobytes()
        emblems.SCALE[f] = round(min(0.95, 0.58 / math.sqrt(max(0.05, sum(1 for v in a if v > 100) / len(a)))), 2)
    emblems.write(root, emb, log, src_dir=HERE)
    log("paraguai: %d emblem(s): %s" % (len(emb), ", ".join("%d %s" % (c, os.path.basename(f)[:-4].replace("py_", "")) for c, f in sorted(emb.items()))))
