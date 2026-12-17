# FL27 — Catalogo de patrones reutilizables (sobre beta-0.5.0)

Fuente de verdad del codigo: rama beta-0.5.0 en victormican/ForkLife-new-leagues
(sider/*.lua y tools/*.py del upstream c2ea7dba). Las herramientas de injerto
propias (conifa_expand, transplant_cups, recover_missing, intercontinental_cups,
national_extra, flatten_*, youthcups/conifacups/sub23cups) nacieron en la rama
archivada fl27/conmebol-countries; se portan a esta rama a medida que se usan,
verificando imports contra el beta antes de darlas por buenas.

Regla comun a todos los patrones: backup antes, invariantes siempre,
verificacion despues. Ver docs/FUSION-MASTER-PLAN.md y el runbook.

## P1. Generar caps a la medida (romper limites del motor)

- Herramienta beta: tools/patchset.py + sider/fl26caps.template.lua + patches/<set>.json.
- Salida: sider/fl26caps.lua (instalado en SiderAddons/modules/fl26caps.lua).
- Invariantes: el set de caps y el mundo se generan juntos; nunca reutilizar caps de otro mundo.
- Sets de referencia en beta: teams8000/regulations2000 (base), teams16000/18000/2000,
  teams17300/regulations4096/teamwide15 (era del estable), y el escalado teams24000/regulations4096 (08/12).
- Verificar: cabecera "Set:" del generado + arranque del juego con el mundo destino.

## P2. Crear una liga (mkleague.add_league)

- Herramienta beta: tools/mkleague.py::add_league (copia prototipo ENGLAND_D1_LEAGUE,
  pone cid/region/nombre/teams/tier y entradas con eid correlativo).
- Invariantes: cid NUEVO >= 256 (nunca reutilizar la banda nativa 1..255 eliminada por el builder);
  rid por encima del maximo en uso; slot de menu segun destino (clubes < 362 o selecciones >= 362);
  region codificada con enc_region(); nombre inline (R_NAMEID a cero).
- Verificar: sin cids duplicados, sin slots repetidos, patron de grupos (seccion 6).

## P3. Crear una seleccion dentro del build (el metodo bueno)

- Herramientas: tools/national_extra.py::clone + flatten_nofifa_conifa.py + flatten_selection_rows.py.
- Entrada: (es, en, fid, grupo) de NATIONS; CONTINENT_LEVEL + TEMPLATE_PARENT (padre FIFA por continente/nivel).
- Invariantes: tid/alt correlativos libres; fid en bits 2..10 (+0x46), bit nacional +0x53;
  nombre en los 20 slots; plantilla 26 (3 porteros primero); jugador: nombre "<en> NN", nacionalidad = fid;
  ligas de 1 equipo con grupo por seccion (6 Oceania, 7 No-FIFA, 8 CONIFA, 9 Regionales, 10 Sub, 12 WUFA/Classics);
  flatten asigna country id nuevo desde 370 con su bandera y confnames coherente.
- Limites: Country.bin 315 filas (fid max 321; techo 512: ver P8). Slots < 2048.

## P4. Recuperar selecciones tras el build (solo staging, con correcciones)

- Herramienta: tools/conifa_expand.py (rama archivada; portar verificando imports).
- Comando: conifa_expand.py --world <staging> --stable-world <estable> [--include-extra] [--apply]
- Invariantes (commit e382ae3): grupo por SECCION (nunca regions_map->0), cids >= 256, rids sobre el maximo.
- Verificar: 0 ligas de 1 equipo en grupos 0-5; cids nuevos min >= 256; 0 duplicados de nombre entre selecciones.

## P5. Trasplantar una copa alineada del estable

- Herramienta: tools/transplant_cups.py (--target staging --stable estable --apply).
- Patron: copiar reg+comp del estable con cid/rid nuevos (>=256 / sobre maximo), remapear entry/clubs/from por nombre de liga y (fid, edad), entry <ko>:0 para campeon de otra copa.
- Verificar: 0 saltadas por fuente sin resolver; referencias cruzadas resueltas.

## P6. Crear una copa de un partido entre campeones (fases tipo Intercontinental)

- Patron: clonar la Recopa (reg 2300): una fila ccup, entry=<ko-reg>:0,<ko-reg>:0, sin filas de entrada.
- Tokens de campeon (regs de knockout del mundo): UCL 4, Libertadores 10, AFC 16, CAF 2282, OFC 2291, CONCACAF 3058.
- Encadenar fases con los rids nuevos: play-off -> copa de fase -> Challenger -> Final.
- Herramienta: tools/intercontinental_cups.py.

## P7. Copas de clubes/selecciones dentro del build (tcups)

- Herramientas: tools/andeskit.py (Kit.add_cups; fuentes T/Wn/Ls/Cw('cw' = ganador de copa)), youthcups, conifacups, sub23cups.
- Invariantes: fuentes declarativas (campeon de liga T(liga,1), ganador Wn(k, copa)); ids por encima de top (free_c con x > top).
- Verificar: lineas sline/lpname presentes; campeones alimentan la siguiente fase.

## P8. Ampliar Country.bin (315 -> 512)

- Patron: copiar el Country.bin vigente; anadir registros donantes al final con fid nuevo en bits 10-18 del primer dword y nombres en los slots (0x4E + 70k); confederacion en +5 segun el continente.
- Usos: fids inventados 322-361 (CONIFA/WUFA nuevos) y 414-467 (ya usados sin fila en el estable).
- Verificar: registros = 512, fids presentes para todo fid usado, arranque sin referencias colgantes.

## P9. Recuperar contenido que falta (equipos/ligas/copas)

- Herramienta: tools/recover_missing.py (--target staging --stable estable --apply).
- Invariantes: clonado por nombre con guarda de variantes (fid+similitud); ligas solo si la mayoria de clubes faltan o son Classic; grupo 12 para Classics con country=0; cids >= 256.
- Verificar: 0 duplicados de selecciones por nombre tras aplicar.

## P10. Instalar un mundo sin contaminar

- Cerrar FL/sider. Backup previo (mundo + entorno + hashes). Copia con robocopy /MIR (purga) al destino. modules/fl26world.txt del staging. cpk.root actualizado.
- Auxiliares Coach/Tactics: regeneradas para el mundo final o ausentes (datapack). Jamas las de otro mundo.
- Verificar: hash destino == staging, 1 instancia de FL, sin evento 1000 nuevo tras arrancar, revision del usuario en menus.
