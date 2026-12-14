### 2026-12-14 — Sistemas de ligas completos de 12 países y profundidad del motor

**¿Hasta cuántos niveles?** El motor no pone tope de profundidad:

- `tier` en `fl26world.txt` es un número libre: este mundo llega ahora al 17 (Alsacia).
- El juego solo intercambia clubes entre una liga y la de debajo una vez por pasada. Todo
  lo demás lo hace `fl26chain.dll`: pares (tier ≥ 3 impar o ≥ 6) y conjuntos `gset`,
  sin límite de nivel. El paseo hacia arriba de `from_world` corta en 32 saltos.
- El rango de la regulación tiene 3 bits (1-7, con `fl26rank` y `fl26deeprank`, ambos en
  `sider.ini`). Por debajo de 7 todas valen igual y las compuertas `>= 2` y «la de debajo
  es 3 o más» siguen funcionando.
- Los topes son de cantidad: 1024 pares (799 usados), 256 conjuntos (102), 2048 ligas en
  conjuntos y play-offs (~1740), 96 grupos por conjunto (máx. 93), 32 768 clubes en ghome
  (19 587).

**Creado** (fuente: Wikipedia, páginas de cada sistema leídas hoy), con
`tools/fl27_piramides.py` (`spec` → `fl27_ligas_newlife --custom`, luego `link`):

| País | Ligas | Clubes | Niveles nuevos |
|---|---:|---:|---|
| Francia | 441 | 5 344 | Régional 2-3 (+R4 Córcega), departamentales de 90 distritos, niveles 7-17 |
| Italia | 578 | 7 028 | Eccellenza → Terza Categoria por región (5-9); las 4 Prima existentes pasan al 7 |
| Bélgica | 118 | 1 579 | Provinciales 1-4 (6-9); Namur y Brabante con clubes reales NewLife |
| Portugal | 71 | 946 | Distritales de 22 asociaciones (5-8); Liga 3 ya por encima del Campeonato de Portugal |
| Alemania | 13 | 208 | Bremen-Liga (5) y las 12 Verbandsligas/Landesligas del nivel 6 |
| Hungría | 121 | 1 731 | Vármegye I-IV de las 20 vármegyék (4-7) |
| Croacia | 80 | 940 | 4. NL / MŽNL y ligas de condado (5-9) |
| México | 25 | 366 | Liga TDP (17 grupos) y Sector Amateur (8 zonas) |
| EE. UU. | 17 | 217 | NISA, USL League Two, NPSL, NISA Nation: ligas cerradas, sin enlaces |
| Rusia | 10 | 140 | LFL (10 zonas) y la segunda liga enlazada a la FNL |
| Turquía | 12 | 168 | Bölgesel Amatör Lig (12 grupos) |
| Dinamarca | 261 | 2 262 | 3. division enlazada, Danmarksserien y series regionales (5-11) |

Total: 1 747 ligas y 20 973 clubes (equipos 48 193 de 64 000, jugadores 1,19 M,
regulaciones 6 841 de 10 400, slot máximo 4 984 de 6 400). Partidos de liga por
temporada: 546 064 de 600 000, por lo que no se ha subido el tope.

**Clubes.** Por debajo de lo que trae NewLife no hay listas reales. Los clubes son
«Club <distrito/región> NNN», con jugadores inventados del país (el patrón genérico que
`fl27_listas_fusion` sabe sustituir). Donde la página no da el número de grupos de Italia
se usa la progresión de la misma tabla (Prima = 2 × Promozione, después igual).

**Enlace.** Una división sola bajo otra a partir del nivel 5 va como par. Las demás van
en un conjunto por nivel, cortado a 96 grupos por región, con su `ghome`. Se reutilizan
el gset 45 (Italia), el 43 (Bremen-Liga) y los 46 y 25 (Portugal). Respaldo del mundo:
`D:\FL27-backups\piramides-20261214-142953`. Cada creación tiene su
`D:\FL27-backups\ligas-newlife-*`.

**Sin tocar, para decidir:**
- Alemania tiene cuatro Regionalligas duplicadas (Nord/North, Nordost/Northeast,
  Südwest/Southwest, Bayern/Bavaria).
- Francia mantiene en paralelo la estructura antigua (Championnat National con National
  2 y 3) junto a la Ligue 3.
- Canadá ya tenía todas las ligas de la página, con duplicados (OPL/OPL1, Ligue 1
  Québec ×2 y LS Pro).
- Turquía: los niveles 6-8 son locales y la página no da su estructura.

**Riesgo abierto: la cabecera de la temporada.** Está instalada a 2 048 entradas, y
fl26joindll ya registraba 2 839 ligas antes de hoy. Ahora serán unas 4 600. Según
fl27-crash-diagnosis, lo que no cabe se descarta sin aviso. Nadie ha medido una
temporada de LM con más de 2 048 ligas: subir `--standings-header` exige regenerar los
caps, y las copias B/S de guardado no crecen igual. Pendiente también en partida: el
primer cierre de temporada con intercambios por debajo del nivel 7.
