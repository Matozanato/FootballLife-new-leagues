"""Competition emblems of Bolivia, Colombia, Peru and Venezuela (01/12/2026): the 8 logos of the Codex's delivery
(C:/fl26/lab/entregas/emblemas-federacoes-2026-12-01) the user approved after checking they are current -- the league's own mark
or its federation's crest, no expired sponsor (the Copa Tigo, the Liga 1 Betsson and the Simon Bolivar 2020 were left out).
Written with the Argentine writer (argentina/emblems), the same visible size each (sqrt(covered area) x share ~ 0.58, as the
Paraguayan ones).  Run after every country has its records (tools/conmebol/__init__).

  Colombia   Liga BetPlay DIMAYOR (the game's comp) and its phases LI1/LI2  -> co_liga_betplay
             Torneo BetPlay and its phases                                  -> co_torneo_betplay
             Primera C, its groups and phases                               -> co_difutbol
  Peru       Liga 2 and its groups / play-offs                              -> pe_liga2
             Liga 3 and its phases (the FPF's)                              -> pe_fpf
             the Copa Peru: the departmentals and the Etapa Nacional        -> pe_copa_peru
  Venezuela  Liga FUTVE and its phases (not the Liga FUTVE 2)               -> ve_liga_futve
  Bolivia    the departmental leagues (Primera A / B of each association)   -> bo_fbf
"""
import os, math
from PIL import Image
import pesdb, mkleague as M
from argentina import emblems

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "logos")
PREFIX = {"CHILE_": 147, "FL_CHI_": 147, "FL_ECU_": 149, "FL_BOL_": 145, "FL_COL_": 148, "COLOMBIA_": 148, "FL_PER_": 151, "FL_VEN_": 153}
LIGA_A = ("COLOMBIA_D1_LEAGUE", "FL_COL_CLI", "FL_COL_CLQ", "FL_COL_CLF")


def _slug(n):
    import unicodedata
    return unicodedata.normalize("NFKD", n).encode("ascii", "ignore").decode().lower().replace(" ", "_")


def _edge(im):
    """the outline a crest needs: its rim's brightness -- a light rim fades on the light tiles, a dark one on the dark tile"""
    a, px = im.getchannel("A").load(), im.convert("RGB").load()
    w, h = im.size
    rim = [px[x, y] for y in range(h) for x in range(w) if a[x, y] > 200 and any(0 <= x + dx < w and 0 <= y + dy < h and a[x + dx, y + dy] < 60
           for dx, dy in ((4, 0), (-4, 0), (0, 4), (0, -4)))]
    if not rim:
        return None
    lum = sum(0.3 * r + 0.59 * g + 0.11 * b for r, g, b in rim) / len(rim)
    return (("", "w_"), (40, 40, 60)) if lum > 190 else (("b_",), (235, 235, 235)) if lum < 90 else None


NAMED = {"Liga Profesional - Trofeo de Campeones": "ar_trofeo_campeones.png", "Liga Profesional - Trofeo - desempate": "ar_trofeo_campeones.png",   # 02/12/2026: the user's Argentine logos, by exact name
         "Copa Federación": "ar_copa_federacion.png", "Copa Federación - Zonas": "ar_copa_federacion.png",
         "Copa Santa Fe": "ar_copa_santa_fe.png", "Ligas de Santa Fe": "ar_ligas_santa_fe.png",
         "OFI": "uy_ofi.png", "Copa Perú": "pe_copa_peru.png", "Departamentais": "pe_copa_peru.png",   # 03/12/2026: the list entries
         "Segunda Categoría": "ec_ascenso_ecuador.png", "Provinciais": "ec_ascenso_ecuador.png",
         "Liga Regional del Sud - Supercopa": "ar_supercopa_regional_sud.png",
         "Liga Departamental San Martín - Supercopa": "ar_supercopa_san_martin.png"}


def pick(country, code, name):
    if country == 145 and name.startswith("División Profesional"):   # 04/12/2026: the user's logo (and its indirect relegation)
        return "bo_division_profesional.png"
    if country == 145:   # 02/12/2026: the user's cup logos (Copa Paceña = the Copa Bolivia)
        if name.startswith("Copa Simón Bolívar"):
            return "bo_copa_simon_bolivar.png"
        if name.startswith("Copa Bolivia"):
            return "bo_copa_bolivia.png"
    if country == 147:   # 02/12/2026: the user's Chilean cup logos
        if name.startswith("Copa Chile"):
            return "cl_copa_chile.png"
        if name.startswith("Copa de la Liga"):
            return "cl_copa_liga.png"
        if name.startswith("Supercopa"):
            return "cl_supercopa.png"
        # 04/12/2026: the user's league logos (Liga de Ascenso = the Primera B, Liga de Segunda, Tercera A, Tercera B Norte/Sur, ANFA)
        if name.startswith("Primera B Chile"):
            return "cl_primera_b.png"
        if name.startswith("Segunda"):
            return "cl_segunda.png"
        if name.startswith("Tercera A"):
            return "cl_tercera_a.png"
        if name.startswith("Tercera B Sur"):
            return "cl_tercera_b_sur.png"
        if name.startswith("Tercera B"):
            return "cl_tercera_b_norte.png"
        if name.startswith("Asociaciones ANFA"):
            return "cl_anfa.png"
    if country == 148:   # 02/12/2026: the user's Copa BetPlay and Superliga BetPlay
        if name.startswith("Copa BetPlay"):
            return "co_copa_betplay.png"
        if name.startswith("Superliga"):
            return "co_superliga_betplay.png"
    if country == 148:
        if code in LIGA_A:
            return "co_liga_betplay.png"
        if name.startswith("Torneo BetPlay"):
            return "co_torneo_betplay.png"
        if name.startswith("Primera C"):
            return "co_difutbol.png"
    if country == 149:   # 02/12/2026: Ecuador, the user's logos (the provincial leagues and the Ascenso Nacional: none yet)
        if name.startswith("Supercopa"):
            return "ec_supercopa.png"
        if name.startswith("Copa de la Liga"):
            return "ec_copa_liga.png"
        if name.startswith("Copa Ecuador"):
            return "ec_copa_ecuador.png"
        if name.startswith(("LigaPro Serie A", "Serie A ")):
            return "ec_ligapro.png"
        if name.startswith(("LigaPro Serie B", "Serie B ")):
            return "ec_ligapro2.png"
        if name.startswith("Ascenso Nacional"):   # 03/12/2026: the user's logo, the Ascenso and its groups / quadrangulars / final
            return "ec_ascenso_nacional.png"
        if name.startswith("Provincial "):   # 02/12/2026: the 22 associations (graderiolocal, 512 px, entregas/equador-escudos-pes21)
            return "ec_prov_%s.png" % _slug(name[len("Provincial "):])
    if country == 151:   # 02/12/2026: the user's logos (fl27/logo/recebidos-2026-12-02)
        if name.startswith(("Liga 1 - Copa de la Liga", "Copa de la Liga")):
            return "pe_copa_liga.png"
        if name == "Liga 1" or name.startswith("Liga 1 - "):
            return "pe_liga1.png"
        if name.startswith("Tradición Copera"):
            return "pe_tradicion_copera.png"
        if name.startswith("Recopa"):
            return "pe_recopa.png"
        if name.startswith("Liga 2"):
            return "pe_liga2.png"
        if name.startswith("Liga 3"):
            return "pe_fpf.png"
        if name.startswith(("Departamental ", "Etapa Nacional")):
            return "pe_copa_peru.png"
    if country == 153 and (name == "Liga FUTVE" or name.startswith("Liga FUTVE - ")):
        return "ve_liga_futve.png"
    if country == 153:   # 02/12/2026: the user's logos (fl27/logo/recebidos-2026-12-02); the Liga FUTVE 3 is not in the world
        if name.startswith("Liga FUTVE 2"):
            return "ve_liga_futve2.png"
        if name.startswith("Supercopa Venezuela"):
            return "ve_supercopa.png"
        if name.startswith("Copa Venezuela"):
            return "ve_copa_venezuela.png"
    if country == 145 and name.startswith("Provincial "):   # 04/12/2026: each department's association crest (escudosfutbolivia.blogspot.com, the blog's frame taken off)
        return "bo_assoc_%s.png" % _slug(name[len("Provincial "):])
    if country == 145 and (code == "FL_BOL_DEP" or name.startswith(("Primera A ", "Primera B "))):
        return "bo_fbf.png"
    return None


def apply(pl, root, base, log=print):
    d = os.path.join(root, "common", "etc", "pesdb")
    regs = pesdb.wesys_unpack(open(os.path.join(d, "CompetitionRegulation.bin"), "rb").read())
    comp = pesdb.wesys_unpack(open(os.path.join(d, "Competition.bin"), "rb").read())
    country = {L["cid"]: L.get("country") for L in pl["leagues"] if L.get("country") in (145, 147, 148, 149, 151, 153)}
    code = {}
    for i in range(len(comp) // M.COMP):
        x = comp[i * M.COMP:(i + 1) * M.COMP]
        c = M.comp_cid(x)
        code[c] = x[M.CODE_OFF:M.COMP].split(bytes([0]))[0].decode("latin1", "ignore")
        for p, ct in PREFIX.items():
            if code[c].startswith(p):
                country.setdefault(c, ct)
    emb = {}
    for i in range(len(regs) // M.REG):
        r = regs[i * M.REG:(i + 1) * M.REG]
        c = M.reg_cid(r)
        if c in emb:
            continue
        if c not in country:
            n = r[M.R_NAME:M.R_NAME + 48].split(bytes([0]))[0].decode("utf-8", "ignore")
            if n in NAMED and os.path.isfile(os.path.join(HERE, NAMED[n])):
                emb[c] = NAMED[n]
            continue
        n = r[M.R_NAME:M.R_NAME + 48].split(bytes([0]))[0].decode("utf-8", "ignore")
        f = NAMED.get(n) or pick(country[c], code.get(c, ""), n)
        if f and os.path.isfile(os.path.join(HERE, f)):
            emb[c] = f
    for f in set(emb.values()):   # the same visible size as the rest
        im = emblems.square(emblems.clear(Image.open(os.path.join(HERE, f)).convert("RGBA")))
        a = im.getchannel("A").tobytes()
        emblems.SCALE[f] = round(min(0.95, 0.58 / math.sqrt(max(0.05, sum(1 for v in a if v > 100) / len(a)))), 2)
    for f in ("ec_ascenso_nacional.png", "ec_ascenso_ecuador.png"):   # 03/12/2026 (the user): bold gold, they looked bigger than the rest
        if f in emblems.SCALE:
            emblems.SCALE[f] = 0.78
    emblems.EDGE.update({"ve_supercopa.png": (("b_",), (235, 235, 235)), "ve_liga_futve.png": (("b_",), (235, 235, 235)),
                         **{f: (("b_",), (235, 235, 235)) for f in ("ec_supercopa.png", "ec_copa_liga.png", "ec_copa_ecuador.png", "ec_ligapro.png", "ec_ligapro2.png", "pe_liga1.png", "pe_copa_liga.png", "pe_tradicion_copera.png", "pe_recopa.png")}})
    for f in set(emb.values()):
        if f.startswith(("ec_prov_", "bo_copa_", "cl_", "ar_", "ec_ascenso", "uy_ofi", "co_copa_", "co_superliga")):
            e = _edge(Image.open(os.path.join(HERE, f)).convert("RGBA").resize((256, 256)))
            if e:
                emblems.EDGE[f] = e
    emblems.EDGE["ar_copa_federacion.png"] = (("", "w_"), (40, 40, 60))   # its white lettering faded on the light tiles
    emblems.EDGE["cl_anfa.png"] = (("b_",), (235, 235, 235))   # 04/12/2026: its black lettering faded on the dark tiles
    emblems.write(root, emb, log, src_dir=HERE)
    by = {}
    for c, f in emb.items():
        by.setdefault(f[:-4], []).append(c)
    log("conmebol: %d emblem(s) of Bolivia, Colombia, Peru, Venezuela: %s" % (len(emb), "; ".join("%s %d" % (k, len(v)) for k, v in sorted(by.items()))))


# 04/12/2026 (the user): "the phases left without a logo take the logo of the main competition they belong to" -- a competition still on the
# drawn badge (initials on a shield: leaguebuilder.pictures) gets its parent's six files; the parent is found by its name, in the same region:
# an explicit one below, else the name with its zone / phase / number taken off ("Regional Norte Zona 4" -> "Regional Norte").
import re, shutil
PARENT = {"Competencia Serie A": "Segunda División", "Competencia Serie B": "Segunda División",
          "C Inicial Serie B": "Primera Divisional C", "C Inicial Serie C": "Primera Divisional C", "C Torneo Final": "Primera Divisional C"}
DRAWN = 33806   # the drawn badge's opaque pixels at 256 px (every one the same shield)
TAIL = re.compile(r"\s+(Zona \w+|2ª fase|Reválida|\d+)$")


def _drawn(f):
    if not os.path.isfile(f):
        return True
    a = Image.open(f).convert("RGBA").getchannel("A").tobytes()
    return sum(1 for v in a if v > 128) == DRAWN


def inherit(root, log=print):
    d = os.path.join(root, "common", "etc", "pesdb")
    E = os.path.join(root, "common", "render", "symbol", "emblemLc")
    regs = pesdb.wesys_unpack(open(os.path.join(d, "CompetitionRegulation.bin"), "rb").read())
    comp = pesdb.wesys_unpack(open(os.path.join(d, "Competition.bin"), "rb").read())
    region = {M.comp_cid(comp[i * M.COMP:(i + 1) * M.COMP]): comp[i * M.COMP + M.REGION_OFF] for i in range(len(comp) // M.COMP)}
    name, cid_of = {}, {}
    for i in range(len(regs) // M.REG):
        r = regs[i * M.REG:(i + 1) * M.REG]
        c = M.reg_cid(r)
        n = r[M.R_NAME:M.R_NAME + 48].split(bytes([0]))[0].decode("utf-8", "ignore")
        name.setdefault(c, n)
        cid_of.setdefault((n, region.get(c)), c)
    done = []
    for c, n in sorted(name.items()):
        f = os.path.join(E, "emb_%04d_l.png" % c)
        if not os.path.isfile(f) or not _drawn(f):
            continue
        p, seen = PARENT.get(n), 0
        if not p:
            p = n
            while TAIL.search(p) and seen < 3:
                p = TAIL.sub("", p); seen += 1
            if p == n:
                continue
        pc = cid_of.get((p, region.get(c)))
        if pc is None or pc == c or _drawn(os.path.join(E, "emb_%04d_l.png" % pc)):
            continue
        for pre in ("", "b_", "w_"):
            for suf in ("l", "ll"):
                src = os.path.join(E, "emb_%04d_%s%s.png" % (pc, pre, suf))
                if os.path.isfile(src):
                    shutil.copyfile(src, os.path.join(E, "emb_%04d_%s%s.png" % (c, pre, suf)))
        done.append("%s <- %s" % (n, p))
    log("conmebol: %d phase(s) with their main competition's emblem%s" % (len(done), (": " + "; ".join(done)) if done else ""))
    return done
