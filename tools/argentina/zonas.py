r"""zonas.py -- the world's fl26zonas.txt: the colours, legend texts and points column of the standings.

fl26swiss.dll reads SiderAddons\modules\fl26zonas.txt (the format: fl26swiss.c, the "fl26zonas.txt" block, and
the LPF table notes). The file is the user's to edit; this writes the starting one for a world:

  - the Liga Profesional (the league of the world's `sline fl26_swiss_l27` line), in the palette of the official graphic
    as near as the game's palette goes: Libertadores blue, Sudamericana teal, play-offs amber, descent red, the points
    column on a blue band;
  - the legend texts of the Argentine ascenso's zones (the leagues of the `sline fl26_swiss_zpaint` lines, by their
    name: tools/argentina/__init__.py's `paint` block says what each zone is);
  - the league phase of the UEFA cups;
  - every other league keeps the built-in colours and names (fl26swiss.c ZONE_COLOUR, ZK_TEXT, ZF_TEXT).

    python -I zonas.py <fl26world.txt> <fl26zonas.txt to write>
"""
import re, sys

# Places by the zpaint kinds (3 up, 4 play-off, 5 down): the texts of each league family, by the start of the league's
# name in the world file -- the longest start first. From __init__.py's paint block (prueba 6, AFA 2026).
ASCENSO = [
    ("Primera Nacional", {"ascenso": "Final", "reducido": "Reducido", "promocion": "Promoción", "descenso": "Descenso"}),
    ("Primera B Metropolitana", {"ascenso": "Ascenso", "reducido": "Reducido", "descenso": "Descenso"}),
    ("Primera C", {"ascenso": "Final", "reducido": "Reducido", "descenso": "Desafiliación"}),
    ("Torneo Promocional Amateur", {"ascenso": "Final", "reducido": "Reducido"}),
    ("Torneo Federal A 2ª fase", {"ascenso": "Zona Campeonato", "reducido": "Reválida"}),
    ("Torneo Federal A Reválida", {"reducido": "2ª etapa", "descenso": "Descenso"}),
    ("Torneo Federal A", {"ascenso": "2ª fase", "reducido": "Mejores 5º"}),
]
KIND_COLOUR = {"ascenso": "verde", "reducido": "ambar", "promocion": "naranja", "descenso": "rojo"}
# the LPF's exact colours (the user, 15/12/2026: the official graphic's palette)
LPF_COLOUR = {"libertadores": "#3B8BE0", "prelibertadores": "#5EC3F0", "sudamericana": "#1FB58F", "playoffs": "#E8A23A",
              "descenso": "#E04848"}
UEFA_PHASES = [(1027, "Champions"), (1029, "Europa League"), (1210, "Conference")]   # fl26swiss.c: 1027, 1029, UECL_ROW
TEXT_MAX = 15   # bytes: fl26swiss's cells take the short std::string only

HEAD = """\
# fl26zonas.txt -- colores y leyenda de las tablas (lo lee fl26swiss.dll).
# Se puede editar con el juego abierto: el cambio se ve al abrir la próxima tabla.
#
# Campos separados por ';'. Una línea que empieza con # es un comentario; también lo que sigue a " # " (un # entre
# espacios). Un # pegado a letras es un color: #3B8BE0.
#
#   tipo   ; <competición> ; <tipo de zona> ; <color> ; <texto>
#   zona   ; <competición> ; <puestos> ; <color> ; <texto> [; <años>]
#   puntos ; <competición> ; <color de la banda> ; <color del número>     (sin línea "puntos": sin banda)
#   ajuste ; banda ; <glifos> ; <escala>      la banda de la columna de puntos
#   ajuste ; glifo ; <glifo> [; <escala>]     el cuadradito de color de la leyenda
#   ajuste ; texto ; <color> [; <escala>]     el texto de la leyenda
#   ajuste ; leyenda ; si | no
#   ajuste ; rojo ; si | no                   el número del puesto en el color del descenso
#   ajuste ; exactos ; si | no                los colores #RRGGBB: si, exactos (en 6 lugares libres de la paleta del
#                                             juego); no, el más parecido de la paleta y esos lugares como estaban
#
# <competición>: * (todas), el número de la competición (reg), o reg:anual (su tabla), reg:promedios, reg:grupo,
#   reg:<mitad> (el número de la mitad: el primero de las líneas "sline fl26_swiss_lhalf" del mundo).
# <tipo de zona> (las zonas que fl26swiss calcula solo): copa1 copa2 copa3 ascenso reducido promocion descenso, o la copa:
#   champions europa conference libertadores sudamericana afc1 afc2 afc3 caf1 caf2 concacaf ofc, y prelibertadores
#   (los que entran a una fase previa de la Libertadores; sin línea propia, usan la de libertadores).
# <color>: azul naranja turquesa verde ambar rojo blanco negro, el número de la paleta del juego (0 a 79), o #RRGGBB
#   (hasta 6 distintos en todo el archivo; si un menú del juego cambia de color raro: "ajuste ; exactos ; no").
# <puestos>: 3, 1..4, -1 (el último), -3..-1 (los tres últimos).
# <años>: 2027.. (desde), ..2026 (hasta), 2026..2027, 2027. Vacío: todos.
# <texto>: hasta 15 bytes (una letra con tilde ocupa 2). Es lo que dice la leyenda.
#
# Las líneas "zona" reemplazan, en esa tabla, a las zonas que calcula fl26swiss.
# Gana la línea más precisa: reg:vista antes que reg, reg antes que *; la copa antes que el tipo; la última antes
# que la anterior.
"""


def read_world(path):
    names, zpaint, halves, l27 = {}, [], {}, None
    for line in open(path, encoding="utf-8", errors="replace"):
        w = line.split()
        if not w:
            continue
        if w[0] == "league" and len(w) > 1 and w[1].isdigit():
            i = line.find(" name=")
            if i >= 0:
                names[int(w[1])] = line[i + 6:].strip()
        elif w[:2] == ["sline", "fl26_swiss_zpaint"] and len(w) > 2:
            if int(w[2]) not in zpaint:
                zpaint.append(int(w[2]))
        elif w[:2] == ["sline", "fl26_swiss_lhalf"] and len(w) > 3:
            halves.setdefault(int(w[3]), []).append(int(w[2]))
        elif w[:2] == ["sline", "fl26_swiss_l27"] and len(w) > 2 and l27 is None:
            l27 = int(w[2])
    return names, zpaint, halves, l27


def family(name):
    for start, texts in sorted(ASCENSO, key=lambda x: -len(x[0])):
        if name.startswith(start):
            return texts
    return None


def make(world):
    names, zpaint, halves, lpf = read_world(world)
    out = [HEAD]
    out.append("# ---- Ajustes")
    out.append("ajuste ; banda ; ██ ; 1.85        # dos bloques: unos 86 px de ancho a 1920")
    out.append("ajuste ; glifo ; ▌")
    out.append("ajuste ; texto ; blanco")
    out.append("ajuste ; leyenda ; si")
    out.append("ajuste ; rojo ; si")
    out.append("ajuste ; exactos ; si               # no: vuelven los colores de prueba de la paleta del juego")
    if lpf:
        h = sorted(halves.get(lpf, []))
        out.append("")
        out.append("# ---- Liga Profesional (%d): los colores exactos de la gráfica oficial (las franjas, la leyenda y el" % lpf)
        out.append("#      número del puesto en descenso). Vistas: %d:anual (la tabla anual), %s%d:promedios." % (
            lpf, "".join("%d:%d (%s), " % (lpf, x, n) for x, n in zip(h, ("Apertura", "Clausura"))), lpf))
        out.append("tipo ; %d ; libertadores ; %s ; Libertadores" % (lpf, LPF_COLOUR["libertadores"]))
        out.append("tipo ; %d ; prelibertadores ; %s ; Prelibertadores    # la fase previa (el 3º de la anual)" % (
            lpf, LPF_COLOUR["prelibertadores"]))
        out.append("tipo ; %d ; sudamericana ; %s ; Sudamericana" % (lpf, LPF_COLOUR["sudamericana"]))
        out.append("tipo ; %d ; copa1 ; %s ; Libertadores" % (lpf, LPF_COLOUR["libertadores"]))
        out.append("tipo ; %d ; copa2 ; %s ; Sudamericana" % (lpf, LPF_COLOUR["sudamericana"]))
        out.append("tipo ; %d ; reducido ; %s ; Playoffs        # Apertura y Clausura: los 16 primeros" % (lpf, LPF_COLOUR["playoffs"]))
        out.append("tipo ; %d ; descenso ; %s ; Descenso" % (lpf, LPF_COLOUR["descenso"]))
        out.append("# puntos ; %d ; azul ; negro      # la banda de la columna de puntos: sacada (el usuario, 15/12/2026)" % lpf)
    asc = []
    for reg in zpaint:
        nm = names.get(reg, "")
        texts = family(nm)
        if texts:
            asc.append((reg, nm, texts))
    if asc:
        out.append("")
        out.append("# ---- Ascenso: qué es cada zona (los puestos los da el mundo, líneas zpaint)")
        for reg, nm, texts in asc:
            for kind in ("ascenso", "reducido", "promocion", "descenso"):
                if kind in texts:
                    out.append("tipo ; %d ; %s ; %s ; %s    # %s" % (reg, kind, KIND_COLOUR[kind], texts[kind], nm))
    out.append("")
    out.append("# ---- Fase de liga de las copas europeas")
    for reg, nm in UEFA_PHASES:
        out.append("tipo ; %d ; ascenso ; verde ; Octavos    # %s" % (reg, nm))
        out.append("tipo ; %d ; reducido ; ambar ; Play-off" % reg)
    out.append("")
    text = "\n".join(out) + "\n"
    for line in text.splitlines():
        if line.startswith("tipo") or line.startswith("zona"):
            t = re.split(r"[ \t]#(?:[ \t]|$)", line)[0].split(";")[4].strip()   # fl26swiss: a comment is " # ", #RRGGBB a colour
            assert len(t.encode("utf-8")) <= TEXT_MAX, "text over %d bytes: %r" % (TEXT_MAX, t)
    return text, lpf, asc


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2:
        raise SystemExit(__doc__)
    text, lpf, asc = make(argv[0])
    with open(argv[1], "w", encoding="utf-8", newline="\r\n") as f:
        f.write(text)
    print("wrote %s: LPF %s, %d ascenso leagues" % (argv[1], lpf, len(asc)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
