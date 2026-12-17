# FL27: selecciones de Oceania, No-FIFA, CONIFA, Regionales y WUFA como listas nativas (15/12/2026)

## Qué se encontró

En Select Team y Competition Info los grupos 6 Oceania, 7 No-FIFA, 8 CONIFA, 9 Regionales e
históricas y 13 WUFA tenían **151 ligas de un equipo**: una competición por selección
(`clubs=1 kickoff=166 tier=0 exhibition=1`), cada una con su cid, regulación, entrada, slot y
país de menú. El cargador `fl26confgroups.lua` las ponía en modo `direct_group`, así que
Select Team enseñaba una fila de competición por selección dentro de cada grupo y Competition
Info las trataba como competiciones de un equipo. Las selecciones nativas, en cambio, no son
ligas: son filas de lista de equipos (`nationals`) y no aparecen como competiciones.

Conteo antes del cambio: Oceania 11, No-FIFA 31, CONIFA 91, Regionales e históricas 14, WUFA
4 = **151**. Las 200 selecciones FIFA de `nationals` (55/54/35/10/46) no se tocaban; China
Taipéi y Sudán del Sur ya estaban fuera de estos grupos por estar en sus continentes nativos.

## Por qué no era una competición única por grupo

El 3/12 se probó una sola competición por grupo con todas las selecciones dentro
(`selection_group_rows.py`): el juego no las lista como clubes de una liga (Oceania enseñaba
2 equipos, CONIFA ninguno) y se revirtió. Una fila sintética copiando entradas de las filas
de liga de un equipo dio nombres cruzados («Afganistán») y también se descartó. Por eso se
quedó el esquema de 151 competiciones de un equipo, que es el que ahora se simplifica.

## Modelo nuevo

Cada grupo es una **fila de lista de equipos al estilo de las selecciones nativas**:

- Línea nueva en `fl26world.txt`:
  `confteams 6:<ids>|7:<ids>|8:<ids>|9:<ids>|13:<ids>`
  con los equipos en el orden de sus antiguos slots (11/31/91/14/4).
- `fl26confgroups.c` exporta `fl26_confgroups_team(grupo, equipo)`, guarda las entradas
  0x50 de las filas nacionales nativas originales (las que ve `filter_national_row` antes de
  filtrar) y construye con ellas una fila `+ Grupo (n)` en el slot 123 (sin bandera),
  con el emblema del grupo (`emblems`: Oceania 9910, No-FIFA 9906, CONIFA 9907, Regionales
  9908, WUFA 9918) y kind `K_GAME`: Confirm entra directamente en la lista de selecciones,
  sin pasar por una fila de liga de un equipo.
- `ts_pick`/`ts_jump` dejan el cursor en esa fila de lista; `ts_open_for`/`ts_level_of`
  mantienen el nivel raíz para esos grupos; League Info reconoce la fila por su nombre y la
  trata como grupo; `cg_emblem` dibuja su emblema.
- En Cup Mode con filtro de confederación (`cup_group_now() >= 0`) las filas de lista no se
  añaden, igual que antes no se colaban las ligas de un equipo en la lista filtrada; en los
  mundos sin `confteams` todo el camino anterior sigue igual (incluido `direct_group`, que
  ahora también incluye Regionales 9 para el modo antiguo).

Datos y tablas:

- `tools/fl27_selection_lists.py --apply` quitó las 151 líneas `league`, sus slots y países
  de `confgroups`, sus pares de `kickorder` y puso a cero las 151 filas `Competition` y
  `CompetitionRegulation`, borrando sus 151 filas `CompetitionEntry` (respaldo
  `D:/FL27-backups/selection-lists-20261215-071431`, con las copias viejas del módulo en
  `modules/`).
- **No** se quitó la región 253 de `confgroups regions`/`order`: sigue usándola la liga
  Dinamarca Sub-19 (slot 593, region=253). El script solo quita una región si ninguna liga
  restante la usa.
- Las entradas de copas que incluyen selecciones (p. ej. competiciones OFC 227/228/229) se
  conservan; los equipos, escudos, Country.bin y `fl26cupnations.txt` no cambian.
- Totales instalados: **4.877 -> 4.726** ligas; `confgroups slots` 4.905 -> 4.754; grupos
  restantes en `confgroups`: UEFA 2.362, CONMEBOL 535, CONCACAF 202, AFC 387, CAF 284, OFC
  65, Sub 852, Clubes No-FIFA 53, Classics 14. Filas a cero en las tablas: 4 -> 155
  (competición y regulación); `CompetitionEntry`: 55.967 -> 55.816 filas.

## Pruebas y estado

- `python tools/test_confgroups_dll.py`: 126 controles del C (incluye filas de lista,
  emblema, pick/jump, fila nativa filtrada) + 18 del cargador (incluye `confteams`).
- `python tools/test_confgroups.py`: 36 OK.
- `python tools/test_selection_lists.py`: OK (151 selecciones en 5 listas, 0 ligas de un
  equipo sénior, 4.726 ligas, natives 55/54/35/10/46).
- `python tools/fl27_selection_lists.py`: ya aplicado; verificación OK.
- Instalado en `D:/SP Football Life 2027 - copia (2)`: `fl26confgroups.dll` y
  `fl26confgroups.lua` nuevos (hash DLL `FCBFB9B4…`) y mundo/tablas del respaldo.
- Pendiente de ver en pantalla (no se lanzó el juego en esta tarea): que las cinco filas
  Oceania/No-FIFA/CONIFA/WUFA/Regionales abran directamente la lista de selecciones con sus
  banderas/nombres, que en Competition Info ya no salgan como competiciones de un equipo, y
  que el Modo Copa y una partida/carrera nueva carguen sin avisos.
- 15/12/2026 (más tarde): las 852 ligas de un equipo de Selecciones Sub (grupo 10) se
  simplificaron también como 24 listas nativas jerárquicas; ver
  [fl27-sub-selection-lists.md](fl27-sub-selection-lists.md).