# FL27 — Fusion master: un solo mundo, todo dentro (09/12/2026)

Rama de trabajo: beta-0.5.0 (unica). Base de partida acordada por el usuario:
el mundo mas grande disponible + todo lo demas fusionado en uno solo,
rompiendo limites con patrones reproducibles. Copia limpia de juego para
probar: D:/SP Football Life 2027 - copia (2) (intacta: sider original de
18 modulos, solo livecpk/root, sin fl26caps.lua).

## Candidatos medidos (09/12)

| Mundo | Ligas | Equipos | Jugadores | Nota |
|---|---|---|---|---|
| rebuild (staging D:/FL27-build/rebuild) | 2138 | 16320 | 486495 | El mas grande en ligas/equipos; capas ya fusionadas; SIN Coach/Tactics en su pesdb (apartadas) |
| estable 1806 | 1806 | 15337 | 3613638 | Mas jugadores (plantillas reales completas); Classics/No-FIFA/Regionales/Sub |
| v1 1108 (prevfull-204218) | 1108 | 14210 | 421988 | Jugable demostrado el 08/12 |
| megamundo 706 | 706 | 8473 | 253996 | Manana 08/12 |
| small2 | 708 | 12977 | 273492 | 01/12 |

## Patron de fusion (reproducible, en este orden)

0. Backup siempre: copia del mundo destino + entorno sider + manifiesto sha256 (ver D:/FL27-backups/INDICE.md).
1. Base = rebuild mas grande en D:/Fusion/world (+ copia del estable en D:/Fusion/stable1806 para injertos).
2. Auditoria de diferencias por nombre normalizado: equipos/ligas/copas en estable ausentes en rebuild (y viceversa). Injerto con tools/recover_missing.py ya corregido (grupo 12 Classics, allocator cids >= 256, rids altos).
3. Limites a romper, por generacion (nunca a mano):
   - Caps del motor: tools/patchset.py genera sider/fl26caps.lua para el set exacto de ESTE mundo (familia teams24000/regulations4096/teamwide15/cidwide). Instalar junto al mundo, con backup del anterior.
   - Country.bin: ampliar de 315 a 512 filas (fid 9 bits) anadiendo registros donantes con fid en bits 10-18 y nombres/confederacion; fids usados hoy 322-361 y 414-467.
   - Slots: < 2048 (11 bits) o modulos .wide de sider/experimental. Cids < 4096 (12 bits): administrar huecos >= 256.
4. Tablas auxiliares: Coach/Tactics/TacticsFormation o regeneradas para el mundo final o AUSENTES del livecpk (probado: el juego usa las del datapack). Nunca las de otro mundo.
5. Instalacion solo en la copia limpia (2) primero: robocopy /MIR (con purga), sider.ini cpk.root a la carpeta nueva, modules/fl26world.txt del staging, caps+modulos de la era del mundo.
6. Verificacion: patron de grupos (0 ligas de 1 equipo en 0-5), cids nuevos >= 256, conteos, hashes destino=staging, arranque unico + revision del usuario en menus. Si crashea: pausa y biseccion por capas; prohibido reintentar variantes a ciegas.
7. Documentar cada paso en docs/ y en el vault ANTES de darlo por hecho; push a beta-0.5.0.

## Estado

- D:/Fusion/world = copia del rebuild 2138 (base de fusion).
- D:/Fusion/stable1806 = copia del estable (fuente de injertos).
- Copia limpia (2) intacta, sin tocar todavia.
