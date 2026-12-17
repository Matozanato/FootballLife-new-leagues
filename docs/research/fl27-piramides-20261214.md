### 2026-12-14 — Sistemas de ligas completos de 12 países y profundidad del motor

**¿Hasta cuántos niveles?** El motor no pone tope de profundidad:

- `tier` en `fl26world.txt` es un número libre: este mundo llega ahora al 17 (Alsacia).
- El juego solo intercambia clubes entre una liga y la de debajo una vez por pasada. Todo
  lo demás lo hace `fl26chain.dll`: pares (tier ≥ 3 impar o ≥ 6) y conjuntos `gset`,
  sin límite de nivel. El paseo hacia arriba de `from_world` corta en 32 saltos.
- El rango de la regulación tiene 3 bits (1-7, con `fl26rank` y `fl26deeprank`, ambos en
  `sider.ini`). Por debajo de 7 todas valen igual y las compuertas `>= 2` y «la de debajo
  es 3 o más» siguen funcionando.
- Los topes son de cantidad: 1024 pares (799 usados), 256 conjuntos (102), 2048 ligas en
  conjuntos y play-offs (~1740), 96 grupos por conjunto (máx. 93), 32 768 clubes en ghome
  (19 587).

**Creado** (fuente: Wikipedia, páginas de cada sistema leídas hoy), con
`tools/fl27_piramides.py` (`spec` → `fl27_ligas_newlife --custom`, luego `link`):

| País | Ligas | Clubes | Niveles nuevos |
|---|---:|---:|---|
| Francia | 441 | 5 344 | Régional 2-3 (+R4 Córcega), departamentales de 90 distritos, niveles 7-17 |
| Italia | 578 | 7 028 | Eccellenza → Terza Categoria por región (5-9); las 4 Prima existentes pasan al 7 |
| Bélgica | 118 | 1 579 | Provinciales 1-4 (6-9); Namur y Brabante con clubes reales NewLife |
| Portugal | 71 | 946 | Distritales de 22 asociaciones (5-8); Liga 3 ya por encima del Campeonato de Portugal |
| Alemania | 13 | 208 | Bremen-Liga (5) y las 12 Verbandsligas/Landesligas del nivel 6 |
| Hungría | 121 | 1 731 | Vármegye I-IV de las 20 vármegyék (4-7) |
| Croacia | 80 | 940 | 4. NL / MŽNL y ligas de condado (5-9) |
| México | 25 | 366 | Liga TDP (17 grupos) y Sector Amateur (8 zonas) |
| EE. UU. | 17 | 217 | NISA, USL League Two, NPSL, NISA Nation: ligas cerradas, sin enlaces |
| Rusia | 10 | 140 | LFL (10 zonas) y la segunda liga enlazada a la FNL |
| Turquía | 12 | 168 | Bölgesel Amatör Lig (12 grupos) |
| Dinamarca | 261 | 2 262 | 3. division enlazada, Danmarksserien y series regionales (5-11) |

Total: 1 747 ligas y 20 973 clubes (equipos 48 193 de 64 000, jugadores 1,19 M,
regulaciones 6 841 de 10 400, slot máximo 4 984 de 6 400). Partidos de liga por
temporada: 546 064 de 600 000, por lo que no se ha subido el tope.

**Clubes.** Por debajo de lo que trae NewLife no hay listas reales. Los clubes son
«Club <distrito/región> NNN», con jugadores inventados del país (el patrón genérico que
`fl27_listas_fusion` sabe sustituir). Donde la página no da el número de grupos de Italia
se usa la progresión de la misma tabla (Prima = 2 × Promozione, después igual).

**Enlace.** Una división sola bajo otra a partir del nivel 5 va como par. Las demás van
en un conjunto por nivel, cortado a 96 grupos por región, con su `ghome`. Se reutilizan
el gset 45 (Italia), el 43 (Bremen-Liga) y los 46 y 25 (Portugal). Respaldo del mundo:
`D:\FL27-backups\piramides-20261214-142953`. Cada creación tiene su
`D:\FL27-backups\ligas-newlife-*`.

**Sin tocar, para decidir:**
- Alemania tiene cuatro Regionalligas duplicadas (Nord/North, Nordost/Northeast,
  Südwest/Southwest, Bayern/Bavaria).
- Francia mantiene en paralelo la estructura antigua (Championnat National con National
  2 y 3) junto a la Ligue 3.
- Canadá ya tenía todas las ligas de la página, con duplicados (OPL/OPL1, Ligue 1
  Québec ×2 y LS Pro).
- Turquía: los niveles 6-8 son locales y la página no da su estructura.

**Riesgo abierto: la cabecera de la temporada.** Está instalada a 2 048 entradas, y
fl26joindll ya registraba 2 839 ligas antes de hoy. Ahora serán unas 4 600. Según
fl27-crash-diagnosis, lo que no cabe se descarta sin aviso. Nadie ha medido una
temporada de LM con más de 2 048 ligas: subir `--standings-header` exige regenerar los
caps, y las copias B/S de guardado no crecen igual. Pendiente también en partida: el
primer cierre de temporada con intercambios por debajo del nivel 7.

### 2026-12-14 (tarde) — Cabecera de temporada y calendario ampliados

Dos topes instalados se quedaban cortos con este mundo, y ya antes de las pirámides:

| Recurso | Pide el mundo | Antes de hoy (pedía) | Instalado antes | Instalado ahora |
|---|---:|---:|---:|---:|
| Cabecera de temporada (competiciones por temporada) | ~4 800 (4 695 ligas registrables + copas nativas) | ~3 000 | 2 048 | 8 192 |
| Partidos por día de calendario | media 1 483 con reparto perfecto en 365 días; ~3 200 en las jornadas punta | media 793 | 812 | 8 204 |
| Tablas de fase | ~1 por regulación con tabla | — | 7 200 | 10 400 (= tope de regulaciones) |

El calendario era el límite más grave: 812 partidos × 365 días son 296 380 partidos al año,
y solo la liga regular pide ahora 541 314. El planificador descarta sin aviso lo que no
cabe en el día, así que la liga juega menos jornadas de las que debe.

**Generado** con el generador de `11564959` (rama fl27/share-2026-12; el de beta-0.5.0 es
anterior) más dos cambios de una línea (`D:\FL27-backups\cabecera-calendario-20261214-150344\generador-11564959.diff`):
`FL26_TEAMS64` permite 64 000 equipos, y `standings.check` admite una cabecera de hasta 8 192.
Control: el mismo comando con `--standings-tables 7200 --standings-header 2048` y sin
`--calendar-ids` reproduce byte a byte el `fl26caps.lua` instalado (SHA-256 4bd3ea37…).

    FL26_TEAMS64=1 python tools/patchset.py teams-coaches-regs-players-dates-matches-upper-mlcopy-fixtures-calendar-pk32-standings-cidwide-regions --fl27 --calendar-elem4 --teamwide --caps teams=64000,coaches=40000,regulations=10400 --match-cap 600000 --fixture-cap 32000 --standings-tables 10400 --standings-header 8192 --calendar-ids 8192 --install-copy

Resultado:
- 8 032 parches en las mismas direcciones que el set anterior; solo cambian los valores.
- El bloque pasa de 0x70806d68 a 0x71251ae8, todavía por debajo del muro de 2 GB.
- El día tiene ahora un paso de 0x80c4, y la unidad del calendario ocupa 11,7 MB.
- Las copias B y S (modo Liga/Copa) se quedan en 367 tablas detrás de la cabecera.

Ningún módulo ni DLL instalado lleva fijas las direcciones que se mueven: fl26join,
fl26chain, fl26swiss, fl26ctlguard y fl26regfast las leen del código parcheado
(`fl26layout.h`). `calaudit.py` no sirve con este exe: da `KeyError` también con el
set anterior.

**Exige carrera nueva**, porque cambia el formato del guardado. Respaldo y vuelta atrás: copiar
`rollback\fl26caps.lua` de esa carpeta en `SiderAddons\modules`.

**Sin probar en el juego:** el arranque, la creación de la Liga Máster y la primera
temporada. El tiempo de simular días con miles de partidos tampoco está medido.

### 2026-12-14 (15:15) — El arranque se colgaba: entrenadores < equipos

El primer arranque tras las pirámides se quedó en el bucle de alineaciones (0x141502460,
llamado desde el recorrido de equipos 0x141504d10; lo localizó `fl26watch.log`). Es la
regla ya conocida de `fl27-ampliar-limites-20261209.md`: al cargar Team.bin el juego crea un
entrenador por equipo, y el mundo tiene 48 193 equipos frente a un tope de 40 000
entrenadores. No lo causó el calendario.

Se regeneró el set con `coaches=64000`, con el resto igual. Se aceptó la copia B
(80 000 no cabría en su `imm16`), y el bloque llega a 0x7200d4e8. El set anterior está en
`D:\FL27-backups\cabecera-calendario-20261214-150344\fl26caps-coaches40000.lua`.
**Regla: entrenadores ≥ equipos.** Pasar de 64 000 equipos no es posible con este diseño.

### 2026-12-14 (15:35) — Arranca pero no se ve el mundo completo

`fl26comptab` (las ligas en Select Team / Liga Máster / Kick Off) abortaba: "5024 rows, more
than 4096". Ese 4 096 era solo una protección del propio módulo, de cuando la clave tenía
12 bits. Con `fl26entrysort` se ordena por la id entera, y la búsqueda por id compara un
word. Al abortar no se instalaba ninguna fila nueva, y `fl26editlist` daba "no row for id(s)".
Ahora `MAX_ROWS = 8192` en el módulo instalado, con una tabla de 2,1 MB. Respaldo:
`D:\FL27-backups\comptab-8192-20261214-153420`.

Queda, cosmético: en `fl26catlist`, la línea «liga inferior» de League Info solo cubre
regulaciones de id ≤ 4 095 (`LINKS_MAX`). Las copas siguen limitadas a cid ≤ 4 095.

### 2026-12-14 (15:37) — Liga inferior en League Info para todas las ids

El `fl26catlist.lua` activo (no el `.wide`) solo enlazaba regulaciones de id ≤ 1 023
(`LINKS_MAX`, y `cmp eax,0x3ff` en los tres stubs). En este mundo, 4 460 ligas quedaban fuera:
las más altas llegan a la id 36 094. Ahora:
- `LINKS_MAX = 65535`, con el `cmp eax,0xffff` del mismo largo.
- Cada stub va en un bloque propio de `LINKS_STRIDE = 0x21000` (su código más una word por
  id), y la reserva es de 3 × 0x21000.

`test_catlist_lower.py` (unicorn) da las 95 comprobaciones, incluida una liga en la id
65 535. Respaldo: `D:\FL27-backups\catlist-ids16-20261214-153645`. Sin probar todavía en el juego.
