# Rankings en FL27 (09/12/2026)

| Ranking | Dónde | Estado |
|---|---|---|
| Clubes, mundial | Datos > Ranking de clubes | del juego |
| Selecciones, mundial | Datos > Ranking de selecciones | del juego |
| Clubes por confederación (UEFA, CONMEBOL, CONCACAF, AFC, CAF, OFC) | Datos > Ranking de clubes (submenú) | `fl26contrank` instalado, **sin probar en juego** |
| Selecciones por confederación | — | **pendiente** |

Los puntos y posiciones los calcula el juego (mejores 11 jugadores); no son la tabla oficial de la FIFA.

## Instalación

- `sider/experimental/fl26contrank.lua` (ya no exige la línea `cwc32`; usa la línea `confed`),
  después de `fl26seasonend.lua` en `sider.ini`.
- `tools/lbcwcmenu.py` `write()` puso 7 flujos de menú y `all.str` de 18 idiomas en
  `livecpk/_FL26Fusion`.
- Volver atrás: `D:\FL27-backups\rankings-20261209-220350` (`sider.ini`, `archivos-nuevos.txt`).

## Selecciones por confederación: cómo hacerlo

La pantalla es la misma que la de clubes (`0x140b108c0`, `[this+0x90]=1`): lista en
`bloque+0x167348c` (400 entradas de 16 bytes, número en `+0x1900`). Hay que filtrar la llamada
`0x140b109d1`, renumerar tras `0x140b10a0e`, saltar la fila fuera de rango en `0x140b10a4a`, usar
el tamaño del vector en `0x140b10a6c`, y añadir pantallas, botones y textos propios.
