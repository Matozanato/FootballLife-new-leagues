# Clubes mezclados entre competiciones (09/12)

Síntoma: en las ligas Clásicas salían juveniles (p. ej. AS Roma U19).

## Datos

Los datos estaban bien: las 12 ligas Clásicas solo inscriben clásicos y la carpeta 12 del menú
solo contiene esas 12 ligas.

## Causa

`tools/cidwide.py` (`CID_LIMIT = 1024`) ordena las inscripciones con la clave de 16 bits
`cid << 6 | (orden - 1)`. El mundo usa ids hasta 3362, así que 270, 1294, 2318 y 3342 comparten
clave y sus filas quedan intercaladas. Select Team (0x1414f6e20) reparte los clubes suponiendo que
las filas de cada competición van seguidas, y añade clubes de una a la lista de otra.

En el mundo auditado 1105 de 1132 ligas de dos o más clubes compartían clave con otra competición.

## Arreglo

`tools/native/fl26entrysort.c` sustituye la ordenación 0x1414ecff0 (solo la llaman el censo y
Select Team) por una que lee el id completo de la fila de CompetitionEntry.bin. Se carga con
`sider/fl26entrysort.lua`, después de `fl26caps.lua`.

Comprobado: `tools/native/test_entrysort.c` sobre el CompetitionEntry.bin del mundo
(22875 filas, 2868 competiciones, ninguna partida).

Quitarlo: borrar la línea `lua.module = "fl26entrysort.lua"` de `sider.ini`
(copia previa en `D:\FL27-backups\entrysort-20261209-165828`).
