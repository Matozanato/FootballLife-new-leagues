# FL27 — TRASPASO COMPLETO para continuar (09/12/2026, 11:00)

Documento de traspaso. Todo lo hecho, lo demostrado, lo descartado y lo que falta.
Rama unica de trabajo: beta-0.5.0 (https://github.com/victormican/FootballLife-new-leagues/tree/beta-0.5.0).

## 0. Hallazgo decisivo de hoy

SIN SIDER el juego carga normal (probado lanzando FL_2027.exe con sider.exe apartado).
CON sider, el juego crashea siempre (23 s a 200 s segun entorno).
=> El exe, el mundo y los saves NO son la causa. La causa esta en sider / modulos / caps.

## 1. Repositorio

Rama beta-0.5.0, basada en upstream Matozanato c2ea7dba (03/12) y con estos commits propios:
- 1b886c9c docs: reinicio desde beta-0.5.0 como rama unica
- a589b86e docs: plan maestro de fusion
- 1434de72 docs: catalogo de patrones P1-P10
- f542456e docs: fusion vs limits.md (208ec0c)
- 3ce2f4ee fix: MAX_IDS 4096 en fl26join.c
- 2d1941eb docs: estado de la fusion y diagnostico

Docs clave en docs/:
- docs/PATTERNS.md (P1-P10: caps, ligas, paises, copas, Country.bin, instalacion)
- docs/FUSION-MASTER-PLAN.md
- docs/RESTART-BETA-0.5.0.md
- docs/research/fl27-runbook-from-scratch.md
- docs/research/fl27-fusion-intent-from-97ee018.md (inventario de todo lo pedido)
- docs/research/fusion-vs-limits-208ec0c.md
- docs/research/fl27-estado-fusion-20261209.md

## 2. Mundos en disco

- D:/Fusion/world: MUNDO FUSIONADO REAL. 2.170 lineas league, 16.321 equipos,
  486.495 jugadores, 3240 filas Competition, 3790 regs, 7 tablas (incluye Country.bin
  ampliado a 512). Hash world file 7a8478cd0935.
  Contenido: rebuild 2138 + 32 ligas exclusivas del estable (Sub-17 de clubes y otras)
  + Country.bin 512. Auditoria: 0 entradas a equipo inexistente, 0 desajustes clubs=,
  0 rids duplicados, 32 referencias above= a ligas sin linea.
- D:/Fusion/stable1806: copia del estable 1806 (fuente de injertos).
- D:/SP Football Life 2027 - pruebas: carpeta de trabajo; livecpk/_FL26FusionReal = 2170.
- D:/SP Football Life 2027 - copia (2): copia limpia pristina (respaldada).
- D:/FL27-build/rebuild: staging del rebuild 2138 (post961, backups por capa).

## 3. Entorno instalado

Caps: dos sets en juego segun carpeta.
- Set era 97ee018: teams 17300, coaches 18000, regs 4096, players 3.922.257 (506.698 bytes).
- Set 24000 (08/12): teams 24000, regs 4096, cidwide, standings h1024 (1.220.673 bytes).
  Copia en SiderAddons/modules-drift-backup-20261209-97ee018/.
Modulos de limite activos: fl26caps, fl26regs600 (regs4096), fl26slots250, fl26slot7,
fl26hdr255 (dice que el caps ya trae standings), fl26regions, fl26reg128, fl26appcap,
fl26guards, fl26gameguard.
fl26join.dll: dos versiones.
- Vieja (07/12, 180224 bytes): install FAILED status 9 (MAX_IDS 1024) en mundos >1024 ligas.
- Nueva compilada (09/12, 126976 bytes, sha 2A6FE2A5): MAX_IDS 4096, install OK (2183 ligas).
  Fuente parcheada en tools/native/fl26join.c (commit 3ce2f4ee); build con zig 0.16.0.
fl26catlist.lua: promovido desde sider/experimental del repo (trae el fix de 'nd' nil).
Catalogo de copas fl26cups.txt: 24 filas; contra el mundo fusionado faltan 9 regs
(Mundial 12322, 4200, 6188, 8364, 4798, 266...). NO regenerado todavia.

## 4. Firmas de crash (dos, con causas distintas)

| Firma | Cuando | Duracion |
|---|---|---|
| FL_2027.exe+0x159ecf0, AV c0000005 | con DLL viejas (join 07/12, swiss 06/12), tambien el estable | 23-53 s |
| ucrtbase+0x11858, BEX64 c0000409 | con DLL nuevas (join 4096) y caps24000 | 80-200 s |

El codigo en RVA 0x159ecf0 (seccion .trace) contiene un bucle con stride 0xB4 (180) y
cmp edx,0x64 (100): misma forma que la tabla de cabeceras de temporada (100 competiciones,
stride 0xB4 en el FL26 original). Los parches de capacidad van en runtime, asi que el
fichero en disco no refleja el estado parcheado.

## 5. Pruebas hechas y descartes

Invalidas (contenian el rebuild v2 hash 36438ae4, no la fusion 7a8478cd):
1) caps17300, 2) sin fl26cup, 3) caps24000, 4) sin Country.bin, 5) swiss 07/12,
6) join 07/12, 7) pre-injertos, 8) entorno replicado.
Validas:
9) Mundo fusionado real (2170) + join 07/12 -> AV 0x159ecf0 a los 27 s.
10) Estado swiss apartado -> AV a los 64 s.
11) EDIT00000000 apartado (11 MB del 22/11) -> AV a los 23 s.
12) SIN SIDER -> cargas normal (el dato mas importante de la sesion).

Descartados como causa unica: fl26cup, Country.bin 512, los 32 injertos Sub-17, el estado
fl26swiss-state.bin, EDIT00000000, el join (viejo y nuevo), la DLL swiss 07/12,
caps17300 vs caps24000 (cambia la velocidad, no la existencia), el mundo (auditoria limpia).

## 6. Siguiente paso (para Claude)

Biseccion de MODULOS de sider, una variable por prueba, con el mundo fusionado real:
1. Sin fl26swiss (pendiente; el run quedo cancelado al cerrar la sesion).
2. Sin fl26chain, sin fl26compcache, sin fl26clubs.
3. Sin los parches de capacidad uno a uno (hdr255, regs600, slots250, reg128, appcap).
4. Probar el caps set nativo/pequeno para ver si el AV viene del propio patchset.
Metodo: respaldar sider.ini, comentar un modulo, arrancar 210 s, comprobar
Get-WinEvent Id 1000 de FL_2027, restaurar. Registrar cada resultado aqui.
Herramienta util: el log de sider (SiderAddons/sider.log) muestra 'Loading module' y el
resultado de init de cada modulo; los AV en .trace apuntan a hooks de standings/fases.

## 7. Reglas

- Todo sobre beta-0.5.0. Documentar en docs/ y en el vault antes de dar nada por hecho.
- Backup antes de tocar: D:/FL27-backups/INDICE.md esta generado desde disco.
- No instalar nada en la copia limpia (2) sin respaldo previo (clean-copy2-pristine-*).
- Caps y mundo son un par; no mezclar sets de eras distintas.
- Instalaciones con robocopy /MIR, nunca copiar encima sin purgar.
