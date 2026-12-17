# CAF, Shopee Cup, conectores de la Intercontinental y torneos de Asia (14/12)

## Conectores del sorteo de la Intercontinental (instalado, sin ver en partida)

Las 12 líneas estaban en `fl27ic.bin` (sprite 22, profundidades 765-776) pero declaraban color
con `0x2000`/`0x4000` sin el bit `0x8`. En las 667 pantallas de `dt11` el color solo se aplica con
`0x8`, y va en orden A,R,G,B (multiplicar `ff 00 00 00` + sumar `00 RR GG BB` = color plano, como
`entryMemberList.bin`, flags `0x650e`). La plate desnuda no tiene color propio: sin `0x8` no se ve.
`tools/fl27_ic_draw.py` usa ahora `0x650e` y gris claro `e6e6e6`; vale también para `fl27tree.bin`.
Respaldo `D:\FL27-backups\ic-conectores-color-20261214-091213`.

## Copas CAF (instalado, sin ver en partida)

Formato 2026-27 (cafonline.com): dos rondas previas, 16 clubes en 4 grupos de 4, cuartos,
semifinales y final. En FL27 había 8 grupos (16 directos + 16 ganadores de una previa de 32).

`python tools/fl27_caf_format.py JUEGO SALIDA`:

- La previa de 32 (2278 Champions, 2279 Confederation, día 232) es la 1.ª ronda.
- 2.ª ronda nueva (3235/3236, cids 1192/1193, un partido, relleno 233, día 236): ganador de la
  1.ª contra cada uno de los 16 que antes entraban directos. Las alternativas de la Confederation
  (`alt=`) pasan a la 2.ª ronda con su posición nueva.
- Grupos 2281/2283 a 16 clubes y 4 grupos (réplicas 5-8 borradas), relleno el día 238 con los
  16 ganadores; eliminatoria 2282/2284 de 8.
- `fl26cupmode.txt` a 4 grupos y `fl26cupmode.c` admite 4 grupos de CAF sobre la plantilla de 8
  (test en `tools/test_cupmode.py`).

Respaldo `D:\FL27-backups\caf-formato-20261214-091555`; copia en `D:\FL27-work\caf-20261214`.

## "Previa de Libertadores de 22 equipos"

Era la `lpre 2280 cup=2289`: 22 campeones de CONCACAF (Honduras, Guatemala, Haití...), no de
CONMEBOL. Esos clubes ya juegan la Central American Cup (4x5) y la Caribbean Cup (2x5), y la copa
2289 no existe. Se quitó la línea (va en el mismo cambio que CAF).

## Shopee Cup y las copas de selecciones de Fusion: no se juegan en la LM

- `ccup 33757` (Shopee Cup) tiene su cabecera en la base, pero **ni réplicas de grupo ni
  eliminatoria**: `ko=3065` es la fila de la «Liga sub-20 de Panamá». Igual ASEAN Hyundai Cup
  (= AFF Championship, ko 3066 = Liga sub-20 de Puerto Rico), FIFA ASEAN Cup, FIFA ASEAN
  Challenge Cup y FIFA Arab Cup (ko 3083 = réplica de grupo de la Champions).
- **72 líneas `ccup`** tienen su eliminatoria ocupada por una liga añadida después (Leagues Cup,
  Central American Cup, Caribbean Cup, CONCACAF Champions Cup, Nations Leagues, Gold Cup, OFC
  Nations Cup, playoffs de ascenso, copas estatales de Brasil...). Lista: comparar `ccup ... ko=X`
  con `league X` en `fl26world.txt`.
- El cargador de la LM (`fl26swiss.lua`) no lee `group_size=`, `qual=`, `rounds=`, `from=`,
  `until=`, `every=`, `order=`, `sizes=`, `seeds=` ni `guest=`: son claves de Fusion.
- En la LM solo hay grupos a una vuelta en casos hechos a mano (ACLE, Challenge, festival Sub-15);
  el resto juega ida y vuelta.
- Shopee real (2025-26): 2 grupos de 6 a una vuelta, semifinales y final a doble partido.

## Torneos de Asia pedidos (formatos consultados el 14/12)

| Torneo | Formato real reciente |
|---|---|
| EAFF E-1 (selecciones) | 4 equipos, liga a una vuelta (2025) |
| EAFF U-15 (M-Cup) | 2 grupos de 4 (2025) |
| AFF Championship | ya existe como «ASEAN Hyundai Cup» (2x5, semis y final a doble partido), sin filas |
| SAFF Championship | 6 equipos, 2 grupos de 3, semis y final (2026) |
| CAFA Nations Cup | 8 equipos, 2 grupos de 4; final de primeros y 3.er puesto (2025) |
| WAFF Championship | 12 miembros; la edición 2026 se aplazó sin fecha |
| WAFF U-23 | 9 equipos, 3 grupos, semifinales (1.º + mejor 2.º) |
| WAFF U-20 | 11 equipos, 3 grupos (4,4,3), semifinales |
| WAFF U-17 | 7 equipos, grupos y semifinales |
| Mekong Club Championship | 4-5 campeones (Camboya, Laos, Myanmar, Tailandia, Vietnam), eliminatoria |
| SAFF Club Championship | 8 clubes de 7 países, eliminatoria ida y vuelta (2026) |
| CAFA Silk Way Cup | 8 clubes (6 países), previa de 4; aplazada a 2026 |
| CAFA U-20 | 6 equipos, 2 grupos de 3, final y 3.er puesto (2025) |

Posibles olvidos: Copa del Golfo (Arabian Gulf Cup), ASEAN U-23/U-19/U-16, SAFF U-20/U-17,
CAFA U-17/U-23, Gulf Club Champions League (AGCFF) y Arab Club Champions Cup (UAFA).

Pendiente de decidir: las de selecciones solo tienen camino probado en Modo Copa; en la LM el
motor no juega grupos de selecciones a una vuelta ni lee las claves de Fusion.

## Torneos de Asia creados (instalado, sin ver en partida)

`tools/fl27_asia_regional.py GAME OUT` crea 14 copas (cids 188-201, regulaciones 3237-3264 y sus
réplicas). Motor LM: `legs=1` en `ccup` (grupos a una vuelta de 3 a 7, en sus `gdays`), semifinales
con tres grupos (tres primeros y mejor segundo) y selecciones invitadas tomadas de la tabla de
equipos cuando ninguna liga las tiene. Eliminatorias de 4 u 8 a doble partido con final única
(fila de la Europa League, 7 días); finales solas con `adv=1 kolike=7` (fila de supercopa).

| Copa | Formato | Modo copa |
|---|---|---|
| Campeonato EAFF E-1 | 1 grupo de 4 + final 1.º-2.º | no |
| Campeonato Sub-15 de la EAFF | 2x4 + semifinales | sí (44/45) |
| Campeonato de la AFF | 2x5 + semifinales | no |
| Campeonato de la SAFF | 2x4 + semifinales (grupos de 2023) | sí (44/45) |
| Copa de Naciones de la CAFA | 2x4 + final de primeros | no |
| Campeonato de la WAFF | 2x4 + semifinales | sí (44/45) |
| Campeonato Sub-23 de la WAFF | 3x3 + semifinales | no |
| Campeonato Sub-20 de la WAFF | 3x4 + semifinales (12 en vez de 11) | no |
| Campeonato Sub-17 de la WAFF | 2x4 + semifinales | sí (44/45) |
| Campeonato Sub-20 de la CAFA | 2x3 + final de primeros | no |
| Campeonato de Clubes del Mekong | eliminatoria de 4 (campeones VN, TH, KH, LA) | sí (46/46) |
| Campeonato de Clubes de la SAFF | eliminatoria de 8 | sí (46/46) |
| Copa Silk Way de la CAFA | 2x4 + semifinales | sí (9/10) |
| Copa Shopee | 2x6 + semifinales (clubes de la ASEAN) | no |

Fuera del modo copa quedan los grupos de 3, 5 o 6 y las finales solas: el modo copa no tiene
plantilla de esa forma. Las líneas antiguas de Shopee (33757) y ASEAN Hyundai (33758) salen del
mundo y de los menús; sus filas siguen en la base, sin uso. Copia: `D:/FL27-backups/asia-regional-20261214-094141`.

Posibles torneos que faltan (no creados): Copa del Golfo, ASEAN Sub-23/Sub-19/Sub-16, SAFF
Sub-20/Sub-17, CAFA Sub-17/Sub-23, Liga de Campeones de Clubes del Golfo y Copa de Campeones
Árabe de clubes.

## Segunda tanda: AFC, CAF, OFC y CONCACAF, todas en modo copa

Mismo generador (`tools/fl27_asia_regional.py`). Ahora salta las copas que el mundo ya tiene (por
nombre), sustituye la línea de cada copa en `fl26cupmode.txt` y `fl26cupnations.txt` y pone la
confederación de su carpeta en la fila de competición (AFC 3, CAF 5, CONCACAF 6, OFC 7). Las 45
copas van al modo copa: un grupo con la plantilla 3/4, selecciones con la 44/45, clubes con la 9/10 y
eliminatorias solas con la 46/46. La excepción de `fl26cupmode.c` cubre los cids 188-255.

| cid | Copa | Formato |
|---|---|---|
| 202 | Copa de Naciones del Golfo | 2x4 + semifinales (grupos de 2024) |
| 203-206 | ASEAN Sub-23 / Sub-19 / Sub-17 / Sub-16 | 3x4 + semifinales (equipos SUB-23, SUB-20, SUB-17, SUB-15) |
| 207-208 | SAFF Sub-20 / Sub-17 | 2x3 + semifinales |
| 209-210 | CAFA Sub-17 / Sub-23 | 2x3 + final de primeros |
| 211 | Liga de Campeones de Clubes del Golfo | 3x4 + semifinales (campeones y subcampeones del Golfo) |
| 212 | Copa de Campeones Árabe | 4x4 + cuartos (clubes de ligas árabes de Asia y África) |
| 213 | CHAN | 4x4 + cuartos |
| 214 | Copa COSAFA | 4x3 + semifinales de primeros |
| 215 | Copa CECAFA | 3x3 + semifinales |
| 216 | Copa de Naciones WAFU-UFOA | 2x4 + semifinales |
| 217 | Torneo de la UNAF | 1 grupo de 5 + final |
| 218-219 | COSAFA Sub-20 / Sub-17 | 3x4 / 2x4 + semifinales |
| 220-221 | CECAFA Sub-20 / Sub-17 | 3x3 / 2x4 + semifinales |
| 222-223 | WAFU-UFOA B Sub-20 / Sub-17 | 2x4 + semifinales |
| 224-225 | UNAF Sub-20 / Sub-17 | 1 grupo de 5 + final |
| 226 | Copa Kagame de la CECAFA | 3x4 + semifinales (campeones de África oriental) |
| 227 | Juegos del Pacífico | 2x4 + semifinales |
| 228 | Copa MSG de Melanesia | 1 grupo de 5 + final |
| 229 | Copa de Polinesia | 1 grupo de 4 + final |
| 230 | Copa Centroamericana | 1 grupo de 6 + final |
| 231 | Copa del Caribe | 2x4 + semifinales |
| 232 | Campeonato Sub-15 de CONCACAF | 2x4 + semifinales |

La Intercontinental: el repechaje África-Asia-Pacífico (`ccup 2361`) toma ahora `1797:1`, el
campeón de la OFC Pro League, en vez del ganador de la OFC Champions League (2291). En el modo copa,
el slot 1582 de esa liga entra en el filtro de los cids 1 y 6 de `fl26cupconf.txt`.

Arreglo de la primera tanda: las siete copas que pasaban al modo copa habían quedado con una línea
`nations` vacía, que el DLL tomaba como "sin selecciones" (manda la última línea de cada copa).

La liga saudí de primera es nativa (regulación 162, cid 139, 18 clubes; no tiene línea `league` en el
mundo): la Liga del Golfo y la Árabe toman de ahí sus plazas, como ya hacen la AFC Champions League
Two y el Mundial de Clubes. Fuentes de
formato: [COSAFA Cup 2025](https://en.wikipedia.org/wiki/2025_COSAFA_Cup),
[CHAN 2024](https://www.cafonline.com/totalenergies-african-nations-championship/),
[Kagame Cup 2025](https://en.wikipedia.org/wiki/2025_CECAFA_Kagame_Cup),
[OFC Pro League](https://www.ofcproleague.com/).
Copias: `D:/FL27-backups/regionales2-20261214-095234` (y `modules-before-nationsfix`).
