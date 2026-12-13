# FL27 Fusion: límites del mundo ×2 · 13/12/2026

Base: copia (2), beta-0.5.0, FL_2027.exe SHA-256
`ef263e8533d7bf1470c7e67b33a3ccdb5b31114bdf57ea47c3cb75b6a09642d1`.
Medir desde la raíz con `python tools/_caps.py --game "D:/SP Football Life 2027 - copia (2)"`.
El informe distingue los módulos en disco, el código de fl26chain y el último log.
Duplicar los datos usados no equivale a duplicar los límites. No se añadieron filas al mundo.

| Recurso | Medido | Doble del uso | Capacidad al comenzar | Doble del tope |
|---|---:|---:|---:|---:|
| Filas Team | 25.585 | 51.170 | 32.000 | 64.000 |
| Filas Player | 691.135 | 1.382.270 | 3.598.865 | 7.197.730 |
| Regulaciones | 4.700 | 9.400 | 5.200 | 10.400 |
| Slots distintos | 2.987 | 5.974 | 3.200 | 6.400 |
| Tablas de fase | sin medir | — | 3.600 | 7.200 |
| Cabeceras de temporada | sin medir | — | 1.024 | 2.048 |
| Entrenadores | sin medir | — | 40.000 | 80.000 |
| Partidos | sin medir | — | 600.000 | 1.200.000 |
| Registros de rondas | sin medir | — | 32.000 | 64.000 |

Hay 4.126 filas Competition, 2.991 líneas de liga y un slot máximo de 3.098.
El número de filas no es el cid más alto. El log confirma que fl26entrysort ordena
por id completo; no se puede inferir un menú roto contando 4.096 filas.

## Ascensos y descensos instalados

| fl26chain | Uso | Antes | Ahora |
|---|---:|---:|---:|
| Regulaciones protegidas frente a listas vacías | 2.991 solicitadas | 1.024 | 8.192 |
| Pares | 343 | 512 | 1.024 |
| Copas de cadena | 176 | 512 | 1.024 |
| Conjuntos | 62 | 128 | 256 |
| Ligas de conjuntos y play-offs | 441 | 1.024 | 2.048 |
| Play-offs | 38 | 64 | 128 |
| Asignaciones de origen | 4.405 | 16.384 | 32.768 |
| Fronteras / clubes fijados | — | 1.024 cada uno | 2.048 cada uno |
| Movimientos | — | 2.048 | 4.096 |

El log anterior decía `empty-list guard on 1024 of our regulations`. El índice
por id de 16 bits evita recorrer la lista en cada consulta y se limpia al recargar.
Se sincronizaron el cargador Lua, fl26world y leaguebuilder. Sigue habiendo 96
ligas por lado como máximo. Cambiar el número de conjuntos no aumenta ese valor.

Verificación: test_chain_groups.py, test_chain_cupfit.py, test_e9_chain.py,
test_league_groups.py y test_league_cup_chain.py. Las dos últimas ejecutaron la
parte offline, sin construir otro mundo. Se probaron 5.982 altas de protección,
256 conjuntos con 2.048 ligas, rechazo del 257 y recarga. La DLL aceptó los
recuentos reales de 2.991 ligas, 62 conjuntos y 38 play-offs en el ensayo de carga.
Paquete y rollback: `D:/FL27-backups/world-x2-1797177887792/` (archivos en la raíz del ZIP para SiderAddons/modules).

## Qué impide duplicar el mundo entero

- teamwide15 amplía el índice de fila, no el id del club. 51.170 filas requieren
  como mínimo 16 bits de índice y revisar el empaquetado, centinelas y persistencia.
  Duplicar por completo el bloque inicial de 0x6d0d9768 bytes superaría los
  desplazamientos positivos con signo de 32 bits. La reserva Player ya alcanza
  el doble de las filas de hoy; no prueba que todas entren en una carrera.
- mkslots.py rechazó 6.400 (admite 124–4.096). La región fija de listas tampoco
  admite 6.400 × 16 entradas más agregados. El slot de un club en LM es otro
  límite: fl26slot7 aplica 93 parches de 9 bits. fl26layout.h y fl26_chain_gslots
  usan 0–511. Solo 115/441 slots de conjuntos llegaron explícitamente en el log;
  el resto depende de los clubes. Harían falta 13 bits para 6.400, más espacio
  en las listas y lectores y escritores compatibles en juego y DLL.
- El generador limita fixture-cap a 32.767 por los índices de ronda. Aumentar
  partidos por sí solo no amplía rondas, fechas ni entradas diarias.
- Las 96 plazas de ASSIGN de Copa son independientes de estos límites.

## Ampliación global instalada en disco

- fl26caps.lua y fl26regs600.lua: 10.400 regulaciones, 7.200 tablas de fase y
  2.048 cabeceras de temporada. El bloque de edición pasa de 0x6d0d9768 a
  0x6d4c1d68. La copia A admite las 7.200 tablas; las copias B y S solo 543
  frente a 573 al ampliar la cabecera. No extrapolar el tope de A a otros modos.
- Generador en copia privada de `D:/FL27-backups/ampliacion-20261209/generador`. Desde esa copia, con
  FL26_EXE apuntando al ejecutable indicado y salida en un directorio de trabajo:

```powershell
python tools/patchset.py teams-coaches-regs-players-dates-matches-upper-mlcopy-fixtures-calendar-pk32-standings-cidwide-regions --fl27 --calendar-elem4 --teamwide --caps teams=32000,coaches=40000,regulations=10400 --match-cap 600000 --fixture-cap 32000 --standings-tables 7200 --standings-header 2048 --install-copy
python tools/mkregs.py 10400 --out fl26regs600.lua
```

El primero produce sider/fl26caps.fl27.lua (instalar como fl26caps.lua).
El control 5200 / 3600 / 1024 reprodujo el archivo previo con SHA-256
267A1E94415A878E2879D4A3A97F543A67327359C17189D8BD7E1D166DE57B66.
Coinciden direcciones, bytes originales y tamaños de los 8.032 parches y
de los cinco de recuento. Constructor y destructor concuerdan en 0x28a0.
Se verificaron los hashes al copiar. La prueba es estática: el proceso ya
abierto sigue con la versión anterior.

Restauración: en `D:/FL27-backups/world-x2-1797177887792`, aplicar world-x2.zip y caps/world-x2.zip
en SiderAddons/modules. SHA-256 respectivamente:
`F28609A64C997FA5D651E2550ACF5461C2A63FD3317179DF2B3F98DEE68831C0` y
`8E25422A2BC3657477E822A7EC7007AA56BC3F1E042551D9AB416410167C5CE5`.
Para revertir con FL27 y Sider cerrados, extraer rollback.zip y caps/rollback.zip
en el mismo destino. Restaurar siempre caps y regs juntos.

Prueba pendiente: reiniciar con FL 2027 start.exe, buscar en sider.log
8032 parches aplicados con 0x6d4c1d68, regs10400 (5), cabecera 2048 y
protección de 2991 regulaciones. Crear una LM de prueba, guardar y recargar,
verificar clasificación, ascensos y paso a la siguiente temporada. Medir
también Copa y Liga antes de dar por validada la reducción de B/S.

## Cierre de los límites pendientes (13/12)

Instalado y verificado sin el juego:

| Cambio | Valor | Estado |
|---|---|---|
| fl26chain: protección, pares, copas, conjuntos, play-offs, orígenes | 8.192 / 1.024 / 1.024 / 256 / 2.048 / 128 / 32.768 | instalado |
| fl26join: ids y lista fusionada | 8.192 / 16.384 | instalado |
| fl26clubs: guarda de slots | 6.400 | instalado |
| fl26confgroups: filas y slots | 8.192 / 6.400 | instalado |
| Guarda de partidos en cadena, join, swiss, clubs, Brasil | 1.200.000 | compilado |
| fl26layout: bits del slot leídos del stub | 7, 8, 9 o 13 | compilado |

Pruebas: `test_chain_groups`, `test_chain_cupfit`, `test_e9_chain`,
`test_league_groups`, `test_league_cup_chain`, `test_b494_colombia_chain`,
`test_join_already`, `test_join_twice`, `test_confgroups` (36) y
`test_confgroups_dll` (70), `test_cupmode --swiss`, `test_season_sum`,
`test_fl27_big_rounds`. Respaldo: `D:\FL27-backups\limites-4096-1797180500792`.

### Techos: qué se pudo duplicar y qué no

**Slots: 6.400 hecho.** La región fija no da 16 por slot, pero sí 9 con capacidad variable y
`--need` por liga. `mkslots.py 6400 --big 2600 --min-per 4 --need` genera 35 parches, 89.050 dwords,
85.111 usados; 9 por slot ordinario y 2.600 para 79/80. Instalados `fl26slots250.lua` (6400),
`fl26slot7.lua` (13 bits), `NSLOTS = 6400` en `fl26comptab` y `fl26editlist`, y
`fl26contrank` con la lectura de 13 bits. `fl26layout` lee el número de bits del stub.
Respaldo: `D:\FL27-backups\slots6400-1797182048811`. **Exige carrera nueva.**

**Equipos: 64.000 hecho (capacidad).** No se ensanchó el handle a 16 bits: se usa el diseño de
`fl26teamrows`, que deja la fila en 14 bits y repite bloques cada 16.384; el id del club
desambigua y las tres búsquedas recorren todos los bloques. La prueba nativa se amplió a
64.000 registros (cuatro bloques) y pasa entera, incluidas las filas 50.000 y 60.000.
Generado con `FL26_TEAMS64=1` y `--caps teams=64000,coaches=40000,regulations=10400`:
bloque 0x70806d68, 8.032 parches; instalado con respaldo
`D:\FL27-backups\teams64000-1797187584916`. `sider.log` confirma cap 64.000.
El mundo actual tiene 25.585 equipos: el arranque no toca las filas nuevas. La prueba que
falta es un mundo con más de 32.764 equipos.

**Partidos: 1.200.000 no.** El bloque pasaría de 2 GB y el generador aborta con
`1414b8ac6: 82e88070 does not fit in the 32-bit field`. Es un muro de desplazamiento de 32 bits,
no un número arbitrario.

**Rondas: 64.000 no.** El generador rechaza más de 32.767: *"a round's index may travel as a
signed word"*. No se localizaron y ensancharon esos sitios.

**Entrenadores: 80.000 no.** El pase de capacidades sube 24 sitios, pero la copia B (Copa/Liga
Máster) aborta: `copy B grow: 80000 coaches do not fit mov di, imm16`. Su arreglo no se mueve y
el contador es de 16 bits.

**Jugadores: 3.598.865**, ya cubren el doble del uso.

## Espacio libre instalado (13/12)

`python tools/_free.py --game "D:/SP Football Life 2027 - copia (2)"` lee los módulos
instalados y el mundo; no abre el juego.

| Recurso | Uso | Tope | Libre |
|---|---:|---:|---:|
| Equipos | 25.585 | 64.000 | **38.415** |
| Slots de Select Team | 3.013 mapeados | 6.400 posiciones | **3.301 consecutivos** |
| Regulaciones | 4.700 | 10.400 | **5.700** |
| Jugadores | 691.135 | 3.598.865 | **2.907.730** |

Slots: 2.986 distintos en 2.991 líneas de liga excluyendo 123. Los huecos inferiores pueden estar reservados. Los slots 3.099–6.399 están libres.

**Cómo se ve en el juego.** No hay filas vacías: Edit > Teams crea la fila de un slot solo
cuando ese slot tiene clubes (0x140c93780 salta el slot sin clubes), y Select Team muestra
ligas, no huecos. El espacio libre es capacidad: al asignar una liga nueva a un slot libre,
la fila aparece con sus clubes. Lo que sí se ve al arrancar es el estado en `sider.log`:

```text
fl26caps: applied all 8032 patches -- block 0x1877068 -> 0x70806d68
fl26slots: applied all 35 patches -- competition slots 123 -> 6400
fl26slot7: applied all 93 patches ... 13 bits
fl26teamrows: ok -- ... cap 64000
```

**Antes de usar un slot nuevo:** su capacidad ordinaria es 9 clubes. Una liga de más clubes
necesita regenerar el módulo con `mkslots.py 6400 --big 2600 --min-per 4 --need fl26world.txt`, que
reparte capacidad según las ligas del mundo. Sin eso, la lista de la liga se rechaza entera.

## Auditoría de Fusion · 13/12/2026

1. Arranque previo: Sider confirma 8.032 parches, 64.000 equipos, 600.000 partidos, 3.598.865 jugadores, 35 parches de slots y 93 de 13 bits. Topes de perfil: 10.400 regulaciones, 32.000 rondas y 40.000 entrenadores. No se alcanzaron los demás objetivos ×2.
2. Espacio: `slotsemu.py` con 6400 --big 2600 --min-per 4 --need y el mundo instalado pasa. Dos escritores de temporada y el lector del parche slot7 pasan 12.800 recorridos en Unicorn conservando bandera y byte vecino. Todas las ligas con slot útil caben por separado.
3. Equipos: corregidas guardas 0x3fff/0x7fff de join y lecturas directas en swiss (control, reservas, recarga). Pruebas con 64.000 registros incluyendo la última fila; el mundo real solo tiene 25.585.
4. Select Team: ver [raíz](fl27-select-team-raiz.md). El filtro ya no depende del idioma.
5. AFC Elite Copa: 32 clubes distintos con plantilla y entrada en Fusion. Registro 15, zonas 1039/2063, KO 16. Prueba del salto parcheado con emisor simulado: 64+64 partidos en ocho fechas. Repetición del sorteo y registro comprobados.
6. AFC Elite LM: 256 sorteos, ocho rivales y cuatro localías, cambio de año, ocho clasificados por zona y cuadro hasta la final en pruebas nativas. Eliminatorias y agenda revisan todos los bloques de 65.536 partidos, rechazan ambigüedades y prueban el id 599.999. No demuestra guardado, carga, segunda temporada ni avance real. El log previo avisa de un fallback de tabla UEFA y firmas de Leagues Cup; no acredita un fallo en AFC.

Respaldo: `D:/FL27-backups/audit-classics-1797189188687/rollback.zip`. Reiniciar con `FL 2027 start.exe` y comenzar carrera nueva. Probar en Copa y LM las ocho jornadas, guardado y recarga, octavos regionales a ida y vuelta y final. Las DLL sustituidas en disco no actualizan un proceso ya abierto.
