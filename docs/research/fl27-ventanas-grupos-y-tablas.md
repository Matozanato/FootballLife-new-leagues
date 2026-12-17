# FL27 · Cómo se registran, dibujan y recorren los grupos de 4, 5, 16, 32, 36 y 48

**Actualización posterior a la medición:** `stand_handler` ya pagina por zona.
La sonda actual verifica ida y vuelta con hasta dos vectores de 96 filas: 12
páginas por zona con diez controles. Usa el índice de zona real al pintar y
restaura el índice de página al salir. Los resultados de recorte de abajo son
la referencia anterior. Son filas inyectadas, no una liga generada por el motor.
La ampliación de ASSIGN se limita a [copas grandes](fl27-cuadros-64-92-128.md).

13/12/2026 · Modo Copa, con referencias a las tablas de Liga Máster. Base de código
`bdd502fd`. Todas las direcciones son RVA respecto a `0x140000000`.
Esta revisión sustituye la interpretación de que cada caja es un grupo y de que
`screen` basta para ampliar una competición.

**Patrón:** una zona tiene una regulación y una lista ordenada de participantes.
El sorteo presenta fragmentos de esa lista; la clasificación presenta fragmentos
de las filas ordenadas por el motor. La página es un estado de navegación, no
una regulación, una ronda ni un grupo nuevo.

## 1. Evidencia y reproducción

- **E1 — ejecutable local.** `FL_2027.exe`, 461007872 bytes, SHA-256
  `ef263e8533d7bf1470c7e67b33a3ccdb5b31114bdf57ea47c3cb75b6a09642d1`.
  Identidad PE de REA `ev_c92b943d47934283f05f19f8b113b9a1d26a4dff8f97682b3ba7299b759c5d7c`.
  Direcciones y saltos comprobados aparte con Capstone 5.0.7 en las secciones PE
  del archivo de disco. Sider puede cambiar esos destinos en memoria.
- **E2 — recursos.** Se leyó `Data/dt11_x64.cpk` con `cpkread`, descompresión
  WESYS cuando procede, contenedor TXP2, películas AP2 y sus tablas de intercambio
  de bytes con `mkmpcol`. Se contaron nombres distintos en etiquetas PLACE_OBJECT
  por sprite. Un objeto declarado no garantiza visibilidad en todos los fotogramas.
  No incluye posibles sustituciones de LiveCPK, paquetes 4K o de descarga.
- **E3 — prueba reproducible.** Desde la raíz, con Zig y Python:

  ```powershell
  $env:ZIG = 'C:\tools\zig-x86_64-windows-0.16.0\zig.exe'
  python tools/fl27_probe_group_views.py --game 'D:\SP Football Life 2027 - copia (2)'
  ```

  Sin `--game` prueba solo las vistas. Compila en un temporal los cuerpos reales
  de `league_redraw`, `league_group`, `elite_view`, `acle_shape` y `stand_handler`.
  Simula la raíz, diez controles de clasificación, el consumidor de dibujo y
  una página de liga con cid 2. Desactiva `acle_boxes` para aislar la ruta de liga.
  Verifica orden, límites y restauración de vectores. No ejecuta FL27, no simula
  controles físicos, no crea competiciones ni acredita un calendario jugable.
- **E4 — registros previos de la copia.** `fl26cupmode.log` líneas 84029–84038:
  32 fichas dibujadas, dos altas de 16 para master 15. `sider.log` contiene
  `standings row guard live (@140af72b0)` y `zones -- league table screen L1/R1
  installed (0)`. Son pruebas de alta o instalación, no de acceso visual a la última fila.

## 2. Matriz medida y calendario de referencia

| N de una zona | Cajas entregadas al dibujo de liga | Última caja | `acle_shape` con una zona | Clasificación de una zona | Dos zonas: filas enviadas por zona | Una vuelta: jornadas / partidos |
|---:|---:|---:|:---:|---|---:|---:|
| 4 | 1 | 4 | sí | 4 | 4 | 3 / 6 |
| 5 | 2 | 1 | no | 5 | 5 | 5 / 10 |
| 16 | 4 | 4 | sí | 8+8 | 10 | 15 / 120 |
| 32 | 8 | 4 | sí | 8+8+8+8 | 10 | 31 / 496 |
| 36 | 9 | 4 | no | 8+8+8+8+4 | 10 | 35 / 630 |
| 48 | 12 | 4 | no | 8+8+8+8+8+8 | 10 | 47 / 1128 |

Los tamaños de tabla proceden de E3 con las filas ya construidas. El número de cajas
no mide las que quedan visibles. `acle_shape` solo valida tamaño, no todas las
condiciones de alta. Dos zonas se inyectaron como vectores de prueba, incluso si su
suma excede el límite actual del archivo de participantes. Los diez controles
incluyen dos que el módulo descuenta por el pie de pantalla. **Con dos zonas de 16
ni siquiera llegan al dibujante las posiciones 11–16 de cada una.**

La última columna es aritmética, no la agenda instalada. Liga completa a una vuelta:
`N*(N-1)/2` partidos; si N es par, N−1 fechas; si es impar, N fechas con un
descanso en cada una. Para 5, introducir un descanso solo en el generador y nunca
en la inscripción. Para dos vueltas duplicar fechas y partidos. Una fase suiza
de ocho rivales con 16 equipos produce 64 partidos, no 120. Hay que validar fechas,
capacidad de generación, avance y desempates por separado, especialmente 47 fechas.

## 3. Desde la selección hasta el alta

1. `Compe/CompeTeamSel` (`adef10`) elige al usuario. `CompeTypeCheck`
   (`12efee0`, desvío `12eff4d`) decide la familia visual. `type_cid` y
   `like_screen` en `tools/native/fl26cupmode.c` resuelven la herencia. Un cid
   visual prestado no cambia la identidad de los equipos ni de la regulación.
2. `CompeGroupings` (`b2f500`) abre el sorteo; `CompeTeamSelGroupingsChange`
   (`addff0`) cambia un equipo. Las llamadas `b2ef5f` y `b2f128` a `1542300`
   separan página de previas y grupos; confundirlas enseña cruces como grupos.
   `b302b0` inicializa el sorteo. En `26da7a0` los cid 2 y 3 solicitan cerrar
   de inmediato (`26da7b8`); `keep_league_draw` evita ese cierre en Copa.
3. `cup master ko like_master like_ko groups cid`: **groups es el número de
   grupos**, no sus plazas. El módulo construye `master + 1024*(g+1)` para g
   desde cero. Verificar que el id cabe en 16 bits, no es centinela, no colisiona
   y tiene padre y evento. `MAX_GROUPS=16` es otro límite; el preparador especial
   utiliza arreglos locales de ocho y admite solo una o dos zonas para `screen`.
4. En `ASSIGN` (`126be60`), `on_assign` lee el campo del padre y las filas de
   selección. Cada fila de setup mide `0xc4`: cabecera de 4 bytes y hasta 48
   handles de 4 bytes. `prepare_group_rows` se invoca por cid 8, 35, 36 o 3161;
   declarar `screen` no añade automáticamente otro cid a esa rama.
5. En `START` (`126f000`), `on_start` comprueba las regulaciones hijas y sus
   plazas. La ruta de recuperación acepta grupos dibujados del mismo tamaño;
   si falla, reparte por división entera y limita el total a 48. No sirve para
   tamaños mixtos. La AFC 15/8 activa explícitamente 1039 y 2063 y desactiva
   las hijas antiguas. La ruta de Liga Máster no pasa por este alta de Copa.
6. **Tope verificado en E1.** El alta individual `14c9a10` enmascara `+0x308`
   con `0x7f0000`, compara con `0x300000` y sale si ya hay 48. Escribe en
   `+0x170 + 4*índice`. El contador son siete bits de `+0x30a`, no seis.
   `14fd600` inicializa 48 entradas de 16 bytes desde `+0x10` en otra estructura.
   No confundirlas con las filas visuales de 40 bytes. No se deduce que quepan
   127 participantes porque el contador tenga siete bits.
7. `g_nat` y `g_held` tienen **48 plazas por copa**, aunque `g_grp` reserve
   48 por grupo y la previa especial reserve 64. `nations` deja de leer al llegar
   a 48. Por tanto, 2×32, 2×36 y 2×48 necesitan otra fuente de alta por zona o
   ampliar el campo agregado. No basta cambiar `ACLE_MAX`. El mecanismo de copas
   grandes eliminatorias no resuelve por sí mismo el alta de zonas.

## 4. Sorteo: cómo se pinta una fila

`common/menu/general/groupLeagueTable.bin` (SHA-256 prefijo `59972b6eb8f4`):
sprite 22 contiene `p_team_0…15`; sprite 17, `c_team_0…3`. La película incluye
`groupName`, `teamName`, `teamEmblem`, `iconUserHighlight`, `emptyGroup_0/1`.
Hay etiquetas `numGroups_2` a `_8`, `_12`, `_2_6` y `_2_16`; no se encontró
`numGroups_5` como diseño de cinco **equipos**: el número identifica cajas.
La etiqueta `_2_16` tampoco demuestra dos listas de dieciséis equipos.

El constructor lee `screen+0xc4` en `ca521f`. La tabla de índices en `ca569c`
y los destinos en `ca5680` dan estas ramas del ejecutable, antes de los cambios de la DLL:

| cid en el selector | RVA | `+0xe0` | `+0xe4` | etiqueta |
|---|---|---:|---:|---|
| 2 | ca5342 | 1 | 36 | numGroups_8 |
| 3 | ca5380 | 1 | 36 | numGroups_12 |
| 5, 48 | ca53fc | 8 | 32 | numGroups_8 |
| 8 | ca53be | 8 | 32 | numGroups_8 |
| 6, 91 | ca543a | 16 | 64 | numGroups_2_16 |
| 37 | ca524c | N>>2 | 4*(N>>2) | numGroups_ + sufijo |
| resto | ca547c | N>>2 | N | numGroups_ + sufijo |

N en las ramas variables viene del byte `block+0x1787ab0`. `ca55d1` oculta
cajas desde `+0xe0`. En `26da5c0` otro método devuelve 36 para cid 2/3 y 4 para
los demás. Son tres decisiones separadas: diseño, cajas visibles y longitud
lógica. El parche `put_group_boxes` en `ca5256` está en la rama 37; no demuestra
por sí solo cobertura de 35/36. Comprobar el cid efectivo antes de reutilizarlo.

- `+0x90`: vector de `view_t` (32 bytes: id u16 y, desde +8, inicio/fin/capacidad
  de handles u32). `+0xa8`: vector de `page_t` (24 bytes, tres punteros a ids u16).
  `+0xe8`: página. `b31330` recorre los ids de la página, busca su vista y pide
  el control (`b31543`); `b315e7` llama a `b31150` para una fila con club.
  `b311a4` resuelve la ficha en `14bca80`. Nombre en `+4`, marca de usuario en `+0x41d`.
- `league_redraw` sustituye los vectores solo durante la llamada y los restaura.
  El primer id es real; los demás son temporales. `title_boxes` busca `p_team_k`
  y `groupName`. Para una zona se parte por `ceil(N/4)` y la última vista termina
  en el fin real. El caso 5 forma **4+1**, sin registrar tres equipos ficticios.
- `league_focus_group`, `league_focus_row` y `league_set_focus` traducen caja/fila
  a grupo/posición y viceversa. Para una zona: `posición=4*caja+fila`. La ruta
  AFC de edición requiere cid 8 y dos vistas exactas de 16. `league_layout`
  pide el diseño 3; `league_hide_from` conserva nueve cajas para 2/3/174.
  Con 48, las vistas 10–12 se pueden construir y seguir ocultas.

## 5. Clasificación y ventanas relacionadas

| Recurso en `common/menu/` | SHA-256 prefijo | Hallazgo AP2 |
|---|---|---|
| general/rankingGroupLeaguePes.bin | 8e190365fcdc | sprite 15, `choice_0…9` |
| licence/rankingGroupLeagueAcl.bin | 1994b9250bdd | sprite 26, `choice_0…3`; variante licenciada, no se ha confirmado su uso en la Elite modificada |
| general/rankingTeam.bin | 509058269e00 | sprite 17, `choice_0…15` |
| general/rankingTeamAll.bin | 1f789eb52cc4 | sprite 15, `choice_0…15`, nombre de grupo |
| general/rankingPlayerGoals.bin | ae490e260fee | sprite 16, `choice_0…15`; ranking individual |
| general/tournament.bin | d55e1a36cf70 | películas `tournamentBoth` y `tournamentSingle`, ambas sprite 33, `c_team_0…31` |

**Información de competición → Grupos.** Los constructores `151f5f0` y `1520040`
y la selección `e3d310` son distintos del sorteo. La entrada `standings` lleva a
la tabla. `af6130` prepara controles. `af6ac0` y `af6b40` cambian `+0x90` según
`+0x94`, llaman a `af6c60` y saltan a `af72b0`. Aquí `+0x90` es un índice, no
el vector del sorteo. `+0xa0/+0xa8` delimitan vectores de 24 bytes con filas de
40. `af53e0` compone el título, `e3dc90` resuelve la raíz y `e5a790` un hijo.

`stand_handler` en `tools/native/fl26swiss.c` calcula `vis=controles−2` cuando
hay más de dos. Solo si `ngroups==1` crea páginas temporales (hasta ocho), cambia
el número de páginas y restaura los punteros. Con varias zonas limita el final
de cada vector al número de controles, sin crear páginas internas. Esta es la
causa reproducida del recorte. No debe aplicarse el supuesto de ocho filas a la
variante ACL sin medir el árbol activo.

**Tabla de liga.** `aeda10`, vtable `26844b8`, regulación en `+0xa8`.
`ltab_page` cambia la regulación de `zn_set`, reinicia las filas y los indicadores
y vuelve a preparar la pantalla. `e40fa0` habilita botones 6/7, `e3c810` despacha
L1/R1. La fila se rellena en `aee0c0`; `1579b90` da una tabla con registros de
20 bytes. El byte `+0x0f` cuenta partidos jugados. `mkmpcol.py` añade las celdas
de PJ y franja; `fl26swiss` escribe números y colores. Dieciséis controles
reutilizables no limitan la liga a dieciséis inscritos.

**Otras ventanas.** `goalranking` y `assistranking` consultan `157c5d0` por
regulación y clave de temporada: hasta 40 jugadores por lista. `CompeKnockout`
(`b33250`, edición `ade000`) usa otro árbol. Las dos películas de `tournament.bin`
declaran `numTeams_2…16`, 18, 20, 24, 28, 30 y 32. No prueban una plantilla
de grupo ni el límite de clubes de toda la copa. Ver [cuadros](fl27-cuadros-64-92-128.md).

## 6. Diseño derivado para una plantilla reutilizable (pendiente de implementar)

1. Resolver la competición activa por master y cid real. Evitar que `acle_config`
   elija la primera compatible. Guardar por edición y zona el id, participantes
   efectivos tras insertar al usuario y sorteo confirmado. Un redibujo no sortea.
2. Validar 4–48 por zona, capacidad total y plazas disponibles. Eliminar la
   dependencia de `per % 4`, `per <= 32`, `count / 4` y las búsquedas fijas
   de 32 de `acle_draw_record`. No aplicar siembras AFC por coincidencia de tamaño.
3. Crear por zona descriptores `(reg, inicio, longitud)` con paso 4 y longitud
   `min(4,N−inicio)`. Cada zona empieza en caja nueva. Usar la plantilla de 12
   como candidata para 48, ajustando también `+0xe4`, conteo, ocultación y foco.
   Si faltan controles, cambiar de página. No seleccionar huecos vacíos.
4. En clasificación crear un índice plano de páginas `(reg, inicio, fin)` por
   zona con capacidad medida. Ejemplo 2×16: Oeste 1–8, Oeste 9–16, Este 1–8,
   Este 9–16. Para 2×48 se requieren 12 páginas de ocho, más que `fake[8]`.
   Conservar el puesto original y mostrar zona e intervalo. Cambiar página no
   puede cambiar los equipos inscritos ni el orden deportivo.
5. Para columnas simultáneas de 16 validar primero los controles reales. Si se
   requieren dos listas con desplazamiento independiente, hacen falta dos focos
   y dos desplazamientos; cambiar solo el texto de las cajas no los crea.
6. Aceptación en Copa nueva por cada N y por dos zonas: usuario en última plaza,
   mover y regresar, confirmar igualdad entre previa y alta, guardar/cargar,
   recorrer todos los puestos en ambos sentidos, comprobar la primera y última
   jornada y contar partidos. Para LM comprobar otra temporada. Ninguna de estas
   pruebas visuales se deduce de la sonda offline.

## Sorteo nativo AFC Elite en Copa (cid 8)

`python tools/fl27_cup_draw.py <juego> <salida>` reconstruye exclusivamente
`groupLeagueTable.bin` desde dt11. Instalar el resultado en modules/fl27acle,
escribir `draw` en mode.txt allí y cargar fl27acle.lua después de fl26cupmode.lua.
La DLL de Copa debe exportar fl26_cupmode_acle_layout. Sider no ofrece next
en el entorno de módulos. El cargador registra solo livecpk_get_filepath.

Los dos paneles Oeste y Este muestran 16 clubes cada uno (dos columnas de
ocho, orden vertical). Se fijan los tamaños del escudo, texto y marcador
en los fotogramas de la fila para que una transición no duplique la altura.
La posición del botón queda debajo de ambas zonas. La prueba relee el AP2,
comprueba profundidad, fotogramas y las 32 posiciones. test_cupmode comprueba
el foco de ida y vuelta sobre páginas originales 8×4 y 2×16 con widgets simulados.
Si falta c_team_15 se conserva la ruta de cuatro por caja.

Verificar en el juego: `ACLE layouts armed: draw`, `ACLE layout ...: 16`,
`ACLE: 2 boxes for 32 clubs` y `native rows rendered=32/32`. Revisar el
marcador, selección 8→9 y 16, sustitución, regreso y entrada en otra copa.
La sonda fl27_probe_group_views mide el camino original sin el AP2 privado.

## Tablas largas en Información: AFC 16+16 con desplazamiento (13/12, 17:13)

La tabla con desplazamiento (`UEFA10`, 0xaf4e20) estaba apagada en FL27 porque el
inicializador de la vtable (`2684408` +0xd8) ya no es `aeda10` sino el del parche
(`7ff82c46a150`). `u10_install` acepta ahora el puntero real de la vtable en lugar
de compararlo con el RVA fijo; `u10_native_init` es ese puntero.

AFC comparte el controlador: con comp 8 y las tablas 1039/2063 de 16 filas,
`acle_ci_zones` inserta dos entradas tras `standings` («Fase de grupos - Zona Oeste»
y «... Este», textos `0x3a2ffea/eb`), guarda 1039/2063 en `g_ci_reg` y
`u10_factory` construye la tabla con la vtable de 16 filas y cabecera «Zona Oeste/Este».
El desplazamiento vertical es el nativo de la tabla; desaparecen las páginas de 8.

Verificado offline: test_cupmode, test_fl27_acle_loader, test_season_sum y arranque
con `UEFA10 install=0 selection-offset=5194e75c` y `scrolling standings available=1`.
Respaldo D:/FL27-backups/standings-1797200006229. Pendiente de prueba visual en Copa y LM.

El sorteo de Conference (36 en un grupo) usa el camino nativo de 9 cajas de cuatro
(4-4-1); un solo panel de 36 filas no cabe en el área de dibujo. Si la pantalla
sigue sin dibujar, hay que localizar sus llamadas de dibujo, no el recurso.

## Vista de un solo grupo con 36 (13/12, 18:00)

`conference36.bin` (fl27acle) amplía la fila de grupo a `c_team_0..35`; con ese
recurso y `league_panel` la pantalla de sorteo se dibuja como **un solo grupo** de
36, sin cortar en nueve cajas de cuatro. Aplica a cid 2 (Champions), 3 (Europa) y
174 (Conference) en Modo Copa; AFC (cid 8) sigue por `acle_boxes`. El cargador
devuelve `conference36.bin` cuando la export devuelve 36 y la DLL cae en la vista
de nueve cajas si el recurso no está. El tercer puesto del Intercontinental se borra
en cada parada (`ic_clear_third`), no solo al inicializar la copa.
