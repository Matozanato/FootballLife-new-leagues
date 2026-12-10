"""Uruguay's competition emblems (27/11/2026): the AUF's own logos (Liga AUF Uruguaya, Segunda Profesional, Primera C, Divisional D, Copa AUF) and the
OFI's two cups (Copa Nacional de Clubes, de Selecciones), into the world's emblemLc with the Argentine writer.  Run last (tools/conmebol), when every
competition has its record: the cid of each is found by its name in the Uruguayan region."""
import os
import pesdb, mkleague as M
from argentina import emblems

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "logos")
# competition name (the regulation's) -> logo; every competition of that name in the region gets it
BY_NAME = {"Primera Divisi\u00f3n": "uy_primera.png", "Segunda Divisi\u00f3n": "uy_segunda.png", "Primera Divisional C": "uy_primera_c.png",
           "Divisional D": "uy_divisional_d.png", "Copa AUF": "uy_copa_auf.png", "Copa AUF - Grupos": "uy_copa_auf.png",
           "Copa AUF - Rota amadora": "uy_copa_auf.png", "Copa Nacional - Divisional A": "uy_copa_clubes.png", "Copa Nacional A - Grupos": "uy_copa_clubes.png",
           "Copa Nacional - Divisional B": "uy_copa_clubes.png", "Copa Nacional B - Grupos": "uy_copa_clubes.png",
           "Copa Nacional de Selecciones": "uy_copa_selecciones_ofi.png", "Supercopa Uruguaya": "uy_supercopa.png", "Copa de la Liga": "uy_copa_liga_auf.png",
           # 04/12/2026: the user's logos -- the Intermedio's two series and the Copa Nacional de Selecciones' nine (one card each, from one sheet)
           "Torneo Intermedio Serie A": "uy_intermedio_a.png", "Torneo Intermedio Serie B": "uy_intermedio_b.png",
           "Sel Sur A": "uy_sel_sur_a.png", "Sel Sur B": "uy_sel_sur_b.png", "Sel Sur C": "uy_sel_sur_c.png",
           "Sel Litoral Norte": "uy_sel_litoral_norte.png", "Sel Litoral A": "uy_sel_litoral_a.png", "Sel Litoral B": "uy_sel_litoral_b.png",
           "Sel Este A": "uy_sel_este_a.png", "Sel Este B": "uy_sel_este_b.png", "Sel Este C": "uy_sel_este_c.png"}
# 02/12/2026 (the user): the Supercopa, the Copa de la Liga and the Selecciones' new logo (fl27/logo/recebidos-2026-12-02); each OFI league
# wears its department league's logo (delaplatea.com.uy, logos_ligas), the Interior ones and the OFI's own phases the OFI's (ofi.png)
OFI_DIR = "ofi"


def ofi_logo(n):
    import unicodedata
    if not n.startswith("OFI "):
        return None
    if " Interior" in n or n.startswith("OFI - ") or " - " in n:
        return OFI_DIR + "/ofi.png"
    dep = n[4:].replace(" Capital", "")
    for suf in (" A", " B"):
        if dep.endswith(suf):
            dep = dep[:-2]
    k = unicodedata.normalize("NFKD", dep).encode("ascii", "ignore").decode().lower().replace(" ", "_")
    return OFI_DIR + "/" + k + ".png"
REGION_OF = "Divisional D"          # a name only the Uruguayan region has


def apply(pl, root, base, log=print):
    d = os.path.join(root, "common", "etc", "pesdb")
    regs = pesdb.wesys_unpack(open(os.path.join(d, "CompetitionRegulation.bin"), "rb").read())
    comp = pesdb.wesys_unpack(open(os.path.join(d, "Competition.bin"), "rb").read())
    region = {M.comp_cid(comp[i * M.COMP:(i + 1) * M.COMP]): comp[i * M.COMP + M.REGION_OFF] for i in range(len(comp) // M.COMP)}
    named = []
    for i in range(len(regs) // M.REG):
        r = regs[i * M.REG:(i + 1) * M.REG]
        named.append((r[M.R_NAME:M.R_NAME + 48].split(bytes([0]))[0].decode("utf-8", "ignore"), M.reg_cid(r)))
    rg = next((region.get(c) for n, c in named if n == REGION_OF), None)
    if rg is None:
        log("uruguai: emblems -- no region found (no '%s'): none written" % REGION_OF)
        return
    emb = {c: BY_NAME[n] for n, c in named if n in BY_NAME and region.get(c) == rg}
    for n, c in named:
        f = ofi_logo(n)
        if f and c not in emb and region.get(c) == rg and os.path.isfile(os.path.join(HERE, f)):
            emb[c] = f
    import math
    from PIL import Image
    for f in set(emb.values()) - set(emblems.SCALE):   # the new ones the same visible size as the rest (as the Paraguayan ones)
        im = emblems.square(emblems.clear(Image.open(os.path.join(HERE, f)).convert("RGBA")))
        a = im.getchannel("A").tobytes()
        emblems.SCALE[f] = round(min(0.95, 0.58 / math.sqrt(max(0.05, sum(1 for v in a if v > 100) / len(a)))), 2)
    for f in set(emb.values()):   # 04/12/2026: the Selecciones' series (transparent, a soft glow): by their area they came out small
        if f.startswith("uy_sel_"):
            emblems.SCALE[f] = 0.9
    emblems.EDGE.update({"uy_supercopa.png": (("b_",), (235, 235, 235)), "uy_copa_selecciones_ofi.png": (("b_",), (235, 235, 235)),
                         "uy_copa_liga_auf.png": (("", "w_"), (40, 40, 60)),
                         "uy_intermedio_a.png": (("b_",), (235, 235, 235)), "uy_intermedio_b.png": (("b_",), (235, 235, 235)),
                         **{f: (("b_",), (235, 235, 235)) for f in set(emb.values()) if f.startswith("uy_sel_")}})   # 04/12/2026 v2 (colour bands): the dark "COPA NACIONAL" on the dark tiles   # dark blue on the dark tiles
    emblems.write(root, emb, log, src_dir=HERE)
    log("uruguai: %d emblem(s) of the region %s" % (len(emb), rg))
