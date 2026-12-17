# FL27 — Estado de la fusion y diagnostico de crashes (2026-12-09, 10:25)

Documento de parada. Recoge lo hecho, lo que se demostro y lo que queda abierto.
Rama unica: beta-0.5.0 (victormican/FootballLife-new-leagues).

## 1. Base de trabajo

- Copia limpia de juego: D:/SP Football Life 2027 - copia (2) (intacta, respaldada en
  D:/FL27-backups/clean-copy2-pristine-20261209-090523).
- D:/Fusion/world = mundo fusionado en construccion.
- D:/Fusion/stable1806 = copia del estable (fuente de injertos).
- D:/Fusion/CONMEBOL-FL27 y packs zip: material de origen sin integrar aun.

## 2. Que se construyo en D:/Fusion/world

- Base: rebuild 2.138 ligas / 16.320 equipos / 486.495 jugadores (el mas grande en ligas).
- Injerto de lo exclusivo del estable: 32 ligas por nombre ausente, trasplantadas con
  cid >= 256, rid sobre el maximo, slot libre >= 362 y pareja en confgroups (grupo 10).
  Resultado: 2.170 lineas league. Los 3 "equipos ausentes" eran variantes ya presentes
  (DR Congo = Congo DR, Sportivo 2 de Mayo = 2 de Mayo, U. Catolica = Universidad Catolica).
- Country.bin ampliado a 512 filas (base 315 + fids 322..511 con nombres de confnames +
  huecos 0/307-310/314/315). Decision del usuario: dejarlo asi.
- Auditoria de datos: 0 entradas a equipo inexistente, 0 desajustes clubs= vs entradas,
  0 rids duplicados, 1 slot duplicado, 32 referencias above= a ligas sin linea.

## 3. Herramientas corregidas y publicadas (origin/beta-0.5.0)

- 3ce2f4ee: fl26join.c MAX_IDS 1024 -> 4096 (mundos de +1024 ligas daban status 9).
  DLL compilada con zig 0.16.0: 126.976 bytes, sha 2A6FE2A5..., instalada; el log ya dice
  "fl26joindll: installed -- 2183 added leagues".
- fl26catlist: el bug (nd nil) ya estaba corregido en sider/experimental del repo; se
  promovio a modules de pruebas y copia (2). Respaldo catlist-fix-20261209-091823.
- Docs en la rama: RESTART-BETA-0.5.0.md, FUSION-MASTER-PLAN.md, PATTERNS.md (P1-P10),
  fl27-fusion-intent-from-97ee018.md, fl27-runbook-from-scratch.md,
  fusion-vs-limits-208ec0c.md.

## 4. Limites instalados (medidos, no supuestos)

Set activo de la era 97ee018: teams 17.300, coaches 18.000, regulations 4.096,
players 3.922.257, cid 4096, slots 2.048, regiones 256, 255 competiciones por temporada.
Set 24000 (08/12) aparte en modules-drift-backup (1.220.673 bytes).
Uso del mundo fusionado: 16.321 equipos, 3.790 regs, 3.236 cids, 1.407 slots.

## 5. Diagnostico de los crashes

Dos firmas distintas, dos causas distintas:

| Firma | Cuando | Duracion |
|---|---|---|
| FL_2027.exe+0x159ecf0, AV c0000005 | con DLL viejas (join 07/12 status 9, swiss 06/12) e incluye el estable a las 08:12 | 24-53 s |
| ucrtbase+0x11858, BEX64 c0000409 | con DLL nuevas (join MAX_IDS 4096) y caps24000 | 80-200 s |

Hallazgo que invalida las pruebas 1-8: las carpetas de prueba contenian el REBUILD V2
(world hash 36438ae4, 2.139 ligas), no la fusion (hash 7a8478cd, 2.170). Se estaba
re-probando el mundo ya roto. La unica pasada con el mundo real (FusionReal) cayo con
AV 0x159ecf0 a los 27 s usando el join del 07/12.

Hipotesis principal, abierta: estado persistente escrito por los modulos (fl26swiss escribe
fl26swiss-state.bin en la carpeta de guardado y lo relee al arrancar) o mezcla de DLLs de
eras distintas. El estable, que funcionaba ayer, tampoco arranca hoy: apunta a estado/entorno,
no al contenido del mundo.

## 6. Pruebas realizadas y resultado (una variable por prueba)

1. Fusion + caps17300 -> BEX64 ~85 s.
2. Sin fl26cup -> BEX64 ~85 s (modulo exonerado).
3. caps24000 -> BEX64 195 s.
4. Sin Country.bin 512 -> BEX64 ~117 s.
5. swiss 07/12 -> AV 24 s.
6. join 07/12 -> AV 53 s.
7. Tablas pre-injertos -> BEX64 ~170 s.
8. Pruebas con entorno replicado -> BEX64 ~136 s.
9. Mundo fusionado real (FusionReal) + join 07/12 -> AV 0x159ecf0 a los 27 s.

Todas las anteriores salvo la 9 corrian sobre el v2 por el fallo de copia.

## 7. Respaldos

D:/FL27-backups/INDICE.md (indice generado desde disco).
Master: master-20261209-082642. Entorno: env-before-97ee018-restore-20261209-082850.
Herramientas: catlist-fix-20261209-091823, joindll-max4096-20261209-092410.
Pruebas: fusion-preinjertos-20261209-090436, cupoff-20261209-092905, swiss612-test,
swiss-dec7-test, caps17300-before24000-20261209-093128, pruebas-env-dec9-20261209-100540.

## 8. Siguiente paso acordado

Localizar el estado persistente (fl26swiss-state.bin y logs de modulos) en Documents/KONAMI,
ambas carpetas del juego y LOCALAPPDATA; si es de otro mundo, apartarlo y arrancar UNA vez
con el entorno coherente (un solo set de DLLs, un solo caps, un solo mundo). Sin mas pruebas
hasta tener ese dato.
