"""Club crests of the CONMEBOL pack from the Source Logos the collector (scrapling-test, Codex) downloaded (28/11/2026).

The collector's folders each hold `clubes.json` (id, name, Short name) and `imagens.json` (id, logo_status, logo_file); a crest found
there is written for the world's club of the same name (lbassets.club_crest: the three sizes, `e_<tid>_r*.png`). Names are matched
whole after folding case, accents and the words every club carries (club, deportivo ...); no fuzzy guess: what does not match is
listed in `faltam-escudos.csv` (next to the world file) for a manual search.
"""
import csv, glob, json, os, re, unicodedata

SRC = os.environ.get("FL26_CRESTS", r"C:\fl26\lab\scrapling-test\resultados")
GENERIC = {"club", "clube", "deportivo", "deportes", "de", "del", "la", "el", "los", "las", "futbol", "football", "fc", "cf", "cd", "ca", "sc", "sa",
           "atletico", "asociacion", "sociedad", "anonima", "social", "cultural", "y", "and", "the", "c", "a", "s"}


def fold(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return s.split()


def keys(name):
    t = fold(name)
    k = {" ".join(t)}
    core = [w for w in t if w not in GENERIC]
    if core:
        k.add(" ".join(core))
    return k


# the world's country ids (the plan's `country`) and the collector's folders
COUNTRY = {144: "argentina", 145: "bolivia", 147: "chile", 148: "colombia", 149: "ecuador", 150: "paraguay", 151: "peru", 152: "uruguai", 153: "venezuela"}


def country_of(base):
    p = base.replace("\\", "/").lower()
    for c in ("bolivia", "chile", "colombia", "ecuador", "paraguay", "peru", "venezuela"):
        if "/conmebol-complemento/" + c in p:
            return c
    if "/argentina-" in p:
        return "argentina"
    if p.endswith("/uruguai"):
        return "uruguai"
    return None


def index(src=SRC):
    """{country: {key: {files}}} of the crests downloaded (a key with two files is ambiguous: no match)"""
    by = {}
    for imf in glob.glob(os.path.join(src, "**", "imagens.json"), recursive=True):
        base = os.path.dirname(imf)
        ct = country_of(base)
        if not ct:
            continue
        try:
            ims = {x["id"]: x for x in json.load(open(imf, encoding="utf-8")) if x.get("entity_type") == "club" and x.get("logo_status") == "downloaded"}
            clubs = json.load(open(os.path.join(base, "clubes.json"), encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for c in clubs:
            im = ims.get(c["id"])
            if not im:
                continue
            f = os.path.join(base, im["logo_file"].replace("\\", os.sep))
            if not os.path.isfile(f):
                continue
            for nm in (c.get("name"), c.get("Name"), c.get("Short name")):
                for k in keys(nm or ""):
                    if k:
                        by.setdefault(ct, {}).setdefault(k, set()).add(f)
    return by


def match(by, country, name):
    """a name with a place in brackets ("Deportivo Municipal (Loreto)") only matches the same name: Lima's crest is not Loreto's"""
    for k in sorted(keys(name), key=len, reverse=True):
        fs = by.get(COUNTRY.get(country), {}).get(k)
        if fs and len(fs) == 1:
            return next(iter(fs))
    return None


# 30/11/2026: crests found by hand for a club id (escudosfc.com.br for Argentina: fl27/andes/escudos/argentina/instalar_escudosfc.py),
# <pais>/escudosfc_png/<tid>.png -- used before the name match
TID_DIR = os.environ.get("FL26_CRESTS_TID", "C:/fl26/lab/fl27/andes/escudos")


def by_tid(tid):
    # 01/12/2026: the TRFA 25/26 pack (trfa/, the Regional's own crests, matched on today's tids) before escudosfc
    f = os.path.join(TID_DIR, "trfa", "escudosfc_png", "%d.png" % tid)
    if os.path.isfile(f):
        return f
    for f in glob.glob(os.path.join(TID_DIR, "*", "escudosfc_png", "%d.png" % tid)):
        return f
    return None


# 01/12/2026: crests saved by the club's name as the game shows it (<pais>/karaipelota/<name>.png, the Interligas' leagues):
# the name survives a rebuilt world, a tid does not (the escudosfc crests went to the wrong clubs on 01/12)
NAME_DIRS = ("karaipelota", "por_nome")


def by_name(nm):
    for sub in NAME_DIRS:
        for f in glob.glob(os.path.join(TID_DIR, "*", sub, glob.escape(nm) + ".png")):
            return f
    return None


_UY = None


def uy_crest(league, nm):
    """04/12/2026: the Uruguayan crests already on disk, by (league, club) -- escudos/uruguai/por_liga.json
    (fl27/andes/indice_escudos_uy.py: manual, delaplatea, escudosdefutbol)"""
    global _UY
    if _UY is None:
        try:
            _UY = json.load(open(os.path.join(TID_DIR, "uruguai", "por_liga.json"), encoding="utf-8"))
        except (OSError, ValueError):
            _UY = {}
    f = _UY.get(league + "|" + nm)
    return f if f and os.path.isfile(f) else None


def apply(pl, root, base, log=print, write=True):
    import lbassets, mkcrests
    by = index()
    done = 0; missing = []
    for L in pl["leagues"]:
        names = L.get("club_names") or []; tids = L.get("teams") or []
        for i, nm in enumerate(names):
            tid = tids[i] if i < len(tids) else None
            if not tid or tid < mkcrests.FIRST_OURS or nm.startswith("Reserva "):
                continue
            if L["name"].startswith(("Clubes locales", "Clubes de las Ligas")):   # 28/11/2026: fictional clubs, a plain shield of their own
                if write:
                    from paraguai import crests_locais as CL
                    lbassets.club_crest(root, tid, CL.initials(nm), None, CL.kit(nm))
                done += 1
                continue
            f = (uy_crest(L["name"], nm) if L.get("country") == 152 else None) or by_name(nm) or by_tid(tid) or match(by, L.get('country'), nm)
            if not f and L["name"].startswith("Ligas Santafesinas"):   # 30/11/2026: no crest found -- a plain shield in its kit's colours
                if write:
                    from paraguai import crests_locais as CL
                    kits = L.get("club_kits") or []
                    lbassets.club_crest(root, tid, CL.initials(nm), None, (kits[i] if i < len(kits) and kits[i] else None) or CL.kit(nm))
                done += 1
                continue
            if f:
                if write:
                    lbassets.club_crest(root, tid, nm, f)
                done += 1
            else:
                missing.append((COUNTRY.get(L.get("country"), L.get("country")), L["name"], tid, nm))
    missing.sort(key=lambda x: (str(x[0]), x[1], x[3]))
    out = os.path.join(root, "faltam-escudos.csv")
    with open(out, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh, delimiter=";"); w.writerow(["pais", "liga", "tid", "clube"]); w.writerows(missing)
    try:
        import shutil
        shutil.copyfile(out, os.path.join(os.environ.get("FL26_LAB", "D:" + chr(92) + "FL26Lab"), "faltam-escudos.csv"))
    except OSError:
        pass
    log("conmebol crests: %d written, %d missing (%s)" % (done, len(missing), out))
    return done, missing
