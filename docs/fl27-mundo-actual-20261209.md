# FL27 · El mundo actual (foto del 09/12/2026, 21:13)

Estado que el usuario confirmó que **funciona en el juego** (09/12, tras el arreglo de entrenadores).

## Dónde está

| Qué | Ruta |
|---|---|
| Juego | `D:\SP Football Life 2027 - copia (2)` |
| Mundo (cpk root) | `SiderAddons\livecpk\_FL26Fusion` |
| Descripción del mundo | `fl26world.txt` (copia idéntica en `SiderAddons\modules`) |
| Tablas | `common\etc\pesdb\*.bin` |
| Módulos | `SiderAddons\modules` + `SiderAddons\sider.ini` |
| **Respaldo de esta foto** | `D:\FL27-backups\mundo-estable-20261209-211349` (tablas, mundo, `sider.ini`, módulos; `manifest.json` con sha256) |

Arrancar **solo** con `FL 2027 start.exe` (el arranque directo se cae).

## Contenido

| Elemento | Cantidad |
|---|---|
| Ligas (`league`) | 2.457 |
| Copas declaradas (`ccup`) | 313 |
| Equipos | 20.172 |
| Jugadores | 572.259 |
| Asignaciones jugador-equipo | 571.454 |
| Inscripciones en competiciones | 26.714 |
| Países | 512 |
| Regulaciones | 4.131 (liga 2.556 · eliminatoria 761 · fase de grupos 1 553 · grupos 218) |
| Competiciones (cid) | 3.581 filas |
| Filas del menú Copa (`fl26cups.txt`) | 1.050 |

## Límites

| Recurso | En uso | Tope | Libre |
|---|---|---|---|
| Regulaciones | 4.131 | 5.200 | ~1.069 |
| Competiciones (cid) | 3.578 | 4.096 | ~518 |
| Equipos | 20.172 | 24.000 | 3.828 |
| Entrenadores (regla: ≥ equipos) | uno por equipo | 32.000 | — |
| Slots de Select Team (máximo usado 2.544) | 2.482 en grupos | 2.600 | 55 por encima del máximo |

## Módulos activos (35, en orden)

`fl26gameguard` `fl26caps` `fl26entrysort` `fl26teamrows` `fl26watch` `fl26match` `fl26appcap`
`fl26regs600` `fl26slots250` `fl26slot7` `fl26guards` `fl26regfast` `fl26walk` `fl26compcache`
`fl26joindll` `fl26hdr255` `fl26chain` `fl26comptab` `fl26slotnames` `fl26clubs` `fl26regen`
`fl26editlist` `fl26edit` `fl26rank` `fl26deeprank` `fl26regions` `fl26reg128` `fl26regnames`
`fl26catlist` `fl26squadlist` `fl26confgroups` `fl26swiss` `fl26augseason` `fl26lateguards`
`fl26seasonend`

Capacidades de `fl26caps`: `teams24000`, `coaches32000`, `regulations5200`, `m600000`, `f32000`
(cómo regenerarlo: `docs/research/fl27-ampliar-limites-20261209.md`).

**`fl26cup` está desactivado** (`;lua.module = "fl26cup.lua"`): ahora mismo el menú Copa enseña
solo las copas del juego, aunque `fl26cups.txt` tenga 1.050 filas.
`fl26watch` es un testigo de diagnóstico que quedó puesto.

## Huellas de las tablas (sha256, 12 primeros)

| Tabla | Huella |
|---|---|
| Competition.bin | `0f8bd07bfe1f` |
| CompetitionEntry.bin | `5c3195b05151` |
| CompetitionRegulation.bin | `802a92f9b28a` |
| Country.bin | `c29fe2d2c295` |
| Player.bin | `3b52eee264be` |
| PlayerAssignment.bin | `46d18e9442e4` |
| Team.bin | `fa68efbe5c25` |

## Volver a esta foto

Con el juego y sider cerrados, copiar desde el respaldo: `pesdb\*.bin` a
`_FL26Fusion\common\etc\pesdb`, `fl26world.txt` a `_FL26Fusion` y a `modules`, `modules\*` a
`SiderAddons\modules` y `sider.ini` a `SiderAddons`.

## Pendiente de comprobar o hacer

- Crear, guardar y cargar una Liga Máster en profundidad.
- Modo Copa: solo 10 copas nativas son jugables (`docs/research/fl27-modo-copa.md`).
- Clásicos con plantillas genéricas, no históricas.
- Copas con nombres en inglés o repetidos (`docs/research/fl27-inventario-copas.md`).

## Cambio posterior (21:16)

Se reactivó `fl26cup` y se añadió `fl26cupmode` (copas jugables en Modo Copa, ver
`docs/research/fl27-modo-copa.md`). Sin probar en juego. La foto de arriba es la anterior a ese cambio.

## Tiempos de carga (2026-12-09, 22:34)

Perfil de `fl26watch.log` en el arranque de las 22:21: un hilo pasó unos 50 s seguidos
(22:21:57 → 22:22:47) en 0x1414cb725, el recorrido lineal de las regulaciones dentro de
0x1414cb660 (unas 2.600 fichas por 2.600 regulaciones en cada llamada). `fl26compcache.c` ya lo
resuelve con OPT_REG_O1 desde el commit 35665e74, pero la DLL instalada (6/12, 80 KB) no traía
ninguna opción OPT_* (sider.log solo tenía 4 líneas de fl26compcache). Se instaló la compilación
del código actual (99 KB). Antes pasaron test_compcache_lf, _league y _rml contra este
FL_2027.exe con 0 diferencias. Respaldo: D:\FL27-backups\compcache-carga-20261209-223409.
Al arrancar, sider.log debe listar las líneas OPT_DB_NOSLEEP … OPT_OVR_CACHE.

### Segunda vuelta (22:51)

Con las opciones OPT_* la carga seguía en ~40 s: `0x1414cb030` (llamada por cada elemento de la
lista del bucle 0x1414f7530) copia la tabla de fases y la recorre contra las regulaciones, y cada id
de fase que no es una regulación (las réplicas de grupo) recorría las 2.600 regulaciones. Commit
55d33a9b:
- el recorrido de 0x1414cb660 arma en la fila 0 un mapa de bits de los ids presentes y responde así
  las demás filas de esa llamada (exacto: el array no cambia dentro de una llamada). Una búsqueda
  binaria con un orden comprobado antes fallaba, porque el juego cambia ids en su sitio; la prueba
  lo detectó;
- OPT_REGION_SLOT_CACHE: guarda el resultado de 0x1414cb030 por clave mientras no cambia la firma de
  las tablas, y lo compara con el juego cada 64 respuestas. Acepta el salto que pone fl26slots250
  en 0x1414cb0f0.

Medido con fl26watch: el hilo de carga pasa de ~40 s a ~5 s (22:51:46 → 22:51:50).
