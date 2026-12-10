# FL27 · Cómo funciona el Modo Copa y cómo hacer jugable una copa nueva

Fecha: 2026-12-09. Análisis estático de `FL_2027.exe` (capstone), cruzado con
`research-findings.md` y las notas de `fl27-cup-menu-20261205.md` / `fl27-cup-cid-switch-20261207.md`.
Módulo construido e instalado (ver «Módulo» al final); **sin probar en juego todavía.** Direcciones con base `0x140000000`.

## Resumen

- Que una copa **aparezca** en la lista lo decide `fl26cup` + `fl26cups.txt` (ya resuelto).
- Que una copa **se pueda jugar** lo decide una **tabla fija dentro del ejecutable**: 165 fases,
  de las que solo **20** están marcadas como jugables en Modo Copa.
- Una copa nueva no está en esa tabla, así que el juego carga **cero fases** y el hub sale con
  «Avanzar en el tiempo» deshabilitado. No es un problema de datos del mundo.
- Solución: un **módulo** que amplíe esa tabla clonando la ficha de una copa nativa.

## Recorrido al confirmar una copa

```
0x141267040  cargador de la sesión; [G+0x78] = modo (7 Copa, 8 Liga, 9/10 Liga Máster)
 ├─ 0x141264880  junta las fases de la competición elegida en el vector G+0x48
 │    └─ 0x1414cab50(cid)  -> 0x1414cb660  recorre la TABLA DE FASES (0x1414fdde0)
 │                            deja las fases cuya regulación tiene ese cid
 │                            y 0x1414cab50 solo conserva las que tienen byte +0x28 != 0
 ├─ 0x1412687a0  completa equipos (en modo 7 no hace nada)
 ├─ 0x14126be60  asigna los equipos (usa 0x141266ab0)
 └─ 0x14126f000  copia cada regulación al bloque de la partida, le pone los clubes
                 y enciende el bit de temporada (+0x304 bit 8, setter 0x1414ca020)
```

Después, el constructor de temporada (`0x1413156e0`) solo registra las regulaciones que llegaron
hasta aquí y tienen ese bit; con cero fases no hay sorteo ni calendario.

## La tabla de fases

- Dirección `0x1434fdf00`, **165 entradas de 0x108 bytes**.
- En el archivo está vacía: la rellena el inicializador estático `0x1401e7130` con constantes.
  `tools/fl27_cup_phase_table.py <FL_2027.exe>` la reconstruye sin abrir el juego.
- Campos identificados: `+0x00` u16 id de regulación · `+0x28` **jugable en Copa**.
  El resto (`+0x04`, `+0x38..0x68`, etc.) varía por competición y **no está descifrado**: por eso
  conviene clonar una ficha entera y cambiar solo el id.
- Segunda tabla en `0x14297d810` (28 entradas de 0x18: id padre, puntero a ids hijos, cantidad):
  relaciona cada fase de grupos con sus grupos (41 → 1065, 2089 … 6185).

### Las 20 fases jugables

| cid | Copa | Grupos (reg) | Eliminatoria (reg) |
|---|---|---|---|
| 2 | UEFA Champions League | 3 | 4 |
| 3 | UEFA Europa League | 5 | 6 |
| 5 | Copa Libertadores | 9 | 10 |
| 8 | Liga de Campeones de la AFC | 15 | 16 |
| 27 | Copa Mundial | 34 | 35 |
| 33 | Eurocopa | 41 | 42 |
| 34 | Copa América | 104 | 43 |
| 35 | Copa Asiática | 44 | 45 |
| 36 | Copa Africana de Naciones | — | 46 |
| 37 | Copa personalizada | 47 | 48 |

(La entrada 177 no tiene regulación en el mundo actual.)

De las 1.050 filas del catálogo del menú, solo estas 9 copas visibles (más la personalizada)
tienen ficha. Coincide con todo lo medido antes en juego: Libertadores y EURO sortean; la Copa
Paulista, la Copa de Rusia y nuestras copas no. Además, EURO cargaba exactamente 8 regulaciones
(41, sus 6 grupos y la 42).

## Cómo hacer jugable una copa nueva

Módulo propuesto (`fl26cupmode.dll` + una lista de texto «copa → plantilla»):

1. Reservar una copia de la tabla con sitio para N fichas más y copiar las 165 originales
   (después de que el inicializador haya corrido).
2. Por cada copa nueva, clonar las fichas de una plantilla **con la misma forma** (p. ej.
   Libertadores 9 + 10 para clubes con grupos y eliminatoria; 46 para eliminatoria pura) y poner
   en `+0x00` los ids de nuestras regulaciones.
3. Hacer lo mismo con la tabla de grupos (id padre → ids de nuestros grupos).
4. Redirigir las instrucciones que leen ambas tablas:

| Instrucción | Bytes actuales | Qué es |
|---|---|---|
| `0x1414fdbda` | `4c8d251f030002` | `lea r12` → tabla de fases |
| `0x1414fdd71` | `488d0588010002` | `lea rax` → tabla de fases |
| `0x1414fde07` | `4c8d35f2000002` | `lea r14` → tabla de fases |
| `0x1414fdc4a` | `81fea5000000` | límite 165 |
| `0x1414fdd60` | `81f9a5000000` | límite 165 |
| `0x1414fde1b` | `41bca5000000` | límite 165 |
| `0x1414fdbe7` | `4c8d3d22fc4701` | `lea r15` → tabla de grupos |
| `0x1414fdc3b` | `4183fb1c` | límite 28 (inmediato de 8 bits: máximo 127) |
| `0x1414fdf7a` | `488d2d8ff84701` | `lea rbp` → tabla de grupos |
| `0x1414fdf81` | `41bf1c000000` | límite 28 |

Los `lea` son relativos (±2 GB): la tabla nueva debe reservarse cerca de la imagen. Antes de
parchear, comprobar los bytes; si no coinciden, no instalar.

El límite de 127 grupos padre obliga, para muchas copas con grupos, a sustituir `0x1414fdbc0` y el
tramo de `0x1414fdde0` en vez de solo cambiar el inmediato.

## Primera prueba recomendada

Una sola copa: clonar la Libertadores para una copa propia de 32 clubes en 8 grupos (o EURO para
24 selecciones en 6). Éxito = aparece la pantalla de grupos y «Avanzar en el tiempo» se activa.
Luego: jugar un partido, llegar a la final, guardar y cargar.

## Correcciones a notas anteriores

- El «switch de temporada» de `0x141518dd0` **no construye la temporada**: está dentro de
  `0x141518610`, que arma la lista de equipos de la pantalla de selección.
- El parche `hook_cup_switch` de `fl26cup.dll` además nunca se activa: compara con `0x1000`
  (4096) y todos los cid son menores. Se puede retirar.
- El bit `+0x304` no hay que encenderlo a mano: lo pone `0x14126f000` cuando la fase entra.

## Riesgos y cosas sin verificar

- Que no haya otra comprobación posterior por cid (hay otra en `0x14133f420`, que por lo visto solo
  elige presentación por copa: sin ficha propia, la copa nueva podría salir sin ella).
- La ficha clonada puede arrastrar nombre, trofeo o calendario de la plantilla.
- Una copa con forma distinta a la plantilla (otro número de grupos o clubes) puede fallar.
- Solo afecta al Modo Copa; las copas de Liga Máster van por `fl26swiss`.

## Módulo (09/12, 21:16)

- `tools/native/fl26cupmode.c` + `sider/experimental/fl26cupmode.lua`; lista en
  `modules/fl26cupmode.txt` (`cup <grupos> <elim> <plantilla grupos> <plantilla elim> <n grupos>`);
  registro en `modules/fl26cupmode.log`. Admite 90 copas.
- `tools/test_cupmode.py <FL_2027.exe> <dll>` ejecuta la función real del juego antes y después:
  las fases nativas no cambian y las de la copa nueva (y sus grupos) pasan a resolverse.
- `fl26cup.dll` se recompiló con las sondas apagadas (solo amplía la lista).
- Instalado en copia (2) con la Copa Sudamericana (cid 1807, regs 2287/2288, forma Libertadores),
  puesta la primera de las añadidas en el menú.
- Con la misma forma quedan listas para añadir: CAF Champions League (2281/2282), CAF Confederation
  Cup (2283/2284), AFC Champions League Two (2285/2286), AFC Challenge League (2292/2293).
- Volver atrás: `D:\FL27-backups\cupmode-20261209-211630` (`sider.ini`, `fl26cup.dll`, `fl26cups.txt`).

## Primera prueba en juego (09/12, 21:18): seguía en gris

`fl26cupmode.log`: `site 0x14fdbda is not as expected; nothing changed`. `fl26comptab` ya había
movido la tabla de fases (una fila por liga añadida) y reescrito sus tres `lea` y cuatro
contadores (el cuarto, `0x1414fe1e0`). El módulo ahora lee tabla y número de filas de esas
instrucciones y se encadena detrás; `tools/test_cupmode.py` simula a `fl26comptab`
(`--sin-comptab` para el caso sin él). Reinstalado; **pendiente de probar en juego**. La señal de
que cargó es `installed: 1 cup(s)` en `modules/fl26cupmode.log`.

## Ligas nativas que no salían

La Liga Profesional (30 clubes) y la MLS no cabían en los 28 puestos de su hueco tras ampliar a
2600 huecos. `mkslots.py --native-min 40` y `fl26confgroups` lista primero en cada país las ligas
del juego. Respaldo: `D:\FL27-backups\ligas-nativas-20261209-213125`.

## Segunda prueba en juego (09/12, 21:51): bucle sin fin. Módulo apagado

El módulo cargó (`installed: 1 cup(s), phase table 2606 entries`) y al empezar la Copa
Sudamericana el juego no salió del avance del calendario. `fl26watch.log`: el hilo principal rota
sin fin entre `0x134b630` (recorre las regulaciones), `0x1304810`, `0x1314350` y `0x132efb9`.
Causa **no determinada**. Hipótesis sin probar: la copa tiene 16 inscritos para 8 grupos de 4
(la Libertadores nativa tiene 17, así que no basta para afirmarlo). Falta el control: empezar la
Libertadores en Modo Copa. `fl26cupmode.lua` queda comentado en `sider.ini`
(respaldo `D:\FL27-backups\cupmode-off-20261209-215550`).

## Escudos tapados por banderas (09/12)

Una tanda del 27/11 escribió la bandera del país sobre el escudo de clubes que el juego ya tiene
en `dt15_x64.cpk`. `tools/fl27_restore_native_crests.py` restauró 495 clubes moviendo 1485
archivos a `D:\FL27-backups\escudos-nativos-20261209-220056`. Quedan 36 clubes con imagen
repetida de otras fechas, sin tocar.

## Tercera prueba: por qué la copa nueva no avanzaba (2026-12-09)

El bucle no era infinito: el calendario (0x141314fc0) pasaba los días sin nada que jugar. Cada día
reúne los ids que empiezan hoy con dos tablas fijas del exe, leídas por 0x14157e760 y 0x14157e850:

- 0x1426d2490: 251 filas de 0x14 bytes `{u16 reg, ..., u32 evento en +0x10}`. Dice qué evento de
  calendario arranca cada regulación (Libertadores 9, sus grupos 1033..8201 y su ko 10: evento 2).
- 0x14298ca30: 15 eventos `{id, día, año, día, año}`.

En Modo Copa el constructor de temporada (0x1413156e0) solo construye los ids de esa lista. La
Sudamericana (2287/2288 y grupos 3311..10479) no tenía fila, así que nunca se sorteaba ni se
jugaba: el registro de fl26join lo mostraba (`builder N: include list has 0 ids`).

fl26cupmode ahora también copia la tabla de eventos a su bloque, añade una fila por cada id de la
copa (fase de grupos, cada grupo y eliminatoria) con el evento de la plantilla, y reescribe el
`lea rdi` de 0x14157e77d y el contador `mov ebp, 0xfb` de 0x14157e784.

Información de la competición: las fichas clonadas traían la etiqueta de nombre (+0x38/+0x3c) y
los textos de League Info (+0x44/+0x48) de la Libertadores. Se ponen a 0xffffffff, como hace
fl26comptab con las suyas; el hueco 26 no tiene nombre fijo (0x140ea0b3c), así que la pantalla
toma el nombre de la propia regulación.

`tools/test_cupmode.py` comprueba las 10 filas nuevas del calendario y las fichas sin etiquetas,
con y sin fl26comptab. Falta probarlo en el juego.

## Cuarta ronda (10/12): el sorteo, su edición y por qué la copa se repetía

### Flujo de pantallas del Modo Copa

Los nombres de página están en `.rdata` y se registran en `.data` con `{fábrica, clase, nombre, 1, 0}`:

| Página | Fábrica | Clase |
|---|---|---|
| `Compe/CompeTeamSel` | `0x140adef10` | `CreateStartupTeamSelectMulti` |
| `Compe/CompeGroupings` | `0x140b2f500` | `ModeGroupLeagueBase::CreateGroupLeague` (sorteo de grupos) |
| `Compe/CompeTeamSelGroupingsChange` | `0x140addff0` | `CreateCompeChangeGLTeamSelect` (editar el sorteo) |
| `Compe/CompeKnockout` | `0x140b33250` | `MenuModeTournamentBase::CreateObject` (cuadro de eliminatoria) |
| `Compe/CompeTeamSelTournamentChange` | `0x140ade000` | `CreateCompeChangeKOTeamSelect` |
| `Compe/CompeTypeCheck` | `0x1412efee0` | `ProcessCompeTypeCheck` (nodo de decisión) |

### El nodo que decide (0x1412efef0)

Tras elegir equipo, `ProcessCompeTypeCheck` hace `switch (cid)` solo para 1..91 y devuelve una
etiqueta a `0x141311980`:

- **"group"** (pantalla de grupos): 2, 3, 5, 6, 8, 27, 33, 34, 35, 48, 91; la 37 según `+0xaa0`.
- **"knockout"**: 1, 15–20, 24, 36, 42–44, 49.
- **"proceed"** (directo al hub, sin sorteo): todo lo demás, incluida la Sudamericana (1807).

Consecuencia: la copa nunca pasaba por el sorteo. Los grupos llegaban con 0 plazas, la tabla de
clubes elegidos (lea en `0x14126bf97`, +0x120: 32 filas de 0xc4 `{u16 reg, u32 club[48] en +4}`)
quedaba vacía y el club del usuario no entraba. Los partidos de los grupos sí se generaban
(sondas en `0x1413f36c0` / `0x1413f29e0` / `0x1413f4430`: 6 jornadas, 4 clubes), pero sin partido
del usuario el avance simulaba la temporada entera y empezaba otra (137–160 veces).

Otras lecturas del cid (40 funciones): la mayoría solo compara con 86 o 37. `0x1412f0a60` fija el
número de clubes (`+0xab0`) con un caso para cada copa nativa y, por defecto (cueva de FL27 en
`0x1426da590`), las plazas de la regulación; `0x14150c3c0` (cid → regulación) y `0x14150c930`
(fuentes de los bombos; switch por regulación) caen en el caso genérico con nuestros ids.

### Parche (fl26cupmode)

- La línea `cup` admite un sexto campo, el cid. Con él, en `0x1412eff4d` (`dec ecx; cmp ecx,0x5a;
  ja`) el cid se cambia, solo para ese switch, por el de la copa plantilla (Libertadores 9 → 5,
  Champions 3 → 2, Europa 5 → 3, AFC 15 → 8, Mundial 34 → 27, EURO 41 → 33, Copa América 104 → 34,
  Asiática 44 → 35, Africana 46 → 36, personalizada 47 → 37).
- Al empezar (`0x14126f000`), si los grupos siguen sin plazas pero la tabla de elegidos trae sus
  filas, se copian en ese orden (el sorteo del juego o lo editado). El sorteo propio queda como
  último recurso.
- Pruebas: `t_type.py` (switch), `t_draw2.py` / `t_draw.py` (sorteo), `tools/test_cupmode.py`.
