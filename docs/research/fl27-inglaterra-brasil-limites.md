### 2026-12-12 — Inglaterra hasta el nivel 7, cadenas y copas de Brasil: estado y límites

**Inglaterra (Liga Master).** Niveles 1-7 presentes y enlazados: Premier
(17), Championship (79), League One (365), League Two (366), National
League (367), North/South (368/951) y los cuatro Step 7 (1629-1632).
Entre la National y North/South manda el conjunto de grupos 6; entre
North/South y los Step 7, el 40; los play-offs son ccups 687-690 y 696.
**La cadena no se rompe por nivel, se rompía por tope:** el registro de
arranque traía 87 pares descartados («more than 256 chain pairs») porque
`MAX_CHAINS` era 256 y el mundo pide 343. Ahora: 512 cadenas, 128 conjuntos
de grupos (había 58 de 64), 1024 ligas en conjuntos (había 342) y 2048
movimientos por pasada. La prueba `test_chain_groups.c` añade el escenario
17: diez conjuntos enlazados, once divisiones, 220 clubes, nadie perdido
ni duplicado y la segunda pasada sin escribir nada.

**Límite — niveles 8 a 11.** No existen como ligas del mundo y no se pueden
crear con lo que hay: la asignación oficial de la FA para 2026-27 (Steps
4-6) lista ~175 clubes de Step 4 (nivel 8) y cientos más de Steps 5-6
(niveles 9-10), pero solo 11 de los de Step 4 tienen ficha de equipo en la
base NewLife (274 clubes ingleses en total, hasta el nivel 7) y el nivel
11 son ~45 ligas de condado sin lista de clubes. Sin registros de equipo
no hay ligas que enlazar; los topes ya están subidos para cuando existan.

**Copas inglesas.** Están la FA Cup, la Carabao (92, ver fl27-modo-copa),
la Community Shield y los play-offs de ascenso. Faltan la EFL Trophy
(niveles 3-4: equipos hay; falta construirla y verificarla en partida,
receta lista en fl27_brasil_cups este documento), la FA Trophy (niveles
5-8: falta el 8) y la FA Vase y la NLS Cup (niveles 9-11: bloqueadas por
los equipos). Ninguna se ha inventado a medias.

**Brasil — estatales.** Campeonato A1 de los 27 estados (1567-1593), A2
(34 ligas) y A3 (9), con enlaces `above` y ascensos/descensos: A1<->A2 lo
mueve el juego y A2<->A3 entra en la cadena de fl26chain (nivel 3 impar),
que era justo la que el tope de 256 dejaba fuera en las últimas ligas del
archivo. El A4 paulista comparte grupo con el A3 (gset 51). Pendiente de
ver en partida el primer cierre de temporada.

**Brasil — copas de estado.** Las copas 701-709 (Nordeste, Paulista, Rio,
Mineiro, Parana, Santa Catarina, Rio Grande do Sul, Pernambuco y Fares
Lopes) no podían llenar su campo: pedían las posiciones 1-8 de la
regulación 675 (los grupos de la Eurocopa) o invitaban por `clubs=` a
equipos que no están en ninguna liga de este mundo (ids 83xxx presentes en
Team.bin pero sin liga, y el equipo 45 repetido). Ahora toman el campo de
la tabla del campeonato estatal que corresponda (la del Nordeste, de los
nueve estados del nordeste: siete campeones y siete segundos), igual que
ya hacían las copas por estado 710-733; en `fl27_brasil_cups.py`. Las
listas de equipos de los masters 713 (Amazonas) y 724 (Parana) estaban
vacías y han recibido los ocho primeros de su liga. La Copa Verde (734)
ya mezclaba estados correctamente y no se ha tocado; la Finalissima (700)
sigue con invitados (50 y 7) sin verificar; la Sur-Sudeste (298) es del
plantillero nativo y su campo en Modo Copa sale de los elegidos, también
sin verificar en partida.

**Límite — Modo Copa.** Las copas de grupos de 2 (casi todas las
estatales) y las de club de 4 grupos (Nordeste, Verde) no tienen plantilla
nativa de club que clonar (las hay de 1 fase de liga, 4/6/12 de
selecciones y 8 de clubes): se juegan en Liga Master con el motor ccup,
pero no se pueden ofrecer en Modo Copa. `fl27_cupmode_apply_all.py` las
salta ya a propósito (3114 y 3147 constan en su lista). El patrón de
invitados inválidos también aparece en la OFC Nations Cup (698); fuera del
alcance de esta tanda.

**Verificación pendiente en partida** (cerrar y reabrir FL27): el arranque
debe decir 343 cadenas y los conjuntos nuevos; llenar un día de Paulista o
Nordeste en LM; el cierre de temporada de un estatal y del conjunto 40
inglés.
### 2026-12-12 (actualización) — Niveles 8 a 11 creados, sin intercambios

A petición expresa («solo que estén», como las divisiones bajas de España) se
han creado las 85 ligas que faltaban, sin ascensos ni descensos:

- Nivel 8 (Step 4): 8 ligas de 22. Nivel 9 (Step 5): 16 de 20. Nivel 10
  (Step 6): 15 de 20. Nivel 11: las 46 ligas del listado del sistema de
  ligas, de 5 equipos. Total: 85 ligas y 1026 equipos.
- Sin `above`, sin `promote`/`demote` y sin grupo: la cadena de fl26chain
  no crea pares para ellas y el juego no mueve a nadie entre ellas ni
  hacia el nivel 7. Son ligas jugables tal cual, en Select Team (país 204)
  y en Liga Master.
- Los equipos **no son los clubes reales** de cada división: sus fichas no
  existen en Team.bin (0 coincidencias con las asignaciones oficiales), así
  que los campos se llenan con equipos registrados sin liga (1.044
  disponibles; quedan 18 libres). Si una de estas ligas se juega, los
  clubes son esos equipos de otros packs ya presentes en la base.
- Ids: competiciones 4167 en adelante (el parche cidwide ya soportaba 71
  por encima de 4095; por debajo de 4096 solo quedaban 9 libres),
  regulaciones desde 36000 saltando las que usan las filas de grupos de
  las copas, slots nuevos tras el máximo del mundo. Totales: 4118 filas de
  competición y 4692 de regulación (tope 5200).
- Herramienta: `tools/fl27_england_lower.py <juego> <stage> [base]`.
- Desplegado con respaldo `D:\FL27-backups\england-lower-20261212-123535`
  (también incluye la cadena a 512 y las copas de Brasil de la tanda
  anterior, aún sin desplegar). Arranque verificado: 2991 ligas, 343 pares
  de cadena, 58 conjuntos de grupos, copas 701/702 registradas, sin errores.
- Límite preexistente sin tocar: `MAX_PROTECT` sigue en 1024 (el guardarraíl
  de listas vacías cubre las primeras 1024 ligas del archivo; las nuevas
  van al final, igual que otras muchas que ya funcionaban así).
### 2026-12-12 (actualización) — Copas inglesas creadas (despliegue pendiente)

Creadas con `tools/fl27_england_cups.py` sobre el mundo ya desplegado, en
`stage-cups/` (mundo, pesdb y los tres txt de Modo Copa), sin desplegar
porque FL27 sigue abierto:

- **EFL Trophy** (master 36085 / ko 36086): los 24 de League One y los 24
  de League Two.
- **FA Trophy** (36087/36088): los seis primeros de cada liga del nivel 8.
- **FA Vase** (36089/36090): los tres primeros de cada liga del nivel 9.
- **FA National League System Cup** (36091/36092): los 46 campeones del
  nivel 11 y dos segundos.

Las cuatro son copas de grupos de 8×6 con qual=2 (16 a la eliminatoria
directa), el formato que el motor ccup juega y que fl26cupmode clona en
Modo Copa desde la plantilla de 8 grupos de clubes (líneas `cup ... 9 10 8`
como la Sudamericana, 2287), con su línea de confederación y su carpeta en
Select Team. Son versiones reducidas de los torneos reales (48 equipos en
vez de 64/320/600), que es lo que el campo máximo de una ccup admite; el
llamado de grupos lo ponen las posiciones de las ligas de este mundo,
incluidas las de relleno de los niveles 8-11.

Al cerrar FL27 se despliegan los tres pesdb, los dos mundos y los txt de
Modo Copa (respaldo nuevo), y se verifica el arranque: las cuatro copas
registradas en el log y la EFL Trophy ofrecida en Modo Copa.
**Desplegado el 2026-12-12** (respaldo `D:\FL27-backups\england-cups-20261212-132624`):
el arranque registra las cuatro copas —«cup 36085/36087/36089/36091: 8
groups, 48 entries»—, fl26cupmode entra con estado 0 y no hay errores de
Lua. Queda por ver en partida el primer llenado de grupos (día de cada
coppa en Liga Master) y su selección en Modo Copa.
## Auditoría y garantías (2026-12-12)

### Integridad de la cadena (medido sobre el mundo instalado)

- 2.991 ligas en `fl26world.txt`, 4.697 regulaciones en pesdb.
- **0 enlaces `above` rotos**: cada destino existe en el mundo o es una
  regulación del propio juego (Premier 17, Championship 79, Série A/B de
  Brasil, Liga BetPlay, etc., que no se declaran como `league` y por eso
  no aparecen en el archivo).
- Inglaterra por niveles: nivel 3 = 365, 4 = 366, 5 = 367, 6 = 368/951,
  7 = 1.629-1.632, 8 = 8 ligas, 9 = 16, 10 = 15, 11 = 46. Los niveles 1-2
  son las ligas del juego.
- La cadena estaba **cortada entre el 7 y el 8** (los niveles nuevos se
  crearon sin `above`). Preparada en `stage-chain/` la continuación:

  | conjunto | enlace | descienden | ascienden |
  |---|---|---|---|
  | 59 | nivel 7 (4) → 8 (8) | 2 por liga = 8 | 1 por liga = 8 |
  | 60 | nivel 8 (8) → 9 (16) | 2 por liga = 16 | 1 por liga = 16 |
  | 61 | nivel 9 (16) → 10 (15) | 1 en 15 ligas = 15 | 1 por liga = 15 |
  | 62 | nivel 10 (15) → 11 (46) | 1 por liga = 15 | 1 en 15 ligas = 15 |

  Cada liga queda con el mismo tamaño (validado por script) y cada
  `group=` impide que fl26chain cree además un par suelto. Prueba nativa
  nueva (escenario 18 de `test_chain_groups.c`): los cuatro conjuntos se
  aceptan con las medidas reales, ningún conjunto se rechaza y ningún club
  desaparece ni se duplica. **Pendiente de desplegar**: FL27 estaba
  abierto al prepararlo.

### Copas de Inglaterra

Presentes y registradas: FA Cup (nativa, cid 15; `cup 23 23 46 46 0 15`,
catálogo y carpeta), Carabao (kcup 272, 92 clubes), Community Shield
(nativa, cid 86, carpeta), play-offs de la National League (689/690/696),
EFL Trophy, FA Trophy, FA Vase y NLS Cup (36085-36092, 8 grupos de 6 con
16 clasificados, cids 1198-1195 tras la corrección).

Límites reales de estas cuatro: 48 equipos (el máximo de campo de una
ccup), frente a 64/320/600 reales; sin fase previa ni eliminatorias de
condado; los equipos salen de las posiciones del mundo, no de las listas
oficiales de la FA.

### Brasil

- Estatales: A1 en los 27 estados, A2 en 26 y A3 en 8, todos con `above`
  válido; **27 de 27 estados tienen copa estatal** (los dos campeonatos sin
  copa son los sub-17 y sub-19, no estados).
- El ascenso A1↔A2 lo ejecuta el juego; A2↔A3 va por la cadena de
  fl26chain, que ahora no pierde pares por el tope.
- Copas 701-709: campo tomado de la tabla estatal (antes pedían la
  Eurocopa o invitaban equipos sin liga). 710-733: ya tomaban su estado.
  La Verde (734) mezcla 11 estados correctamente.
- Pendiente fuera de Brasil: la OFC Nations Cup (698) y la Finalissima
  (700) siguen con `entry=675` o invitados fijos sin verificar; no afectan
  al bloque brasileño.

### Límites del motor (estado actual)

- Cadenas: 343 pares para 512 (`MAX_CHAINS`).
- Conjuntos de grupos: 62 para 128 (`MAX_GSETS`); ligas en conjuntos 342
  para 1.024 (`MAX_GL`); 2.048 movimientos por pasada (`GMOVE_MAX`).
- Guardarraíl de listas vacías: 1.024 regulaciones (`MAX_PROTECT`).
- Menú de copas: el catálogo (`fl26cups.txt`) solo admite **cid ≤ 4095**;
  quedan 9 cids libres en 256-4.094 (1.190-1.198 menos los cuatro usados).
  Cualquier copa nueva debe usar uno de ellos o liberar otro.
- Copas en Modo Copa: solo las formas con plantilla nativa (1 fase de
  liga, 4/6/12 de selecciones, 8 grupos de clubes, eliminatoria directa).
  Las de 2 grupos y las de 4 grupos de clubes siguen fuera.
## ¿Se puede duplicar el mundo en todos los límites? (2026-12-12)

**No completo.** Medido sobre la instalación:

| Magnitud | Uso | ×2 | Tope | Resultado |
|---|---|---|---|---|
| Ligas | 2.991 | 5.982 | motor (listas) | cabe |
| Regulaciones | 4.700 | 9.400 | 5.200 (parche) | **no** |
| Competiciones | 4.126 | 8.252 | ids de copa ≤ 4095 | **no** |
| Equipos | 25.585 | 51.170 | 32.767 (id de 15 bits) | **no, muro duro** |
| Slots | 2.987 (máx 3.098) | ~6.000 | 3.200 (fl26slots250) | **no** |
| Pares de cadena | 343 | 686 | 512 | **no** (habría que subir) |
| Conjuntos | 62 | 124 | 128 | cabe |

El muro real no es el motor de módulos, que ya tiene holgura, sino **el id
de equipo: 15 bits, 32.767**. Duplicar necesita 51.170 fichas de equipo y
además 6.000 slots cuando el parche guarda en 3.200. Subir eso obliga a
rehacer el manejo de identificadores en miles de puntos del ejecutable
(equipo, slot y competición se empaquetan juntos en varias estructuras),
con riesgo alto y sin garantía de estabilidad.

### Lo que sí se puede

- **Ampliar los topes de los módulos** sin tocar el ejecutable: cadena
  512→1.024 pares, conjuntos 128→256, ligas en conjuntos 1.024→2.048,
  movimientos 2.048→4.096, guardarraíl 1.024→2.048. Cuesta memoria y no
  añade contenido por sí solo.
- **Duplicar contenido parcial**: hay 500 regulaciones libres y ~100 slots;
  alcanza para añadir una veintena de ligas cortas, no para duplicar.
- **Un segundo mundo alternativo** (no simultáneo): mantener dos
  `fl26world.txt` + pesdb y cambiar de uno a otro entre partidas, como dos
  instalaciones lógicas. Es la única vía limpia para "tener el doble".
- Si algún día se quiere duplicar de verdad: primero ampliar el parche de
  slots (3.200→6.400) y el de regulaciones (5.200→9.600); el de equipos
  exige cambiar el ancho del id y queda fuera de un cambio seguro.
## Select Team: por qué no aparecían (y qué se corrigió)

Dos fallos independientes, ambos en las 85 ligas inglesas nuevas:

1. **Slots sin país.** El mapa de Select Team vive en la línea `confgroups`
   del mundo: `slots=<slot>:<grupo>` y `countries=<slot>:<país>`. Las ligas
   nuevas traían slots 3014-3098 que no estaban en ninguno de los dos, así
   que el juego no sabía bajo qué país ponerlas. Se añadieron los 85
   (grupo 0 = Inglaterra, país 204). El arranque pasó de «2.793 slots por
   país» a **2.879**.
2. **Área en cero.** En la fila de competición, el byte +3 guarda el área
   como `región << 3` (Inglaterra = región 2 → 0x10). El generador escribió
   el número plano (2), que se lee como área 0. Se copió el área de una
   competición inglesa existente (regulación 1629) a las 85.

Herramientas: `tools/fl27_selectteam_slots.py` (idempotente; añade los
slots que falten tomando grupo y país de una liga hermana) y
`tools/fl27_england_area.py` (corrige el área y valida las 85).
Desplegado con respaldos `selectteam-slots-20261212-163758` y
`england-area-20261212-163942`.

Si tras esto siguiera sin verse, el siguiente paso es activar `trace=1` en
la línea `confgroups` para que el módulo escriba en
`modules\\fl26confgroups-trace.txt` qué slots asigna a cada país y verlo
con datos.