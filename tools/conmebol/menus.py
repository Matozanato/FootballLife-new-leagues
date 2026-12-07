"""02/12/2026 (the user's prints): Competition Info's lists without loose items, run after every country has its records.

  Uruguay  an "OFI" entry: the Copa Nacional (Divisional A, B), the Copa Nacional de Selecciones and the "OFI - Ligas Departamentais"
           entry (a level below it, as the Ecuador's Segunda Categoria)
  Peru     a "Copa Peru" entry: the Etapa Nacional and a "Departamentais" entry over the 25 departmental leagues
  names    a league whose first group stands for the others (its zones are L1/R1 pages of its table) loses the group from its name:
           "Primera C Grupo 1" -> "Primera C", "Liga FUTVE 2 Occidental" -> "Liga FUTVE 2", "Tercera Interregional 1" ->
           "Tercera Interregional", "Segunda Profesional Norte" -> "Segunda Profesional", "Tercera B Norte" -> "Tercera B"
           (the regulation's name, the list's and the table's title; the first page keeps the group's name by lpname)
The entries are competitions of their own code (FL_MNU_): a run again takes them out first (andeskit.Kit)."""
import os, struct
import mkleague as M
import andeskit as K

CODE = "FL_MNU_"
RENAME = {"Primera C Grupo 1": "Primera C", "Liga FUTVE 2 Occidental": "Liga FUTVE 2", "Tercera Interregional 1": "Tercera Interregional",
          "Segunda Profesional Norte": "Segunda Profesional", "Tercera B Norte": "Tercera B"}
UY_OFI = ["Copa Nacional - Divisional A", "Copa Nacional - Divisional B", "Copa Nacional de Selecciones", "OFI - Ligas Departamentais"]
PE_NAC = "Etapa Nacional"
PE_DEP = "Departamental "


def _name(r):
    return r[M.R_NAME:M.R_NAME + 48].split(bytes(1))[0].decode("utf-8", "ignore")


def _rid(r):
    return struct.unpack_from("<H", r, M.R_ID)[0]


def apply(pl, root, base, log=print):
    kit = K.Kit(pl, root, base, log, CODE)
    rows = [kit.regs[i:i + M.REG] for i in range(0, len(kit.regs), M.REG)]
    rid = {}
    for r in rows:
        rid.setdefault(_name(r), _rid(r))
    host = {}
    for L in pl["leagues"]:
        host.setdefault(L.get("country"), L["name"])
    lines = []
    if all(n in rid for n in UY_OFI) and host.get(152):
        e = kit.menu("OFI", "OFI", host[152], high=True)
        lines.append("sline fl26_swiss_lvmenu %d %d %s" % (e, len(UY_OFI), " ".join(str(rid[n]) for n in UY_OFI)))
    else:
        log("menus: Uruguay's OFI entry not made (a member or the country is missing)")
    dep = sorted((n for n in rid if n.startswith(PE_DEP) and " - " not in n), key=lambda n: rid[n])
    if dep and PE_NAC in rid and host.get(151):
        cp = kit.menu("CPE", "Copa Perú", host[151], high=True)
        dp = kit.menu("DEP", "Departamentais", host[151], high=True)
        lines.append("sline fl26_swiss_lvmenu %d 2 %d %d" % (cp, rid[PE_NAC], dp))
        lines.append("sline fl26_swiss_lvmenu %d %d %s" % (dp, len(dep), " ".join(str(rid[n]) for n in dep)))
    else:
        log("menus: Peru's Copa Peru entry not made")
    kit.regs = bytearray(kit.regs)
    done = []
    for i in range(0, len(kit.regs), M.REG):
        n = _name(kit.regs[i:i + M.REG])
        if n in RENAME:
            g = bytearray(kit.regs[i:i + M.REG]); M.put_names(g, 0, RENAME[n]); kit.regs[i:i + M.REG] = g
            done.append(n)
    kit.write_tables()
    path = kit.path
    old = [l for l in open(path, encoding="utf-8").read().splitlines()]
    for n in done:   # the first page keeps its group's name (lpname of the league's own reg, the zones' way)
        if not any(l == "lpname %d %s" % (rid[n], n.rsplit(" ", 1)[1]) for l in old) and not any(l.startswith("lpname %d " % rid[n]) for l in old):
            lines.append("lpname %d %s" % (rid[n], {"Primera C Grupo 1": "Grupo 1", "Tercera Interregional 1": "Chave 1"}.get(n, n.rsplit(" ", 1)[1])))
    open(path, "w", encoding="utf-8").write("\n".join(old + lines) + "\n")
    log("menus: %d entr(ies) and %d name(s): %s" % (sum(1 for l in lines if "lvmenu" in l), len(done), ", ".join(done)))
