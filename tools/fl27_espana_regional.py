"""Spain's regional football: one ladder per Tercera Federación group, with short Spanish names.

    python tools/fl27_espana_regional.py --spec tools/data/fl27_espana_regional.json
    python tools/fl27_ligas_newlife.py --root <world> --newlife <NewLife> --custom tools/data/fl27_espana_regional.json --apply
    python tools/fl27_espana_regional.py --fix --root <world> [--apply]

--spec writes the leagues to build: a Preferente where the community has none, then Primera, Segunda,
Tercera and Cuarta <community> (levels 7 to 10). NewLife's real regional clubs go to their level
(nl:<id>), invented clubs from the community's towns fill each league up to CLUBS. --fix renames the
Federación and Preferente leagues, hangs every Preferente under its Tercera Federación group and every
level under the one above, gives the regulations the league's name, sets tiers 6-10, and lets only the Preferente and the Primera promote: levels
8, 9 and 10 have no promotion for now (anexo de categorías regionales de fútbol de España).
"""

import argparse
import collections
import csv
import io
import json
import re
import shutil
import sys
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import mkleague as M
import pesdb

M.CID_WIDE = True

CLUBS = 12
LEVELS = ("Primera", "Segunda", "Tercera", "Cuarta")
PREFIX = ("CD", "UD", "Atlético", "CF")
TERCERA_FIRST = 1372

# Tercera Federación group: (community, existing Preferente league ids by name, towns)
GROUPS = {
    1: ("Galicia", {1396: "Preferente Galicia norte", 1397: "Preferente Galicia sur"},
        "Monforte|Viveiro|Ribadeo|Carballo|Betanzos|Noia|Cambados|Lalín|Verín|O Barco|Xinzo|Sarria|Chantada|Ordes|Burela|Padrón"),
    2: ("Asturias", {1403: "Preferente Asturias"},
        "Llanes|Cangas de Onís|Navia|Tineo|Pravia|Grado|Luarca|Villaviciosa|Pola de Siero|Mieres|Laviana|Cangas del Narcea|Salas|Noreña|Candás|Ribadesella"),
    3: ("Cantabria", {},
        "Reinosa|Castro Urdiales|Laredo|Santoña|Colindres|Ampuero|Cabezón de la Sal|Suances|Comillas|Ramales|Potes|Sarón|Renedo|Solares|Noja|Liérganes"),
    4: ("País Vasco", {1394: "Preferente País Vasco"},
        "Durango|Bermeo|Gernika|Amorebieta|Tolosa|Zarautz|Azpeitia|Hernani|Llodio|Amurrio|Ondarroa|Lekeitio|Mungia|Balmaseda|Oñati|Beasain"),
    5: ("Cataluña", {1404: "Preferente Cataluña"},
        "Vic|Manlleu|Igualada|Banyoles|Olot|Tàrrega|Berga|Ripoll|Valls|Amposta|Tortosa|Solsona|Balaguer|Calella|Blanes|Palafrugell"),
    6: ("Comunidad Valenciana", {1395: "Preferente Comunidad Valenciana"},
        "Alcoy|Ontinyent|Xàtiva|Gandia|Dénia|Vinaròs|Benicarló|Requena|Utiel|Villena|Elda|Novelda|Crevillent|Sueca|Alzira|Burriana"),
    7: ("Madrid", {1399: "Preferente Madrid 1", 1400: "Preferente Madrid 2"},
        "Aranjuez|Alcalá|Arganda|Collado Villalba|Torrelodones|Navalcarnero|Valdemoro|Pinto|Galapagar|Colmenar Viejo|Tres Cantos|San Martín de la Vega|Chinchón|Villaviciosa de Odón|Moralzarzal|Guadarrama"),
    8: ("Castilla y León", {},
        "Astorga|La Bañeza|Benavente|Toro|Medina del Campo|Aranda de Duero|Briviesca|Béjar|Ciudad Rodrigo|Arévalo|Cuéllar|El Espinar|Villablino|Bembibre|Almazán|Tordesillas"),
    9: ("Andalucía oriental", {1393: "Preferente Andalucía oriental"},
        "Motril|Baza|Almuñécar|Órgiva|Ronda|Nerja|Vélez-Málaga|Úbeda|Baeza|Andújar|Alcalá la Real|Huércal-Overa|Vera|Roquetas|Adra|Coín"),
    10: ("Andalucía occidental", {1392: "Preferente Andalucía occidental"},
         "Écija|Carmona|Osuna|Utrera|Marchena|Morón|Lucena|Priego|Puente Genil|Cabra|Ayamonte|Lepe|Moguer|Sanlúcar|Barbate|Chiclana"),
    11: ("Baleares", {},
         "Manacor|Inca|Felanitx|Sóller|Pollença|Alcúdia|Llucmajor|Sa Pobla|Santanyí|Campos|Ciutadella|Maó|Sant Antoni|Santa Eulària|Andratx|Calvià"),
    12: ("Canarias", {1398: "Preferente Las Palmas", 1401: "Preferente Tenerife"},
         "Arucas|Gáldar|Telde|Agüimes|Ingenio|Teror|Arrecife|Puerto del Rosario|La Orotava|Los Realejos|Icod|Güímar|Adeje|Los Llanos|Valverde|San Sebastián"),
    13: ("Murcia", {1405: "Preferente Murcia"},
         "Lorca|Cieza|Jumilla|Yecla|Caravaca|Mula|Totana|Alhama|Mazarrón|Águilas|Molina de Segura|Archena|Bullas|Calasparra|Torre Pacheco|San Javier"),
    14: ("Extremadura", {},
         "Plasencia|Coria|Navalmoral|Trujillo|Don Benito|Villanueva de la Serena|Zafra|Almendralejo|Jerez de los Caballeros|Olivenza|Llerena|Montijo|Miajadas|Moraleja|Fregenal|Azuaga"),
    15: ("Navarra", {1402: "Preferente Navarra"},
         "Tudela|Estella|Tafalla|Olite|Sangüesa|Alsasua|Lodosa|Corella|Cintruénigo|Peralta|Burlada|Villava|Huarte|Lesaka|Elizondo|Viana"),
    16: ("La Rioja", {},
         "Calahorra|Haro|Arnedo|Alfaro|Nájera|Santo Domingo|Ezcaray|Cervera|Autol|Rincón de Soto|Pradejón|Lardero|Villamediana|Albelda|Navarrete|Fuenmayor"),
    17: ("Aragón", {},
         "Barbastro|Monzón|Fraga|Jaca|Sabiñánigo|Binéfar|Calatayud|Ejea|Tarazona|Caspe|Alcañiz|Andorra|Utebo|Zuera|Borja|Calamocha"),
    18: ("Castilla-La Mancha", {1390: "Preferente Castilla-La Mancha 1", 1391: "Preferente Castilla-La Mancha 2"},
         "Puertollano|Valdepeñas|Manzanares|Tomelloso|Alcázar de San Juan|Villarrobledo|Hellín|Almansa|La Roda|Quintanar|Illescas|Torrijos|Sonseca|Tarancón|Sigüenza|Azuqueca"),
}
# NewLife 1.6 league -> (Tercera group, level: 0 Preferente, 1 Primera, 2 Segunda)
REAL = [
    (r"Regional Preferente Cantabria", 3, 0), (r"1ª Regional Castilla y León", 8, 0),
    (r"Regional Preferente Aragón", 17, 0), (r"Mallorca|Menorca|Ibiza", 11, 0),
    (r"Primera Extremeña", 14, 0), (r"Primera Catalana", 5, 1),
    (r"Primera Andaluza Gr\. (Cádiz|Huelva|Córdoba|Sevilla)", 10, 1),
    (r"Primera Andaluza Gr\. (Málaga|Granada|Almería|Jaén)|Melilla", 9, 1),
    (r"Lliga Comunitat Valenciana 1", 6, 1), (r"Primera Federación Valenciana", 6, 2),
    (r"División Honor Álava", 4, 1), (r"Regional Preferente Navarra", 15, 1),
]
FED = [(r"^Primera Federación Grupo ([12])$", lambda m: "Primera Federación " + "AB"[int(m[1]) - 1]),
       (r"^Segunda Federacion (\d+)$", lambda m: "Segunda Federación " + m[1]),
       (r"^Tercera Federacion (\d+)$", lambda m: "Tercera Federación " + m[1])]


def title(level, group):
    return "%s %s" % (level, GROUPS[group][0])


def write_spec(path, newlife):
    real = collections.defaultdict(list)
    for z in sorted(Path(newlife).glob("NewLife-*Europe*.zip")):
        with zipfile.ZipFile(z) as f:
            for r in csv.DictReader(io.TextIOWrapper(f.open("clubs.csv"), "utf-8-sig")):
                if r["country"] != "236" or r.get("in_game") not in ("", "0", "False", "false", None):
                    continue
                for pat, g, lv in REAL:
                    if re.search(pat, r["league"]):
                        real[g, lv].append("nl:" + r["newlife_id"])
                        break
    leagues = []
    for g, (name, prefs, towns) in GROUPS.items():
        towns = towns.split("|")
        ladder = ([] if prefs else ["Preferente"]) + list(LEVELS)
        for k, level in enumerate(ladder):
            lv = 0 if level == "Preferente" else LEVELS.index(level) + 1
            clubs = real.get((g, lv), [])[:16]
            prefix = "SD" if lv == 0 else PREFIX[lv - 1]
            n = 0
            while len(clubs) < CLUBS:
                clubs.append("%s %s" % (prefix, towns[(lv * 3 + n) % len(towns)]))
                n += 1
            leagues.append({"title": title(level, g), "tier": 5, "age": [18, 34], "invented": True, "clubs": clubs})
    Path(path).write_text(json.dumps({"country": 236, "leagues": leagues}, ensure_ascii=False, indent=1),
                          encoding="utf-8")
    print("%d ligas, %d clubes (%d reales de NewLife)" % (len(leagues), sum(len(l["clubs"]) for l in leagues),
                                                        sum(len(v) for v in real.values())))


def fix(root, apply):
    wf = Path(root) / "fl26world.txt"
    module_wf = Path(root).parent.parent / "modules/fl26world.txt"
    before = wf.read_bytes()
    bom = before[:3] == b"\xef\xbb\xbf"
    eol = "\r\n" if b"\r\n" in before else "\n"
    lines = before.decode("utf-8-sig").splitlines()
    rid_of = {}
    for l in lines:
        if l.startswith("league ") and " country=236 " in l:
            rid_of[l.split(" name=", 1)[1]] = int(l.split()[1])
    want, rename, into = {}, {}, collections.Counter()
    for g, (name, prefs, _t) in GROUPS.items():
        tercera = TERCERA_FIRST + g - 1
        top = list(prefs)
        for rid, new in prefs.items():
            rename[rid] = new
        if not prefs:
            rid = rid_of.get(title("Preferente", g))
            if rid is None:
                raise SystemExit("falta %s: crea antes las ligas" % title("Preferente", g))
            top = [rid]
        for rid in top:
            want[rid] = {"tier": 6, "above": tercera, "promote": 1, "demote": 1 if rid == top[0] else 0}
            into[tercera] += 1
        above = top[0]
        for k, level in enumerate(LEVELS):
            rid = rid_of.get(title(level, g))
            if rid is None:
                raise SystemExit("falta %s" % title(level, g))
            want[rid] = {"tier": 7 + k, "above": above, "promote": 1 if k == 0 else 0,
                         "demote": 1 if k == 0 else 0}
            above = rid
    for tercera, n in into.items():
        want[tercera] = {"demote": n}
    out, changed = [], 0
    for l in lines:
        if l.startswith("league ") and " country=236 " in l:
            rid = int(l.split()[1])
            head, nm = l.split(" name=", 1)
            for k, v in want.get(rid, {}).items():
                if re.search(r"\b%s=\d+" % k, head):
                    head = re.sub(r"\b%s=\d+" % k, "%s=%d" % (k, v), head)
                else:
                    head = head.replace(" promote=", " %s=%d promote=" % (k, v), 1)
            nm = rename.get(rid, nm)
            for pat, f in FED:
                m = re.match(pat, nm)
                if m:
                    nm = f(m)
            new = head + " name=" + nm
            if new != l:
                changed += 1
                print("  ", new[:170])
            l = new
        out.append(l)
    print("%d ligas cambiadas" % changed)
    regf = Path(root) / "common/etc/pesdb/CompetitionRegulation.bin"
    packed = regf.read_bytes()
    regs = bytearray(pesdb.wesys_unpack(packed))
    title_of = {}
    for l in out:
        m = re.match(r"league \d+ cid=(\d+) .*? country=236 .*? name=(.*)$", l)
        if m:
            title_of[int(m[1])] = m[2].strip()
    renamed = 0
    for o in range(0, len(regs), M.REG):
        t = title_of.get(M.reg_cid(regs, o))
        if t is None:
            continue
        names = {pesdb.cstr(bytes(regs[o + 0x14 + k * 115:o + 0x14 + (k + 1) * 115])) for k in range(20)} - {""}
        if names != {t}:
            M.put_names(regs, o, t)
            renamed += 1
    print("regulaciones renombradas como su liga: %d" % renamed)
    if not apply:
        print("ensayo: no se ha escrito nada")
        return
    bak = Path("D:/FL27-backups/espana-regional-" + time.strftime("%Y%m%d-%H%M%S"))
    bak.mkdir(parents=True)
    shutil.copy2(wf, bak / "fl26world.txt")
    shutil.copy2(regf, bak / "CompetitionRegulation.bin")
    new = pesdb.wesys_pack(bytes(regs), packed[:3])
    if pesdb.wesys_unpack(new) != bytes(regs):
        raise SystemExit("CompetitionRegulation no sobrevive el empaquetado")
    regf.write_bytes(new)
    text = (eol.join(out) + eol).encode("utf-8-sig" if bom else "utf-8")
    wf.write_bytes(text)
    if module_wf.exists():
        shutil.copy2(module_wf, bak / "modules-fl26world.txt")
        module_wf.write_bytes(text)
    print("escrito. respaldo:", bak)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--spec")
    ap.add_argument("--newlife", default="C:/Users/viarm/Downloads/Database Newlife")
    ap.add_argument("--fix", action="store_true")
    ap.add_argument("--root")
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if a.spec:
        write_spec(a.spec, a.newlife)
    if a.fix:
        fix(a.root, a.apply)


if __name__ == "__main__":
    main()
