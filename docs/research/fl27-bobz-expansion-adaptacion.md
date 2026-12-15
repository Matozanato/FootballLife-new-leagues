# BobZ Expansion (rama engine): revisión y adaptación a nuestro mundo FL27

Revisado el 15/12/2026 sobre `BobZ96/BobZ-Expansion`, rama `engine`,
commit `053ad8b` (2026-12-15). Documento de análisis y hoja de ruta; no se ha
instalado nada de BobZ en el juego.

## 1. Qué es y qué no está en el repositorio

BobZ Expansion es un **MegaPack CONMEBOL** de Football Life 2027 construido
sobre FL Mod Studio. Su reparto publicado:

- 478 competiciones y 2.593 clubes de BobZ en 10 países (Argentina, Bolivia,
  Brasil, Chile, Colombia, Ecuador, Paraguay, Perú, Uruguay y Venezuela).
- Mundo completo de 7.494 clubes: los otros 4.901 vienen del GigaPack de
  Matozanato.
- 27 sistemas estatales brasileños.
- Capa de motor propia (`fl26brasil`, segunda instancia del host) con reglas
  de país, copas, clasificación continental, calendario, persistencia y
  módulos de carrera.

**Importante:** el GitHub es solo código y documentación para desarrolladores.
No incluye la base de datos del MegaPack (está en Discord), ni las tablas
`Competition*.bin`, `Team.bin`, `fl26world.txt` reales. La edición pública
sustituye datos privados por ejemplos sintéticos y desactiva la instalación del
host y de `fl26join`.

## 2. Compatibilidad: no es un reemplazo directo

- **Ejecutable distinto:** BobZ fija `FL_2027.exe` SHA-256
  `B95B7543...`. El nuestro instalado es `EF263E85...`. Sus scripts
  `host/native_build.py`, `join/build.py` y la instalación del host están
  atados a su ejecutable y a un `fl26swiss.dll` de hash
  `0171d2df...`.
- **Base de motor distinta:** su host es una segunda instancia de Swiss de la
  línea 0.4.1b; nuestro `fl26swiss.c` es una versión posterior con ampliaciones
  propias (FL27, límites, sline/jline/xline, copas, países, kcup 256, etc.).
  Cargar las dos capas a la vez duplicaría callbacks (generación, fechas, día).
- **Tamaño y claves distintas:** nuestro mundo instalado tiene 4.877 ligas,
  6.063 competiciones, 6.841 regulaciones, 55.967 entradas y 48.193 equipos;
  2048 competiciones ya pasan del cid 4095. No se puede copiar el mundo de
  BobZ ni sus claves de regulación/cid: hay que **mapear reglas a nuestras
  competiciones**.
- **Capacidad ya superada:** BobZ propone perfiles de 16.000 equipos, 2.000
  regulaciones, 300.017 jugadores, calendario 4140 y perfil de crecimiento
  262144. Nuestros caps instalados ya van por 64.000 equipos/entrenadores,
  10.400 regulaciones, 600.000 partidos, 32.000 fixtures, 8.204 partidos/día,
  cabecera 8.192 y tablas 10.400. No sustituir nuestros caps por los suyos.
- **Licencia:** FL Mod Studio License (gratis, conservar “Powered by
  FL ModStudio”, avisar cambios) + partes MIT. Se puede reutilizar código con
  atribución y sin vender; mantener NOTICE y créditos.

Conclusión: adaptar **reglas, formatos y piezas de código seleccionadas**, no
instalar el paquete de BobZ.

## 3. Qué tenemos ya en nuestro mundo (país a país)

Datos de `SiderAddons/modules/fl26world.txt` instalado (solo líneas
`league`; las copas salen de `fl26cupfolders.txt`/`fl26cupmode.txt`):

| País | Ligas nuestras | Clubes | Copas nuestras | Base de motor nuestra |
|---|---:|---:|---:|---|
| Argentina | 115 | 631 | 52 | sline/tcup Argentina, copas, Federal, TRFA parcial |
| Bolivia | 39 | 303 | 10 | Simón Bolívar, promoción; falta contraste con motor BobZ |
| Brasil | 87 | 735 | 42 | 27 estados + A2/A3/A4, Série C/D, Copa do Brasil 128, copas regionales |
| Chile | 16 | 156 | 11 | Segunda/Tercera/ANFA, Copa Chile, liguilla |
| Colombia | 65 | 566 | 19 | BetPlay, Torneo BetPlay, Copa Colombia, Superliga |
| Ecuador | 57 | 438 | 7 | splits, Copa Ecuador, Tradición Copera |
| Paraguay | 53 | 443 | 9 | Intermedia/B/C, parnext, paridad Interligas |
| Perú | 52 | 644 | 47 | Liga 1/2/3, Copa Perú, bonus/acumulada, playoffs |
| Uruguay | 67 | 837 | 24 | Primera/Segunda/C/D, OFI, Copa AUF, definiciones |
| Venezuela | 18 | 100 | 12 | FUTVE, FUTVE 2/3, cuadrangulares, finales |

Además hay 363 líneas `ccup`, 237 `tgroup`, 228 `tcup`, 677 `sline` y
30 `jline`: nuestro motor ya cubre buena parte de lo que BobZ enseña, pero con
otra implementación. Primero hay que **auditar qué está igual, qué falta y qué
tiene reglas distintas**, no reescribir por reflejo.

## 4. Qué aporta BobZ que merece la pena revisar

### 4.1 Reglas de país (host/src)

- **Brasil:** 27 formatos estatales exactos (tablas, cruces, finales y
  subfases), 36 entradas de divisiones inferiores, selector estatal →
  Série D de 96 (2 descendidos de C + 64 plazas estatales 2–4 por federación
  + 30 reservas nacionales), Copa do Brasil 128 en 9 fases escalonadas con
  clasificación (20 de Serie A + 6 rutas de títulos + 102 plazas estatales +
  ranking de reemplazo), copas regionales (Verde, Rio, Mineiro, Nordeste,
  Forró/Frevo…) con exclusiones por club ya clasificado.
- **Argentina:** Primera 30 clubes con zonas, tabla anual y promedio de
  temporadas separados; Primera Nacional dos zonas de 18, final de líderes y
  Reducido; descensos metropolitanos/federales; TRFA/Federal A; Copa Argentina
  y súper copas con rutas alternas.
- **Bolivia:** elite de 16 a 30 fechas/240 partidos; copa con 4 grupos de 4 a
  doble vuelta (48) + 16 cruces intergrupales = 64 antes de llaves; 14
  partidos de eliminación (ida/vuelta) = 78; movimiento Simón Bolívar;
  desempates por tarjetas si hay datos.
- **Chile:** ascenso por ganador de liguilla por encima del subcampeón
  nominal; ventana de años; Copa Chile con siembra geográfica; inscripciones
  ANFA y Segunda 2026; adaptador de cadena de ascenso.
- **Colombia:** 20 clubes, 190 partidos por semestre; primer semestre con
  cuartos/semifinal/final a doble partido (14); segundo con dos grupos de 4 y
  final; reclasificación de 20; ascenso; cierre de Copa BetPlay; campeón
  repetido sin duplicar plaza continental.
- **Ecuador:** 16 clubes/240 partidos; split 6 título + 4 continental + 6
  descenso; segunda de 12 que se parte en dos grupos de 6 tras 132 partidos;
  doble vuelta en los 5 grupos suma 132; puntos arrastrados una sola vez;
  sanciones antes de sembrar; ascenso con afiliados no elegibles.
- **Paraguay:** Intermedia de 16 + rama interior de 14; 3 descensos clasificados
  por destino (1 interior → 2 metro + 1 interior; 2 → 1 metro + 2 interior; 3 →
  top 3 interior; 0 → ruta especial); fallback si no hay interior suficiente;
  frontera B/C con 4 IDs; Interligas y repechaje con paridad.
- **Perú:** Liga 1 con tabla anual + ganadores de semestre; dos ganadores
  distintos → 4º vs 1º y 3º vs 2º; uno solo → finalista directo; mismo
  ganador en ambos → debe liderar la anual; cierre con orden de 18; Copa Perú
  independiente; bonus de Liga 2/3.
- **Uruguay:** cierre anual/intermedio con buffer de 20 IDs para el año
  siguiente (campeón, subcampeón, finalistas Inicial/Intermedio y 16 puestos
  anuales), identidades repetidas permitidas; fallback de copa; Copa AUF y OFI.
- **Venezuela:** 14 clubes, 13 fechas, 91 partidos por semestre; registros
  separados de los grupos Apertura/Clausura; resolver la final de cada semestre
  antes de la decisión global; guardar ganador por semestre/año; campeón
  repetido.

### 4.2 Continental y mundial

- **Libertadores 47 / Sudamericana 44** en la apertura: no meter todos en
  grupos; preservar ganadores de previas y perdedores de fase 3; reservar
  campeones defensores antes del acceso doméstico; una sola lista de usados;
  puesto 0 = campeón de copa con fallback alternativo; rutas por ranking que
  saltan clubes ya usados; override de primera temporada que caduca; 32
  clasificados distintos por grupo.
- **Mundial de Clubes de 32 a 4 años** e **Intercontinental de 6 campeones**
  (modelo SQLite offline en `countries/clubes.py`): 12 UEFA, 6 CONMEBOL, 4
  AFC, 4 CAF, 4 CONCACAF, 1 OFC, 1 anfitrión; ranking de 4 años y repetición
  de campeones; Intercontinental alterna AFC/CAF y hace 5 resultados.
- Nuestro mundo ya tiene Libertadores/Sudamericana con 363 `ccup` y un
  Mundial de Clubes; hay que **comparar la lógica de acceso** con estas
  reglas, no sustituir el calendario a ciegas.

### 4.3 Motor y módulos

- Capacidad/growthprof/entrysort/career records/fichas_criacao/fixture grid y
  cup sidecar de persistencia.
- `fl26match`: allocator para IDs que colisionan (alias 65536).
- `fl27anotela`: año mostrado en pantalla sin tocar fechas guardadas.
- `fl26bodykit`: partes del cuerpo por carpetas.
- `fl26regen`: flags de regeneración separados de datos del jugador.
- `fl26clubs/confgroups`: selección de divisiones y etiquetas largas/grupos
  vacíos.
- `fl26chain`: reconciliación de tablas split y movimiento Chile.
- Swiss: corrección de 51 orientaciones local/visitante para mantener ventaja
  en la fase de liga de 36; grid de 512 planes.
- Persistencia de copa por edición (fingerprint y sidecar) para evitar
  redibujar o perder una edición al recargar.

## 5. Plan de adaptación por fases

### Fase 0 — Preparación (antes de tocar datos)

1. Respaldo del mundo instalado (`fl26world.txt`, `modules`, pesdb y
   `fl26caps.lua`) en `D:\FL27-backups\bobz-adapt-<fecha>`.
2. Congelar el hash de `FL_2027.exe` y de cada DLL instalada; registrar
   versiones. No copiar DLLs de BobZ.
3. Auditoría de tablas con un script propio equivalente a
   `capacity/audit.py`: 10 tablas, claves únicas, referencias, posiciones de
   entrada; guardar JSON de inventario.
4. Crear una tabla de mapeo `BobZ regulation/cid -> nuestra regulation/cid`
   por país. BobZ no publica su base; las claves de sus headers son de su mundo
   privado y no deben asumirse.
5. Elegir una regla piloto pequeña y escribir primero su prueba offline con
   IDs ficticios, igual que hacen `countries/qualify.c` y `routes_test.c`.
6. Mantener cada cambio en commit local, con prueba y respaldo; nada de push
   sin petición.

### Fase 1 — Auditoría país a país (sin cambios en juego)

Para cada país, comparar nuestra implementación actual (`sline`, `tcup`,
`ccup`, `fl26swiss.c`, `fl26join.c`, `fl26chain.c`) contra la regla BobZ y
clasificar cada punto en: **ya está**, **falta**, **difiere**, **no aplica a
nuestro mundo**. Salida esperada: una ficha por país con reglamentos, clubes,
fechas, criterios de desempate, rutas de ascenso/descenso y pruebas.

### Fase 2 — Países por orden recomendado

Orden propuesto (de menor a mayor riesgo de romper lo existente, dejando
Brasil como bloque grande al final o en paralelo según prioridad):

1. **Colombia** — ya muy cubierta (BetPlay/Copa Colombia/Superliga). Cerrar
   semestres, reclasificación, cupón continental sin duplicados y ascenso.
2. **Venezuela** — ya tiene FUTVE/FUTVE 2/3 y finales. Cerrar registros
   separados de semestre, guardado por semestre/año y campeón repetido.
3. **Perú** — ya tiene Liga 1/2/3, Copa Perú y bonus. Cerrar guardas de
   `pe1_plano`, orden de 18, Copa Perú y bonus de ascenso.
4. **Uruguay** — ya tiene definiciones/Copa AUF/OFI. Cerrar buffer de 20 IDs,
   identidades repetidas y fallback de copa.
5. **Ecuador** — cerrar splits 6/4/6, arrastre único de puntos, sanciones y
   ascenso con afiliados no elegibles.
6. **Paraguay** — cerrar ruteo geográfico de descensos, frontera B/C,
   fallback y paridad Interligas.
7. **Chile** — cerrar liguilla vs subcampeón, cadena de ascenso, Copa Chile
   geográfica e inscripciones ANFA.
8. **Argentina** — bloques: zonas/anual/promedio, Reducido, rutas
   metropolitanas/federales, Federal A/TRFA y copas.
9. **Bolivia** — copa de 4 grupos + cruces + 14 partidos de KO, promoción y
   desempates.
10. **Brasil** — subfases: formatos de 27 estados y divisiones inferiores →
    selector estatal a Série D 96 → Copa do Brasil 128 en 9 fases y
    clasificación → copas regionales y exclusiones → acceso continental.
    Es el mayor esfuerzo y el que más reutiliza piezas del host BobZ.

Cada país se termina con pruebas de aceptación antes de pasar al siguiente:
partidos/equipos exactos, fechas, ascensos/descensos, guardar antes de la
final, recargar, avanzar dos temporadas y repetir en Leyenda.

### Fase 3 — Bloques comunes

- **Acceso continental:** revisar campeones defensores, campeón de copa con
  fallback, lista única de usados y 32 distintos por grupo; probar rutas
  alternas y Override de primera temporada.
- **Copa/calendario:** evaluar sidecar de copa y reconciliación de conflictos
  de calendario de BobZ; no reemplazar nuestro scheduler sin prueba.
- **Capacidad/carrera:** solo portar lo que nuestra auditoría demuestre
  necesario (posible perfil de crecimiento, fichas compartidas modo 9, match
  twins); nuestros caps ya son mayores.
- **Módulos opcionales:** año mostrado, bodykit y regen solo si el usuario los
  quiere; no son necesarios para adaptar el mundo deportivo.

## 6. Fichas país a país (resumen operativo)

### Brasil
- **BobZ:** 27 estatales con formato propio y 36 divisiones inferiores;
  Série D 96 desde 27 federaciones (2+64+30); Série C/D con formato por
  temporada; Copa do Brasil 128 en 9 fases; copas regionales con exclusiones.
- **Nuestro:** 87 ligas (27 estatales + A2/A3/A4 + C/D), 42 copas, Série
  C/D y Copa do Brasil 128 ya existentes; motor `brasil_engine.h` y kcup.
- **Acciones:** mapear cada estado a su formato BobZ; implementar selector
  estatal 96 (snapshot final, cuotas 2–4, excluidos, reservas) y su prueba;
  implementar Copa do Brasil de 9 fases con clasificación estatal y ranking de
  reemplazo; añadir exclusiones de copas regionales y acceso continental.
- **Riesgo:** alto por volumen de reglas y porque nuestro kcup actual usa un
  cuadro directo de 8 rondas, no las 9 fases escalonadas de BobZ.

### Argentina
- **BobZ:** Primera 30 con zonas, anual + promedio; Nacional 2 zonas de 18,
  final de líderes + Reducido; descensos metro/federal; TRFA, Federal A,
  Copa Argentina y supercopas.
- **Nuestro:** 115 ligas, 52 copas; ya hay tcup de copas argentinas, Reducido,
  Federal y comentarios de reglas de promedio.
- **Acciones:** contrastar formato de Primera/Nacional, doble criterio de
  descenso y desempate, rutas metro/federal y TRFA/Federal A; pruebas de
  inversión del Reducido y clasificación de copas.

### Bolivia
- **BobZ:** elite 16/30 fechas/240; Copa con 4 grupos de 4 (48) + 16 cruces
  =64 + 14 KO =78; Copa Pacena tras ascenso; movimiento Simón Bolívar;
  desempates por tarjetas.
- **Nuestro:** 39 ligas, 10 copas (Simón Bolívar zonas/cuadrangulares/grupos,
  promoción, Copa Bolivia), sin verificar el formato de 78 partidos.
- **Acciones:** implementar/verificar cruces intergrupales, calendario de 78,
  movimiento de ascenso y regla de tarjetas.

### Chile
- **BobZ:** liguilla decide ascenso por encima del subcampeón; orden de 16 y
  ventana de años; Copa Chile geográfica; inscripciones ANFA/Segunda 2026;
  adaptador de cadena.
- **Nuestro:** 16 ligas, 11 copas; Segunda/Tercera/ANFA, Copa Chile grupos,
  liguilla y promoción ya existen.
- **Acciones:** portar/ajustar adaptador de ascenso y regla del ganador de
  liguilla, siembra geográfica Copa Chile e inscripciones.

### Colombia
- **BobZ:** dos semestres 190 partidos, finales 14, cuadrangulares, reclasificación
  20, Copa BetPlay, ascenso y anti-duplicado continental.
- **Nuestro:** 65 ligas, 19 copas; BetPlay, Torneo BetPlay, Copa Colombia y
  Superliga ya con lógica propia y pruebas.
- **Acciones:** auditar diferencias de fases/desempates y cerrar ascenso y
  duplicado continental; es el candidato más rápido para validar el método.

### Ecuador
- **BobZ:** splits 6/4/6, segunda 12→2×6, 132 partidos de grupos, arrastre
  único, sanciones, ascenso con afiliados.
- **Nuestro:** 57 ligas, 7 copas; hay splits, Copa Ecuador y Tradición Copera.
- **Acciones:** cerrar hexagonales/cuadrangulares, puntos arrastrados, sanciones
  y ascenso; pruebas de afiliado no elegible.

### Paraguay
- **BobZ:** Intermedia 16 + interior 14, descensos por destino (1/2/3/0),
  fallback, B/C de 4 IDs, Interligas par/impar.
- **Nuestro:** 53 ligas, 9 copas; parnext, paridad Interligas, Pre Copas y
  Copa Paraguay.
- **Acciones:** portar ruta geográfica de descenso/ascenso y fallback, revisar
  B/C e Interligas.

### Perú
- **BobZ:** anual + campeones de semestre, guardas de `pe1_plano`, orden de
  18, Copa Perú, bonus Liga 2/3.
- **Nuestro:** 52 ligas, 47 copas; Liga 1/2/3, Copa Perú, bonus y acumulada
  ya implementados en fl26swiss.
- **Acciones:** comparar guardas/condicionales y cerrar cualquier diferencia;
  pruebas de campeón repetido fuera del liderato anual.

### Uruguay
- **BobZ:** buffer 20 IDs, campeón/subcampeón/finalistas/puestos anuales,
  identidades repetidas, fallback copa, Copa AUF/OFI.
- **Nuestro:** 67 ligas, 24 copas; definiciones, Copa AUF, OFI y MPDRAW.
- **Acciones:** validar orden y tamaño 20 del cierre, repetición y fallback,
  cadena de ascenso.

### Venezuela
- **BobZ:** 14 clubes, 91 partidos/semestre, registros separados de grupos,
  finales por semestre, decisión global y campeón repetido.
- **Nuestro:** 18 ligas, 12 copas; FUTVE, FUTVE2/3, cuadrangulares y finales.
- **Acciones:** cerrar persistencia por semestre/año, recarga y anti-duplicado.

## 7. Criterios de aceptación y riesgos

- No instalar ninguna DLL de BobZ; todo se integra en nuestros módulos con
  nuestros caps y nuestro exe.
- Cada regla nueva necesita prueba offline con IDs ficticios antes de tocar
  el mundo instalado.
- Siempre respaldo antes de modificar tablas o `fl26world.txt`; commit local
  por cambio.
- Pruebas mínimas por país: altas y fechas, número exacto de partidos,
  ascensos/descensos, desempates, copa, guardar/cargar antes de final,
  rollover y segunda temporada; repetir en Become a Legend.
- Riesgos principales: reglas de BobZ atadas a claves privadas; solapamiento
  con nuestras implementaciones; límites de tabla/calendario; guardado de
  copas/ediciones; licencia y atribución.

## 8. Primer paso recomendado

Empezar por la **Fase 0 + auditoría de Colombia o Brasil**. Colombia permite
validar el flujo completo con poco riesgo porque nuestro motor ya tiene
BetPlay; Brasil es el bloque que más valor añade y donde BobZ tiene más código
reutilizable (estados, Série D 96 y Copa do Brasil 128). Antes de definir
claves hace falta la tabla de mapeo de nuestro mundo y decidir si se porta la
lógica BobZ a nuestras directivas `sline/jline/xline` o se añaden funciones
nativas nuevas a nuestro `fl26swiss.c`/`fl26join.c`.

## 9. Actualización: PR 190 y auditoría hecha país a país

Revisado sobre el PR `Matozanato/FootballLife-new-leagues#190` (cabeza `beb912c`) y la rama
`engine` en `451ea73`. Solo lectura: no se instaló ni ejecutó nada de BobZ.

### 9.1 Qué trae de nuevo respecto a `053ad8b`

El PR copia en `experimental/bobz/` el mismo código que la rama `engine`. **`host/` y
`countries/` no cambiaron**: no hay reglas, países ni clubes nuevos. Lo añadido (71 archivos):

| Pieza nueva | Nos sirve |
|---|---|
| `studio050/`: ocho parches para Studio 0.5.0 | Solo ideas sueltas; nuestros cids y caps ya son mayores |
| `chain.patch`: el primer club de la tabla final está en `0x14`, no en `0x10` | **Sí: fallo real nuestro** (9.2) |
| `chain.patch`: no mover dos veces un par que ya movió `fl26join` | **Sí** (9.3) |
| `fl26swiss.patch`: conservar el sorteo al recargar la partida | A revisar; depende de su DLL |
| `pk32/`: portero repetido con jugadores por encima de 65.535 | Candidato: nuestro `pl_key` usa la misma búsqueda solo por id; caso no reproducido |
| `loading/`, `performance/` | No: `fl26compcache` ya tiene esas cinco opciones; `fl26perf` exige su exe |
| `career/roster`, `calendar/REPLAY.md`, audio de menús | Opcional; REPLAY sirve como guion de prueba |

Sus ids de club no existen en nuestro `Team.bin` (0 de 1.156): se usan sus reglas, no sus listas.
`AGENTS.md` de BobZ pide no portar a Gogosz Patch, Transferpatch ni TheBest; no nos afecta.
Se mantiene la atribución de la licencia.

### 9.2 Fallo confirmado en `fl26chain`

`fetch_table` (`tools/native/fl26chain.c:452`) lee los clubes en `tabla + 0x10`. En nuestro
`FL_2027.exe`, el rellenador `0x14135e3a0` parte de `0x14158e080`, que devuelve `tabla + 4`,
y suma `0x10`: el primer club está en `0x14`. Solo afecta a la lectura de respaldo, cuando el
juego no da la clasificación final; entonces ascensos y descensos salen de datos equivocados.

**Corregido e instalado el 15-12-2026.** Prueba: `tools/test_chain_splittable.py` (falla con `0x10`,
pasa con `0x14`). Respaldo en el juego: `modules/fl26chain.dll.old-20261215-070708`. Falta verlo en un
fin de temporada. `tools/native/fl26chain.dll` del repositorio es una versión anterior: compilar
desde el código con zig 0.16.

### 9.3 Pirámides duplicadas en nuestro mundo

Hay dos juegos de ligas con los mismos clubes reales bajo ids distintos. La columna «buena» es la
que usan las copas y los promedios; la otra tiene sus propios `gset`.

| País | Buena | Duplicada | Coinciden |
|---|---|---|---|
| Paraguay | 427, 342, 1351 | 1349, 1350, 880 (y 1605 colgando de 1350) | 11/11, 16/16, 13/14 |
| Uruguay | 1409 | 881 | 10/10 |
| Perú | 1503+1504; 409, 1505-1507 | 1353; 1609, 1610 (y 1611) | 15/18; parcial, con relleno |
| Chile | 1943+1944 | 1348 | 14/14 |
| Bolivia | copas 521-526 | 882, 1324, 1344 (38 «Clasificado Copa NN») | relleno |

Consecuencias de la configuración:

- Chile: `gset 23` sube a la Primera B 2 clubes de la liga duplicada 1348.
- Bolivia: `gset 20` sube a la División Profesional 2 clubes «Clasificado Copa NN».
- Perú: la copa 1042 toma los clubes de la Liga 2 duplicada (1353).
- En 223 y 1347 hay además una regla de `fl26join`. Según el código gana esa: `rg_reapply` vuelve a
  escribir su lista al empezar la temporada. Un club que el `gset` suba desde una liga ajena a esa
  regla (1348, 1344) puede quedarse sin liga, y el que baje, en dos. Se resuelve quitando las
  duplicadas, no con una guarda en `fl26chain`. Los `gset` 19, 22 y 32 tienen todas sus ligas en ambas
  reglas; queda por ver en partida si eso deja mal la liga anotada en la ficha de algún club.
- Las ligas 880, 881, 882 y 891 repiten clubes dentro de sí mismas (17 plazas y 14 clubes,
  14/10, 16/10 y 19/13).

### 9.4 Ficha por país

«Igual» = mismo número de rondas y partidos en el código de BobZ y en nuestras líneas.

| País | Ya está | Falta o difiere |
|---|---|---|
| Colombia | Liga I (14), Liga II (24+2), Torneo I/II, gran final, repechaje, grupos de Copa (40) | Copa: octavos y cuartos a un partido (nosotros, ida y vuelta). Los playoffs 540 y 541 de la carpeta Colombia **son de Perú** (salen de 1345 y 1608) |
| Venezuela | Cuadrangulares (24), finales de semestre, Gran Final, FUTVE 2 de 17 | 891: 6 plazas con clubes repetidos |
| Uruguay | Definición, Intermedio, Competencia, promedios, Copa AUF, OFI | Quitar 881; sanciones 2026 (−1) |
| Paraguay | Promedios, Interligas par/impar, Repechaje, Copa Paraguay | Quitar 1349, 1350, 880 y 1605; suspensión del peor promedio de Primera C |
| Chile | Copa Chile, Copa de la Liga (48), liguilla, Segunda por zonas | Quitar 1348; partido de desempate por el título y por el descenso; sanción 2026 (−3) |
| Perú | Playoff de Liga 1 con bonus, Liga 2 y 3 por fases, Copa Perú | Quitar 1353, 1609-1611; mover 540 y 541 a Perú |
| Ecuador | Hexagonales 2026 con arrastre, formato 2027, Ascenso Nacional, Copa | Sanciones 2026 de Serie B (−3, −3, −6, −6); 883-890 son 48 clubes de relleno que duplican el Ascenso Nacional |
| Bolivia | Simón Bolívar (zonas, cuadrangulares, grupos, KO) y promoción | Quitar 882, 1324, 1344; Copa: 62 partidos, en BobZ 78 (faltan 16 entre grupos) |
| Argentina | Apertura/Clausura, Reducido, Federal A, Regional, TRFA, promociones, Copa | Solo nombres en portugués en menús («Desfiliação», «Promoção»); «Liga Juvenil de la UEFA» está en su carpeta Sub 20 |
| Brasil | Série D 16×6 con 7 rondas, cuadrangulares de Série C | Ver abajo |

**Brasil** es la diferencia grande:

- Los 27 estatales son todos contra todos a ida y vuelta, sin semifinales ni final: 2.404
  partidos. En BobZ son 1.003 de fase regular más eliminatorias. Además `rcal` los juega de
  agosto a mayo, no a principios de año.
- 36 divisiones inferiores con formato propio en BobZ; las nuestras son liga simple.
- Copa do Brasil: nuestras 31 y 735 son a un partido; en BobZ, 9 fases con ida y vuelta de la
  5.ª a la 8.ª y final única.
- Copa Sul-Sudeste: 11 partidos, en BobZ 42. Verde y Nordeste: sin fase de grupos (70 y 60).
- Serie C: hay clubes de relleno en 1346 y 1352.
- Falta el paso del estatal a la Série D (64 plazas).

### 9.5 Orden recomendado (sustituye al de la fase 2)

0. Motor: `0x14` en `fl26chain` (**hecho**).
1. **Paraguay**: es donde la duplicación es más completa y sirve de piloto.
2. Uruguay. 3. Chile. 4. Perú, con 540 y 541 a su carpeta.
5. Bolivia: pirámide y copa de 78. 6. Ecuador: relleno y sanciones.
7. Colombia: Copa. 8. Venezuela: clubes repetidos. 9. Argentina: nombres.
10. Brasil, en cuatro entregas: estatales; inferiores; Copa do Brasil y regionales; estatal → Série D.

Cada país: respaldo, ensayo sin escribir, aplicar, comprobar recuentos y `gset`, commit y prueba
en el juego antes del siguiente. Los pasos que cambian ligas piden una carrera nueva.

Sin comprobar: criterios de desempate de cada liga, duplicados fuera de estos diez países y todo lo
que requiere jugar una temporada.

### 9.6 Paraguay: fusión hecha (15-12-2026)

`tools/fl27_paraguay_fusion.py` (prueba: `tools/test_fl27_paraguay_fusion.py`). Respaldo:
`D:\FL27-backups\paraguay-fusion-20261215-072245`.

- Las ligas «buenas» (427, 342, 1351) tenían plantillas de relleno al 100 %; las reales estaban en
  las duplicadas. Los 41 clubes reales ocupan ahora el sitio de su copia, con su plantilla,
  entrenador y kits, y el mejor escudo, nombre y abreviatura de los dos.
- Quitadas: 1349, 1350, 880, 1605, 1607, la copa 1041 y los `gset` 2, 24 y 29. La Copa Paraguay es la
  502. Enlaces: 427 - 342 - 1351 - 960, con `fl26join` como única regla de ascenso.
- San Lorenzo: el real (83359) estaba en la liga inglesa 36033; su copia ocupa ese puesto.
- Deportivo Ovetense y Nacional de 1º de Marzo, que solo estaban en 1607, pasan a las Pre Copa de
  Caaguazú (4 clubes) y Cordillera (5).
- Siguen con relleno: River Plate, Atlántida, Martín Ledesma y 24 de Setiembre (Primera B), y casi
  todo lo que hay por debajo. Sin kit en los paquetes: Olimpia, Cerro Porteño y Libertad.
- Los clubes de relleno sustituidos quedan sin liga en `Team.bin`; no se borran.

**Para los países siguientes**: comprobar primero en cuál de las dos ligas está la plantilla real
(`fl27_native_swap.filler_share`). La liga inglesa 36033 (cid 4200) tiene además clubes reales de
Ecuador, Perú, Uruguay y Paraguay, y la cid 4201, al menos tres de Uruguay.

### 9.7 Uruguay, Chile, Perú y Bolivia: fusión hecha (15-12-2026)

`tools/fl27_fusion_paises.py --pais …` (prueba: `tools/test_fl27_fusion_paises.py`). Respaldos:
`D:\FL27-backups\{uruguay,chile,peru,bolivia}-fusion-20261215-*`.

| País | Ligas quitadas | Clubes reales que entran en las ligas buenas |
|---|---|---|
| Uruguay | 881 | ninguno: la 1409 ya tenía las plantillas reales |
| Chile | 1348, `gset` 23 | Puerto Montt (1347), Iberia, Nacimiento y Pumanque (1604) |
| Perú | 1353, 1609-1612, copa 1042, `gset` 33 y 34 | Melgar y UTC (1345); ADA, Pirata (1503); Comerciantes, Ayacucho y Santos (1504) |
| Bolivia | 882, 1324, 1344, `gset` 20 y 21 | 9 en las ligas departamentales y la 1325 |

- El ascenso entre esas ligas queda solo en `fl26join`. Ligas 1326-1342 bajo 223; 1602 bajo 1943.
- La Copa de la Liga de Perú es la 586; la 1042 la repetía con los clubes de la 1353.
- Construcción Civil es Ucayali y Alto Rendimiento se fusionó con Corazón de León (prensa peruana),
  así que no se pierde ningún club de la 1609.
- Parejas hechas solo por el nombre: San Juan FC con I. N. San Juan (1325) y Unión Central Tarija con
  Unión Tarija (1342).
- Siguen con relleno 12 de 18 clubes de la Liga 1 de Perú y 15 de 16 de la Primera B de Chile.
- Sin tocar: 2423 «Primera división amateur» repite 11 clubes de la Primera C de Uruguay, pero tiene
  6 propios y se creó a petición; 2489 son clubes genéricos. Ecuador y Venezuela: §9.9.

### 9.8 Southern Counties East 1 (36033)

`tools/fl27_southern_counties.py` (prueba: `tools/test_fl27_southern_counties.py`). Respaldo:
`D:\FL27-backups\southern-counties-20261215-073754`.

- Tenía 20 clubes sudamericanos, todos ya con versión real en su país. Ahora tiene los 18 de la
  First Division 2026/27 (<https://scefl.com/league-constitution>) y dos genéricos, Club Kent 01 y 02:
  la liga y su calendario son de 20 plazas.
- Son fichas libres de «Liga 3 Peru NN» y «Copa Peru NN»: nombre, siglas y escudo nuevos, y 600
  jugadores con nombre inglés y nacionalidad inglesa. Los escudos son de letras.
- Las ligas inglesas de los niveles 8 a 11 se llenaron en su día con clubes libres de otros países
  (`fl27_england_lower.py`). Las revisadas de los niveles 9 y 10 siguen así, también la 36034.

### 9.9 Ecuador y Venezuela (15-12-2026)

`fl27_fusion_paises.py --pais ecuador|venezuela`. Fuera las 883-890 (48 clubes «Segunda Cat X NN», que
repetían los ocho grupos del Ascenso Nacional) y la 891 (sus 11 clubes están en la Tercera
Interregional, 1486-1493, y Zamora salía siete veces). No había plantillas reales que mover.
Respaldos: `D:\FL27-backups\{ecuador,venezuela}-fusion-20261215-*`.

### 9.10 Inglaterra, nivel 8 (36000-36007)

`tools/fl27_england_level8.py` (prueba: `tools/test_fl27_england_level8.py`). Respaldos:
`D:\FL27-backups\england8-20261215-075601` y `england8-conf-*`.

- 176 clubes de 2026/27, según Wikipedia (Isthmian, Northern Premier y Southern League). Los 48 que
  jugaban la FA Trophy (cid 1197) ceden su plaza al club nuevo.
- 57 son copias de relleno de clubes italianos y españoles con su versión real en su país, renombradas
  en su sitio; 119 son marcadores sin liga. Las plantillas reales que salen son copias de clubes que
  ya juegan en su país.
- Ascensos (`gset 59` y `above`): 1629 recibe Isthmian North y South East; 1631, Isthmian South Central
  y Southern South; 1630, NPL Midlands y Southern Central; 1632, NPL East y West. Antes estaban cruzados.
- `fl26icclubs.txt`: los clubes nuevos y los de la 36033 pasan a UEFA.
- Jugadores inventados y escudos de letras. La 1632 tiene 21 clubes: falta Avro.
- Los niveles 9, 10 y 11 se hicieron después: §9.11.

### 9.11 Inglaterra, niveles 9, 10 y 11 (15-12-2026)

Hecho con `tools/fl27_england_lower_clubs.py` (datos en `tools/fl27_england_clubs.json`).

- **Pirámide real**: 16 ligas en el nivel 9, 17 en el 10 y 45 en el 11, cada una con su número real de
  clubes (de 13 a 22): 1.366 clubes. Se suma la Southern Counties East 1 (36033), que ya estaba hecha.
- **Ligas cambiadas**: 36016 Western Premier, 36017 Southern Combination, 36023 Essex Senior, 36026 Eastern
  Counties Div 1 S, 36037/36038 SW Peninsula East/West (nivel 10 real), 36045 Devon (hoy es un solo grupo),
  36046 Southern Combination Div 1 (sube del 11 al 10), 36080 West Midlands Regional. Nueva: 37000 Western
  Div 1 (cid 339).
- **Fichas**: 685 recicladas (CLASSIC EXTRA, copias de relleno y fichas sin uso) y 681 creadas con 24
  jugadores. Quedan sin liga, pero no borrados, 217 clubes de relleno de otros países que no tienen una copia
  clara en su liga (casi todos brasileños).
- **Plantillas reales devueltas**: 19 clubes cuya plantilla y escudo auténticos estaban en una liga inglesa
  ocupan ahora la plaza de su copia de relleno (Guadalajara en la Liga MX, Tondela y Portimonense en la Liga
  Portugal 2, Paços y São João de Ver en la Liga 3, Colorado Springs y Lexington en la USL, etc.).
- **Calidad**: los jugadores estaban al revés (nivel 8: 65 de media, nivel 10: 71, CLASSIC EXTRA: 80, frente a
  59 de la National League). Los niveles 8-11 salen ahora de una plantilla del nivel 7, peor en cada escalón.
- **Enlaces**: gset 60, 61 y 62 rehechos por zonas; las 45 ligas del nivel 11 ascienden un club (antes, 15).
- **Copas**: los clubes nuevos ocupan las plazas de la FA Vase (cid 1196) y la National League System Cup (1195).
- **Fuente**: Wikipedia, temporada 2026-27. Con datos anteriores: York y North Riding (2024-25) y West Cheshire
  (2025-26); de las dos últimas se quitaron los clubes que ya figuran en otra liga.
- **Sin sitio**: Tricolor de Paine (82902) conserva su plantilla, pero no hay copia suya en Chile.
