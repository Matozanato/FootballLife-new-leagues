# FL27 — Diagnostico de los crashes del mundo fusionado (09/12/2026)

Revision en frio (sin lanzar el juego) de logs de sider, eventos de Windows (Application 1000/1001),
modulos instalados y tablas del mundo. Corrige las entradas 682 y 683 del vault.

## Lo que el visor de eventos dice (09/12)

| Hora | Carpeta | Firma |
|---|---|---|
| 09:17-09:33 (5) | copia (2) | BEX64 ucrtbase+0x11858, 0xc0000409 (caps17300 y luego DLL MAX_IDS 4096) |
| 09:37, 09:40, 09:44 | copia (2) | BEX64 ucrtbase+0x11858 (ya con caps24000) |
| 09:54, 09:58 | copia (2) | AV 0xc0000005 FL_2027.exe+0x159ecf0 |
| 10:04 | copia (2) | BEX64 ucrtbase+0x11858 |
| 10:10 | pruebas | BEX64 ucrtbase+0x11858 |
| 10:17, 10:46 | pruebas | AV FL_2027.exe+0x159ecf0 |

Conclusion: caps24000 NO estabiliza el mundo fusionado (vault 683 era una observacion de una sola
sesion). Las dos firmas aparecen con los dos sets de caps.

## Hechos verificados

1. La DLL con MAX_IDS 4096 (D:/FL27-backups/fl26join-max4096.dll, 126976 B, sha 2a6fe2a5) NO esta
   instalada: copia (2) y pruebas llevan fl26join.dll del 07/12 (180224 B, sha d45c554d), restaurada
   a las 09:34 junto con el resto de modules-drift-backup. Por eso sider.log da
   `fl26joindll: install FAILED (status 9)` en las ultimas sesiones de ambas carpetas.
2. Los crashes NO dependen de fl26join: hay AV y BEX64 tanto con join vivo (09:24-09:54,
   fl26join.log "2183 competition ids") como con join fallido (10:04 copia (2), 10:17/10:46 pruebas).
3. Las dos firmas ocurren en el mismo punto: al entrar en Kick Off (ultimas lineas del log:
   fl26slotnames "Kick Off -- 2108 league(s) ...", CommonLib lee CompetitionRegulation.bin,
   kits.lua, fl26cup page/wrap, uniparam loaded). Unos 80 s tras arrancar = cuando se abre el menu.
4. FL_2027.exe+0x159ecf0 es el bucle de la funcion 0x14159ecd0: busca una competicion por id en la
   cabecera de standings (r11 = [[0x143705e10]+0x78], entradas de 0xb4, cota parcheada a 1024 por el
   paso standings del set h1024). Con la cabecera dentro del objeto (0x2d000 B) la AV solo es posible
   si el puntero del objeto standings es nulo o basura: el objeto no se asigno o el owner esta pisado.
5. El set de caps instalado (teams24000, players=3598865) agranda el bloque de edicion de 0x1877068
   (25 MB) a 0x6b69d268 (1,8 GB) y su copia de respaldo [owner+0x80] igual: ~3,6 GB reservados para
   3,6 M jugadores (los del estable). El fusionado tiene 486.521 jugadores.

## Descartado (existe tambien en mundos que funcionaron)

- cids 4093-4095 (FL_ECU_PRV, FL_ECU_SEG, FL_BOL_DEP) y 88 competiciones huerfanas CONMEBOL
  (regulacion playoff con 0 equipos, sin entradas, sin linea en fl26world.txt): el v1 1108 jugable
  (prevfull-20261208-204218) ya tiene 71 y cid 4095; el rebuild pre-capas 74.
- Aliasing de bases de regulacion (rid >> 12): el estable tiene 660 bases compartidas.
- Ids de fases split 4090-4095: el estable usa el mismo rango.

## Defectos del cambio MAX_IDS (3ce2f4ee) a corregir antes de reinstalar la DLL

- ID_SLOTS sigue en 1024: g_moved_conf/g_door_yes/g_cal_shut ignoran ids >= 1024 (calendario doble
  y segunda temporada perdida en ligas enero-diciembre, segun el propio comentario de fl26join.c).
  La rama archivada usaba FL26_WIDE con MAX_IDS 2048 / ID_SLOTS 2048 / MAX_LIST 9216.
- MAX_LIST 8192 con MAX_IDS 4096 deja solo 4096 para la lista del juego (join_pre).
- Cabecera de standings h1024 < 2183 ids registrados: con join vivo, las competiciones que no caben
  en la cabecera de la temporada se descartan sin aviso (fl26hdr255).

## Hipotesis abierta (a confirmar con un volcado)

Agotamiento/fallo de asignacion al entrar en Kick Off con un mundo de 2.138-2.170 ligas: una ruta
aborta (BEX64, abort() de ucrtbase) y otra deja el objeto standings nulo (AV en 0x14159ecf0). Encaja
con que v1 1108 y estable 1806 funcionen con el mismo entorno y el fusionado no.

## Siguiente paso propuesto

1. Activar volcados locales de WER para FL_2027.exe (LocalDumps) y reproducir una vez: la pila del
   BEX64 dice que modulo llama a abort().
2. Biseccion por capas en copia (2), un solo arranque por paso: mismo entorno + estable 1806; si no
   crashea al entrar en Kick Off, el problema es el mundo (tamano), no el entorno.
3. Set de caps a la medida del fusionado (jugadores reales, no 3,6 M) con tools/patchset.py.

## Volcados activados (09/12/2026)

WER LocalDumps para FL_2027.exe en HKLM\SOFTWARE\Microsoft\Windows\Windows Error Reporting\LocalDumps\FL_2027.exe:
DumpFolder D:\FL27-dumps, DumpType 0 con CustomDumpFlags 0x1925 (datos de modulos, hilos, handles y
mapa de memoria completo, sin el heap entero), DumpCount 5. Scripts: D:\FL27-dumps\enable-dumps.ps1 y
disable-dumps.ps1 (este ultimo, con elevacion, quita la clave).

## Causa del BEX64 confirmada por volcado (09/12/2026 10:59)

D:\FL27-dumps\FL_2027.exe.8104.dmp: c0000409 FAST_FAIL_INVALID_ARG en ucrtbase!invoke_watson <-
invalid_parameter <- strcpy_s <- FL_2027 0x1414f5b0f (hilo de trabajo). La llamada en 0x1414f5b09 copia
la abreviatura del equipo (Team.bin +0x372, o +0x566 segun los flags +0x50/+0x54) a dst+0x4a con
tamano 4. En el fusionado 35 equipos tenian 4-6 bytes ahi ("SUB-15", "B-17", "NETSK", "HANSK",
"TIVE"); en el estable 0. No era memoria ni caps.

Origen: national_extra.clone (rama fl27/conmebol-countries) escribe el nombre en las 16 ranuras de
70 B desde +0x170 hasta el final del registro; la cola del nombre cae en +0x372 (ranura 7, byte 24) y
en +0x566 (ranura 14, byte 34). Para los clones cuya abreviatura no se reescribio despues queda el
trozo del nombre. (El relleno de 16 ranuras tambien existe en 258 equipos del estable y es inocuo.)

Arreglo: tools/fix_team_abbr.py <mundo> [--apply] escribe 3 letras ASCII (abreviatura de la
seleccion absoluta para las Sub-N, iniciales si no; Donetsk DON, Luhansk LUH). Aplicado a
D:\Fusion\world y copiado a copia (2) (_FL26Fusion): hash d7fd7a3e en ambos, 0 abreviaturas >= 4
bytes. Backup: D:\FL27-backups\team-abbr-fix-20261209-110123 (MANIFEST.sha256). Pruebas sin tocar.

Regla nueva para la verificacion de cualquier mundo (runbook paso 6): fix_team_abbr.py sin --apply
debe dar 0. Al portar national_extra/flatten a beta-0.5.0, reescribir la abreviatura despues de
rellenar ranuras de nombre.

Pendiente: la AV en FL_2027+0x159ecf0 (lookup de cabecera standings) no tiene volcado propio; si
reaparece tras este arreglo, el volcado dira su pila.

## Tras el arreglo de abreviaturas: ya no crashea, se congela (09/12/2026 11:06-11:16)

Arranque del usuario en copia (2): pasa el punto del BEX64 (el log sigue tras fl26slotnames Kick Off y
kits.lua, 11:06:04) y se queda en la pantalla de carga. Medido: 0 lecturas de disco en 10 s, 15,7 s
de CPU de usuario + 18,6 s de nucleo cada 10 s (bucles de espera activa). Dos muestras de pilas con
cdb no invasivo (D:\FL27-dumps\stacks1.txt, stacks.txt), minutos de diferencia, mismas direcciones:

- hilo principal: espera en bucle (SleepEx) en 0x1403f3ae1 <- 0x1403dc7de <- 0x14171713a.
- hilo ad44: spinlock 0x141fed9c0 (lock xadd [rcx+0x18]; SwitchToThread) <- 0x141feca74 <- 0x141714110,
  entrada de hilo 0x1403f3829. +39 s de CPU entre muestras.
- hilo e2ac: trabajador del pool 0x141b3779c esperando en 0x141b3f9b5 (el mismo pool del strcpy_s).
- hilo b1e8: EnumChildWindows(NULL, 0x141ae63c0) -> CryptQueryObject/ImageGetCertificateData de
  los programas con ventanas (proteccion del exe). Abiertos en ese momento: hex.exe, Cheat Engine instalado.
- Ningun hilo ejecuta codigo de sider/Lua/fl26 en ese momento.

Conclusion: bloqueo (nadie libera el lock que espera ad44 / la tarea que espera el hilo principal).
Hasta ahora quedaba oculto porque el BEX64 mataba el proceso en ese mismo punto. Falta saber el
poseedor del lock: requiere un volcado completo (.dump /ma) del proceso congelado, o biseccion con el
estable 1806 en el mismo entorno.

## Volcado completo del proceso congelado (09/12/2026 11:18)

D:\FL27-dumps\hang-full.dmp (5,2 GB), del PID 53912 que siguio vivo tras cerrar la ventana.
Analisis en D:\FL27-dumps\hang-analysis.txt:

- Ningun trabajador esta bloqueado: los 104 hilos esperan (56 en NtSignalAndWaitForSingleObject del
  pool, eventos, sondeos con Sleep) salvo el ciclo de fotograma (ad44, entrada 0x1403f3829, bucle en
  0x14170fa90: actualiza y dibuja la pantalla de carga; el spinlock 0x141fed9c0 es suyo y normal).
- La tarea que sondea en 0x1414b12c0 es de fondo (0x1414b11a0 la lanza con flag 0, 0x1414b12f0 la para):
  normal.
- Orden de eventos en el log: en la sesion que crasheaba, Team.bin (kits.lua p/q) -> "uniparam loaded"
  -> crash. En una sesion buena (sider.log.prev de pruebas): Team.bin -> uniparam loaded -> step 1..3
  del kitserver -> fl26swiss "watch reg" desde 0x1414f7ef0/0x1414f1db9/0x1414f6cb3 (pool). En la
  congelada: Team.bin y nada mas; el juego no llega a pedir uniparam y ningun hilo esta en 0x1414f....

Conclusion: la tarea de carga del pool que procesa los equipos (familia 0x1414f..., la del strcpy_s)
termino o se aborto sin avisar; la pantalla de carga espera un estado que no llega. Hipotesis: una
excepcion C++ capturada en el pool. Descartado en Team.bin: nombres no UTF-8, ranuras sin NUL, ids
duplicados (0 en ambos mundos).

Siguiente: arranque bajo cdb con registro de excepciones de primera oportunidad (C++ e06d7363 y AV)
con pila, para ver que tarea muere y por que.

## Causa de la congelacion: se pierde el dispositivo D3D11 en la GPU integrada (09/12/2026 11:49)

Reproducida sin pulsar nada: la segunda carga de base de datos del arranque se congela igual que Kick Off.

- Muestras no invasivas: el hilo principal espera `[G+0xc0]==0` en 0x141717110 (G=[0x143747e98]). El hilo de
  fotograma (bucle 0x14170fa90 -> 0x1417140d0 -> 0x141feca30) gira en el spinlock 0x141fed9c0 con
  SwitchToThread. La palabra del lock ([obj+0x18], obj 0x4e3be310) sube sin parar (0x34d73330 -> 0x35674821
  en 3 s) y el puntero de tarea [obj+0x10] es 0: lock huerfano, ningun hilo vivo lo tiene.
- cdb (D:\FL27-dumps\cdb-exc2.log, solo pilas cortas, sin simbolos): justo antes, `D3D11: Removing Device.`;
  despues `Present` lanza C++ EH (d3d11!NDXGI::CDevice::PresentCB) y el hilo principal lanza otra desde
  d3d11!...FinishCommandList llamada por el juego en 0x141fed960. La excepcion sale del render con el lock
  tomado -> lock huerfano -> carga infinita. Ninguna excepcion C++ viene de codigo del juego.
- El driver en todas las pilas es igd10um64xe (Intel Iris Xe). El portatil tiene RTX 3050 4 GB.
  HKCU\Software\Microsoft\DirectX\UserGpuPreferences: `FL 2026 start.exe` GpuPreference=2 (alto rendimiento);
  FL_2027.exe sin entrada -> Windows lo ejecuta en la integrada. Con el mundo ampliado la carga desborda la
  integrada y Windows retira el dispositivo.

Errores mios descartados: dos sesiones parecieron congeladas por el depurador (cdb atascado resolviendo
simbolos con `.exr`; y muestras `cdb -pv` que fallaban a mitad de comando y dejaban los 161 hilos con
Suspend+1). Regla: en -pv, solo comandos que no puedan fallar, y comprobar `~0` Suspend: 1 despues.

Arreglo propuesto: GpuPreference=2 para FL_2027.exe y "FL 2027 start.exe" de copia (2) (y pruebas).

## Menu de Select Team clasificado como el PR estable (2026-12-09)

Sintoma: el mundo fusionado cargaba, pero Select Team salia como una lista plana; Brasil, Argentina,
Peru, Mexico, la Federacion espanola y otros no aparecian.

Causas:
- 732 ligas de clubes estaban en el slot 123 (sin fila en Select Team). Libres en 0..2047 habia 641 slots: faltaban 91.
- `fl26confgroups` instalado era el antiguo (6 grupos). El estable tiene 13; WUFA iba mezclado con Classics en el grupo 12.
- Faltaban las lineas `nationals`. `confnames` estaba roto (la entrada 1 era "Afganistán Sub-15"). Habia dos pares
  `confsub`/`confsubnames` con ids de carpeta repetidos y 284 entradas en el slot 123.

Arreglo (`tools/fl27_menu_regroup.py`, solo toca fl26world.txt):
- Selecciones Sub: las cuatro ligas Sub de un pais comparten un slot, que se nombra con la linea nueva
  `slotname <slot> <nombre>`. El arbol queda Selecciones Sub > 6 continentes (paises de menu 480+) > pais > Sub-15/17/20/23.
  Libera 613 slots. fl26comptab admite slots compartidos por ligas de un mismo pais.
  Los slots 850-852 se evitan, porque fl26clubs los sirve desde una regulacion fija.
- Las 732 ligas reciben slot dentro de su confederacion y pais, ordenadas por nivel.
- Carpetas: un solo par con ids distintos. Cada liga va a su carpeta del estable 1806 o, si no, a la carpeta de su pais
  cuyos nombres de ruta contiene enteros (Brasil > Estatales > Campeonato X, Paraguay > Pre Copa > departamento).
- Las carpetas continentales de CONIFA, WUFA y NOFIFA pasan a ser paises de menu de su grupo.
  WUFA es el grupo 13: fl26confgroups.c con NG 14, compilado con zig 0.16.
- Los nombres de seleccion en mayusculas toman la grafia del estable. `confnames` se rehace desde el estable cuando el pais
  coincide. `nationals` son los del estable con los ids del fusionado; se cambian por pais (fid) 58 selecciones que faltaban.

Backups: D:\FL27-backups\menu-regroup-20261209-122353 (mundo original y modulo anterior) y menu-regroup-20261209-122520.

### Grupos obligatorios desde el estable (2026-12-09)

Regla del usuario, ahora obligatoria en `fl27_menu_regroup.py`:
- Oceania (6): selecciones de la OFC afiliadas a la FIFA.
- No-FIFA (7): selecciones ligadas a una confederacion pero fuera de la FIFA.
- Clubes No-FIFA (11): ligas de clubes de esos territorios (Monaco Premier League, Vaticano, Reunion...).

El mundo fusionado lo tenia mal:
- las 11 selecciones de Oceania estaban en UEFA;
- 21 No-FIFA estaban repartidas entre CONIFA, Oceania y UEFA;
- Oceania tenia Cataluña, País Vasco o Somaliland;
- las 18 ligas de Clubes No-FIFA estaban en el slot 123.

Cada liga que el estable tenia en los grupos 6-12 (menos Sub) va ahora a ese grupo. Las selecciones se emparejan por pais
(y toman el nombre del estable) y el resto por nombre. Un chequeo final aborta sin escribir si alguna liga queda fuera de su
grupo obligatorio, si hay una liga de clubes en un grupo de selecciones o si queda alguna liga sin slot.

Resultado: 6=11, 7=32, 8=94, 9=14, 10=826 (213 slots), 11=18, 12=11, 13=4.
Quedan por decidir Chinese Taipei (No-FIFA) y South Sudan (CONIFA), que son miembros FIFA.
Backup: D:\FL27-backups\menu-regroup-20261209-123734.

### Miembros FIFA fuera de No-FIFA / CONIFA (2026-12-09)

China Taipéi (AFC) y Sudán del Sur (CAF) son miembros FIFA: sus absolutos (81920 y 81921) ya estan en `nationals` Asia y
África. Regla obligatoria nueva: la liga de un equipo de los grupos 6-9/13 cuyo equipo esta en `nationals` sale del grupo
(slot 123). La seleccion queda solo en su continente; sus Sub siguen en Asia Sub y África Sub.

### CONIFA por continentes (2026-12-09)

CONIFA queda como CONIFA → 6 continentes → selecciones. Habia 14 selecciones fuera de las carpetas continentales del mundo
(Cataluña, País Vasco, Somaliland, Aymara...). Se colocan con la tabla de zonas: `PRESENT_CL` de `conifa_expand.py` donde la
tiene y, si no, la geografia (`CONIFA_CONT`). Es obligatorio: el script aborta si queda una seleccion CONIFA sin continente.
Resultado: Europa 37, Asia 29, África 14, Sudamérica 6, Norteamérica 5, Oceanía 2.

## Cierre al cargar en FL_2027.exe+0x14f8027 (15/12/2026, resuelto)

Dos volcados (07:37 y 07:43) con el mismo fallo: lectura de la dirección 2 en `0x1414f8027`, al
copiar a un grupo de copa los datos de su regulación madre (`+0x06`, `r13` = 2295). La madre no está,
el mapa devuelve una entrada vacía y el puntero es nulo.

- Las copas 1812 (Caribbean Cup) y 1813 (Central American Cup) tenían las madres 2295 y 2297. Se
  renumeraron a 33748 y 33749 y sus ocho grupos no. Las ligas de un equipo de Papúa Nueva Guinea y
  Samoa ocuparon los dos ids, y eso tapó el fallo.
- `fl27_selection_lists.py --apply` quitó esas dos ligas a las 07:14 y los grupos quedaron sin madre.
- `tools/fl27_cup_parents.py` (prueba: `tools/test_fl27_cup_parents.py`) los cuelga de 33748 y 33749,
  con ids madre + 1024 * grupo. Respaldo: `D:/FL27-backups/cup-parents-20261215-074813`.
- `fl27_selection_lists.py` y `fl27_fusion_paises.py` se niegan ahora a dejar grupos sin madre.
- Arranque comprobado: 90 s con el juego cargado y sin volcado nuevo. Las dos copas no se han jugado.
