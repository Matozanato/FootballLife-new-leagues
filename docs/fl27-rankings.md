# Rankings en FL27 (09/12/2026)

| Ranking | Dónde | Estado |
|---|---|---|
| Clubes, mundial | Datos > Ranking de clubes | del juego |
| Selecciones, mundial | Datos > Ranking de selecciones | del juego |
| Clubes por confederación (UEFA, CONMEBOL, CONCACAF, AFC, CAF, OFC) | Datos > Ranking de clubes (submenú) | `fl26contrank` instalado, **sin probar en juego** |
| Selecciones por confederación (las mismas 6) | Datos > Ranking de selecciones (submenú), Liga Máster y Ser una Leyenda | `fl26natrank` instalado, **sin probar en juego** |

Los puntos y posiciones los calcula el juego (mejores 11 jugadores); no son la tabla oficial de la FIFA.

## Instalación

- `sider/experimental/fl26contrank.lua` (ya no exige la línea `cwc32`; usa la línea `confed`),
  después de `fl26seasonend.lua` en `sider.ini`.
- `tools/lbcwcmenu.py` `write()` puso 7 flujos de menú y `all.str` de 18 idiomas en
  `livecpk/_FL26Fusion`.
- Volver atrás: `D:\FL27-backups\rankings-20261209-220350` (`sider.ini`, `archivos-nuevos.txt`).

## Selecciones por confederación

- `sider/experimental/fl26natrank.lua`, después de `fl26contrank.lua`. Reutiliza los stubs de
  clubes sobre el bucle de selecciones (`0x140b109d1`), renumera, usa el tamaño del vector y pone
  el título «Selecciones <confederación>». El botón «Ranking de selecciones» (89) pasa a submenú
  (100) con la lista mundial y los botones 101, 102, 104, 107, 111 y 112 (ids que ningún switch
  del juego usa).
- Países: `modules/fl26natrank.txt`, generado por `tools/fl27_natconfed.py` solo con miembros
  FIFA (211: UEFA 55, AFC 46, CAF 54, CONCACAF 35, CONMEBOL 10, OFC 11). La línea `confed` del
  mundo mete No-FIFA (Cataluña, Padania...) y Martinica/Guadalupe en la AFC; eso sigue afectando
  al ranking de clubes de `fl26contrank`.
- `tools/test_natrank.py` ejecuta los dos módulos en LuaJIT sobre los bytes del ejecutable y
  comprueba menús, tablas y saltos.
- No está en el menú del Modo Liga.
- Volver atrás: `D:\FL27-backups\natrank-20261209-221053`.
