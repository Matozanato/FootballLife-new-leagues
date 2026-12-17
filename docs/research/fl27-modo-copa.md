# FL27 · Cómo funciona el Modo Copa y cómo hacer jugable una copa nueva

Fecha: 2026-12-09. Análisis estático de `FL_2027.exe` (capstone), cruzado con
`research-findings.md` y las notas de `fl27-cup-menu-20261205.md` / `fl27-cup-cid-switch-20261207.md`.
**Jugable en el juego desde el 10/12 (Copa Sudamericana)**: la receta para repetirlo con otra copa
está en «Receta» al final. Direcciones con base `0x140000000`.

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

## Quinta ronda (10/12): por qué seguía en bucle y por qué el sorteo traía clubes de cualquier liga

### El bucle: los grupos no tenían fechas

Una sonda en la comprobación de parada del bucle de días (`0x141306b50`, `fl26cupdiag`) cuenta,
después de cada armado de la copa, sus partidos en las listas de días (365 registros del calendario;
`0x14150d990` → `0x14151cc70` solo se detiene en un día con partido de un club de usuario, byte
`+0x41d` de su ficha != 0xff):

```
antes:  days on 2026-04-25: Sudamericana 0 match(es) on 0 day(s) ...       (y otra vez cada año: 2027, 2028 ...)
        days on 2026-03-04: ... Libertadores 84 (first 2026-03-04), 6 with a user's club
despues: days on 2026-03-04: Sudamericana 96 match(es) on 6 day(s), 6 with a user's club ... 2717 (0) v 5366 (255)
```

- El juego fecha una regulación por su id (`0x14157f810`): solo los ids nativos 1..175 y sus grupos
  `id + 1024·k` hasta el séptimo (`0x141583980` da a un grupo, p. ej. `0x409`, las fechas de su fase 9).
- `fl26swiss` fecha la fase y la eliminatoria de una línea `ccup` (una copa `cal=1` como 9 y 10,
  log «cup reg 2287 dated as the Libertadores' group stage»), pero **no sus grupos**: `ccup_of()`
  (`fl26swiss.c`) acepta un grupo solo si `(id & 0x3ff) == regulación`, y eso nunca se cumple con
  una regulación de 1024 o más (2287 & 0x3ff = 239). El mismo patrón está en `lpre` (`(id & 0x3ff) ==
  g_lpre[i].reg`): pendiente de corregir allí.
- Los partidos de los grupos se generaban, pero ningún día los listaba: el bucle nunca encontraba
  el partido del usuario, recorría la temporada entera, empezaba otra y volvía a armar la copa.
- El 8.º grupo de la Libertadores (8201 = 9 + 1024·8) tampoco tenía fechas: 84 de 96 partidos.
- Arreglo (solo datos): `tools/fl27_cup_dates.py` escribe `dates <grupo> like=<grupo de la plantilla>`
  (fl26swiss fecha una línea `dates` como la regulación nativa; se mira antes que `ccup`).
- La marca de usuario **no** se perdía: 2717 conserva el byte 0 después de empezar. La lectura en
  `on_start` daba -1 porque `0x141269090` copia las fichas de la sesión al bloque **después** de ese
  gancho (dentro de `0x14126f000`).

### El sorteo: de dónde salen los bombos

`0x14150c930(u16 reg, vector<u32>* slots)` llena las fuentes de los bombos (callers: Seleccionar
equipo `0x140adf534`, bombos `0x14155627c`, `0x141556fc5`, `0x141558480`, `0x14155ba44`): el slot
de la copa (`0x1414cb2e0`), un slot de «otros clubes» de la región (0x45 = 69, 0x49 = 73, 0x1e, 0x46)
y **todas** las ligas de la región, de cualquier nivel (`0x1414cac20`). En FL27 el slot 73 es la Pro
League de Uzbekistán (cid 792) y el 69 la Segunda de Egipto (cid 802): por eso salían clubes uzbekos,
de ligas regionales argentinas, de la Intermedia paraguaya…

`fl26cupmode` sustituye la lista por los slots de la línea de `fl26cupconf.txt` de esa copa, los
mismos que filtra Seleccionar equipo (el cid se lee en `regulación + 0x80`, `0x1414bb000` reg_by_id;
push `0x14047be40`). Solo en el Modo Copa (`0x14149a470` → `0x14149f4f0` == 7): en la LM el juego
hace su propio sorteo. Comprobado: los 32 clubes del sorteo, de las 10 primeras divisiones del filtro
(Liga FUTVE, LigaPro, Primera de Paraguay, División Profesional, Liga 1, Primera División y las
nativas cid 21, 22, 23 y 122).

## Receta: hacer jugable en el Modo Copa una copa con grupos y eliminatoria

Copa con cid **C**, regulación de la fase de grupos **G**, eliminatoria **K** y **n** grupos
(`G + 1024·1 … G + 1024·n`). Archivos en `SiderAddons\modules` (copia de `fl26world.txt` también en
`livecpk\_FL26Fusion`). Antes: copia de seguridad en `D:\FL27-backups`.

1. **Plantilla de la misma forma** (tabla «Las 20 fases jugables»): grupos y eliminatoria de clubes →
   Libertadores 9/10 (8×4) o Champions 3/4; selecciones → Mundial 34/35, EURO 41/42 (6 grupos), Copa
   América 104/43, Asiática 44/45; eliminatoria pura → Africana 46.
2. **`fl26cupmode.txt`**: `cup G K <plantilla G> <plantilla K> n C`. Da las filas de la tabla de fases,
   de la de grupos y del calendario de eventos, y con el sexto campo (C), la pantalla de sorteo
   (switch de `0x1412eff4d`, C se cambia por el cid de la plantilla).
3. **`fl26cupconf.txt`**: `C <confederación> <slots,...>` (0 UEFA, 1 CONMEBOL, 2 CONCACAF, 3 AFC, 4 CAF,
   5 OFC). Los slots son las ligas que muestra Seleccionar equipo y las **únicas** de donde salen los
   bombos. Para una copa nativa, también (la Libertadores, cid 5, tiene su línea).
4. **Fechas**: `python tools/fl27_cup_dates.py --modules <modules> --apply`, y lo mismo con
   `--world <livecpk>\fl26world.txt`. Escribe las líneas de los grupos, las de G y K si ninguna `ccup`
   las fecha y la del 8.º grupo nativo; quita las suyas que sobran. Sin --apply solo informa.
5. **Comprobar la configuración**: `python tools/fl27_cupmode_check.py --modules <modules>` (sale 1 si a
   una copa le falta cid, filtro o fechas).
6. **Probar** (abrir con `FL 2027 start.exe`): Modo Copa → la copa → Seleccionar equipo (solo las
   ligas del filtro) → sorteo (pantalla de grupos y su edición) → Avanzar tiempo → el día se detiene
   en el primer partido del usuario.
7. **Verificar los registros**: `python tools/fl27_cupmode_check.py --modules <modules> --pesdb
   <livecpk>\common\etc\pesdb`. Muestra lo que instaló el módulo («pots: regulation G (cid C) takes its
   clubs from the filter's …»), qué regulaciones fechó fl26swiss (deben salir G, K y todos los grupos),
   los clubes sorteados fuera del filtro (0) y, con `fl26cupdiag.dll` instalado, la línea «days on»
   (partidos > 0 y alguno con club de usuario). Un grupo armado más de una vez = el bucle no se detuvo.

Síntomas y su causa:

| Síntoma | Causa | Dónde |
|---|---|---|
| La copa sale en gris o sin «Avanzar tiempo» | sin fila en la tabla de fases | paso 2 |
| Pasa directo al hub, sin sorteo | la línea `cup` no tiene el cid | paso 2 |
| El sorteo trae clubes de otras ligas o niveles | sin línea en `fl26cupconf.txt` | paso 3 |
| Tras el sorteo se queda en bucle (años que pasan) | grupos sin fechas | paso 4 |
| Faltan partidos de un grupo | grupo > 7 de una copa nativa sin `dates` | paso 4 |

Pruebas sin juego: `tools/test_cupmode.py <FL_2027.exe> <fl26cupmode.dll>` (exe real),
`tools/test_fl27_cup_dates.py`, `tools/test_fl27_cupmode_check.py`.

## Aplicación a todas las copas viables (10/12)

`fl26cupmode` ahora admite copas de solo eliminatoria (`grupos=0`, plantilla 46/46, sin fila
padre) y hasta 1200 líneas `cup` (el tope real es el contador de grupos de 8 bits: 28 + copas
con grupos < 128). `tools/fl27_cupmode_apply_all.py` generó desde el inventario:

- **966 líneas `cup`** en `fl26cupmode.txt` (Sudamericana + 15 de grupos + 950 de eliminatoria)
  y **957** en `fl26cupconf.txt` (las de selecciones no llevan slots de liga).
- Plantillas por el conteo real del exe (tabla padre en `0x297d800`): Libertadores 9/10 (8
  grupos, clubes), EURO 41/42 (6, selecciones), Mundial 34/35 (12, selecciones), Asiática 44/45
  y Copa América 104/43 (4, selecciones), Champions 3/4 (1, fase liga: Leagues Cup). Ojo:
  Europa 5/6 y Champions 3/4 tienen count=1 (fase liga única), no 12/8 grupos.
- **75 omitidas**: 25 con `ko=0` (clasificaciones sin eliminatoria), 42 con 2 grupos y otras con
  1/3/5/9 grupos sin plantilla de ese conteo, 5 de clubes con 4 grupos (OFC CL, Central
  American, CFU Shield, Copa do Nordeste, Copa Verde), el duplicado `master 671` (FIFA Arab Cup
  Third Place cede ante UEFA Conference) y la única copa `league` (European Playoffs, cid 128,
  varias regulaciones). Para esas hace falta una plantilla nativa con su conteo o extender el
  clonado de filas de grupo del módulo.
- Fechas: `fl27_cup_dates.py` corregido (una `ccup` solo cubre si su `ko` coincide con el de la
  copa) y un pase de corrección dejó 0 faltas en `fl27_cupmode_check.py` (470 líneas `dates`
  fijadas/añadidas en ambos `fl26world.txt`).
- Verificado en juego (starter): `installed: 966 cup(s), phase table 3675 entries, group table
  44, calendar events 1409`, 0 omitidas por el módulo, sin crashes. Queda por probar a mano en
  el Modo Copa una copa de grupos nueva (p. ej. CAF Champions League) y una de eliminatoria
  (p. ej. FA Cup). Respaldo: `D:\FL27-backups\cupmode-all-20261210-091641`.

## Supercopas de partido único y escudos RGBA (10/12)

- La Supercopa de Europa (reg 7, 2 clubes) sorteaba bien (2 elegidos) y se colgaba tras el
  sorteo: su regulación resuelve las entradas como ganadores de otras copas, inexistentes en
  una temporada nueva de Modo Copa, y el constructor entra en bucle. `fl26cupmode` ahora, en
  `on_start`, mete los 2 clubes elegidos en los slots de la regulación cuando `grupos=0` y hay
  exactamente 2 (equivale al relleno de grupos; log: `single match filled`). Aplica a las
  supercopas de partido único habilitadas (Community Shield, Supercopas nacionales, etc.).
  Verificación pendiente en juego: al confirmar el sorteo debe aparecer esa línea en
  `fl26cupmode.log` y avanzar al partido.
- Los escudos restaurados desde `dt15_x64.cpk` seguían sin verse: son PNG paletizados
  (colortype 3) y los emblemas sueltos de livecpk que renderizan son RGBA (colortype 6).
  `tools/fl27_fix_crest_png_rgba.py` convierte in situ los paletizados de los clubes
  restaurados (1485 ficheros + Cádiz): 1488 convertidos. Respaldo: `cupmode-supercup-*`.

## Eliminatorias: rellenar los slots en on_start (10/12)

La FA Cup (reg 23) seguía colgada tras el sorteo pese a la ficha nativa: `on_assign` lee los
44 elegidos de la fila maestra y el assign los borra; al copiarse la temporada, la regulación
llega sin slots y el builder gira resolviendo entradas (sin líneas `schedule` para la reg 23).
Es el mismo patrón que los grupos de la Sudamericana. `on_start` ahora, para toda copa con
`grupos=0` y la regulación sin slots, mete los clubes elegidos en `TEAMS_OFF` (forzando el
club del usuario si falta, como en grupos) y marca el conteo en `SLOTS_OFF`. Vale para
eliminatorias de muchos clubes (FA Cup), de un partido (Supercopa de Europa, 2) y de ida y
vuelta (Superliga BetPlay cid 124, reg 131: las piernas las pone la regulación, no el relleno).
Log esperado: `draw: cup <G> knockout filled with the <n> picked clubs`.

Con los handles enmascarados (`id<<14|posición`) el cuadro se generaba pero se simulaba
entero —eliminado en 2ª ronda / subcampeón sin jugar—: el builder marca el partido del
usuario comparando el handle completo, y el enmascarado no coincide. El relleno escribe
ahora los handles completos de la tabla de elegidos (con el del usuario forzado si falta);
log: `knockout filled ... (full handles)`. Vale igual para la Supercopa (2) y para la
Superliga BetPlay (cid 124) ida y vuelta: las piernas las pone la regulación.

Con la ficha nativa intacta el cuadro igualmente se simulaba entero al construir la
temporada (eliminado en 2ª ronda / subcampeón sin jugar, «Avanzar» en gris): la fila de
evento nativa de esas regs es la 0, ya empezada antes de la fecha del hub, y el builder
juega todo lo anterior a esa fecha al construir. Ahora las eliminatorias nativas también
clonan la fila de evento de la plantilla (Africana), conservando su fila de fase; es el
mismo arreglo que los eventos de la Sudamericana. Pendiente de confirmación en juego.

## Revisión del pase de OpenCode (10/12, 11:20)

- **Filtro con tope**: `fl26cupconf.txt` pasó a 957 líneas, pero `fl26cupmode` leía 16 y
  `fl26confgroups` 64. La Sudamericana (línea 515) perdió el filtro: sorteo con grupos de club
  vacío (262143), «days on … 0 with a user's club» y el bucle de años. Ahora: 2048 líneas, 128 ligas
  por línea y búfer de 4096 caracteres.
- **Eventos del calendario en todos los modos**: la tabla ampliada (las eliminatorias nativas con el
  evento de la Copa Africana) también la leía la LM: `0x14157e760` es el único lector y lo usa el
  calendario de temporada de todos los modos. Ahora el par `lea rdi / mov ebp` de `0x14157e77d`
  salta a un stub que elige por modo (7: la ampliada; otro: las 251 filas del juego).
- **Fechas de las eliminatorias**: el comprobador exigía `like=<plantilla>` también con 0 grupos y se
  reescribieron 470 líneas (`like=23` → `like=46`) que valen para la LM. Restauradas; las copas de 0
  grupos ya no reciben ni pierden líneas `dates` (fl27_cup_dates.py, fl27_cupmode_check.py).
- **Sin aplicar** (stash `opencode 10:45`): parchear en memoria las fechas nativas de la Supercopa
  (`0x298dee8`) y la FA Cup (`0x298e950`) al cargar el juego, en todos los modos, y marcar al
  usuario en la tabla de equipos en `on_start` (allí aún no están los clubes de la copa: se copian
  después, en `0x141269090`). Hay que rehacerlo solo para el modo 7.


## Champions/Europa en Modo Copa: tabla de 36 y sorteo (10/12, 16:38)

- **Tabla en páginas con filas repetidas**: la tabla con desplazamiento (`UEFA10`) estaba apagada
  (`UEFA10 disabled` en `sider.log`). Con las capacidades ampliadas la competición elegida está en
  `bloque+0x5194e75c`, por encima del tope `0x10000000` de `u10_decode_offset`. Tope retirado;
  respaldo `D:\FL27-backups\uefa-tabla-20261210-163800`. **Pendiente de probar en juego**
  (debe salir `UEFA10 install=0`).
- Sin la tabla, `stand_handler` pagina de 8 en 8 y la página 5 (33-36) deja las filas 5-8 con los
  clubes de la primera.
- **Sorteo que no aparece (abierto)**: en el exe, el switch de `0x1412efef0` devuelve "group" para
  los cid 2 y 3, y ni la pantalla ni el sorteo (`0xb2f500`, `0xb31840`, `0xb30610`) vienen
  parcheados. Aun así el vídeo pasa de Seleccionar equipo al hub. Causa no determinada. La
  Conference (cid 174) sí sortea porque está clonada como eliminatoria (`cup 671 3084 46 46 0 174`).
  Siguiente dato: empezar la Champions con `fl26cupdiag` y mirar si sale una línea `draw:`.

## Copas de más de 48 clubes en el Modo Copa (10/12, 16:40)

Meta del usuario: «64 y 92 y 128». Medido en `FL_2027.exe`:

- **Elegidos, 48 como mucho**: `0x140adf660` (lector de la fila de elegidos, struct en
  `block + 0x1787a48`) hace `cmp k, 0x30; jae vacío`; las filas son 32 de `0xc4` (49 dwords,
  `imul fila, 0x31`, club en `+0x124 + 4k`). Ninguna copa nativa pasa de 48: los casos de
  `0x1412f0a60` dan 48 (Mundial, cid 27), 38 (Libertadores), 36, 32, 24, 16 y 14; el resto toma
  `[reg sesión + 0x30a] & 0x7f` (cueva `0x1426da590`).
- **Regulación de la sesión**: `0x314` bytes, handles en `+0x170 .. +0x308` = **102 clubes**;
  conteo en `+0x30a & 0x7f` (127). 92 cabe en una regulación; 128 no (dos fases o los clubes
  repartidos en dos regulaciones).
- **Constructor nativo de eliminatorias** (`0x1413f49f0`): un registro de ronda tiene 16 cruces
  (`cmp …, 0x10` sobre `+0x204`). Una ronda de más de 32 clubes no cabe en un `kind`.
- La **kcup** de nissindiaz (`fl26swiss.c`) ya reparte una ronda en varios `kind` (`KC_KIND`, 4 × 16
  cruces) y crea cada partido con el creador del juego `0x1413f54b0`: es el motor para 64/92/128.
  En el Modo Copa está apagada (`kc_cup_mode()`), y lee sus clubes de las clasificaciones de liga
  (`stc_league`), que en el Modo Copa no existen.

Diseño (pendiente de código):

1. `tools/fl27_cupmode_big.py` escribe `modules/fl26cupbig.txt`: `big <copa> <liga> <ids…>`, los
   clubes de cada liga de la línea `kcup` según `CompetitionEntry`, la de arriba primero
   (Carabao: 20 + 24 + 21 + 24 = 89; a la League One, reg 365, le faltan 3 en la base).
2. `fl26cupmode`, en `on_start` del Modo Copa: mete en la regulación de la copa el club del usuario
   y los de `fl26cupbig.txt` (hasta 102, sitio k), para que START cree un registro de equipo por
   club; después de copiada la lista de equipos (`0x141269090`), deja la regulación sin plazas para
   que el constructor nativo no haga nada; exporta los clubes de cada liga con su handle.
3. `fl26swiss`, kcup en modo 7: lee los clubes de esa exportación en vez de `stc_league`, con días
   del Modo Copa desde el 62 (huecos de 7 días como mucho) y la fila de evento 2.
4. La pantalla de elegidos sigue con 48 como mucho (o la copa va directa al hub).

## Por qué la Champions y la Europa League no enseñaban el sorteo (11/12)

El final del `init` de la pantalla de grupos (`0x140b30610`) salta a una cueva del exe
(`0x1426da7a0`) que, si el cid es 2 o 3, cierra la pantalla al momento (`call 0x140e411e0(self, 1)`
en `0x1426da7b8`). El sorteo se hacía (1 grupo de 36) pero la tabla no llegaba a verse. La
Conference (174) no entra en esa condición. `fl26cupmode` desvía esa llamada: en el Modo Copa no
cierra; en los demás modos, igual que antes. Log: `Champions and Europa League show their draw in
Cup mode`. Sin probar en juego: cómo dibuja la pantalla un grupo de 36 y si deja editarlo. La tabla
de 36 en Información (arreglo del 10/12) ya se confirmó en juego.

## Europa League en bucle: solo 34 inscritos (11/12)

El sorteo de la fase de liga necesita 36 clubes; `CompetitionEntry.bin` tenía 36 para la Champions
(cid 2) y la Conference (174) pero 34 para la Europa League (cid 3), y el sorteo de la regulación 5
no terminaba nunca. `tools/fl27_uel_36.py` añade los que faltan (SS Lazio 122 y Rangers 132).
Respaldo `D:\FL27-backups\uel-36-20261211-082832`. Sin probar en juego.

## Conference League como fase de liga en el Modo Copa (11/12)

Su línea era `cup 671 3084 46 46 0 174` (la 671 es el tercer puesto de la Copa Árabe, que comparte
cid): abría un cuadro de eliminatoria. Ahora `cup 186 187 3 4 1 174`, forma Champions (un grupo de
36, regulación 1210). Sin líneas `dates`: `fl26swiss` ya fecha 186/1210/187 en cualquier modo.
Respaldo `D:\FL27-backups\uecl-liga-20261211-084014`. Sin probar en juego.

## Europa League sin partido: dos páginas en el sorteo (11/12)

`0x140b2eee0` arma las páginas de la pantalla de grupos. Para las competiciones que no son 2, 5 ni
48 mete primero la lista de la fase 0 (llamada en `0x140b2ef5f`) y detrás la de la fase 2. En la
Europa League la fase 0 son los 8 cruces de la regulación 188 (1212 a 8380): eran el "Grupo A" que
se veía, recibían 36 clubes cada uno y la temporada nunca llegaba a un partido. La Conference tiene
lo mismo con la 189. En el Modo Copa `fl26cupmode` deja vacía esa primera página para los cid 3 y
174. Respaldo `D:\FL27-backups\uel-pagina-20261211-084822`. Sin probar en juego.

## Los 36 en la pantalla del sorteo (11/12)

Una caja de la pantalla tiene 4 filas y la fase de liga es un grupo de 36. Los datos siguen siendo
un grupo; `fl26cupmode` solo corta la vista en 9 cajas "Fase Liga 1-4" … "33-36":

- disposición: `0x140ca521f` hace que Champions (2) y Conference (174) usen la de la Europa (12 cajas);
- plazas: el método `+0x268` de la pantalla daba 4 a la Conference; ahora 36;
- dibujo (`0x140b31330`, 5 llamadas): los vectores `+0x90` y `+0xa8` apuntan a 9 vistas mientras dibuja;
- cursor: grupo (`0x140b2f920`) y fila (`0x140e3d120`) se leen como club `caja*4 + fila`, y al volver
  de cambiar un club el cursor va a la caja `fila/4` (`0x140e411f0`).

El titular grande sigue diciendo "Fase de grupos". Sin probar en juego.

## Supercopa y FA Cup: marcar al club del usuario (11/12)

Cada club de la temporada tiene un registro (`0x690`); el byte `+0x41d` es `0xff` en todos menos en el
del usuario, y el calendario se detiene en su partido. En las copas del módulo la marca no se ponía
(el global del club del usuario aún está sin fijar al construir la temporada). `fl26cupmode` la pone
tras `0x141269090`, solo en el Modo Copa y solo si ningún registro está marcado (idea del stash
`opencode 10:45`). Log: `user: club N; …`. Respaldo `D:\FL27-backups\usuario-copa-20261211-090712`.
Sin probar en juego.

### Supercopa de Europa: dónde se perdían las dos fichas (11/12)

En el intento de las 10:05 (`reg 7`) salieron AF Elbasani (77932) y el club 78729. `sider.log`
registró `count set 2 -> 0 by 141266b73`; `fl26cupmode.log`, cero fichas en START y también
después de la copia. La final de la prueba anterior estaba pendiente el mismo día del hub
(4 de marzo), con los dos clubes sin ficha. El mensaje antiguo «marked as the user's» se
imprimía aunque no se hubiera marcado nada.

`0x141266ab0` limpia los handles y pone a cero el número de plazas de la regulación sin padre.
El bucle siguiente (`0x14126bf56`) sí admite una eliminatoria de tipo 3, pero con cero plazas
no llama a `0x141266490`, que registra el club y devuelve su handle de temporada. Reponer los
nombres en START llegaba tarde: `0x141269090` solo **copia** las fichas que ya existen.

`fl26cupmode` conserva las dos plazas en la llamada de limpieza del Modo Copa cuando la
regulación de eliminatoria tiene dos finalistas identificados. El bucle del juego los registra
y pone en los slots los handles devueltos. La prueba `tools/test_cupmode.py` ejecuta la limpieza
y ese bucle del exe: antes pasaba cero clubes a la función de alta; después, los dos en el
orden elegido. La función de alta se sustituye en esa prueba; no demuestra entrada al partido.
La BetPlay nativa (`cid 124`, reg 131) tiene tipo **de archivo** 1 y cero plazas en la fila
maestra de la base instalada; no se puede extrapolar la prueba de Europa a sus dos partidos.

## Estado tras las pruebas en juego (11/12, 14:10)

Confirmado en juego: **Supercopa**, **Eurocopa**, **AFCON**, **Copa América**, **Mundial**, **AFC Asian Cup** y **ASEAN**. Resumen de lo aplicado y de lo aprendido, para no repetir el camino.

### Sorteo y elección de selecciones

- El filtro de Select Team por copa (`fl26confgroups`, `fl26cupconf.txt`) usa **solo la lista de slots de la línea** cuando la hay: la lista manda, no el grupo. Así el Mundial (slot 44), la Copa América (46), la AFCON (1 = África), la Asian Cup (47 = su pool de 16) y las ASEAN no mezclan equipos de liga.
- En ese filtro solo se leían slots con valor mayor que 0: el **slot 0 (Europa)** se perdía y con él la lista del Mundial. Corregido en `fl26cupmode` (`v < 0x10000`).
- El Mundial y la Copa América conservan el **árbol completo** de Select Team (`return -1` en `cup_group_now`): sus slots son pools de sorteo, no filas de liga, y con el filtro puesto no dejaban confirmar equipo.

### Eurocopa (cid 33), la nativa

- Se metió en el Modo Copa como una copa más (`cup 41 42 41 42 6 33`) para que el reparto y la marca del usuario pasen por el módulo; el sorteo de la pantalla sigue siendo el del juego.
- La marca se corregía a medias: había un registro marcado que **no era el del usuario** y la guarda daba el trabajo por hecho. Ahora se limpia el ajeno y se marca el propio.
- El grupo que no llegaba al calendario era el tercero (**reg 3113**) y no dependía de la selección elegida. Se resolvió en el mundo con `dates 3113 like=1065`: ese grupo toma las fechas del primero. El dato decisivo salió de la sonda del append al día (`0x135030d`).
- **No tocar la función de fechas de grupos (`0x141582350`) por hook**: dos intentos de trampolín dieron crash (`0xc00000fd` por recursión y `0xc0000005` por usar r15, que la función no preserva). El hook quedó desactivado y así se queda.

### AFCON (cid 36) y AFC Asian Cup (cid 35)

- AFCON: 24 selecciones senior (las 16 + Angola, Benín, Botsuana, Burundi, RCA, Chad, Comoras y Yibuti), 6 grupos de 4, avance de 2.º + 4 mejores terceros, como la Euro. Regulaciones nuevas 33800 y 34824/35848/36872/37896/38920/39944; `cup 33800 46 41 42 6 36`.
- La pantalla pedía las páginas con la **cid real**: para 36 se desvía la segunda llamada (`0x140b2f128`) a la Euro. Sin eso salían 3 grupos llenos y 3 vacíos.
- Asian Cup: el formato viejo (16) pasó a 24 senior con 6 grupos; regulaciones de grupo nuevas 5164 y 6188 clonadas de 4140. `cup 44 45 41 42 6 35` y `conf 35 3 47`.

### ASEAN

- **ASEAN Hyundai Cup (3066)**: restaurada a su formato de siempre (2 grupos de 5, eliminatorias a doble partido).
- **FIFA ASEAN Cup (3067)**: 8 selecciones senior en 2 grupos de 4 (Indonesia, Malasia, Singapur, Bangladés, Tailandia, Vietnam, Filipinas, Pakistán), final de los primeros.
- **FIFA ASEAN Challenge Cup (3068)**: 6 senior en 2 grupos de 3 (Hong Kong, Laos, Brunéi, Camboya, Myanmar y Timor-Leste en lugar del club Assalam).
- `fl26swiss` exigía grupos de 4 (o 5): ahora el tamaño sale de los equipos, y admite los de 3. La tabla de eventos ampliada también se lee en la LM para regulaciones mayores de 175 (AFCON/ASEAN), sin tocar las copas nativas.

### Oceanía (revertido)

- Se probó una fila sintética de Oceanía en el slot 5 y hubo que revertirla: **el slot 5 del juego es Classic Teams** y se perdieron los clásicos. Queda como estaba: selecciones de Oceanía en su menú existente, Kiribati, Tuvalu y Palau en No-FIFA, y los pools de copas visibles de nuevo.

### Copas de dos clubes (Supercopa)

- `0x141266ab0` ponía a cero las plazas de la regulación; sin plazas el juego no crea fichas y la final se simulaba. Se conservan las 2 plazas en la limpieza del Modo Copa para eliminatorias de 2 clubes: el juego registra ambos y deja sus handles. Ya jugable.

### Respaldos de datos de la sesión

`supercopa-alta-finalistas`, `euro-sorteo`, `euro-mark-fix`, `afcon-asean`, `afcon-paginas`, `asian-format`, `asean-cup-fix`, `asean-fifa-format`, `swiss-groups3`, `euro-g3-dates`, `reversa-oceania`, `gdates-fix*`, todos en `D:\FL27-backups`.
## Copa Africana y Copa de Asia de 24: hasta dónde se llegó y qué falta (11/12, 15:50)

Objetivo: las dos copas de selecciones con el formato de la Eurocopa (24 equipos, 6 grupos de 4,
pasan los dos primeros de cada grupo y los cuatro mejores terceros a octavos), en Modo Copa y en
la LM. Hoy quedan en su formato nativo de 16; esto es lo medido y lo que falta.

### Lo que sí quedó hecho

- **Mejores terceros en el motor** (`fl26swiss`): campo `thirds` en `ccup_t`, export
  `fl26_swiss_ccup_thirds`, opción `thirds=<n>` en la línea `ccup` y el paso de grupos a
  eliminatoria ampliado en `ccup_progress` (2 por grupo + los N mejores terceros, ordenados por
  puntos y diferencia de goles de la fila de 20 bytes, con la fila cruda en el log para verificar
  el desplazamiento). Activo y verificado en el registro.
- **Tamaños por competición**: en `0x1412f0a60`, la Copa de Asia pasa de 16 a 24 y la AFCON de 14
  a 24 (Euro 24, Copa América 16 sin tocar), parcheando el inmediato de cada caso.
- **Paneles de seis cajas**: `0xca5256` fuerza 6 cajas y 24 plazas para cid 35/36.
- **Topes del motor**: `dates … like=` de 512 a 2048 (el mundo tiene 585 y las nuestras caían
  fuera) y copas continentales de 256 a 512 (el mundo tiene 290 y las nuestras se descartaban).
- **Evento propio**: la AFCON y la Copa de Asia toman el evento 12 de su eliminatoria nativa, no
  el 13 que heredaban del clon de la Euro.
- Registro correcto: `cup 33800 (knockout 46) … 6 groups, 24 entries` y `2 cup(s) with best
  thirds, 2 matched`.

### El muro, medido

Con los grupos clonados (34824…39944 y 5164/6188):

| prueba | resultado |
|---|---|
| construcción | sí: `schedule` y `emit … matchdays=3 clubs=4` |
| volcado al día (`append` en `0x135030d`) | **nunca** para esos grupos; sí para la eliminatoria 46, repetida |
| fechas heredadas (`dates X like=1065`) | descartado |
| días explícitos (`dates X 205,208,211`) | descartado |
| evento propio (12) | descartado |
| `+0x308` bits 29-31 de 1 a 2 | descartado (y un fallo mío: escribirlo sin comprobar el registro provocó un crash en `fl26cupmode.dll+0x67c8`, corregido) |

Con los grupos **nativos** (usando los de la Euro y los del Mundial): la eliminatoria sí entra al
calendario (ids 8-15), pero la ficha del equipo del usuario no existe: `user: club 1040; 0 season
record(s)`. La lista de elegidos se lee de la fila de la regulación de la copa (33800/44), y al
apuntar la copa a una regulación ajena esa fila llega vacía; sin ficha el calendario no se detiene.

### Qué falta tocar para que sea real

1. **Fechar regulaciones clonadas.** El constructor de calendario no reparte días para
   regulaciones que no están en sus tablas. Puntos a instrumentar, en orden: `0x1413f4430` (el
   emisor por regulación, ya enganchado en `fl26cupdiag`) para ver qué devuelve; la tabla de
   rondas (`0x447ed20`, tope `lay_fixcap` 8000) para ver si la ronda existe; y el recorrido que
   asigna días (caller de `0x135030d`), para ver por qué no llega a los grupos.
2. **Ficha del equipo.** Asegurar que la lista de elegidos de la copa (fila de la regulación
   propia) llega a START con sus clubes, para que el juego cree las fichas y marque la del usuario.
3. Solo con (1) se puede volver a la regulación propia (33800/44) y mantener el sorteo de seis
   grupos; (2) es lo que hace que el día se detenga.
### 2026-12-11 · Alta de las selecciones después del sorteo

El intento de kcup con cero grupos se rechazó: `cup 33800 skipped: template 41/42 is not a playable cup with 0 groups`.
Restaurada la línea `cup 33800 46 41 42 6 36` y retirada la kcup 33800 del mundo instalado (queda la 272).
ASSIGN limpia las plazas en 0x141266b31. En 0x14126bf9e consulta 0x140adf660 por id de grupo y posición;
si solo están las filas 1065…6185, devuelve vacío y no llama a 0x141266490. Escribir antes en +0x170 no sobrevive.
Ahora se preparan las seis filas propias de 33800/44 en la tabla de elegidos. Se conservan las posiciones
válidas del sorteo y se completan huecos con selecciones senior distintas. El registro devuelve los handles.
Prueba offline: test_cupmode.py ejecuta la limpieza y el bucle del EXE con alta simulada en 50 casos.
Falta confirmar en juego 24 fichas, una marcada, seis partidos por grupo y el paso a octavos.

### 2026-12-11 · Fechas de grupo en Modo Copa

Prueba AFCON 16:55 con 81a3804e: 24 fichas, una marcada (1040), grupos con las mismas selecciones que las filas propias. Cero partidos de grupos. El emisor registró 6 jornadas y 2 vueltas tras forzar los bits de +0x308; se retira ese ajuste.
En 0x141350b40, la llamada 0x141350c80 solicita fechas y 0x141350cab omite el partido si el vector llega vacío. En Modo Copa, solo para los doce grupos de 33800/44 se añaden con el push del juego los registros (184,0,2), (187,1,2), (190,2,2). La comparación de ronda y vuelta precede al append de 0x141350cf7. Test offline con vector preasignado y push del EXE OK. Falta comprobar que el juego alcance esa llamada para cada partido.

### 2026-12-11 · Mundial de Clubes FIFA, Intercontinental y Superliga BetPlay

Generar en un directorio aparte con `python tools/fl27_fifa_cups.py <juego> <salida>` sobre el mundo anterior al cambio. Las tres tablas y los cinco TXT se instalan junto con fl26cupmode.dll y fl26swiss.dll.

- Mundial: cid 3161, maestra 33790 y ocho réplicas a pasos de 1024. Octavos en 748; la regulación 3161 es Cuarta Asturias. Modo Copa usa los 32 del Mundial 2025. LM mantiene las plazas de ligas y activa el llenado cada cuatro años desde 2029.
- Intercontinental: cid y regulación 1, seis altas. Orden AFC/OFC/CAF/CONMEBOL/CONCACAF/UEFA. Tras registrar las fichas se cede el calendario a fl26_swiss_intercontinental. Días 62, 69 (dos cruces), 76 y 83. En LM las cinco etapas siguen encadenadas por campeones: 2361, 2418, 2419, 2420, 2421.
- Superliga: 1184/33791, plantilla 7 y modo de piernas 2. La 131 se conserva para los datos originales. LM toma ganadores de 160 y 161, con Junior y Santa Fe como respaldo.
- Offline: test_cupmode.py valida las altas de seis y dos clubes, 32 posiciones del usuario y vectores de fechas. test_season_sum.py valida cruces de octavos y los 32 caminos de resultados de la Intercontinental. Pendiente verificar calendario, localías y progresión en el juego.

### 2026-12-11 · Copa do Brasil de 128: por qué hacen falta dos regulaciones

Medido en la base instalada y en `FL_2027.exe`:

- **Serie A 29, Serie B 163, Serie C 1346**: 20 clubes cada una por `CompetitionEntry`; **series D 1551..1566**: 6 cada una. Total 156 clubes distintos, sin solaparse entre divisiones.
- **Una regulación de sesión** (0x314 bytes) lleva 102 handles en +0x170..+0x308 y el conteo en +0x30a & 0x7f. El lector de elegidos 0x140adf660 corta en 48. Por eso 92 cabe (Carabao) y 128 no.
- **Diseño para 128**: dos regulaciones de 64 clubes (copa + espejo +1024) inscritas a la vez en START; kcup lee ambas, sortea 64 cruces de primera ronda y los ganadores pasan a una sola regulación desde la segunda. Evita el límite de 102 y sigue cabiendo en el constructor de 16 cruces por kind (cuatro chunks por ronda).
- **Pendiente de código**: emparejar las dos regulaciones en `big_fill`/START, y que `kc_make` acepte 64 cruces en la ronda 1 (ya probado el reparto por chunks).

### 2026-12-11 · Sorteo en lista y dibujo árbol según la ronda

El árbol «Tabla del torneo» (CompeKnockout) dibuja 8 cruces por columna: aguanta una ronda de 16 equipos (8 cruces) y las siguientes. El listado paginado de la Fase inicial dibuja 8 cruces por página, sin tope práctico por debajo de las 8 páginas del widget.

Combinación para una copa grande (Carabao de 92, o 128):

| Fase | Cruces | Vista |
|---|---:|---|
| Ronda 1 | 28 (92) / 64 (128) | Lista paginada |
| Ronda 2 | 32 | Lista paginada |
| Ronda 3 | 16 | Lista paginada |
| Octavos | 8 | Árbol |
| Cuartos | 4 | Árbol |
| Semifinal | 2 | Árbol |
| Final | 1 | Árbol |

El corte natural son 16 equipos. Es el patrón que ya usa el juego: la Libertadores tiene la fase de grupos en la regulación 9 y la eliminatoria en la 10, y el árbol dibuja la 10.

Para aplicarlo: una regulación de eliminatoria propia (16 clubes) a la que el motor mueve los 16 ganadores al cerrar la ronda 3; las rondas 1–3 se quedan en la regulación grande y se ven en la lista. Hay que dar a `kc_make` una regulación destino y añadir la ficha de fase de la eliminatoria (forma de la 10).

### 2026-12-11 · Carpetas de 4 niveles en el menú de copas (investigación)

**Patrón que ya existe (Select Team y Competition Info): `fl26confgroups`.** Dos niveles: confederación → país → liga. Los usa con filas pseudo («+ UEFA (164)», «- UEFA»), slot 123 sin liga, regiones pseudo `0x0C0F0000+g`, y decide/cancel de la pantalla (`+0x188` / `+0x190`) para entrar y volver. Grupos: 0 UEFA, 1 CONMEBOL, 2 CONCACAF, 3 AFC, 4 CAF, 5 OFC, 6 Oceanía, 7 No-FIFA, 8 CONIFA, 9 Regionales e históricas, 10 Selecciones Sub, 11 Clubes No-FIFA, 12 Classics, 13 WUFA.

**Menú de copas (CupSelect, `fl26cup`).** La lista es un vector propio (+0x90) que el módulo ya rellena, amplía y entrega al init nativo. La función decide está localizada en `0xc6bdd0` (hay sonda apagada), así que una fila de carpeta se puede interceptar antes de confirmar la copa.

**Propuesta de 4 niveles (definitiva):**

1. Raíz: **Nacional**, **Selecciones**, **Clubes**.
2. Segundo nivel:
   - Nacional → **país**.
   - Selecciones → **Global**, las **6 confederaciones** (UEFA, CONMEBOL, CONCACAF, AFC, CAF, OFC) y **No-FIFA** (CONIFA, WUFA).
   - Clubes → **Global**, las **6 confederaciones** y **No-FIFA**.
3. Tercer nivel, edades: **Mayores, Sub 23, Sub 20, Sub 17, Sub 15**. Las **Sub-19 se cuentan como Sub 20** (también U19, Juvenil de 19, Primavera de 19).
4. Las copas de esa categoría.

Ejemplo:

```
Selecciones → Global          → Mayores → Mundial de selecciones
Selecciones → CONMEBOL        → Sub 20  → Sudamericano Sub-20 (y los Sub-19)
Clubes      → UEFA            → Sub 17  → UEFA Youth League
Nacional    → Colombia        → Mayores → Copa BetPlay
Clubes      → No-FIFA         → Mayores → CONIFA / WUFA
```

**Lo que falta por resolver:**

- Cómo rotula CupSelect sus filas: la sonda solo registró cid y regulación. Sin saber de dónde toma el texto, una fila de carpeta no se puede nombrar.
- Retroceso (Back) dentro del menú: el árbol de Select Team usa cancel; en CupSelect hay que localizar el suyo.
- Clasificación de las 1050 copas: hace falta una tabla reproducible (herramienta que escriba `fl26cupfolders.txt`, como `fl26cupconf.txt`) con raíz, país/confederación y edad. La edad se deduce del nombre: U15/Sub-15, U17/Sub-17, U20/Sub-20/U19/Sub-19, U23/Sub-23; sin marca, Mayores; Global para las mundiales y el Mundial de Clubes. La condición de selección se toma de las competiciones que ya llevan `nations` o cid de selecciones.

**Viabilidad:** alta por el lado del motor (el módulo ya reconstruye la lista y conoce decide); el riesgo está en el rótulo de las filas y en el retroceso. Cuatro niveles caben si el menú conserva la lista en memoria por nivel.

### 2026-12-11 · Encarpetado de las copas: clasificación y filas de carpeta

**Clasificación (ejecutada).** `tools/fl27_cup_folders.py` lee `fl26cups.txt`, `fl26cupconf.txt`, `fl26cupmode.txt`, `fl26cupnations.txt` y `fl26world.txt` (ligas con `slot=`, `country=` y el `confnames` del mundo) y escribe `fl26cupfolders.txt`:

```
folder <Nacional|Selecciones|Clubes>|<pais, Global o confederacion>|<Mayores, Sub 23, 20, 17 o 15>|<Copa, Supercopa o Superliga>|<cid>|<reg>|<nombre>
```

Reparto de las 1050: **641 Nacional, 184 Selecciones, 225 Clubes**; Mayores 832, Sub 15 101, Sub 20 74, Sub 17 37, Sub 23 6; Copas 822, Supercopas 213, Superligas 15. Ninguna sin clasificar. Las copas de los estados brasileños (Copa do Nordeste, Copa Rio, Copa Paraná, Copa Rondônia, Copa Roraima, Fares Lopes, Amazonas, Verde, Paulista, Mineiro…) quedan en Nacional → Brasil, junto a la Copa de Brasil. El Mundial de Clubes y la Intercontinental quedan en Clubes → Global.

Reglas: país por las ligas del filtro y el `confnames`; Global para mundiales; la edad sale del nombre (U15/Sub-15, U17/Sub-17, U20/Sub-20/U19/Sub-19, U23/Sub-23; sin marca, Mayores); Sub-19 dentro de Sub 20.

**Filas de carpeta (probado en seco, sin escribir).** `tools/fl27_cup_folder_rows.py` construye el árbol y escribe `fl26cupfolds.txt` con `node <cid> <tipo> <padre> <profundidad> <nombre>`: 3 raíces, 7 u 8 subnodos por raíz de Selecciones y Clubes, **211 países en Nacional** (incluye las regiones propias del mundo) y 5 edades compartidas. Son **233 nodos**.

Cada nodo necesita una competición y una regulación con su nombre para que el menú de copas lo muestre (como una copa). Decisión del usuario: **no escribirlas por ahora**; queda documentado. Si se crean, el siguiente paso es la navegación: el módulo lee los dos ficheros, dibuja el nivel actual (raíz → país/confederación → edad → copas) y el decide de CupSelect (`0xc6bdd0`) navega en vez de abrir la copa, con una fila «Volver».

### 2026-12-11 · Intercontinental: sembrar al europeo en la final y enseñar el camino

**Orden de 2024 (no universal; ver corrección de 2025 abajo).** Seis campeones: UEFA, CONMEBOL, CONCACAF, CAF, AFC y OFC. El camino es asimétrico: AFC contra OFC (play-off), su ganador contra CAF (Copa Africano-Asiático-Pacífico); CONMEBOL contra CONCACAF (Derby de las Américas); los dos ganadores juegan la Challenger Cup; y el campeón de la UEFA espera en la final al ganador de la Challenger. El europeo no juega ninguna ronda previa.

**Lo que ya está bien: Liga Máster.** Las cinco etapas son cinco regulaciones encadenadas por campeones:

| Reg | Enfrenta | Día |
|---|---|---|
| 2361 | 16:0 (AFC) – 2291:0 (OFC) | 322 |
| 2418 | 2282:0 (CAF) – 2361:0 | 330 |
| 2419 | 10:0 (CONMEBOL) – 3058:0 (CONCACAF) | 330 |
| 2420 | 2418:0 – 2419:0 | 338 |
| 2421 | 2420:0 – **4:0 (campeón de la Champions)** | 346 |

La 2421 toma como segunda entrada el ganador de la regulación 4 (la Champions), así que **el europeo queda sembrado en la final** por datos, no por sorteo. El camino se ve como en la vida real porque cada etapa es una copa con su partido, en orden.

**Lo que falla en Modo Copa.** La Intercontinental se colapsa en una sola copa (cid 1, regulación 1) con los seis participantes de 2025 y plantilla 46/46 (la AFCON). El registro del juego lo confirma: `cup 1 (cid 1) goes to the draw screen as cid 36` — abre la pantalla de grupos de la AFCON, no un cuadro. El módulo sí arma los cinco cruces con el camino sembrado (`ic_pair`: AFC/OFC, luego CAF; CONMEBOL/CONCACAF; Challenger; y `clubs[5]` = UEFA directo a la final), pero el árbol del juego no dibuja un cuadro asimétrico con byes.

**Dos caminos para que se vea:**

1. **Cinco etapas también en Modo Copa (recomendado).** Usar las regulaciones 2361, 2418, 2419, 2420 y 2421 como cinco copas, con las entradas `entry=<reg>:0` que ya usa la Liga Máster. El europeo entra en la 2421 y el camino se ve como cinco copas en orden. Requiere que el Modo Copa lea las líneas `entry=` del mundo (hoy las usa la Liga Máster) y que las cinco fichas de fase sean de eliminatoria, no de grupos (plantilla 23/23 en vez de 46/46).
2. **Una copa con cuadro.** Cambiar la plantilla del cid 1 a una de eliminatoria (23/23) para que el sorteo abra el cuadro y dejar los cinco cruces que arma el módulo. El árbol dibuja 8 huecos por columna, así que los byes del formato real se ven forzados.

La 1 respeta el formato; la 2 es más rápida pero el dibujo no es el real.

### 2026-12-11 · Plantillas propias y límites de un cuadro viable

**Plantillas derivadas.** Una plantilla es una fila de la tabla de fases del ejecutable (165 filas de 0x108). Solo están descifrados el id (+0x00), la marca de jugable en Copa (+0x28) y el recuento de clubes; el resto (+0x04, +0x38..+0x68) no. Por eso solo se puede **clonar una forma existente y cambiar el id**:

1. Copiar la fila de una plantilla nativa (p. ej. 23, la FA Cup: eliminatoria de clubes) en la tabla ampliada que ya construye fl26cupmode.
2. Ponerle id propio (240) y la marca de jugable.
3. Hacer que la búsqueda de plantillas mire también la tabla ampliada, no solo la original (`find_phase(phases, pn0, …)`).
4. Usarla en la línea `cup <maestra> <ko> 240 240 <grupos> <cid>`.

Una plantilla nueva **no aumenta la capacidad de ronda**: el tope sigue siendo 16 cruces por registro de ronda. Para 92 o 128 sigue haciendo falta el motor kcup con varios tipos de ronda.

**Estimación inicial de un cuadro viable (correcciones al final).**

| Clubes | Cruces en la ronda 1 | Tipos de ronda (16 cruces cada uno) | Dónde se puede ver |
|---:|---:|---:|---|
| 2 a 16 | 1 a 8 | 1 | Árbol (8 cruces por columna) |
| 32 | 16 | 1 | Listado: 2 páginas de 8 |
| 64 | 32 | 2 | Listado: 4 páginas |
| 92 | 28 + 36 byes | 2 | Listado: 4 páginas; luego 32, 16… |
| 128 | 64 | 4 | Listado: 8 páginas; desde octavos, árbol |

Topes duros:

- **16 cruces por registro de ronda** (cmp +0x204, 0x10). Cuatro tipos por ronda en el motor kcup dan 64 cruces.
- **8 cruces por página** en el listado y **8 por columna** en el árbol.
- **8 páginas** necesarias para 64 cruces; no se ha probado un tope de ocho páginas.
- **102 clubes por regulación** (+0x170..+0x308) y 48 en la fila de elegidos (0x140adf660): 128 exige dos regulaciones de 64.
- **Más de 128** en una copa no cabe: la ronda 1 pediría más de 64 cruces; haría falta una ronda preliminar en otra regulación.

Escala recomendada: listado hasta 16 cruces (32 clubes) y árbol desde 8 cruces (16 clubes). La previsualización requiere adaptar la interfaz; el listado de resultados no se conecta solo.

### 2026-12-11 · CupSelect instalado y calendario FIFA en prueba

**Sustituye el diseño de las 233 filas.** En FL27 el pintor 0x140c6c590 conserva self en r14 e índice en r15d. En 0x140c6c770 se construye la cadena del rótulo. fl26cupfolders.h usa una fila real por rama y cambia el texto sólo durante ese pintado. No ejecutar el prototipo fl27_cup_folder_rows.py --apply: no se necesita y su escritura binaria no está validada. Sin altas en Competition ni CompetitionRegulation.

- Init 0x140b1c990; vtable 0x142692c40 +0x188 (Decide) y +0x190 (Cancel). Índice 0x140e3d140. La hoja delega al Decide original; en raíz Cancel sale. Al cambiar de nivel se reconstruyen filas +0x90 y detalles +0xb8 (12 bytes por elemento), se repintan con 0x140c6bc30, se actualiza el tamaño con 0x140e41fe0 y se pide el detalle inicial. Falta verificar foco, desplazamiento, emblemas y retorno en pantalla.
- Catálogo instalado: 812 Nacional, 201 Selecciones, 37 Clubes. Las 1050 entradas más la nativa personalizada 37 (Selecciones / Global / Mayores). Solo se muestran ramas con contenido. Revisión de fases sudamericanas, BetPlay, ASEAN, CONIFA y etapas FIFA. Las asociaciones por intervalos de cid corresponden a esta edición. Si se retira fl26cupfolders.txt o no coincide con el catálogo, vuelve el listado plano al abrir el menú.
- Verificación: test_cupfolders.c recorre y vuelve, 1051 hojas únicas. Arranque: fl26cup.log «folders: hooks=1». No equivale a confirmación visual. Respaldo: D:/FL27-backups/cupfolders-1797044307597.

**Calendario.** En los intentos anteriores se eligió AF Elbasani (77932), fuera de los campos reales. Mundial: 32 fichas, una marcada, cero partidos en el escaneo. Intercontinental: seis fichas, una marcada, cuatro partidos totales. fl26cupdiag.log de las 21:42:54: ids 0/1 día 349, 4/5 día 352. Concuerda con las fechas nativas: 0x14157f86f añade seis registros desde 0x14298dea0 (348/349, 351/352, 351/352), no usa el salto que corrige la FA Cup.

- El despacho 0x1413ac170 consulta 0x1414bc860, exige bit 8 de +0x304 y ramifica por +0x84. En START se activa ese bit en las ocho réplicas del Mundial solo con 32 clubes distintos y padre 33790. También se fecha la maestra en la colocación (184/187/190). No se ha probado que el bit estuviera apagado: el log FIFA imprime el valor anterior. Buscar 48 partidos de grupo y tres del usuario, luego octavos 748. Swiss ya reconoce las réplicas en ccup_of: no añadir a ciegas fechas globales de la Libertadores que afectarían a LM.
- En 0x1413ac269 se omite el constructor KO nativo de la 1 solo en Modo Copa con seis altas válidas y el export de Swiss disponible. Se conservan los handles verificados. El tick de Swiss debe crear cinco cruces en 62/69/69/76/83; PSG (114) en la final. Buscar FIFA: calendar y FIFA: reg 1 reserved. La carga del hook (status=0) no prueba que el calendario progrese. Diagnóstico auxiliar fl26cupdiag: 6/9 sondas.
- [FIFA 2025](https://fifa.com/en/tournaments/mens/intercontinentalcup/2025/articles/intercontinental-cup-dates-venues-confirmed): Pyramids–Auckland, ganador contra Al Ahli; Flamengo–Cruz Azul; Challenger y final ante PSG. Los datos actuales de Modo Copa son Al Ahli–Auckland, luego Pyramids. Para reproducir 2025 en una sola copa, ordenar las seis plazas 77109,73255,1349,1248,1265,114; ajustar también 2361 y 2418 en el generador. En LM intercambiar las fuentes AFC y CAF según edición. Un equipo externo sustituye al primero. Probar con PSG o Flamengo para no alterar el cuadro.

### 2026-12-11 · Qué hay que cambiar para pintar las copas grandes

**Corrección:** 23/23 no cambia por sí sola la vista. like_screen resuelve 272 → 23 → 46 → cid 36. El salto tras Select Team, la previa y los resultados son tres pasos diferentes. Para seis clubes asimétricos, representar cinco filas con dependencias (ganador 1, ganador 2, etc.) y reservar la última para UEFA; no encajar a la fuerza seis clubes en un árbol simétrico ni iniciar cinco partidas.

1. Previa CompeKnockout: 0x140b33540..578 recorre self+0x94; 0x140b33558 pide cada elegido a 0x140adf660 y 0x140b33567 lo añade a +0xc0. El límite de 48 no desaparece escalando el dibujo. Preparar una lista de ids antes de ASSIGN, congelar sorteo y exentos, y reutilizarla al crear las fichas. No consultar kcpg_build antes de que existan partidos.
2. Resultados: 0x140af8ac8 lee la ronda; 0x140af8af0 compara con 16 y usa slots de 32 bytes. 0x140af8e4c corta cada **8 filas**, no demuestra un máximo de 8 páginas. kcpg_break separa rondas. kc_menu manda sus dos entradas a playoff: todavía no hay transición automática a árbol.
3. Páginas por ronda, a ocho cruces: 64 → 32/16 (4+2); 92 → 28/32/16 (4+4+2), 36 exentos; 128 → 64/32/16 (8+4+2). Separar por ronda y reutilizar los controles. Desde 16 clubes, alimentar el árbol con 8/4/2/1 cruces. kcup_cup_rounds hoy rechaza menos de 65: para 64 empezar en r=2 sin exigir ganadores de r=1. Para 128 faltan las dos altas de 64 (102 por registro). En la FA Cup de 44, 12 cruces y 20 exentos sería una reducción a 32, no una medición del formato instalado; mantener su ruta funcional.
4. Prueba pendiente: primera y última página, volver sin resorteo, ningún duplicado, usuario y exentos correctos y paso a octavos. No se ha activado una interfaz experimental de cruces.

### 2026-12-11 - Intercontinental: el usuario entra por su confederacion

La siembra de una sola copa (reg 1) queda en el orden real de 2025:
77109 Pyramids (CAF), 73255 Auckland City (OFC), 1349 Al Ahli (AFC),
1248 Flamengo (CONMEBOL), 1265 Cruz Azul (CONCACAF), 114 PSG (UEFA).
fl26swiss.ic_pair ya jugaba ese camino: apertura CAF-OFC, el ganador contra
AFC, Derby de las Americas CONMEBOL-CONCACAF, Challenger y final ante UEFA.

Antes, un club del usuario fuera de los seis ocupaba siempre la plaza 0.
Ahora prepare_finalists pide fl26_swiss_club_confed (canon_club +
team_country +0x418 + mapa confed del mundo, cargado por fl26swiss.lua) y
coloca al usuario en su plaza: CAF 0 y OFC 1 (abren), AFC 2 (segunda fase),
CONMEBOL 3 y CONCACAF 4 (Derby), UEFA 5 (final directa). Los cruces previos
sin el usuario los sigue creando y resolviendo el tick de fl26swiss
(fl26_swiss_intercontinental) con los ganadores reales de cada partido.
Si la confederacion no se puede leer, se conserva la plaza sembrada si el
usuario ya era uno de los seis; si es externo, vuelve la plaza 0 anterior.
En on_start/on_teams g_big_user se fija para cualquier plaza, no solo la 0.

Instalado en la copia (2): fl26cupmode.dll, fl26swiss.dll y la linea
nations 1 reordenada en fl26cupnations.txt (tambien FIELDS[1] del generador).
Respaldo: D:/FL27-backups/ic-confed-20261211-223902.
Pruebas: test_cupmode.py (las seis plazas con un club externo y el caso sin
confederacion) y test_season_sum.py (cinco cruces, 32 caminos) en verde.
Pendiente en juego, con un club de cada zona: buscar en fl26cupmode.log
"Intercontinental: user ... takes place" y comprobar que los cruces previos
se juegan hasta la entrada del usuario. Reiniciar FL27 para cargar las DLL.

### 2026-12-11 - Fecha de clasicos (variante creada, desactivada)

Opt-in en fl26swiss: las lineas classic <reg> <team> ... dan las parejas derby por id
de equipo. classic_apply (en gen_handler) exige campo par cubierto una sola vez y
legs=1: juega el todos contra todos simple mas una fecha extra de clasicos
(matchdays = clubs). Sin linea classic, nada cambia. El builder la emite solo con
classic_days en la receta (leaguebuilder.classic_lines); el mundo instalado no
lleva ninguna: desactivada. Para Colombia serian los regs 168/169 de la BetPlay
con sus parejas clasicas; al activarla hacen falta fechas para la ronda extra.
Prueba: test_season_sum (emparejamientos, cobertura y todos contra todos).

### 2026-12-12 — Colombia: Liga, Torneo y Copa BetPlay

Nacional → Colombia → Mayores: 123/126 Copa Colombia (antes Eliminatorias de
Selecciones), 1958/530 y 1959/531 Liga I y II (antes Perú), 1960–1967 fases y
finales. La entrada 126 reúne grupos y eliminatorias en 15 fechas de Modo Copa;
539 permite abrir solo grupos. La lista de 36 proviene de las divisiones instaladas.
Las fases 531/533/535 incluyen seis jornadas y final a ida y vuelta. Las finales
sueltas usan dos plazas. Arranque y altas offline verificados; sorteo visual,
usuario y avance en partida pendientes.

El cambio demote/promote de 11/12 solo alteró contadores. La corrección de la
lógica de cierre y sus limitaciones se detallan en [la auditoría](fl27-tcup-colombia.md).

### 2026-12-12 — Intercontinental: simular hasta el debut (Modo Copa, reg 1)

La siembra del 11/12 elegía plaza pero dependía de una ficha de temporada que
podía faltar en ASSIGN. El bucle esperaba marcadores sin crearlos. Ahora
`python tools/fl27_fifa_cups.py "<juego>" "<salida>" --ic-only` genera
fl26icclubs.txt con el país de Team.bin y la línea confed del mundo (24.185
clubes). Rehacerlo al cambiar de mundo. Si falta un id se consulta Swiss en vivo
y, sin información, se conserva la semilla conocida o la plaza inicial.

| Confederación | Debut | Partidos simulados antes de jugar |
| --- | --- | ---: |
| CAF, OFC | Apertura | 0 |
| AFC | Copa África-Asia-Pacífico | 1 |
| CONMEBOL, CONCACAF | Derby de las Américas | 2 |
| UEFA | Final ante el campeón de la Challenger | 4 |

El calendario sitúa el debut el día 62. Los cruces previos reciben marcador
sintético (penales si empatan) al crear su registro, sin añadirse como partidos
pendientes. No se usa una simulación por nivel de plantilla. El Derby y el cruce
contra AFC comparten ronda, con orden físico independiente del camino deportivo.
Los resultados existentes no se vuelven a sortear. Las cinco competiciones de
Liga Master siguen su propio calendario.

Verificación offline: test_cupmode.py con alta ASSIGN de seis externos y
test_season_sum.py con seis debuts, 32 combinaciones, protección del partido
del usuario y repetición del tick. Se comprobó el índice con Elbasani, Millonarios,
Nacional y las seis semillas. Respaldo D:/FL27-backups/ic-debut-20261212-055547.
Tras reiniciar con FL 2027 start.exe y abrir una Copa nueva, comprobar
`Intercontinental: user ... debut stage ... ready=1` en fl26cupmode.log y
`Intercontinental simulated stage` en Sider. Pendiente validar la agenda en vivo.

### 2026-12-12 — Porte Nissin y Select Team

Origen: Carabao 9ba3304b (ya en la beta), Brasil 11916e0e y CONMEBOL
87133d0e. Se integran las reglas de construcción de nueve países, los lectores
sline/xline/jline, las tablas y eliminatorias y el motor de Série C y D.
Los calendarios de la Sudamericana y Libertadores usan los valores de esta beta.
El motor kcup tiene prioridad frente a la segunda definición tcup de la 272.
En Modo Copa se mantiene la lista de ASSIGN al pasar a START. La prueba
test_cupmode.py admite --swiss <dll> para ejecutar el alta de los 92 clubes
con la rutina de FL27 desde una fila vacía de tipo 1.

La instalación tiene 228 definiciones tcup: 227 más la 272 que toma kcup,
237 grupos, 46 fases de grupos y 40 multifase. La Copa do Brasil de ese
mundo tiene 106 plazas previas y 20 directas, no 128. Las líneas xline
de Série C/D requieren una receta que reserve sus regulaciones. No usar
los números de ejemplo del documento brasileño: están ocupados.

El jline regional instalado declara 884 registros y consume todo el vector
sin las otras cuatro secciones. El lector ahora rechaza el vector incompleto.
La reproducción aislada desde el plan anterior dio 307 ligas, 2375 destinos,
125 mapas, 55 reglas y 14 reservas. Faltan conciliar el mapa real de slots,
el cambio de clubes de Colombia y los ids de Paraguay antes de activar esos
intercambios. No copiar el mundo de ensayo sobre el instalado.

Select Team: en la instalación con el marcador fl27-acle-slot70-off se filtran
las filas sin grupo al construir la raíz de ambos lados. Se usan las etiquetas
de las selecciones y de las ligas del mundo. Granada Sub-20: slot 2860,
CONCACAF, país 117. Prueba de filas al principio y al final y selección duplicada.
Respaldo select-internal-20261212-104158. Pendiente comprobación visual tras
reiniciar FL27, así como avance de las copas y cierre de temporada en LM.

### 2026-12-12 — Activación de las tres ramas de Nissin en Fusion

- Modo Copa: 272 usa los 92 clubes; 31 suma 20 de A, 106 estatales y dos
  plazas de B sin duplicados. Se reservan 64 posiciones nativas para Brasil
  y se registran los otros 64 en la misma sesión. En LM siguen la previa
  735 y la fase final 31. El cuadro grande solo se activa en el modo 7.
- La prueba test_cupmode.py con --swiss ejecutó ASSIGN y START del EXE con
  registros de equipo simulados, incluidas las llamadas de on_teams. El
  selector nativo de rondas pasó 220 recorridos con resultados simulados
  (test_fl27_big_rounds.py), 91 y 127 cruces. No es una prueba de partida.
- LM: fl27_conmebol_regional.py recibe la ruta del juego, el fl26world.txt
  reconstruido de Nissin y una carpeta de salida. Lee las cinco secciones,
  coteja clubes, ligas y países y separa las 30 ligas de BetPlay gestionadas
  por fl26chain. Paraguay usa 1351 para su B y 960 para C; Argentina 966 y
  970/971. Las copas 501/505 y los promedios ya no reciben la B argentina.
- Sobre esa salida, fl27_brasil_series.py <juego> <carpeta> prepara ambas
  variantes de fl26world.txt y las tres tablas de competición. Es una
  migración de la instantánea Fusion anterior, no se reaplica al resultado.
  C 1346: 24 (20 anteriores + cuatro de estatales), grupo B 1352 con
  siete reservas, quadrangulares 1361/1362, final 1363. D 1551–1566,
  eliminatorias 1365. En 2028 se piden 14 + 14. Los grupos existentes de D
  determinan los domicilios; las altas sin domicilio se equilibran por cupo.
- Respaldo D:\FL27-backups\nissin-world-20261212-111305 (nueve archivos).
  SHA-256 verificados. Arranque con FL 2027 start.exe: 296 ligas, 42 altas
  tardías, sdko, cquad, cqleague y dos reglas de tamaño aceptadas. Sider
  informó que el fallback de página League Phase no se instaló (call 4).
  Pendiente observar el calendario y jugar partidos en Copa y el cierre
  2027/28 en LM. Para revertir, cerrar el juego y restaurar modules en
  SiderAddons/modules, fusion en livecpk/_FL26Fusion y pesdb en su
  common/etc/pesdb.

### 2026-12-12 — Inglaterra hasta el nivel 7, cadenas y copas de Brasil: estado y límites

Estado completo de la pirámide inglesa, los topes de cadena y las copas de Brasil: ver `docs/research/fl27-inglaterra-brasil-limites.md`.

### 2026-12-13 — Intercontinental: resultados y estadísticas desde la apertura

Sustituye la simulación del 12/12. Con UEFA el código antiguo escribía cuatro
marcadores y el bit de jugado sin pasar por la agenda. No existían eventos
de jugador que permitieran reconstruir quién marcó o asistió. Empezar una Copa
nueva: los marcadores de partidas antiguas no bastan para recuperar esa información.

Modo Copa (7), regulación 1, seis clubes. El debut ya no desplaza las fechas:

| Día | Tipo | Partido |
|---:|---|---|
| 62 | 0x2e | CAF – OFC |
| 69 | 0x33 | Derby CONMEBOL – CONCACAF y AFC – ganador de la apertura |
| 76 | 0x34 | Challenger entre los ganadores del día 69 |
| 83 | 0x35 | Ganador de Challenger – UEFA |

El Derby ocupa el primer hueco de 0x33 porque se conoce desde el inicio.
`ic_advance` espera a `ko_winner` para cada cruce dependiente. `ic_play`
crea y agenda cada partido una vez con 0x1413f54b0 y 0x141350290.
El motor resuelve los partidos de CPU y es la única fuente de eventos.
La final no se programa hasta conocer el ganador de Challenger.

Los dos constructores de Información de competición llaman a `ic_menu`.
La entrada playoff (Fase eliminatoria) usa la lista nativa con cortes 1/2/1/1;
solo se incluyen rondas creadas. Las listas goalranking y assistranking
consultan por separado 0x14157c5d0 con la clave de temporada de la regulación 1.
Cada una se habilita cuando tiene filas. La vista nativa muestra hasta 40
jugadores por lista. Se preservan premios, once ideal y reglas del menú original,
incluido su estado de bloqueo. No hay tabla de puntos en este formato.

Pruebas: `test_season_sum.py` (seis plazas, 32 caminos, repeticiones, páginas
y menú con datos simulados) y `test_cupmode.py` con --swiss (vector de fechas).
Validación en juego pendiente: elegir UEFA, avanzar, abrir las cuatro páginas
antes de jugar la final y cotejar los cuatro marcadores con ambas listas.
Después de jugar, comprobar el quinto marcador y las estadísticas acumuladas.
No sumar tandas a goles ni exigir asistencia en cada gol. En sider.log buscar
`Intercontinental calendar stage` (cinco ids), `Intercontinental results pages=4`
y `Intercontinental menu` (scorers y providers cuentan filas, no goles).

### 2026-12-13 — Grupos de 8 en Brasil y Carabao

La copa de Brasil (128) y la Carabao (92) se muestran ahora como grupos de
ocho clubes, cuatro grupos por página: 4 páginas y 3 páginas. El recurso
privado fl27cups.bin amplía el panel nativo a c_team_0..7; la variante de
pantalla 3173 lo selecciona. El orden de los grupos es el de los cruces: cada
panel contiene cuatro emparejamientos consecutivos, de modo que el cuadro no
cambia al paginar.

**Por qué no arrancaban.** El alta ancha de 128 clubes escribía el número de
plazas 128 en el campo de 7 bits de +0x30a: se truncaba a 0 y el bucle de ASSIGN
se detenía tras 48 altas. Ahora escribe 96 (WIDE_SLOTS), el club 96 dispara las
32 altas restantes y el último store deja 48 plazas marcadas. En el registro:
«wide: reg 31 ASSIGN 96/96». Si una copa no llega, el nuevo diagnóstico
«wide: reg ... not ready» indica plazas y altas.

**Fases tardías.** kcup solo fabricaba una ronda dentro de su ventana previa al
día. Si la partida avanzaba más allá, la copa quedaba vacía. En Modo Copa, una
ronda sin cruces y con su día pasado se crea en today()+1 y se registra como
«kcup -- ... late».

**Panel de fases.** fl26_swiss_cup_view/fl26_swiss_cup_pages listan la
competición elegida: resumen de rondas con jugados y una página por ronda con
los cruces y el marcador. En el overlay, tecla F; izquierda/derecha cambia de
fase; F o B vuelve. El Sub-15 conserva sus 32 grupos y sus seis categorías.

### 2026-12-13 — Sorteos paginados de Carabao, Brasil y BetPlay

La ruta anterior terminaba en el switch 36 (knockout); no había una previa para
los cruces de kcup ni para los grupos de Colombia. Para 4074/272, 24/31, 123/126
y 1967/539 se pide la familia de pantalla 5 y sus páginas de referencia. La vista
temporal usa hasta ocho paneles. L/R o LB/RB para cambiar de página. Carabao:
28 cruces y 36 exentos; Brasil: 64 cruces; BetPlay: cuatro grupos de cinco y ocho
cruces entre los 16 que ingresan después. La 735 es una entrada previa distinta.

fl27domdraw.h conserva el reparto por id, y fl26_cupmode_draw_order lo traduce
a handles de temporada solo si coincide el conjunto completo. Swiss evita las dos
mezclas de la primera ronda al recuperar el reparto; BetPlay utiliza las posiciones
del sorteo 6 en la copa independiente. Generar nombres y catálogos privados con
python tools/fl27_draw_names.py SiderAddons staging. Instalar con ambas DLL.

test_cupmode.py: render simulado, navegación circular, identidad de participantes,
exentos y rechazo de un campo distinto. test_betplay.c: 10 temporadas simuladas,
alternando el sorteo inicial y el del calendario. Validación en pantalla: comprobar
draw controls, draw plan: reg ... page y matched ... season handles, y los cruces
efectivos al confirmar. No inferir la navegación física de la prueba del renderer.
