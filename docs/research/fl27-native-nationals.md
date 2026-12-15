# FL27: selecciones mayores como las nativas (14/12/2026)

Problema: las selecciones mayores creadas por Fusion estaban metidas en ligas
de un equipo; en Select Team aparecían como competiciones/entradas de copa y no
en las listas nativas de selecciones. Las nativas no tienen liga: están en las
cinco líneas nationals del mundo (Europa, África, Norte y Centroamérica,
América del Sur, Asia-Oceanía) y el juego las filtra por continente.

## Cambios

tools/fl27_native_nationals.py:

- 155 selecciones mayores de ligas de un equipo + las 8 de Country Classics
  Siglo XX pasan a las líneas nationals de su continente:
  - slot 0 Europa (conf 2)
  - slot 1 África (conf 5)
  - slot 2 Norte/Centroamérica (conf 6)
  - slot 3 Sudamérica (conf 4)
  - slot 4 Asia-Oceanía (AFC conf 3 y OFC conf 7)
- Se corrige el byte 5 de Country.bin (confederación) de cada país de esas
  selecciones; sin eso el juego las mandaba al continente equivocado.
- Se quitan sus 155 competiciones de un equipo y la liga Country Classics
  Siglo XX (cid 4261) de CompetitionEntry y de las líneas league del mundo; sus
  filas y slots salen de confgroups. Los equipos siguen existiendo y pueden
  seguir en copas.
- No se borran las filas Competition/Regulation huérfanas, por si alguna copa
  las referenciara; sin league ni entradas no se muestran.

Resultado en el arranque:

- natives: Europa 122, África 74, Norte/Centroamérica 51, Sudamérica 21,
  Asia 93 (los 163 menos 2 que ya estaban: China Taipéi y Sudán del Sur).
- fl26joindll: 2839 ligas, 30 solo de exhibición.
- El menú raíz pierde los grupos Oceania, No-FIFA, CONIFA, Regionales y WUFA:
  esas selecciones ahora están en los continentes nativos. Clubes No-FIFA y
  Selecciones Sub siguen.

## Clásicos

Todas las ligas del grupo 12 que quedan (Clubes Clásicos 1/7..7/7, Selecciones
Clásicas 1/4..4/4 y Marcas Clásicas 1/2..2/2) llevan exhibition=1. Así no
entran en Liga Master ni envejecen/transferen como los Classic Teams nativos.
Los equipos de 7/7, incluido 2007 Millonarios, siguen en la fila Clubes
Clásicos 7/7.

## Respaldo y pruebas

Respaldo: D:/FL27-backups/native-nationals-20261214-130330 (Team, Country,
CompetitionEntry, Competition, CompetitionRegulation y los dos fl26world.txt).

    python tools/test_native_nationals.py
    python tools/test_country_xx.py
    python tools/test_classic_clubs7.py

## 2026-12-14: paneles de vuelta (fl27_national_panels.py)

Decisión del usuario: las selecciones creadas (Oceanía, No-FIFA, CONIFA, Regionales y Country
Classics Siglo XX) conservan su jerarquía y su panel en Select Team. No van dentro de Europa, Asia ni
el resto de continentes, pero tienen que jugar como las nativas.

`tools/fl27_national_panels.py GAME BACKUP OUT` toma la copia `native-nationals-<stamp>` de antes del
cambio (los dos mundos y CompetitionEntry.bin) y hace esto:

- Marca `exhibition=1` en las 151 ligas de un equipo de esas selecciones. Siguen siendo su panel en
  Select Team, pero ninguna se registra en una temporada de LM (fl26joindll), igual que una nativa,
  que no tiene liga. Las copas las inscriben por id. Ninguna `ccup` toma plazas de esas ligas.
- Conserva de fl27_native_nationals.py la confederación de Country.bin (119 países) y los 12
  clásicos con `exhibition=1`.
- Deja las listas `nationals` como estaban (200 selecciones FIFA de las cinco listas nativas) y
  quita las ligas duplicadas de China Taipéi y Sudán del Sur (32785/32786) con sus entradas.

Instalado. La copia de antes está en `D:/FL27-backups/national-panels-20261214-131057`.
`tools/test_native_nationals.py` comprueba el estado anterior y ya no aplica.

## 15/12/2026: listas nativas propias por grupo (confteams)

Los paneles de Oceania, No-FIFA, CONIFA, Regionales e históricas y WUFA dejan de ser ligas
de un equipo: `fl26confgroups.dll` los pinta como filas de lista de equipos (como las
selecciones nativas) con los equipos de la línea `confteams`, en su propio grupo y con su
emblema. Las 151 competiciones de un equipo se quitaron del mundo y de las tablas; las 200
selecciones FIFA de `nationals` siguen igual. Detalle en
[fl27-selection-lists.md](fl27-selection-lists.md).
