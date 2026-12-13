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
| fl26layout: bits del slot leídos del stub | 7–16 | compilado |

Pruebas: `test_chain_groups`, `test_chain_cupfit`, `test_e9_chain`,
`test_league_groups`, `test_league_cup_chain`, `test_b494_colombia_chain`,
`test_join_already`, `test_join_twice`, `test_confgroups` (36) y
`test_confgroups_dll` (70), `test_cupmode --swiss`, `test_season_sum`,
`test_fl27_big_rounds`. Respaldo: `D:\FL27-backups\limites-4096-1797180500792`.

### Techos reales, no duplicables sin otra obra

- **Equipos 32.000.** El índice de fila va en 15 bits (teamwide15); el generador rechaza
  más de 0x7FFC. 64.000 exige un handle de 16 bits y revisar todos los empaquetados.
- **Slots 4.096.** La región fija (0x5a25e) da 17 entradas por slot; 6.400 dejaría 9 y
  el generador la rechaza. 4.096 genera 35 parches, 90.202 dwords, 89.882 usados.
  Instalar 4.096 obliga a carrera nueva; hoy 3.200 con 186 libres.
- **Partidos 600.000.** 1.200.000 es posible en 32 bits, pero el registro rec596 son
  596 bytes: +357 MB sobre un bloque que ya mide 0x6d4c1d68. No se instala sin medir
  memoria y guardado.
- **Rondas 32.000.** El índice de ronda viaja como palabra con signo; el generador corta
  en 32.767. 64.000 no es viable por esa vía.
- **Entrenadores 40.000.** Suficiente para 32.000 equipos; 80.000 solo tiene sentido si
  antes crecen los equipos. La generación con 80.000 no llegó a completarse.
- **Jugadores 3.598.865.** Ya cubre el doble del uso (1.382.270).
