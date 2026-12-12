"""03/12/2026 (the user): each country's list in Competition Info in an order of hierarchy -- super cups, cups, the first division,
the second ... the regional / departmental levels last.  One list for every country (`sline fl26_swiss_ciorder <n> <reg...>`): a list
holds a single country's competitions, so the relative order is what counts and a name several countries share ("Copa de la Liga")
gets one place for all.  A name is matched exactly on the regulation (every regulation of that name); what is not here stays after."""
import os, struct
import pesdb, mkleague as M

ORDER = [
    # super cups
    "Supercopa Argentina", "Supercopa Internacional", "Recopa de Campeones", "Supercopa Uruguaya", "Supercopa Paraguay",
    "Supercopa de Chile", "Superliga", "Superliga BetPlay", "Supercopa Venezuela", "Recopa", "Supercopa Ecuador",
    # cups
    "Copa Argentina AXION", "Copa Federación", "Copa Santa Fe", "Copa AUF", "Copa Paraguay", "Copa San Isidro de Curuguaty",
    "Copa Chile", "Copa BetPlay", "Copa BetPlay Dimayor", "Copa Venezuela", "Copa Bolivia", "Copa Ecuador", "Tradición Copera",
    "Copa de la Liga",
    # first divisions
    "Liga Profesional de Fútbol", "Primera División", "Primera División Paraguay", "Liga de Primera", "Liga BetPlay DIMAYOR",
    "Liga FUTVE", "División Profesional", "Liga 1", "LigaPro Serie A",
    # second divisions
    "Primera Nacional", "Segunda División", "División Intermedia", "Primera B Chile", "Torneo BetPlay", "Liga FUTVE 2",
    "Copa Simón Bolívar", "Liga 2", "LigaPro Serie B",
    # third
    "Primera B Metropolitana (ARG)", "Torneo Federal A", "Primera Divisional C", "Primera B Metropolitana", "Primera B Nacional",
    "Segunda Profesional", "Primera C", "Tercera Interregional", "Liga 3", "Segunda Categoría",
    # fourth and below
    "Primera C (ARG)", "Torneo Promocional Amateur", "Divisional D", "Tercera A Chile", "Primera C1", "Tercera B",
    "Torneo Argentino del Interior", "Torneo Regional Federal Amateur",
    # the regional / departmental levels
    "Ligas de Santa Fe", "OFI", "Campeonato Nacional de Interligas", "Pre Copa - Ligas Departamentais", "Asociaciones ANFA Chile",
    "Ligas Departamentales de Bolivia", "Copa Perú",
]


def apply(root, log=print):
    regs = pesdb.wesys_unpack(open(os.path.join(root, "common", "etc", "pesdb", "CompetitionRegulation.bin"), "rb").read())
    by = {}
    for i in range(len(regs) // M.REG):
        r = regs[i * M.REG:(i + 1) * M.REG]
        n = r[M.R_NAME:M.R_NAME + 48].split(bytes(1))[0].decode("utf-8", "ignore")
        by.setdefault(n, []).append(struct.unpack_from("<H", r, M.R_ID)[0])
    out, miss = [], []
    for n in ORDER:
        if n in by:
            out += [x for x in by[n] if x not in out]
        else:
            miss.append(n)
    path = os.path.join(root, "fl26world.txt")
    lines = [l for l in open(path, encoding="utf-8").read().splitlines() if not l.startswith("sline fl26_swiss_ciorder ")]
    lines.append("sline fl26_swiss_ciorder %d %s" % (len(out), " ".join(str(x) for x in out)))
    open(path, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    log("list order: %d competition(s) in order%s" % (len(out), "; not found: " + ", ".join(miss) if miss else ""))
    return len(out)
