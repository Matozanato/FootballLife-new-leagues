import re, struct, sys
from pathlib import Path

sys.path.insert(0, "tools")
from fl27_cupmode_big import PESDB, WORLD, comp_clubs, pesdb, reg_cids

G = Path(r"D:/SP Football Life 2027 - copia (2)")
ls = (G / WORLD).read_text(encoding="utf-8").splitlines()
regs = pesdb.wesys_unpack((G / PESDB / "CompetitionRegulation.bin").read_bytes())
comp = pesdb.wesys_unpack((G / PESDB / "Competition.bin").read_bytes())
team = pesdb.wesys_unpack((G / PESDB / "Team.bin").read_bytes())
cids = reg_cids(regs)
clubs = comp_clubs(
    pesdb.wesys_unpack((G / PESDB / "CompetitionEntry.bin").read_bytes())
)
leagues = [l for l in ls if l.startswith("league ")]
slots = [int(m.group(1)) for l in leagues for m in [re.search(r"slot=(\d+)", l)] if m]
print("USO ACTUAL")
print("  ligas            %5d" % len(leagues))
print("  regulaciones     %5d" % (len(regs) // 2352))
print("  competiciones    %5d" % (len(comp) // 36))
print("  equipos          %5d" % (len(team) // 1532))
print("  slots usados     %5d  (max %d)" % (len(set(slots)), max(slots)))
print("  pares de cadena  %5d" % 343)
print("  conjuntos        %5d" % len([l for l in ls if l.startswith("gset ")]))
print(
    "  en conjuntos     %5d"
    % len(
        {
            int(x.split(":")[0])
            for l in ls
            if l.startswith("gset ")
            for x in (
                re.search(r"up=(\S*)", l).group(1)
                + ","
                + re.search(r"low=(\S*)", l).group(1)
            ).split(",")
            if x
        }
    )
)
print("\nTOPES")
print("  equipos: id de 15 bits = 32767 duros (parche teams32000)")
print("  regulaciones: parche 5200 (ids u16 hasta 65535)")
print("  replicas de grupo: reg + 1024*grupo <= 65535")
print("  menu de copas: cid <= 4095")
print("  slot: parche fl26slots250 guarda en 3200")
print("  cadenas 512, conjuntos 128, ligas en conjuntos 1024, movimientos 2048")
print("\nDUPLICAR (x2)")
print(
    "  ligas           %5d -> %5d  %s"
    % (len(leagues), 2 * len(leagues), "cabe en el motor")
)
print(
    "  regulaciones    %5d -> %5d  %s"
    % (
        len(regs) // 2352,
        2 * (len(regs) // 2352),
        "NO: tope 5200" if 2 * (len(regs) // 2352) > 5200 else "cabe",
    )
)
print(
    "  competiciones   %5d -> %5d  %s"
    % (len(comp) // 36, 2 * (len(comp) // 36), "NO: ids de copa > 4095 y menu roto")
)
print(
    "  equipos         %5d -> %5d  %s"
    % (len(team) // 1532, 2 * (len(team) // 1532), "NO: pasa de 32767 (15 bits)")
)
