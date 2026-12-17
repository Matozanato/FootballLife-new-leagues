# FL27: Classics (grupo 12) como carpetas de listas nativas (15/12/2026)

Petición: en Select Team, los equipos clásicos creados debían dejar de salir como 14 ligas
y mostrarse como cuatro carpetas dentro de `Classics`, con todos sus equipos debajo:
**Clubes Clásicos**, **Country Clásicas**, **Marcas Clásicas** y **Classics Siglo XX**. Se
eligió la opción B (panel propio dentro del grupo 12, con el mecanismo de listas nativas
de equipos, no la fila nativa Classic Teams de los slots 5/6). El diseño deja las listas
abiertas a añadir más equipos después.

## Qué había

El grupo 12 tenía **14 ligas de exhibición** en 14 slots de `confgroups` con **293 equipos**
en 293 entradas de `CompetitionEntry`:

| Antes | Ligas | Equipos |
|---|---:|---:|
| Clubes Clásicos 1/7..7/7 | 7 | 143 |
| Selecciones Clásicas 1/4..4/4 | 4 | 102 |
| Marcas Clásicas 1/2..2/2 | 2 | 40 |
| Country Classics Siglo XX | 1 | 8 |

Los equipos tenían `T_POOL=0x07`; las 110 selecciones (102 + 8) llevan el bit nacional
`0x80` en `Team.bin +0x53` y los 183 clubes/marcas no. Las ligas tenían `exhibition=1`,
región 222 y sus propios cid/regulación/slot. La región 222 también la usan Premier League
U17/U19, así que no quedó sin ligas y se conserva en `confgroups regions` y `order`.

## Cómo queda

```text
+ Classics (293)
  + Clubes Clásicos (143)    ← las 7 ligas 1/7..7/7 en orden
  + Country Clásicas (102)   ← las 4 ligas Selecciones Clásicas 1/4..4/4
  + Marcas Clásicas (40)     ← las 2 ligas 1/2..2/2
  + Classics Siglo XX (8)    ← los 8 equipos de Country Classics Siglo XX
```

Al abrir el grupo 12 se ve `- Classics` y directamente esas cuatro filas de lista de
equipos; Confirm en una carpeta es la lista de equipos del juego (sin fila de país, sin
liga y sin competición de un equipo). Las filas llevan el emblema de la carpeta:
3342, 3355, 3359 y 3358 (archivos `emb_<cid>_*.png` ya existentes; se reutilizan los de
las antiguas ligas). El grupo conserva su emblema 9917.

- **Mundo** (`fl26world.txt`, las dos copias):
  - 4 líneas nuevas `confsubteams 12:0:<carpeta>:<ids>` con las carpetas 766 (Clubes
    Clásicos), 767 (Country Clásicas), 768 (Marcas Clásicas) y 769 (Classics Siglo XX),
    en ese orden y con los ids de cada liga antigua en orden 1/N..N/N y de sus entradas;
  - 4 entradas nuevas en `confsubnames`:
    `766:0:3342:Clubes Clásicos|767:0:3355:Country Clásicas|768:0:3359:Marcas Clásicas|769:0:3358:Classics Siglo XX`;
  - fuera las 14 líneas `league`, sus 14 slots de `confgroups`, sus países (ninguno) y
    sus pares de `confsub`/`kickorder`; la región 222 se queda (la usan los U17/U19).
- **Tablas**: 14 filas `Competition` y 14 `CompetitionRegulation` puestas a cero y 293
  filas `CompetitionEntry` borradas. Los 293 equipos, plantillas, jugadores y escudos
  quedan intactos.
- **`fl26confgroups.c`**:
  - `flat_hlist_group(12)`: al abrir el grupo 12, `ts_layout` dibuja `- Classics` y una
    fila `K_GAME` de lista de equipos por descriptor `confsubteams` del grupo, sin el nivel
    intermedio de continente/país que usan las Sub (grupo 10). `ts_init` y `ts_pick`
    abren el grupo 12 en el nivel plano y dejan el cursor en la fila de la carpeta.
  - `synth_team_entry`: las listas nativas necesitaban entradas `0x50` de equipo. Las de
    las selecciones nativas salen de las filas nacionales del juego; los 183 clubes y
    marcas no tienen fila nacional, así que se construye la entrada igual que el
    constructor de filas de liga del juego (`0x140c93780`): handle `id << 14`, dos
    `std::string` vacías y flags `1/0` en `+0x48/+0x49`; nombre y escudo se resuelven
    por el id del equipo. Si existe entrada recordada de fila nativa se sigue usando esa.
- **`fl26confgroups.lua`**: ya parseaba `confsubteams` de forma genérica; solo cambia el
  texto del log a `confgroups: hierarchical team lists <n> team(s)` (antes
  `selection sub team lists`). No hace falta otra línea de mundo.
- **Pruebas**: `fl27_sub_selection_lists.py` y `test_sub_selection_lists.py` filtran las
  líneas `confsubteams` por grupo 10 para convivir con las 4 del grupo 12;
  `test_selection_lists.py` ya no espera slots del grupo 12.

## Añadir más equipos a una carpeta

No hace falta crear liga ni competición: basta con que el id del equipo exista en
`Team.bin` y añadir su id al final de la línea `confsubteams 12:0:<carpeta>:<ids>` en
las **dos** copias de `fl26world.txt` (`SiderAddons/livecpk/_FL26Fusion/fl26world.txt` y
`SiderAddons/modules/fl26world.txt`). El DLL recorre la línea entera y construye la lista
nativa; cada carpeta admite hasta 256 equipos (`MAX_GTEAM`; hoy la mayor tiene 144).
Si se añade una carpeta nueva, se le da un id libre de `confsubnames` con su nombre y
cid de emblema y se agrega otra línea `confsubteams 12:0:<id>:<ids>`. Las pruebas fijan
los recuentos actuales (143/102/40/8 = 293); si se amplían, hay que actualizar sus
constantes.

## Aplicado, respaldo y pruebas

- Script: `tools/fl27_classic_lists.py --apply` (respaldo
  `D:/FL27-backups/classic-lists-20261215-092000`: tres tablas, las dos copias del mundo
  y los módulos `fl26confgroups` anteriores). `test` nuevo:
  `tools/test_classic_lists.py`.
- Instalado en `D:/SP Football Life 2027 - copia (2)`: mundo/tablas nuevos y
  `SiderAddons/modules/fl26confgroups.dll` (SHA256 `6614D4FD...`) y
  `fl26confgroups.lua` (SHA256 `D5031AA6...`).
- `python tools/test_confgroups_dll.py` con `ZIG` y `FL27_EXE`: 150 controles del C
  (los nuevos cubren grupo 12 plano, fila `- Classics`, carpetas, entradas sintéticas
  `id << 14` con flags 1/0, emblema, Confirm del juego, `ts_pick` y Back) y checks del
  exe/cargador OK (72 checks). `test_confgroups.py`: 36 OK.
- `python tools/test_classic_lists.py`: OK (4 carpetas 143/102/40/8, 293 equipos únicos,
  0 ligas y 0 competiciones antiguas del grupo 12). `test_sub_selection_lists.py` y
  `test_selection_lists.py`: OK (24 listas Sub y 151 selecciones mayores intactas; mundo
  con 3.837 ligas).
- Pendiente de ver en pantalla (no se lanzó el juego en esta tarea): que el grupo 12
  muestre `+ Classics (293)` y las cuatro carpetas, que cada una abra su lista de
  equipos con nombres/escudos, que no aparezcan las 14 ligas en Select Team ni en
  Competition Info, y que Modo Copa y una carrera nueva carguen sin avisos.

## Ampliación 15/12/2026: 2015 Santa Fe en Clubes Clásicos

- `tools/fl27_add_classic_club.py --root <livecpk> --apply` añade el equipo
  **2015 Santa Fe** (id **116584**) al final de la carpeta 766 (Clubes Clásicos):
  ahora hay **144/102/40/8 = 294 equipos**. Clona el Independiente Santa Fe actual
  (id 2657) con nuevo id de equipo, entrenador/staff, 28 jugadores y 28 asignaciones
  nuevos; nombre en los 10 huecos de idioma, abreviatura SFE, `T_POOL=0x07` y copia
  sus tres escudos `e_116584_r*.png` (RGBA 8 bits; el escudo no cambió desde 1963,
  así que no hay variante histórica distinta). Añade el id a las dos copias de
  `fl26world.txt` y escribe en ambas.
- Respaldo: `D:/FL27-backups/add-classic-santafe-20261215-121316` (Team, Player,
  PlayerAssignment y los dos mundos).
- Pruebas actualizadas: `test_graphics_sweep.py` (144 clásicos, 99 históricos,
  48.203 activos y 48.875 equipos de Team.bin), `test_classic_lists.py`
  (144/102/40/8 = 294), `test_selection_lists.py` y `test_sub_selection_lists.py`: OK.
  Reiniciar Sider/juego para recargar tablas y listas.
