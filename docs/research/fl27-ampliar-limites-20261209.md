# Ampliar límites para ~350 ligas más (09/12/2026)

Fase 1: investigación, generación y prueba de arranque. **Módulos ampliados instalados en copia (2) el 09/12 a las 16:18.**

## Qué cabe

| Recurso | En uso | Tope actual | Tope con los candidatos | Libre con candidatos | Con +350 ligas |
|---|---|---|---|---|---|
| Regulaciones | 3.790 | 4.096 | 5.200 | 1.410 | cabe |
| Slots Select Team (máximo usado) | 2.224 | 2.304 | 2.600 | 375 por encima del máximo | cabe |
| Cids | 3.237 | 4.096 | 4.096 (sin cambio) | 859 | cabe |
| Equipos | 16.333 | **16.380** | 16.380 (sin cambio) | **47** | **no cabe** (ver abajo) |
| Ids de liga de fl26join | 2.183 | 4.096 | 4.096 (sin cambio) | 1.913 | cabe |

El muro siguiente es el de cids (859 libres), suficiente si cada liga nueva usa uno.

## Regulaciones: 4096 no era un tope duro

`patchset.py --caps regulations=N` y `mkregs.py N` aceptan N hasta 65535. Con N=5200 ambos generan.
Control: el set regenerado con N=4096 es idéntico (sin una sola línea distinta) al `fl26caps.lua` instalado.

El generador del set instalado (`--teamwide`, equipos > 16.380) **no está en el HEAD de beta-0.5.0**.
Está en el commit `5b942dec`; hay copia en `D:\FL27-backups\ampliacion-20261209\generador`.

    git archive 5b942dec tools patches sider | tar -x -C <carpeta>
    set FL26_EXE=<FL_2027.exe>
    python tools/patchset.py teams-coaches-regs-players-dates-matches-upper-mlcopy-fixtures-calendar-pk32-standings-cidwide-regions --fl27 --calendar-elem4 --teamwide --caps teams=24000,coaches=18000,regulations=5200 --match-cap 600000 --fixture-cap 32000 --standings-tables 3600 --standings-header 1024 --install-copy

## Slots: capacidad por slot

La región de listas de clubes es fija (~91.000 entradas). `mkslots.py` admite ahora:

- hasta 4096 slots;
- `--need fl26world.txt`: cada slot recibe al menos los clubes de su liga (Classics de 30-32 no se recortan);
- `--min-per N`: mínimo aceptable para el resto.

| Slots | Capacidad base |
|---|---|
| 2304 (instalado) | 32 |
| 2600 (candidato) | 28 |
| 2816 | 26 |
| 3072 | 24 |

Con 2304 el módulo generado coincide con el instalado salvo `LOG_EVERY`.
Hay que regenerarlo con `--need` si una liga crece por encima de la base.

    python tools/mkslots.py 2600 --big 2600 --min-per 16 --need <fl26world.txt> --out fl26slots250.lua

## Candidatos

`D:\FL27-backups\ampliacion-20261209\candidatos`: `fl26caps.lua` (regs 5200), `fl26regs600.lua` (5200),
`fl26slots250.lua` (2600), `fl26comptab.lua` y `fl26editlist.lua` (`NSLOTS = 2600`).
`fl26clubs.dll` no cambia (ya admite 4096). Los anteriores están copiados en `..\actuales`.

## Prueba en el juego (09/12)

| Arranque | Módulos | Mundo | Resultado |
|---|---|---|---|
| 16:12 | ampliados | antes de 10a18364 | cae a los ~130 s (ucrtbase, 0xc0000409) |
| 16:15 | anteriores (control) | antes de 10a18364 | cae a los ~128 s, mismo fallo |
| 16:18 | ampliados | con 10a18364 | vivo a los 210 s, 0 Application Error |

La caída era de la normalización de mayúsculas (arreglada en 10a18364), no de la ampliación.
En el log del último arranque aplican los 8032 parches de caps, regs5200 (5/5) y slots 2600 (35/35).

Para volver atrás: copiar `D:\FL27-backups\ampliacion-20261209\actuales\*.lua` a `SiderAddons\modules`.

Sin probar: crear una carrera, guardarla y cargarla. Una carrera hecha con 2304 slots no debe darse por compatible.

## Antes de crear ligas

La sesión de copas informa que no quedan ids de regulación libres en 300-1023.
Hay que comprobar qué ids pueden usar las ligas nuevas.

## Corrección: el tope de equipos es 16.380 (09/12, 16:50)

La cifra de 24.000 equipos era errónea. El número de fila de un equipo ocupa 14 bits
(`id << 14 | fila`), y 0x3FFD-0x3FFF están reservados. La opción `--teamwide` de `patchset.py`
(commit 5b942dec) solo cambia el número que acepta `--caps`: no parchea el exe ni los DLL.
El inventario de lo que habría que cambiar está en `docs/research/teamwide15-inventory.md` (commit 090fc506).

Se añadieron 320 ligas (59 con clubes de NewLife y 261 genéricas), hasta 20.172 equipos. El arranque
no fallaba, pero el juego se congelaba al usarlo. El mundo se restauró desde
`D:\FL27-backups\ligas-newlife-20261209-163039` (16.333 equipos).

Los generadores quedan en `tools/fl27_ligas_newlife.py` (`--generic` para las inventadas). **No ejecutar
con --apply hasta ampliar el tope de equipos a 15 bits** o liberar equipos.

## Cómo pasar de 16.380 equipos sin ensanchar el número (09/12, análisis estático de FL_2027.exe)

El valor de un club es `id << 14 | fila`. La carga de Team.bin escribe `id << 14` (0x1414f5a66,
guardado en 0x1414f5a86); la fila se rellena después. El id ya identifica al club, así que las filas
pueden repetirse módulo 16.384 siempre que quien busca compruebe el id. No hace falta cambiar el
formato (el inventario de 15 bits toca miles de instrucciones).

Sitios que convierten la fila en posición del array de equipos:

| Dirección | Qué hace | Con filas >= 16.384 | Cambio propuesto |
|---|---|---|---|
| 0x1414b8520 | búsqueda binaria por (fila, id); un solo llamador (0x1414b8230) | el array deja de estar ordenado y no encuentra clubes | probar `fila`, `fila + 16384`; si no, recorrido lineal |
| 0x1414bb5d4 (en 0x1414bb580, 964 llamadas) | modo 2: `array[fila]` sin mirar el id | devuelve otro club | comprobar el id; si no coincide, `fila + 16384` |
| 0x1414bcae5 (en 0x1414bca80, 188 llamadas) | modo 2: `array[fila]` y comprueba el id | devuelve nulo | igual |

Los otros `imul 0x690` con máscara cercana (0x140ddd9dc, 0x14151845a, 0x14157e361) recorren con contador
y comparan el valor entero: no cambian.

Pendiente además:
- Filas cuyos 14 bits bajos son 0x3FFD-0x3FFF están reservadas: poner equipos de relleno en 16381-16383 y 32765-32767.
- DLL propios que suponen `fila == posición`: fl26join.c (`canon_listed`, sale si hay más de 0x3fff equipos),
  fl26swiss.c (`real_club`, `canon_club`); revisar fl26chain.c, fl26clubs.c y fl26match.c.
- El tope de 0x2ee en modo 2 lo cambian los parches de capacidad; comprobar con qué valor queda.
- Tablas por club con otro tamaño de registro indexadas por fila: el escaneo no halló ninguna, pero no
  sigue la fila a través de llamadas.
- Nada de esto está probado en el juego. Que la búsqueda binaria rota explique el congelamiento es una
  deducción, no una medición.

## Aplicado (09/12, 17:09)

Instalados `fl26teamrows.lua` + DLL, `fl26entrysort.lua` + DLL y el `fl26join.dll` ajustado.
Añadidas 320 ligas (59 con datos de NewLife, 261 genéricas): 2457 ligas, 20172 equipos,
4131 regulaciones. Libres: 55 huecos de menú, 3828 equipos.

Comprobado: arranque de 270 s sin errores. **Sin probar:** menús, partido rápido, crear, guardar y
cargar una Liga Máster. `fl26swiss.dll` no se ha ajustado: en carrera no reconoce a los clubes
con fila >= 16384 al sincronizar eliminatorias.

Volver atrás: tablas y fl26world.txt de `D:\FL27-backups\ligas-newlife-20261209-170144`;
`sider.ini` y `fl26join.dll` de `D:\FL27-backups\teamrows-20261209-170132`.

## Patron completado en DLL propias (09/12, 17:35)

- fl26swiss.c: team_array ya no devuelve 0 con mas de 0x3fff equipos (tope 0x10000); canon_club compara (v & 0x3fff) == (i & 0x3fff); real_club sondea fila, fila+16384... como fl26teamrows. Sin esto, en carrera no reconocia clubes con fila >= 16384 al sincronizar eliminatorias.
- fl26match.c: user_club/has_club/clubs() comparan el handle completo (id<<14|fila) en vez de la fila de 14 bits (colisionaban equipos con la misma fila modulo 16384); centinela 0xFFFFFFFF.
- fl26chain.c y fl26clubs.c verificados: trabajan por id (handle >> 14), no por fila; sin cambio. El centinela de relleno de clubs (0x3ffff) solo colisionaria con el equipo id 15 en la fila 16383 (el id 15 esta en la fila 15).
- Rellenos en 16381-16383: NO movidos todavia. Con teamrows sondeando, los equipos reales en esas filas (Chrudim, Horni Redice, Hradec Kralove B) son encontrables; moverlos obliga a reempaquetar todas las referencias (CompetitionEntry, PlayerAssignment, etc.). Pendiente solo si el congelamiento persiste tras estos parches.
- Verificado: DLLs recompiladas (zig 0.16.0) e instaladas con respaldo en D:\FL27-backups\teamrows-pattern-20261209-173533; arranque con FL 2027 start.exe vivo >150 s, 0 Application Error, teamrows cap 24000, swiss/match OK. Sin probar: menus/copas en uso y carrera (crear/guardar/cargar).

## Freeze de carga en ef0 por encima de 16384 registros (09/12 noche, sin resolver)

- Sintoma: con 20172 equipos el juego se para tras `uniparam loaded`, sin llegar a la pantalla de ingreso. Hilo de carga girando en `exe+0x1502477/482` dentro del tercer escaner del trio (`0x141500ef0`, unico llamador `0x141504580` en `0x14150483f`), invocado por registro desde `0x1414ff0e0` (stride `0x690`, dos sitios `0x14ff24c`/`0x14ff48f`). Medido con `fl26scanlog`: el indice del caller supera 16384, avanza lento (~0,1 s por registro envuelto, escaneo de vector a ceros) y se para en un registro entre 17884 y 18383. Truncar Team.bin a 16384 registros deja pasar el punto: es el techo de filas de 14 bits, no un dato corrupto (escaneo UTF-8 limpio).
- Intentos (todos verificados con `FL 2027 start.exe`, nunca con arranque directo): saltar el trio (la carga sondea el trabajo por registro y no termina), aliasar el puntero de registro (los limites salen de la struct del trio), clampar el conteo `[rbp-0x18]`, saltar al `done` (`0x150287b`) o al epilogo (`0x15029ff`) desde cabecera/compare inferior/compare interno del bucle, e incrementar el contador `esi` en cabecera o abajo. El modulo instalado `fl26wrap` (gancho en el caller del trio + cueva en `0x1502482` que salta al epilogo si el indice >= 16384) no llega a actuar: la cueva se muestrea apenas y lee el flag a 0. Sospechas: flag global limpiado por llamadas concurrentes al trio, o back-edges que evitan los compares parcheados. REA fallo al analizar el exe (timeouts) y Ghidra apunta a `FL26-slices.exe`; analisis con capstone local + muestreo externo de RIP/pilas (`D:/FL27-backups/sample_threads2.py`).
- Siguiente paso previsto: parchear los despachos por fila de `ef0` al modelo modulo 16384 con sondeo (patron fl26teamrows) para acotar begin/end, o flag thread-local en la cueva. Si aun asi persiste, mover los rellenos de 16381-16383 reempaquetando referencias. Bisecar las +320 ligas (respaldo pre-320 `D:\FL27-backups\ligas-newlife-20261209-170144`, estado actual preservado en `diag-preserve-20261209-180818`) para aislar el registro exacto.
- Al parar (a peticion del usuario): sin procesos, mundo actual intacto, `fl26wrap` instalado pero ineficaz, `fl26scanlog` fuera del ini. Sin verificar en juego: menus, copas y carrera.

## Congelamiento con 20.172 equipos: el tope de entrenadores (09/12, 20:50)

Al cargar Team.bin el juego crea un entrenador por equipo (0x1414f63ae incrementa el contador de
entrenadores). Con `coaches=18000`, a partir del equipo 18.000 no hay sitio: el arranque se quedaba en el
bucle de alineaciones (0x141502460, llamado por el recorrido de todos los equipos en 0x141504d10)
con el equipo de la fila 18000. Lo localizó `tools/native/fl26watch.c` (testigo de diagnóstico que
anota dónde están los hilos más ocupados).

Arreglo: módulo de capacidades regenerado con `--caps teams=24000,coaches=24000,regulations=5200`
(el resto de opciones como arriba). Tras 200 s sin bucle. **Regla: coaches >= teams.**
Respaldo del módulo anterior: `D:\FL27-backups\ampliacion-20261209\fl26caps-coaches18000.lua`.

### Entrenadores 32.000 y fuera fl26wrap (09/12, 21:00)

El freeze de `ef0` que documentó Open Code (atasco entre los equipos 17.883 y 18.383) es este mismo:
el tope de 18.000 entrenadores. `fl26wrap` (que cortaba ef0 por encima de 16.384) queda fuera de
`sider.ini`: ya no hace falta y se saltaba el trabajo de esos equipos. Tope de entrenadores subido a
32.000 (teams=24000, coaches=32000, regulations=5200). Arranque de 230 s: sin bucle y sin errores.
Respaldo: `D:\FL27-backups\coaches32000-205600`.

## Segunda ampliación (10/12, 16:13)

| Recurso | Antes | Ahora |
|---|---|---|
| Huecos de liga (slots) | 2600 | 3200 (capacidad por hueco 22; `--need` respeta las ligas más grandes) |
| Equipos | 24.000 | 32.000 (`fl26teamrows` ya sondea fila + 0x4000·k) |
| Entrenadores | 32.000 | 40.000 (regla: entrenadores >= equipos) |
| Identificadores de competición | 4096 | 65.535 |

El tope de 4096 cids era la clave con la que el censo ordena las regulaciones (0x1414ed110):
`cid<<20 | tipo<<16 | id` en 32 bits, así que solo cabían 12 bits de cid. `fl26entrysort.dll`
sustituye también esa ordenación (dos llamadas, ambas en el censo) por una con clave de 64 bits
leída de la fila (cid bajo +8, alto +0x910). `fl26cup.c`: la lista de copas y su `seen[]` ya no
cortan en 4096.

Instalado: caps `teams=32000,coaches=40000,regulations=5200`, `mkslots.py 3200 --big 2600
--min-per 16 --need <fl26world.txt>`, `NSLOTS = 3200` en fl26comptab.lua y fl26editlist.lua.
Arranque de 6 min: carga completa (4,9 GB), sin bucle, 0 errores. Sin probar aún una liga con
cid >= 4096 en el juego. Respaldo: `D:\FL27-backups\limites-3200-32000-20261210-161343`.

## Calendarios de liga para todo el mundo (15-12-2026)

`fl26swiss.c` cortaba a 512 tres listas: las ligas cuyo calendario se ajusta a sus jornadas (hay 3.851), las de
calendario enero-diciembre (925) y las de calendario propio `rcal` (1.115).

| Tope | Antes | Ahora |
|---|---|---|
| `MAX_OUR_LEAGUES` (y enero-diciembre) | 512 | 8192 |
| `MAX_RCAL` | 512 | 4096 |
| `RMEMO` (fechas ya dadas a una liga) | 512 | 8192 |
| Primera jornada anotada, avisos por liga | 64-512 | todas, por índice directo |

- El juego pide las fechas de una liga una vez por partido: por eso `RMEMO` tiene que cubrir todas las ligas (si no,
  dos se quitan el sitio y cambian de fechas a mitad) y las búsquedas son por índice.
- Un día guarda unos 8.200 partidos. Simulado con el mundo real (calendario de partida aproximado, sin copas): antes
  no cabían unos 230.000 de 550.000 partidos; solo con los topes, 66.705; con `full_days` (las ligas sin `rcal`
  también evitan los días llenos), ninguno, y el día con más tiene 7.936.
- Pruebas: `test_rcal_days.py` (casos nuevos). Arranque: 7 seguidos bien con la DLL final; el primero se cerró en
  0x14195849c, el cierre a propósito del inicio de gráficos (`research-findings.md`), que no se repitió.
- Sin probar: crear una carrera y jugar una temporada. Respaldo: `D:\FL27-backups\swiss-calendarios-20261215-084920`.

### Resto de listas de 512 (15-12-2026)

| Lista | Tope antes | Ahora | Entraban / entran |
|---|---|---|---|
| Ligas por debajo de la máxima categoría (`MAX_LOW_REGS`) | 512 | 8192 | 512 / 3.108 |
| Sorteos de copa (`CD_MAX`) | 512 | 2048 | 512 / 639 |
| Franja de ascensos y descensos (`g_gzone`) | 512 | 8192 | 512 / 1.638 |
| Días de copa por liga (`CUPD_MAX`) | 1024 | 8192 | 905 / 905 |
| Ligas que empiezan en julio (`MAX_JULY`) | 512 | 8192 | 140 / 140 |
| Campeones de copa y órdenes por plantilla guardados (`CUPWIN_N`, `SEED_N`) | 512 | 2048 | se llenan jugando |

- El archivo `fl26swiss-state.bin` guarda registros sueltos: su formato no cambia.
- No se tocan `MAX_CCUP` (363 líneas `ccup` de 512), `MAX_CAL_SCUPS` (153) ni las confederaciones (315 países): no cortan.
- Pruebas: `test_world_limits.py` (nueva). Las cinco que pedían tablas las buscan ahora con `fl26world.base_dir`
  (argumento, `FL26_PESDB` o `out/base-pesdb`, copia local de `pesdb/_base` fuera de git); `test_league_band.py` y
  `test_lib_lowdiv.py` comprobaban números o textos antiguos del código.
- Arranque, siempre con Sider abierto (sin él no se carga ningún módulo, y Sider se cierra con el juego): 5 de 7 bien con
  la DLL nueva; los otros 2 acabaron a los 109-115 s con código 0 (cierre normal, sin error en Windows) y no se
  repitieron en los 5 siguientes. Respaldo: `D:\FL27-backups\swiss-topes-20261215-093853`.
