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
