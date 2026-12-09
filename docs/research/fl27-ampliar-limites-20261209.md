# Ampliar límites para ~350 ligas más (09/12/2026)

Fase 1: investigación, generación y prueba de arranque. **Módulos ampliados instalados en copia (2) el 09/12 a las 16:18.**

## Qué cabe

| Recurso | En uso | Tope actual | Tope con los candidatos | Libre con candidatos | Con +350 ligas |
|---|---|---|---|---|---|
| Regulaciones | 3.790 | 4.096 | 5.200 | 1.410 | cabe |
| Slots Select Team (máximo usado) | 2.224 | 2.304 | 2.600 | 375 por encima del máximo | cabe |
| Cids | 3.237 | 4.096 | 4.096 (sin cambio) | 859 | cabe |
| Equipos | 16.333 | **16.380** | 16.380 (sin cambio) | **47** | **no cabe** (ver abajo) |
| Ids de liga de fl26join | 2.183 | 4.096 | 4.096 (sin cambio) | 1.913 | cabe |

El muro siguiente es el de cids (859 libres), suficiente si cada liga nueva usa uno.

## Regulaciones: 4096 no era un tope duro

`patchset.py --caps regulations=N` y `mkregs.py N` aceptan N hasta 65535. Con N=5200 ambos generan.
Control: el set regenerado con N=4096 es idéntico (sin una sola línea distinta) al `fl26caps.lua` instalado.

El generador del set instalado (`--teamwide`, equipos > 16.380) **no está en el HEAD de beta-0.5.0**.
Está en el commit `5b942dec`; hay copia en `D:\FL27-backups\ampliacion-20261209\generador`.

    git archive 5b942dec tools patches sider | tar -x -C <carpeta>
    set FL26_EXE=<FL_2027.exe>
    python tools/patchset.py teams-coaches-regs-players-dates-matches-upper-mlcopy-fixtures-calendar-pk32-standings-cidwide-regions --fl27 --calendar-elem4 --teamwide --caps teams=24000,coaches=18000,regulations=5200 --match-cap 600000 --fixture-cap 32000 --standings-tables 3600 --standings-header 1024 --install-copy

## Slots: capacidad por slot

La región de listas de clubes es fija (~91.000 entradas). `mkslots.py` admite ahora:

- hasta 4096 slots;
- `--need fl26world.txt`: cada slot recibe al menos los clubes de su liga (Classics de 30-32 no se recortan);
- `--min-per N`: mínimo aceptable para el resto.

| Slots | Capacidad base |
|---|---|
| 2304 (instalado) | 32 |
| 2600 (candidato) | 28 |
| 2816 | 26 |
| 3072 | 24 |

Con 2304 el módulo generado coincide con el instalado salvo `LOG_EVERY`.
Hay que regenerarlo con `--need` si una liga crece por encima de la base.

    python tools/mkslots.py 2600 --big 2600 --min-per 16 --need <fl26world.txt> --out fl26slots250.lua

## Candidatos

`D:\FL27-backups\ampliacion-20261209\candidatos`: `fl26caps.lua` (regs 5200), `fl26regs600.lua` (5200),
`fl26slots250.lua` (2600), `fl26comptab.lua` y `fl26editlist.lua` (`NSLOTS = 2600`).
`fl26clubs.dll` no cambia (ya admite 4096). Los anteriores están copiados en `..\actuales`.

## Prueba en el juego (09/12)

| Arranque | Módulos | Mundo | Resultado |
|---|---|---|---|
| 16:12 | ampliados | antes de 10a18364 | cae a los ~130 s (ucrtbase, 0xc0000409) |
| 16:15 | anteriores (control) | antes de 10a18364 | cae a los ~128 s, mismo fallo |
| 16:18 | ampliados | con 10a18364 | vivo a los 210 s, 0 Application Error |

La caída era de la normalización de mayúsculas (arreglada en 10a18364), no de la ampliación.
En el log del último arranque aplican los 8032 parches de caps, regs5200 (5/5) y slots 2600 (35/35).

Para volver atrás: copiar `D:\FL27-backups\ampliacion-20261209\actuales\*.lua` a `SiderAddons\modules`.

Sin probar: crear una carrera, guardarla y cargarla. Una carrera hecha con 2304 slots no debe darse por compatible.

## Antes de crear ligas

La sesión de copas informa que no quedan ids de regulación libres en 300-1023.
Hay que comprobar qué ids pueden usar las ligas nuevas.

## Corrección: el tope de equipos es 16.380 (09/12, 16:50)

La cifra de 24.000 equipos era errónea. El número de fila de un equipo ocupa 14 bits
(`id << 14 | fila`), y 0x3FFD-0x3FFF están reservados. La opción `--teamwide` de `patchset.py`
(commit 5b942dec) solo cambia el número que acepta `--caps`: no parchea el exe ni los DLL.
El inventario de lo que habría que cambiar está en `docs/research/teamwide15-inventory.md` (commit 090fc506).

Se añadieron 320 ligas (59 con clubes de NewLife y 261 genéricas), hasta 20.172 equipos. El arranque
no fallaba, pero el juego se congelaba al usarlo. El mundo se restauró desde
`D:\FL27-backups\ligas-newlife-20261209-163039` (16.333 equipos).

Los generadores quedan en `tools/fl27_ligas_newlife.py` (`--generic` para las inventadas). **No ejecutar
con --apply hasta ampliar el tope de equipos a 15 bits** o liberar equipos.
