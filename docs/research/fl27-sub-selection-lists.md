# FL27: selecciones Sub como listas nativas por continente y categoría (15/12/2026)

## Qué había

El grupo 10 Selecciones Sub tenía **852 ligas de un equipo** (`clubs=1 kickoff=166 tier=0`),
una por selección y categoría:

- 213 países x 4 categorías (Sub-15, Sub-17, Sub-20 y Sub-23) = 852.
- 852 slots propios en `confgroups slots`, con `countries` apuntando a 6 continentes de menú
  (310 AFC, 309 CAF, 314 CONCACAF, 308 CONMEBOL, 315 OFC, 307 UEFA).
- 24 carpetas `confsub` (6 continentes x 4 categorías) con nombre y emblema en
  `confsubnames` (9912 Sub-15, 9913 Sub-17, 9914 Sub-20, 9915 Sub-23): 56/54/46/35/12/10
  selecciones por categoría según el continente.
- En Select Team: `+ Selecciones Sub (852)` -> continente -> categoría -> fila de liga de un
  equipo por país; Competition Info las trataba como competiciones de un equipo.

## Cómo queda

Se sustituyen las 852 ligas por **24 listas de equipos nativas** en la misma jerarquía:

    + Selecciones Sub (852)          (grupo 10, emblema 9909)
      + AFC (184)                    (continente, emblema de confctryemb)
        + Sub-17 (46)                (categoría, emblema 9913)
          -> lista directa de las 46 selecciones Sub-17 de AFC
        + Sub-20 (46)
        + Sub-15 (46)
        + Sub-23 (46)
      + CAF ... / CONCACAF ... / CONMEBOL ... / OFC ... / UEFA ...

- Línea nueva del mundo: 24 líneas `confsubteams 10:<continente>:<carpeta>:<ids>`, una por
  lista, escritas en el orden de los antiguos slots para conservar el orden de continentes y
  categorías del menú.
- `fl26confgroups.c`: `fl26_confgroups_team_at(grupo, continente, carpeta, equipo)` guarda
  24 descriptores `hlist_t` (máx. 64 listas, 256 equipos cada una; la mayor tiene 56). El
  grupo 10 sigue siendo una fila de grupo; dentro se dibujan las filas de continente y, al
  abrir un continente, las filas de categoría `+ Sub-15 (n)` etc. como `K_GAME` con las
  entradas 0x50 nativas: Confirm abre directamente la lista de selecciones, sin pantalla
  intermedia de carpeta ni filas de ligas de un equipo. `ts_pick` abre el continente y deja
  el cursor en la fila de la categoría del equipo; `ts_init` restaura la fila por su texto;
  `cg_emblem` dibuja el emblema de la carpeta (9912-9915); League Info y Back funcionan como
  en los grupos mayores. En Cup Mode filtrado las filas de lista se ocultan igual que antes.
- `fl26confgroups.lua`: lee `confsubteams` y llama a `fl26_confgroups_team_at`; el log dice
  `selection sub team lists 852 team(s)`.
- `tools/fl27_sub_selection_lists.py --apply` quitó las 852 líneas `league`, sus slots y
  países de `confgroups`, sus pares de `confsub` y `kickorder`, puso a cero las 852 filas
  `Competition` y `CompetitionRegulation` y borró las 852 filas `CompetitionEntry`.
  Conserva `confsubnames` (necesario para nombres/emblemas de las categorías) y el resto de
  `confsub` de otras ligas. No quedaron regiones sin ligas que quitar.
- Resultado sobre el mundo instalado (que ya incluía las fusiones de Paraguay): **4.702 ->
  3.850 ligas**, **4.730 -> 3.878 slots** (grupos restantes UEFA 2.362, CONMEBOL 511,
  CONCACAF 202, AFC 387, CAF 284, OFC 65, Clubes No-FIFA 53, Classics 14), filas de
  competición/regulación a cero 155 -> **1.007**, `CompetitionEntry` 55.430 -> **54.578**.
  Las 200 selecciones FIFA de `nationals`, las 151 de `confteams` (Oceania, No-FIFA, CONIFA,
  Regionales, WUFA), equipos, Country.bin y copas quedan intactos.
- Respaldo: `D:/FL27-backups/sub-selection-lists-20261215-080742` (mundo, tres tablas y
  `modules/fl26confgroups.{lua,dll}` anteriores).
- Instalado en `D:/SP Football Life 2027 - copia (2)`: mundo/tablas y
  `fl26confgroups.dll`/`.lua` nuevos.

## Pruebas y estado

- `python tools/test_confgroups_dll.py`: 141 controles del C (nuevos: fila de grupo 10,
  continente AFC, categorías Sub-15/Sub-17, emblema 9912, pick 9005/9006, Back) + 19 del
  cargador (incluye `confsubteams`).
- `python tools/test_confgroups.py`: 36 OK.
- `python tools/test_selection_lists.py`: OK (listas mayores).
- `python tools/test_sub_selection_lists.py`: OK (24 listas, 6 continentes x 4 categorías,
  852 selecciones únicas y nacionales, 0 ligas Sub de un equipo).
- `python tools/fl27_sub_selection_lists.py`: ya aplicado; verificación OK.
- Pendiente de ver en pantalla (no se lanzó el juego en esta tarea): que
  Selecciones Sub -> continente -> categoría abra directamente la lista de selecciones con
  nombres/banderas, que Competition Info ya no muestre esas 852 competiciones de un equipo, y
  que Modo Copa y una carrera nueva carguen sin avisos.

## 15/12/2026 (más tarde)

`confsubteams` comparte ahora esquema con las 4 carpetas planas de Classics (grupo 12:
`12:0:<carpeta>:<ids>`, ver [fl27-classic-lists.md](fl27-classic-lists.md));
`verify` y `test_sub_selection_lists.py` filtran por grupo 10. El cargador registra
`confgroups: hierarchical team lists <n> team(s)` (antes `selection sub team lists`).
