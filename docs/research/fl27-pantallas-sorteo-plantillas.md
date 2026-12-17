# Pantallas de sorteo y plantillas de copa (FL27)

**Revisión del 13/12:** [mapa de ventanas y prueba de 4, 5, 16, 32, 36 y 48](fl27-ventanas-grupos-y-tablas.md).
La prueba diferencia cajas, altas y clasificación. La ruta de varias zonas recorta
las tablas largas y la fuente `nations` admite 48 participantes en total.

Revisión del 12 de diciembre de 2026, con el ejecutable `FL_2027.exe` desensamblado.
Responde a: cómo se crea una pantalla de sorteo nueva y una plantilla de copa nueva
para el menú de Modo Copa, sin depender de un overlay externo.

## 1. Qué hay ya y qué se puede hacer

- La pantalla del sorteo **no está en la DLL**: la dibuja el juego (`0x140b31330`) con
  las vistas y páginas que le prepara la inicialización de la competición
  (`0x140b302b0`) a partir del **cid** de la competición.
- Una DLL puede **sustituir la lista de vistas y páginas** antes de llamar a esa
  función y restaurarla después. Así se pinta una pantalla nueva con datos propios,
  dentro del juego y sin overlays (es lo que hacen `league_redraw` y `acle_boxes` en
  `tools/native/fl26cupmode.c`).
- Una plantilla de copa nueva se declara con líneas de texto; el registro nativo
  (filas de fase, grupos, eventos, altas) lo hace `fl26cupmode` en el arranque.

## 2. Modelo de datos

| Pieza | Dónde | Tamaño / campo |
|---|---|---|
| Fila de fase | tabla en `0x1434fdf00` | `0x108`; `+0x00` id, `+0x38` nombre, `+0x44` texto, `+0x76` padre |
| Fila de grupo | tabla de grupos del juego | `0x18`; `+0x00` padre, lista de ids `+1024k` |
| Regulación de una copa | `CompetitionRegulation.bin` | clubes `+0x170` (48), slots `+0x30a` (bits 0-6), piernas `+0x308` bits 29-31 |
| Fila de setup (sorteo) | sesión, `0x120 + 0xc4*(g-1)` | 8 filas de 4 clubs; `+0x8c` es el usuario |
| Calendario | tabla de eventos | `cid` → evento 2 en Modo Copa |

## 3. La pantalla del sorteo

`0x140b302b0` llena la pantalla: `+0x90` vector de `view_t`, `+0xa8` vector de
`page_t`, `+0xc4` cid/layout, `+0xe0` primera caja visible, `+0xe8` página actual.

```
view_t  32 bytes: uint16 id; 6 de relleno; uint32 *b, *e, *cap;   // clubes
page_t  24 bytes: uint16 *b, *e, *cap;                            // ids de vista
```

`0x140b31330` recorre la página actual, busca cada vista por id y pinta sus filas.
Cada fila resuelve el club con `0x1414bca80(block, handle)` y lee el nombre en
`rec+4`; la marca de usuario está en `rec+0x41d`.

Sitios que engancha `fl26cupmode` (todos verificados por firma antes de tocar):

| RVA | Qué es | Sustituto |
|---|---|---|
| `0xb30485, 0xb307b0, 0xb30937, 0xb3097a, 0xb30a04` | llamadas al dibujo | `league_redraw` → `acle_boxes` |
| `0xb308d7, 0xb30a57, 0xb30ab0, 0xb30b1a` | grupo enfocado | `league_focus_group` |
| `0xb308e4, 0xb30a64, 0xb30aa2, 0xb30b2d` | fila enfocada | `league_focus_row` |
| `0xb303d5, 0xb305ae` | fijar foco | `league_set_focus` |
| `0xb311a4` | búsqueda del registro de club | `acle_draw_record` |
| `0xca521f` | switch de layout (`[rbx+0xc4]`) | `league_layout` |
| `0x2722888` | método "clubes por grupo" | `league_count` |
| `0xca55d1` | bucle que oculta cajas desde `+0xe0` | `league_hide_from` |
| `0xb2f128` | segunda página | `page_groups` |

### Pantalla nueva en tres pasos

1. Copiar la lista de clubes de la competición (una vista de 16 o 32) a un vector
   propio.
2. Construir `view_t[]` con las cajas que se quieran (4 filas cada una) y un `page_t`
   con sus ids; apuntar `+0x90`/`+0xa8` a ellos, poner `+0xe8 = 0` y llamar al dibujo
   original. Restaurar los punteros al volver.
3. Para textos propios, `root = 0xe3dc90(screen)`, `child(root,"p_team_%d")` →
   `child(box,"groupName")` y `0xe48bf0` (struct `{char buf[16]; uint64 size, cap;}`).

La búsqueda de club se intercepta en `0xb311a4`: devolviendo una fila estática de
`0x690` bytes con `id | posición` en `+0`, nombre en `+4` y `0xff/0` en `+0x41d` se
pintan 32 clubes sin escribir ni un registro del juego.

### Reusar la pantalla de otra copa

`type_cid` (`TYPE_RVA`, firma `ff c9 83 f9 5a 0f 87`) traduce el cid al de la
plantilla: `{3→2, 5→3, 9→5, 15→8, 34→27, 41→33, 104→34, 44→35, 46→36, 47→37}`.
Es el mecanismo del Carabao (cid 4074) abriendo la FA Cup (36).

## 4. Plantilla de copa nueva

En `SiderAddons/modules/fl26cupmode.txt`:

```
cup <master> <ko> <like_master> <like_ko> <groups> <cid>
screen <master>        # opcional: dos tablas de 16 en cajas de 4 (letras A-H)
```

- `cup` clona la fila de fase y el evento de la plantilla, crea las filas de grupo
  `master + 1024k` y deja el alta al motor nativo.
- En `fl26cupnations.txt`: `nations <master> <32 ids>` (y `acle <club> <puesto>`
  para siembra por asociación).
- Catálogo y menú: fila en `fl26cups.txt`, carpeta en `fl26cupfolders.txt` y cid
  propio en el catálogo de competiciones (`tools/fl27_cup_folders.py`,
  `tools/fl27_cup_classify.py`).
- Regulación y plazas: `CompetitionRegulation.bin` / `CompetitionEntry.bin`
  (`tools/mkleague.py`, `tools/fl27_afc_elite.py` como referencia).
- Fechas: `fl26swiss` toma la lista del calendario y la sustituye; hoy las listas
  de dos tablas están en `tools/native/fl27acle.h` para 15/1039/2063/16.

### Lo que falta para una plantilla de 32 plazas distinta de la AFC

`fl27acle.h` fija `ACLE_SOURCE`, `ACLE_OPEN`, los días y las reglas 15/1039/2063/16.
Para otra competición hay que añadir su bloque de 32 plazas y sus dos regulaciones, y
generalizar `acle_fill`/`acle_schedule`/`acle_tick` para leer esa configuración
(la pantalla ya es genérica con la línea `screen`).

## 5. Desensamblado que sostiene esto

- `0x13f36c0` (programador): `0x13f29e0` cuenta jornadas y piernas desde la
  regulación; luego `0x13f40f0`/`0x13f3010`; si falla, `0x13f3e00` (constructor
  genérico); al final `0x13f4430` (emitir partidos). Nuestros enganches:
  `0x13f3e00` (`gen_handler`), `0x13f3c30` (`group_handler`) y `0x13f38c9`
  (emisor).
- `0x13f29e0`: `+0x308 >> 29` → piernas (`ctx+0x3c`); `(n - unaVuelta) * piernas`
  → jornadas (`ctx+0x38`) en `0x13f2a92..0x13f2acd`.
- `0x13f4430`: lee `ctx+0x38` en `0x13f4490`, recorre la rejilla (`0x13f4550`),
  toma el club `0x14bc710` y crea/programa el partido con `0x1579db0`
  (`0x13f4680`), marcando ronda y tipo en `+4` (`bts edx,0xd`, `0x13f45c1`).
- `0x13f38ce..0x13f38e5`: epílogo del programador (restaura y devuelve `bl`).
- `0x14bca80`: registro de club por handle; en modo 2 indexa `tabla[handle & 0x3fff]`
  y comprueba el id. `0xa73e20`: puntero al nombre (`rec+4`).

## 6. Verificación

```
python tools/test_season_sum.py
python tools/test_cupmode.py $FL27_EXE <fl26cupmode.dll> --swiss <fl26swiss.dll> --acle-emit <test_acle_emit.dll>
python tools/test_first_afc.py
```

`test_cupmode` comprueba: 32 registros nativos con nombre y marca de usuario, dos
redibujados idénticos, registro igual a la vista previa, y que el emisor de FL27
produce 64+64 partidos en ocho jornadas con 4 casa / 4 fuera y separación de
asociación.

## 7. Dos tablas de 16 con desplazamiento (12/12)

Las copas de dos tablas usan el layout de la fase de liga (el del Champions de 36):
cajas de cuatro filas en una columna que se desplaza. La tabla 1 son las cajas A-D
(16 clubes) y la tabla 2 las E-H (16). El cierre del layout se hace en
`league_layout` (cid de la copa → 3), el número de clubes por tabla en
`league_count` (16) y `league_hide_from` deja visibles las ocho cajas. Sin el
layout 3 el cid 8 usa su rejilla nativa de ocho grupos de cuatro, que no desplaza.

## 8. Generador de plantillas

`python tools/fl27_draw_template_add.py list` enumera los presets.
`python tools/fl27_draw_template_add.py add 4000 two16 --out stage-acle`
genera un borrador. Revisar cid único, regulaciones de fase y KO, plazas,
catálogo y calendario antes de instalar. La configuración visual no crea
la competición. El selector actual toma la primera pantalla compatible;
la convivencia de dos copas independientes no está validada.

## 9. 16, 32 o 64 clubes en una o dos tablas (13/12)

La pantalla de dos tablas ya no está fija en 32: toma el tamaño de la copa
(`nations`/`held`) y reparte en grupos de cuatro filas.

| clubes | grupos | cajas | etiquetas |
|---|---|---|---|
| 16 | 1 | 4 | Fase Liga 1-16 |
| 16 | 2 | 4 | A-B Oeste / C-D Este |
| 32 | 1 | 8 | Fase Liga 1-32 |
| 32 | 2 | 8 | A-D Oeste / E-H Este (AFC) |
| 64 | 1 | -- | no: una lista de regulación admite 48 |
| 64 | 2 | 16 | Diseño teórico: la lista de entrada se corta en 48 |

Cada grupo debe ser múltiplo de cuatro y no pasar de 32 clubes (el alta por
fila admite 48). Se solicita el diseño de fase de liga. Falta confirmar el desplazamiento
en partida; la prueba de dibujo cubre AFC 2×16 con cajas de cuatro. Se declara con la línea `screen <master>` y
el `cup ... <grupos>` correspondiente; los clubes, en `fl26cupnations.txt`.

## 10. Propuesta de 189 selecciones (sin instalar)

29 grupos de seis y tres de cinco suman 189. A una vuelta son 465 partidos
(29×15 + 3×10) en cinco jornadas, con un descanso por selección en los grupos
de cinco. A dos vueltas son 930 en diez jornadas. Si pasan los primeros,
quedan 32 y se necesitan 31 cruces más. Pendientes formato de clasificación,
bombos y restricciones. Requiere superar MAX_GROUPS=16, validar ids y
capacidad de inscripción y diseñar páginas para 32 grupos de tamaños distintos.

## 11. Copas de partido único (14/12)

La Supercopa de Europa (reg 7, cid 4) abría la pantalla de grupos sin ningún
grupo ni página, así que no se veía ningún club. `pair_preview` (`fl27icdraw.h`)
presta un cuadro «Final» con los dos clubes: las dos entradas de la competición,
con el club del usuario en el segundo puesto si no es ninguno de ellos (la misma
pareja que registra ASSIGN).

`python tools/fl27_pairs.py GAME` escribe `modules/fl27pairs.txt` (271 copas de
partido único). Los nombres salen de `fl27icteams.txt`. Sin la línea se usan los
dos clubes de `nations`. Probado con `test_cupmode.py`; falta verlo en partida.

### Corrección (14/12): las copas de partido único no abrían el sorteo

En partida la Supercopa (cid 4) iba a la pantalla nativa «Tabla del torneo»
(tipo 36), con los escudos vacíos, y `pair_preview` nunca corría (ninguna línea
`pair:` en el registro). Las copas con sus dos clubes en `fl27pairs.txt` usan
ahora el tipo 5 (sorteo), como la Intercontinental. Falta verlo en partida.

## 10. Presets ampliados y Cup Custom (14/12)

- `fl27_draw_template_add.py list` incluye además:
  - `groups2`, `groups3`, `groups5`, `groups12`, `groups16`, `groups32`:
    grupos de 4 con el número de grupos indicado; 2/3/5 sobre Libertadores 9/10,
    12/16/32 sobre el Mundial 879/3292, cid 27.
  - `league10`, `league32`, `league36`, `league48`: fase de liga de N clubes
    (plantilla 1027/6, 1 grupo, cid 2).
- **Preset `custom`**: llama a cualquier preset fijo:
  `add <master> custom --template <preset>` (o `--groups N` / `--league N`).
- **Línea para Cup Custom nativa** (cid 37, regs 47/48):
  `python tools/fl27_draw_template_add.py custom groups16 --out DIR`
  escribe `cup 47 48 879 3292 16 37`. `add ... --cid 37 --ko 48` permite
  usar cualquier preset fijo para Cup Custom.
- Prueba: `test_draw_templates.py` cubre los presets fijos nuevos, `custom` y
  la línea de Cup Custom.
