# FL27: auditoría de logos de competiciones/copas y escudos genéricos (15/12/2026)

Revisión completa de `D:/SP Football Life 2027 - copia (2)/SiderAddons/livecpk/_FL26Fusion`.

## Competiciones y copas

- **5.044 cid referenciados** (ligas, competiciones, copas de `fl26cups.txt`/
  `fl26cupfolders.txt`, emblemas de grupo y carpetas de país): **0 sin archivo**,
  todos con las 6 variantes (`_l/``_ll`, `_b_l`/`_b_ll`, `_w_l`/`_w_ll`) y
  todas PNG RGBA 8 bits.  Las 993 copas y los 1.017 cid de `fl26cupmode.txt`
  están presentes.
- **107 cid usan placeholder genérico** de `mkemblems.py` (escudo de color con
  iniciales, sin logo real): 85 ligas inglesas de niveles 9-11/condados
  (4167-4251), 10 copas/otras (6-7 African-Asian-Pacific Cup y play-off, 46
  amistoso, 48 Derby of the Americas, 53 Challenger Cup, 4074 Carabao/EFL Cup,
  4253 EFL Trophy, 4255 FA Trophy, 4257 FA Vase, 4259 FA National League System
  Cup) y 12 fases/campeonatos juveniles (CONCACAF/Sub-17/Sub-20/Oceanía y sus
  grupos).  Manifiesto: `D:/FL27-backups/emblem-sweep-20261215-102102/manifest.tsv`.
- **97 cid copian el emblema de su torneo madre** (fases del Mundial Sub-15,
  clasificatorios, etc.): no están sin logo, comparten el del torneo.
- Resto: emblemas propios de dt15/Fusion/ArgentinaPack.

## Escudos de equipos

- **48.875 equipos** en Team.bin, todos con `e_<id>_r[_l|_ll]`: 0 sin archivo.
- **37.670 equipos (77 %) usan escudos genéricos de plantilla** (detectados por
  geometría exacta de la máscara alfa):
  - 28.039 círculos lisos con 3 letras (`circle_plain`, p. ej. CLU, BEL, ATL);
  - 7.307 círculos con anillo (p. ej. ZBX, BAC, CNA);
  - 1.095 círculos con anillo de Sub-17/Sub-20;
  - 1.114 escudos con banda y 3 letras (p. ej. WAS, FAS, AGL; todos con nombre
    real: Zalgiris Vilnius, Al Ain FC, Pakhtakor, Buriram United, Al Rayyan...);
  - 115 escudos de Sub.
  De ellos, 22.877 tienen nombre sintético (`Club X 001`, `... Sub-20`, etc.)
  y 14.793 nombre real; 75 llevan bit nacional.
- **4.256 equipos sintéticos** (`Club ... NNN`, `Champ ... de NN`) comparten un
  logo real repetido en vez de un círculo (p. ej. Club Liège 001-196 con el logo
  del RFC Liège, Club Porto 001-168 con el del Porto).
- **40 Marcas Clásicas** usan sus roundels propios (excluidos del recuento).
- **Clubes Clásicos (144)**: solo **2018 Al-Ain (93307)** tenía escudo genérico
  (escudo amarillo "WAS" heredado de Al Ain FC 66871).  Corregido: 93307 usa el
  escudo real 2014-2023 de una estrella (máster
  `tools/fl27_assets/classic_crests/masters/extra__93307__al-ain-sc.png`,
  VectorSeek, periodo 2014-2023; la 2.ª estrella es de 2024) y el equipo activo
  66871 usa el escudo actual de FootyLogos con dos estrellas
  (`tools/fl27_assets/al-ain-current.png`).  Respaldos:
  `D:/FL27-backups/classic-year-crests-20261215-125014` y
  `D:/FL27-backups/team-crest-66871-20261215-125041`.

## Herramienta

`tools/fl27_set_team_crest.py --root <livecpk> --team <id> --master <png> --apply`
escribe un master 512 RGBA en `e_<id>_r[_l|_ll].png` con respaldo y verificación.


## Actualización 15/12/2026: logos reales de competiciones y copas

Se sustituyeron **106 de los 107 emblemas placeholder** por logos reales
(`tools/fl27_comp_emblems.py --apply`, masters en
`tools/fl27_assets/competition_emblems/` con `emblems.json`):

- **85 ligas inglesas** de niveles inferiores/condados: logos de Wikipedia EN
  (48 archivos), FootballPyramid y webs oficiales (Essex & Suffolk Border,
  Hampshire Premier, Surrey Premier County, Manchester, Peterborough & District).
- **Copas**: Carabao/EFL Cup (Wikipedia), EFL Trophy (Wikipedia), FA Trophy
  (Wikipedia), FA Vase (Commons), FA National League System Cup (sin logo propio
  localizado: se usa el logo real de The FA).
- **FIFA Intercontinental Cup**: logo real de FIFA Intercontinental Cup para el
  Play-off (`6`), y logos reales de African-Asian-Pacific Cup (`7`), Derby of
  the Americas (`48`) y Challenger Cup (`53`) de Wikimedia Commons.
- **Juveniles**: CONCACAF Sub-17/Sub-20 y CONMEBOL Sudamericano Sub-17/Sub-20
  (Commons/Wikipedia); OFC Sub-17 con el logo real del campeonato OFC U-16 y
  OFC Sub-19 con el logo real de la OFC (sin logo propio del torneo localizado).
  Las fases de grupos (4080/4081/4085/4086/4087) usan el logo de su torneo madre.
- Genera las 6 variantes `_l/_ll` y `_b_l/_b_ll` / `_w_l/_w_ll` (alto contraste
  para fondos claros/oscuros) en PNG RGBA 8 bits. Respaldo:
  `D:/FL27-backups/comp-emblems-20261215-134203`.
- Queda **1 placeholder**: cid `46` `연습 경기` (SPE_PRACTICE_MATCH, partido de
  práctica interno; no está en mundo/copas y no tiene logo real).
- Prueba nueva: `tools/test_comp_emblems.py` (106 cid, 6 variantes RGBA y
  `_ll == master`): OK. `test_graphics_sweep.py` y el resto de pruebas: OK.

## Actualización 15/12/2026: escudos reales de equipos genéricos y No-FIFA Saint-Martin/Sint Maarten

### Escudos genéricos

De los **37.668 equipos con escudo de plantilla** detectados (circle_plain,
circle_ring, circle_ring_sub, shield_main, shield_sub) se han sustituido
**2.585** por escudos reales verificados mediante
`tools/fl27_team_crests_real.py --apply` y el manifiesto
`tools/fl27_assets/team_crests_real/crests.json` (825 masters 512 RGBA en
`tools/fl27_assets/team_crests_real/masters/`):

- **951 masters** (escudo real descargado de fuente):
  - FootyLogos: 560 equipos (467 logos; fallaron 2 descargas truncadas
    `joinville` y `mixto`, descartadas).
  - football-logos.cc: 341 equipos (310 logos).
  - stable1806: 43 equipos (escudos reales del mundo anterior con mismo id y
    nombre).
  - dt15_x64.cpk: 7 equipos (69653 Choquecota, 69707 Al Kuwait SC, 70482
    Deportivo Liberación, 70490 Al Wehdat SC, 71135 FC Istiqlol Dushanbe,
    71576 Al Hussein SC, 71580 Nam Dinh FC); se excluyeron ids reasignados del
    cpk (68103 Gladiator 1924, 68179 Guarda FC).
- **1.634 copias** del escudo real del club padre/equipo duplicado en el mundo:
  - 1.546 equipos Sub/U17/U19/etc. y 192 equipos reservas/II/B.
  - Los padres genéricos con logo real (FootyLogos/football-logos.cc) comparten
    el mismo master (97 equipos más).
- Criterios conservadores: mismo país + nombre normalizado exacto (tildes,
  puntos de siglas C.D./U.D./C.F., sufijos legales FC/SC/Club/etc.), rechazo de
  nombres con prefijo/sufijo de club incompatible y de posibles homónimos ya
  presentes como equipo real (p. ej. SC Feyenoord, AFC Liverpool, AFC
  Blackpool, CD/UD Andorra, CD Olot, CD Águilas, Coria C.F., Cruzeiro Futebol
  Clube). Los 35 candidatos ambiguos de FootyLogos y 3 de football-logos.cc se
  dejaron sin tocar.

Quedan **35.083 equipos con escudo genérico**: **21.672 son clubes sintéticos**
(`Club <región> NNN`, sin club real al que apuntar, se conserva su plantilla),
**1.173 son equipos juveniles/reservas sin padre localizable** y **12.238 son
clubes reales de ligas inferiores sin logo real localizado** (principalmente
Italia 7.175, Francia 5.417, Dinamarca 2.271, Hungría 1.666, Bélgica 1.513,
España 1.388, Inglaterra 1.311, Croacia 784, Brasil 750, Uruguay 731, Perú 499).
No se inventan escudos para ellos.

Respaldo de la aplicación: `D:/FL27-backups/team-crests-real-20261215-191756`
(7.755 PNG respaldados + `manifest.json`). Prueba:
`tools/test_team_crests_real.py` (2.585 equipos RGBA8 128/256/512, _ll ==
master o copia idéntica al padre).

### No-FIFA: Saint-Martin (parte francesa) y Sint Maarten (parte neerlandesa)

El grupo 7 (No-FIFA) tenía 31 selecciones e incluía Sint Maarten (equipo 83504,
país 101), pero faltaba Saint-Martin (país 100). Con
`tools/fl27_add_saint_martin.py --apply`:

- Se creó la selección nacional de Saint-Martin, equipo **116585**, en
  Team.bin (copia de la fila de Sint Maarten con país 100, nombres San
  Martín/Saint-Martin, abreviatura SMN, bit nacional) y se añadió al final de
  `confteams 7:...` en las dos copias de `fl26world.txt` (livecpk y
  modules): No-FIFA pasa a **32 selecciones** (11/32/91/14/4).
- `flag_100` (y `flag_100_l/flag_100_ll`) usa la bandera ficticia de
  Saint-Martin enlazada por el usuario:
  `https://es.wikipedia.org/wiki/Archivo:Flag_of_Saint-Martin_(fictional).svg`
  (asset local `tools/fl27_assets/flags/100.png`, añadida también a WIKI de
  `tools/fl27_flags_sweep.py`).
- Se generaron los tres escudos de selección `e_116585_r[_l|_ll].png` a partir
  de la bandera; se actualizaron `EXPECTED` de `fl27_selection_lists.py` y
  las pruebas `test_selection_lists.py`, `test_sub_selection_lists.py`,
  `test_classic_lists.py`.
- Respaldo: `D:/FL27-backups/add-saint-martin-20261215-192148`.
- Pruebas OK: `test_selection_lists.py` (152 selecciones),
  `test_sub_selection_lists.py`, `test_classic_lists.py`,
  `test_team_crests_real.py`, `test_comp_emblems.py`.
