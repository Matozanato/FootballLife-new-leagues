"""Escudos historicos por ano para los Clubes Clasicos creados (grupo 12).

    python tools/fl27_classic_year_crests.py --root <livecpk world> [--apply]

Usa el historial de FootyLogos (tools/fl27_assets/classic_crests/footylogos.json,
las fichas ya descargadas de sus clubes) para elegir, para cada equipo
"AAAA Club" de la carpeta 766, la version del escudo cuyo periodo incluye ese
ano.  La version actual (primary.since <= ano) se deja como esta.  Para los clubes
sin variante historica en FootyLogos se usa el catalogo curado
extra_crests.json (Logopedia, Wikimedia Commons, WorldSoccerPins, SeekLogo y
Wikipedia), que apunta a masters ya presentes en masters/.  Los clubes sin
ninguna variante verificable conservan el escudo que ya tenian.

Los PNG/SVG historicos se guardan como masters de 512 px en
tools/fl27_assets/classic_crests/masters/ y se escriben en
common/render/symbol/flag/e_<id>_r[_l|_ll].png a 128/256/512 px.  Respalda los
escudos que sustituye en D:/FL27-backups/classic-year-crests-<stamp>.
"""

import argparse
import io
import json
import re
import shutil
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import pesdb

ASSETS = HERE / "fl27_assets" / "classic_crests"
FOOTY_JSON = ASSETS / "footylogos.json"
EXTRA_JSON = ASSETS / "extra_crests.json"
MASTERS = ASSETS / "masters"
CHROME_PATHS = (
    r"C:/Program Files/Google/Chrome/Application/chrome.exe",
    r"C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
)

# nombre del club en Team.bin -> slug de FootyLogos
CLUB_SLUGS = {
    "AC Milan": "ac-milan",
    "AS Roma": "roma",
    "Ajax": "ajax",
    "Al Ahly": "al-ahly-sc",
    "Al Hilal": "al-hilal",
    "Al-Ain": "al-ain",
    "Al-Ittihad": "al-ittihad",
    "Al-Nassr": "al-nassr",
    "Al-Sadd": "al-sadd-sc",
    "América": "club-america",
    "América de Cali": "america-de-cali",
    "América de México": "club-america",
    "Arsenal": "arsenal",
    "Atlético Mineiro": "atletico-mineiro",
    "Atlético Nacional": "atletico-nacional",
    "Atlético de Madrid": "atletico-madrid",
    "Auckland City": "auckland-city-fc",
    "Bayer Leverkusen": "bayer-leverkusen",
    "Bayern Múnich": "bayern-munich",
    "Benfica": "sl-benfica",
    "Boca Juniors": "boca-juniors",
    "Bolívar": "bolivar",
    "Borussia Dortmund": "borussia-dortmund",
    "Borussia Mönchengladbach": "borussia-monchengladbach",
    "Chelsea": "chelsea",
    "Colo Colo": "colo-colo",
    "Corinthians": "corinthians",
    "Cruz Azul": "cruz-azul",
    "Cruzeiro": "cruzeiro",
    "Deportivo Guadalajara": "cd-guadalajara",
    "Deportivo La Coruña": "deportivo-la-coruna",
    "Deportivo Saprissa": "deportivo-saprissa",
    "ES Sétif": "es-setif",
    "Espérance de Tunis": "esperance-sportive-de-tunis",
    "Estrella Roja de Belgrado": "red-star-belgrade",
    "Estudiantes": "estudiantes-de-la-plata",
    "FC Barcelona": "fc-barcelona",
    "Galatasaray": "galatasaray",
    "Gamba Osaka": "gamba-osaka",
    "Grêmio": "gremio",
    "Guadalajara": "cd-guadalajara",
    "Guangzhou Evergrande": None,
    "Hamburgo": "hamburger-sv",
    "Independiente": "independiente",
    "Inter de Milán": "inter-milan",
    "Internacional": "sc-internacional",
    "Jeonbuk Hyundai Motors": "jeonbuk-hyundai-motors",
    "Juventus": "juventus",
    "Kashima Antlers": "kashima-antlers",
    "LDU Quito": "ldu-quito",
    "Liverpool": "liverpool-fc",
    "Mamelodi Sundowns": "mamelodi-sundowns",
    "Manchester City": "manchester-city",
    "Manchester United": "manchester-united",
    "Millonarios": "millonarios",
    "Moghreb Tétouan": None,
    "Monterrey": "monterrey",
    "Mónaco": "as-monaco",
    "Nacional": "nacional",
    "Napoli": "napoli",
    "Necaxa": "necaxa",
    "Olimpia": "olimpia",
    "Olympique de Lyon": "olympique-lyonnais",
    "Olympique de Marsella": "olympique-de-marseille-om",
    "Once Caldas": "once-caldas",
    "PSV Eindhoven": "psv-eindhoven",
    "Pachuca": "pachuca",
    "Palmeiras": "palmeiras",
    "Paris Saint-Germain": "paris-saint-germain-psg",
    "Parma": "parma",
    "Peñarol": "penarol",
    "Pohang Steelers": "pohang-steelers",
    "Porto": "fc-porto",
    "Raja Casablanca": "raja-casablanca",
    "Real Madrid": "real-madrid",
    "River Plate": "river-plate",
    "SS Lazio": "lazio",
    "San Lorenzo": "san-lorenzo",
    "Sanfrecce Hiroshima": "sanfrecce-hiroshima",
    "Santos": "santos-fc",
    "Schalke 04": "schalke-04",
    "Sevilla FC": "sevilla-fc",
    "Sporting Cristal": "sporting-cristal",
    "São Paulo": "sao-paulo",
    "TP Mazembe": None,
    "Tigres": "tigres-uanl",
    "Ulsan Hyundai": "ulsan-hd",
    "Universidad Católica": "universidad-catolica",
    "Universidad de Chile": "universidad-de-chile",
    "Urawa Red Diamonds": "urawa-red-diamonds",
    "Valencia": "valencia-cf",
    "Vasco da Gama": "vasco-da-gama",
    "Villarreal": "villarreal-cf",
    "Vélez Sarsfield": "velez-sarsfield",
    "Wolfsburgo": "vfl-wolfsburg",
    "Wydad Casablanca": "wydad-ac",
    "Étoile du Sahel": "etoile-sportive-du-sahel",
}


def parse_period(p):
    if not p:
        return None
    p = str(p).replace("–", "-").replace("—", "-").strip()
    m = re.match(r"^(\d{4})-(\d{4})$", p)
    if m:
        return int(m.group(1)), int(m.group(2))
    m = re.match(r"^(\d{4})$", p)
    if m:
        return int(m.group(1)), int(m.group(1))
    m = re.match(r"^(\d{3})0s(?:-(\d{4}))?$", p)
    if m:
        start = int(m.group(1)) * 10
        end = int(m.group(2)) if m.group(2) else start + 9
        return start, end
    return None


def load_footy():
    if not FOOTY_JSON.exists():
        raise SystemExit("falta %s" % FOOTY_JSON)
    return json.loads(FOOTY_JSON.read_text(encoding="utf-8"))


def load_extra():
    if not EXTRA_JSON.exists():
        return {}
    return json.loads(EXTRA_JSON.read_text(encoding="utf-8"))


def team_club_year(name):
    m = re.match(r"^(\d{4}) (.+)$", name.strip())
    if not m:
        return None
    return int(m.group(1)), m.group(2)


def classic_teams(root):
    db = root / "common/etc/pesdb"
    teams = pesdb.team_rows(pesdb.load("Team", db))
    ids = []
    for l in (root / "fl26world.txt").read_text(encoding="utf-8-sig").splitlines():
        if l.startswith("confsubteams "):
            for g, c, f, tids in re.findall(
                r"(\d+):(\d+):(\d+):([\d,]+)", l.split(None, 1)[1]
            ):
                if int(g) == 12 and int(f) == 766:
                    ids.extend(int(x) for x in tids.split(",") if x)
    out = []
    for tid in sorted(set(ids)):
        nm = teams[tid]["name"].strip()
        cy = team_club_year(nm)
        if cy:
            out.append((tid, nm, cy[0], cy[1]))
    return out


def choose_variant(j, year):
    """None: queda el escudo actual; (variant dict) si hay logo historico del ano"""
    if not j:
        return None
    prim = j.get("primary") or {}
    since = prim.get("since")
    if since and str(since).isdigit() and year >= int(since):
        return None
    hist, alt = [], []
    for v in j.get("variants") or []:
        if not isinstance(v, dict):
            continue
        kind = v.get("kind")
        if kind not in ("historical", "alternate"):
            continue
        per = parse_period(v.get("period"))
        files = v.get("files") or {}
        if not per or not isinstance(files, dict):
            continue
        url = files.get("png") or files.get("svg")
        if not url or not (per[0] <= year <= per[1]):
            continue
        item = (per[0], -(per[1] - per[0]), v.get("id"), v, url)
        (hist if kind == "historical" else alt).append(item)
    pool = hist or alt
    if not pool:
        return None
    pool.sort(key=lambda x: (x[0], x[1]))
    _, _, vid, v, url = pool[-1]
    return {
        "id": vid,
        "period": v.get("period"),
        "url": url,
        "is_svg": url.lower().split("?")[0].endswith(".svg"),
    }


def build_plan(root):
    footy = load_footy()
    extra = load_extra()
    plan = {}
    skipped = []
    for tid, name, year, club in classic_teams(root):
        slug = CLUB_SLUGS.get(club)
        got = choose_variant(footy.get(slug), year) if slug else None
        if got:
            got = dict(got)
            got.update(
                {"tid": tid, "name": name, "club": club, "year": year, "slug": slug}
            )
            plan[tid] = got
            continue
        ex = extra.get(str(tid))
        if ex:
            plan[tid] = {
                "tid": tid,
                "name": name,
                "club": club,
                "year": year,
                "period": ex.get("period", ""),
                "id": ex.get("source_file") or ex.get("source", "extra"),
                "source": ex.get("source", ""),
                "source_url": ex.get("source_url", ""),
                "master": ex["master"],
            }
            continue
        skipped.append(
            (
                tid,
                name,
                "sin slug" if not slug else "sin variante historica del ano",
            )
        )
    return plan, skipped


def master_path(e):
    if e.get("master"):
        return MASTERS / e["master"]
    return MASTERS / ("%s__%s.png" % (e["slug"], e["id"]))


def square_im(im, size):
    im = im.convert("RGBA")
    bbox = im.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
    if bbox:
        im = im.crop(bbox)
    k = size * 0.96 / max(im.width, im.height)
    im = im.resize(
        (max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS
    )
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(im, ((size - im.width) // 2, (size - im.height) // 2), im)
    return out


def ensure_masters(plan):
    MASTERS.mkdir(parents=True, exist_ok=True)
    for e in plan.values():
        if e.get("master") and not master_path(e).exists():
            raise SystemExit("falta master extra %s" % master_path(e))
    missing = [
        e for e in plan.values() if not e.get("master") and not master_path(e).exists()
    ]
    if not missing:
        return 0
    tmp = Path(tempfile.mkdtemp(prefix="fl27-crests-"))
    svg_jobs = []
    for e in missing:
        url = e["url"]
        if e["is_svg"]:
            svg_jobs.append(e)
            continue
        req = urllib.request.Request(
            url, headers={"User-Agent": "FL27ModTool/1.0 (local offline mod)"}
        )
        data = urllib.request.urlopen(req, timeout=30).read()
        im = Image.open(io.BytesIO(data))
        square_im(im, 512).save(master_path(e))
    if svg_jobs:
        from playwright.sync_api import sync_playwright

        exe = next((p for p in CHROME_PATHS if Path(p).exists()), None)
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path=exe, headless=True)
            pg = b.new_page(viewport={"width": 512, "height": 512})
            for e in svg_jobs:
                r = pg.goto(e["url"], wait_until="load")
                if r is None or r.status >= 400:
                    b.close()
                    shutil.rmtree(tmp, ignore_errors=True)
                    raise SystemExit("no se pudo abrir SVG %s" % e["url"])
                png = tmp / ("%s__%s.png" % (e["slug"], e["id"]))
                pg.screenshot(path=str(png), omit_background=True)
                square_im(Image.open(png), 512).save(master_path(e))
            b.close()
    shutil.rmtree(tmp, ignore_errors=True)
    return len(missing)


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    root = Path(a.root)
    plan, skipped = build_plan(root)
    print(
        "Clubes Clasicos: %d equipos -> %d con escudo historico, %d quedan con el actual"
        % (len(plan) + len(skipped), len(plan), len(skipped))
    )
    byclub = {}
    for e in plan.values():
        byclub.setdefault(e["club"], []).append((e["year"], e["period"], e["id"]))
    for club in sorted(byclub):
        print(" ", club, sorted(byclub[club]))
    if not a.apply:
        print("ensayo: no se ha escrito nada")
        return 0
    made = ensure_masters(plan)
    flagdir = root / "common/render/symbol/flag"
    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = Path(r"D:/FL27-backups") / ("classic-year-crests-" + stamp)
    (bak / "flag").mkdir(parents=True, exist_ok=True)
    for tid in plan:
        for suf in ("_r", "_r_l", "_r_ll"):
            p = flagdir / ("e_%06d%s.png" % (tid, suf))
            if p.exists():
                shutil.copy2(p, bak / "flag" / p.name)
    for e in plan.values():
        master = Image.open(master_path(e)).convert("RGBA")
        for suf, px in (("_r", 128), ("_r_l", 256), ("_r_ll", 512)):
            out = master if px == 512 else master.resize((px, px), Image.LANCZOS)
            out.save(flagdir / ("e_%06d%s.png" % (e["tid"], suf)))
    (bak / "manifest.json").write_text(
        json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    print("masters nuevos:", made, "| respaldo:", bak)
    return 0


if __name__ == "__main__":
    sys.exit(main())
