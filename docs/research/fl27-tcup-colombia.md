# FL27 - Motor tcup: cuadrangulares de la B y Copa BetPlay (12/12/2026)

Estado: instalado y probado offline; véase §9 para el alcance actual. Los apartados 1–8 documentan el diagnóstico y porte iniciales.

## 1. Sintoma

En la copia (2), la Primera B (Torneo BetPlay, league 2011) y la Copa BetPlay (cid 123,
reg 126) no avanzan ni en Liga Master ni en Modo Copa:

- los cuadrangulares (regs 533-538) no se sortean ni se juegan;
- la Copa (126 y su fase de grupos 539) no aparece con plazas.

## 2. Causa

El mundo instalado tiene 228 lineas `sline fl26_swiss_tcup`, `_tgroup`, `_gstage` y
`_lhalf`, y la DLL instalada (beta-0.5.0) **no exporta ninguna de ellas**; el
`fl26swiss.lua` instalado tampoco tiene el despachador `sline`. Por eso:

- en Liga Master no hay linea `ccup` que mueva esas regulaciones (las `ccup` son el
  motor de copas de liga; 126 y 533-538 solo existen como `tcup`);
- en Modo Copa la 126 es **tipo 1 con 0 plazas** en su fila, el mismo caso que la
  Carabao: sin motor detras, la pantalla abre vacia.

Comprobado: `fl26_swiss_tcup/tgroup/gstage/lhalf` ausentes en la DLL instalada; 228
lineas presentes en `modules/fl26world.txt`.

## 3. El motor existe (trabajo de Nissin)

Rama `review/conmebol178` (cabeza `87133d0e`, sobre `5068a089` "CONMEBOL countries
(FL 2027): ... Colombia ..."). Es la unica rama del repo con las cuatro piezas:

| Pieza | Export / funcion |
|---|---|
| Copas de eliminatorias por regulacion | `fl26_swiss_tcup`, `_tcupy`, `_tcup_result`, `_tcup_result_y`, `_tcup_rank` |
| Tablas de grupo de copa | `fl26_swiss_tgroup` |
| Pantalla de grupos de la copa | `fl26_swiss_gstage` (item "standings" del popup) |
| Mitades de liga (Apertura/Finalizacion) | `fl26_swiss_lhalf`, `_ldates` |
| Cargador | `world_slines` en `sider/experimental/fl26swiss.lua`: `sline <export> <numeros>` |

Banderas de la rama y correspondencia con las lineas colombianas:

| Flag | Valor | Uso en Colombia |
|---|---:|---|
| `TC_F_BETTER` | 1 | empate a favor del mejor ubicado |
| `TC_F_HOMEBEST` | 2 | el mejor ubicado en casa |
| `TC_F_TRI` | 4 | triangular |
| `TC_F_ACCUM` | 8 | acumulado |
| `TC_F_HOME2` | 16 (0x10) | ida/vuelta sin resiembra, mejor ubicado segundo |
| `TC_F_UYDEF` | 32 (0x20) | definicion uruguaya |
| `TC_F_SAMEWIN` | 64 (0x40) | mismo ganador |
| `TC_F_ALTHOME` | 128 | localias alternas |

Las lineas instaladas usan 0x11 (126, 534, 536) y 0x51 (537), es decir
`BETTER|HOME2` y `BETTER|HOME2|SAMEWIN`: la rama de referencia las interpreta. Las
versiones anteriores (p.ej. `e5d2bbaf`, 23/11) no definen 0x10 ni 0x40.

## 4. Formato de las lineas (decodificado del mundo instalado)

### tcup
`sline fl26_swiss_tcup <reg> <fill> <tier|flags<<8> <nr> ( <legs|reseed<<4> <dia1> <dia2> ) x nr <nt> ( <ronda> <A> <B> ) x nt [ <ng> ( <n> <fuentes> ) x ng ]`

### tgroup
`sline fl26_swiss_tgroup <id> <reg tcup> <modo> <k> <copas x k> <n> <indices de cruce x n>`

### gstage
`sline fl26_swiss_gstage <id> <reg tcup duena> <paginas> ( <k> <ids tgroup x k> ) x paginas`

### lhalf
`sline fl26_swiss_lhalf <id> <reg liga> <ronda desde> <ronda hasta> <reg extra> <dia desde> <dia hasta>`

### Fuentes
`0x1` TAB (puesto en tabla), `0x2` WIN, `0x3` LOSE, `0x4` RANK/BEST, `0x5` club fijo,
`0x7` lhalf, `0x8` modos, `0x9` plantilla mas fuerte, `0xA` tabla final anterior,
`0xB` campeon de copa, `0xD` grupo, `0xE` miembro de grupo de la Copa de la Liga.

## 5. Las ocho regulaciones colombianas

| Reg | Nombre | Fill | Tier/flags | Formato | Fuentes |
|---|---:|---:|---|---|---|
| 126 | Copa BetPlay | 212 | 1 / 0x11 | 5 rondas a 2 vueltas, 23 cruces (8-8-4-2-1) = 24 clubes | 8 lhalf, 8 TAB, 8 grupo, 22 win |
| 533 | Cuadrangulares I | 124 | 1 / 0x01 | 6 jornadas a 1 partido, 24 cruces = 2 grupos de 4 a 2 vueltas | 48 lhalf (7/8) |
| 534 | Final I | 166 | 2 / 0x11 | 1 cruce a 2 vueltas | grupo |
| 535 | Cuadrangulares II | 299 | 1 / 0x01 | igual que 533 | 48 lhalf (7/8) |
| 536 | Final II | 341 | 2 / 0x11 | 1 cruce | grupo |
| 537 | Final anual | 349 | 2 / 0x51 | 1 cruce | modo 9 |
| 538 | Repechaje | 356 | 2 / 0x11 | 1 cruce | LOSE/BEST |
| 539 | Copa BetPlay - Grupos | 128 | 1 / 0x01 | 5 rondas, 40 cruces | 0xE (miembro de grupo) |

Mitades de liga: `lhalf 7` = league 2011 rondas 0-14 y `lhalf 8` = rondas 15-29; el
Torneo BetPlay tiene 16 clubes a 2 vueltas = 30 jornadas, asi que cada mitad es un
torneo de 15 fechas. De ahi salen los 12 clasificados a los cuadrangulares
(8 a los dos grupos de 4 y el resto al repechaje).

Tablas de grupo: ids 74/75 (533, final 534), 76/77 (535, final 536) y 78-81 (539 con
la copa 126, 10 miembros cada una). `gstage 12` (2011, 2 paginas de 2 tablas: 74 y 75)
y `gstage 13` (76 y 77) son el item de posiciones en el popup del torneo.

## 6. Plan de porte (lo pendiente)

1. **Portar el bloque tcup** de `review/conmebol178` a `beta-0.5.0`: es un porte, no
   una copia (nuestra Swiss tiene 22857 lineas frente a 21117). Dependencias a
   arrastrar: `find_rec`, `ic_fresh`, `cwc_club`, `tc_key_t`, `tc_gen_key`,
   `ko_round/ko_slot/ko_match/ko_winner`, `kc_create_fn`, `kc_sched_fn`,
   `sched_rebuild`, `ic_list/ic_new_edition/ic_register_reg`, `cupwin_of`,
   `state_store`, `abs_day`, `today`, `rc_cal_year`.
2. **Enganchar**: `tc_dates` en el `date_handler` (junto a `kc_dates`), `tcup_tick`
   en el bucle de dia (junto a `kcup_tick`), y los hooks `GSTAGE_RVA`/`tcpg_*` para
   las paginas de eliminatoria y la pantalla de grupos.
3. **Cargador Lua**: traer `world_slines` (despacho generico `sline <export> <nums>`)
   al `fl26swiss.lua` de beta, con el log por linea.
4. **Verificar offline**: compilar con zig y probar el parser con las ocho lineas
   colombianas reales (que las acepte y cuente cruces/rondas), mas un caso de fuente
   LHALF y otro de grupo.
5. **Probar en juego**: LM con un club de la B (cuadrangulares tras la jornada 15) y
   Modo Copa con la Copa BetPlay (16 avos -> final), mirando
   `fl26swiss: tcup -- day ... round ... made`.
6. **Ampliar la Copa a 36** (20 de A + 16 de B): regenerar la linea 126 con 16 cruces
   en la ronda 0 (32 clubes) y 4 entradas directas, o 18+18; el motor admite hasta
   `TC_MAXT 128` cruces y 4 tipos por ronda (64 cruces). Requiere ajustar tambien
   `tgroup`/`gstage` de la 539 y las fechas (5 rondas actuales).
7. **Sembrar 8 en octavos/cuadrangulares**: ya descrito por 533/535 (dos grupos de 4).
   Si se quiere "8 a octavos" como ronda previa, es una ronda nueva en 533/535 con
   fuente TAB y no tocar la final.

## 7. Riesgos y avisos

- La rama `review/conmebol178` esta construida sobre otro estado del arbol: hay que
  portar por bloques y recompilar, no fusionar la rama entera.
- `539` usa fuentes `0xE0000000` (miembro de grupo de la Copa de la Liga): solo esa
  rama las resuelve; una version anterior dejaria los cruces vacios.
- Los ids de tabla 74-81 y los de `gstage` 12/13 estan tomados por Colombia; al anadir
  competiciones hay que elegir ids libres.
- No se ha tocado la Copa ni los cuadrangulares instalados: el mundo sigue igual y la
  correccion del descenso B<->C Especial (2/2) ya esta aplicada.
## 8. Portado (12/12/2026): nucleo tcup en beta-0.5.0

Estado: **aplicado a la copia (2)**, pendiente de prueba en juego.

- `tools/native/fl27tcup.h` (nuevo, ~1050 lineas) con el nucleo de la version autonoma
  del 23/11: parser `fl26_swiss_tcup`, `_tcupy`, `_tcup_result`, `_lhalf`,
  `tc_source` (TAB, WIN, LOSE, RANK, lhalf, fijo, modos 1-6), `tc_make`,
  `tcup_tick`, `tc_dates`, `lh_table`, y el parser `tgroup` con su tabla
  (`tg_rows`, `tg_place`, `tg_member`).
- Fuentes nuevas respecto al 23/11: `0xD0000000 | id << 8 | place` (puesto del grupo:
  las finales 534/536) y `0xE0000000 | id << 8 | seat` (miembro del grupo: los grupos de
  la Copa, 539). `LH_MAX` sube de 4 a 16: Colombia usa los ids 7 y 8.
- Frescura: `ic_fresh`/`tc_fresh` propias (una ronda es de esta temporada cuando su
  primer partido lo es), `tc_cal_year` lee el ano del bloque. Sin las `rc_*` del laboratorio.
- Enganches en `fl26swiss.c`: prototipos + `tc_dates` en el `date_handler` (junto a
  `kc_dates`) y `tcup_tick()` en el bucle de dia (junto a `kcup_tick`).
- `sider/experimental/fl26swiss.lua`: despachador `world_slines` ("sline <export>
  <nums>" -> `GetProcAddress` + llamada), asi que las 262 lineas del mundo ya se cargan.
- **No portado** (siguiente paso): capas de pantalla `tcpg` (paginas de eliminatoria),
  `gstage` (item de posiciones y pantalla de grupos), `keep2/par/cat/uy/mphase/izone/
  lbonus/lacc/lcarry`. Sin `gstage`, los grupos de la Copa (539) no tienen pantalla; sin
  `tcpg`, la previa del cuadro usa la del juego.
- Corrección posterior: la final 537 usa modo 9 y se resolvió en el segundo porte.
- Pruebas: `tools/test_tcup_colombia.py` (38 comprobaciones: las 8 copas, 8 tablas de
  grupo y las 2 mitades aceptadas; lineas malas rechazadas; forma de cada copa 8-8-4-2-1,
  dos grupos de 4 a 6 jornadas, finales a ida y vuelta). `test_season_sum.py` en verde,
  con los 10 controles de la fecha de clasicos.
- Respaldo: `D:/FL27-backups/tcup-port-20261211-230130` y
  `.../tcup-port2-20261211-230405`.
- En juego, buscar en `sider.log`: "sline fl26_swiss_tcup (N values) -> K" y en el log de
  Swiss "tcup -- day ...: reg 533 round 1 of 6 made". Si una copa no se llena, la linea
  dice que fuente falta.

## 9. Auditoría e instalación del 12/12/2026

El primer porte aceptaba 48 copas, pero Colombia empezaba después de esa posición.
La prueba anterior filtraba las líneas antes de pasarlas a la DLL. El cargador ahora
selecciona 27 líneas compatibles dentro del mundo de 228 tcup: 11 copas (126 y
530–539), diez grupos (72–81), dos mitades, tres calendarios y el sorteo 6.
Se comprobó la función Lua real con LuaJIT y el arranque con FL 2027 start.exe.

- Liga Master: A con 19 fechas por semestre, eliminatoria de ocho en el primero
  y cuadrangulares en el segundo. B con 30 fechas, cortes 0–14 y 15–29, ocho
  primeros por semestre y dos cuadrangulares de cuatro a doble vuelta. Los líderes
  juegan la final. La 537 usa 0x80090100/01 (modo 9); si coinciden los campeones
  se omite la final. En esta adaptación la segunda plaza pasa al subcampeón de
  la 536 en ese caso; de lo contrario depende del repechaje 538 (perdedor de 537
  contra el primero disponible del 3.º al 6.º anual). No es una certificación DIMAYOR.
- Reclasificación 119 = 168 + 169, ordenada por puntos, diferencia y goles. No se
  verificó la adjudicación de los cupos internacionales. Para descenso se calcula
  puntos/partidos de hasta tres años. El mundo trae los mismos 56/38 y 72/40 para
  los 20 clubes en 2024/25; no se toman como historial real. Se usan años jugados
  disponibles, archivos fl27-betplay-<inicio>-<club>-<año>.bin junto a los guardados.
  Las carreras con mismo inicio y club pueden compartir historial; cambiar de club
  o no disponer de registros puede acortar la ventana.
- La DLL join instalada no admite rprom2/rdown. Chain consulta las tablas completas
  de Swiss antes del cierre y aplica A/B y B/C por separado. B/C con dos plazas
  desde que hay tabla de 30 clubes en C es la variante solicitada. La referencia
  de Nissin suspende ese movimiento en 2026 y 2027. El intercambio con los grupos
  inferiores sigue siendo responsabilidad de gset 30.
- Copa: 20 clubes en cinco bombos de cuatro (A 9–20 y B 9–16), cuatro grupos
  de cinco a una vuelta; A1–B8, A2–B7, etc. por las otras ocho plazas. Los
  dos primeros por grupo y ocho ganadores juegan octavos. Total 40 + 46 = 86.
  En Modo Copa se usan las entradas de CompetitionEntry, no una tabla de LM.
- Clásicos: 190 partidos más diez en una jornada adicional. Plantillas comentadas
  en ambos mundos, con localía invertida; las parejas son propuestas configurables.
  En la superposición de Swiss, B abre las tablas de grupos e izquierda/derecha
  cambia de grupo. Se actualizan al seleccionar la página. No equivale a tcpg/gstage nativos.

### Evidencia y pasos de comprobación

Respaldo: D:/FL27-backups/betplay-20261212-054030. Se verificaron los hashes de
Swiss, Chain, CupMode y el Lua. El instalador de datos tools/fl27_betplay.py conserva
los dos mundos por separado; una segunda ejecución reportó cero cambios. El log
de CupMode registra 36 entradas para 126, 20 para 539 y ocho para 530/531/533/535.
Sider registró tcup hasta 11, gdraw 20, ldates 3 y cupmode status=0.

Pruebas: test_tcup_colombia.py, test_cupmode.py, test_season_sum.py,
test_b494_colombia_chain.py y los binarios C test_betplay (argumento: fl26world.txt)
y test_betplay_chain. El simulador inyecta resultados y registros sintéticos: diez
ediciones, finales, grupos incompletos, años anteriores, promedios e intercambio
20/16/30. No ejecuta el creador nativo de partidos ni el pase real de temporada.

En juego queda por verificar: iniciar 126 con usuario de grupos y de 1B, avanzar
a octavos y final; comprobar los dos cortes de 2011, los resultados de 537/538 y
las líneas BetPlay: ready/applied al pasar de diciembre a enero; reabrir la partida
y comparar las listas con los clasificados. No se da por probado el descenso en vivo.


## Panel de sorteo de grupos (14/12)

La Copa BetPlay (126) y su fase de grupos (539) se dibujan ahora con el panel
privado de dos columnas del Elite: dos grupos de cinco por página (A/B y C/D),
cada grupo completo en una columna; la copa completa añade una tercera página
con las ocho llaves de los 16 clasificados. La variante es 3177 y L/R recorre
las páginas. El sorteo se recalcula con Sortear mediante domestic_preview; el
orden sigue siendo el de fl26_cupmode_draw_order para Swiss.


### Ajuste de una página (14/12)

El sorteo de BetPlay muestra los cuatro grupos A-D completos en una sola
página, cada uno con sus cinco equipos. La copa completa conserva una segunda
página para las ocho llaves. Usa la variante 3177 con fl27acl2.bin.
