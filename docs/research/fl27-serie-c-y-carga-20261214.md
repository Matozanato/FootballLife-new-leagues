# FL27: fases del Brasileirao Serie C visibles y optimizacion de carga (14/12/2026)

## Las 3 ligas del slot 123

Las unicas ligas del mundo que seguian en el slot centinela `123` eran fases del
Brasileirao Serie C:

| regulacion | cid | nombre | equipos | slot nuevo |
|---:|---:|---|---:|---:|
| 1352 | 1185 | Brasileirao Serie C Grupo B | 7 | 4985 |
| 1361 | 1186 | Brasileirao Serie C Quadrangular A | 4 | 4986 |
| 1362 | 1187 | Brasileirao Serie C Quadrangular B | 4 | 4987 |

Se cambiaron las tres lineas `league` en las dos copias de `fl26world.txt` y se
añadieron a `confgroups slots=` (grupo 1, CONMEBOL) y `countries=` (pais 146,
Brasil). La capacidad de `fl26slots250.lua` para 4985..4987 es 8 (sobran 7/4/4).
Respaldo: `D:/FL27-backups/serie-c-slots-20261214-182528`.
Prueba: `python tools/test_slot123_visible.py`.

## Carga (~4 min -> ~1.5 min hasta el titulo)

Perfilado con `fl26watch.log` y `fl26compcache.log`:

- `fl26compcache.c`: el indice de regulaciones por id solo funcionaba con ids
  crecientes; como el mundo actual no lo es, se desactivaba y cada consulta hacia
  busqueda binaria (decenas de millones de llamadas). Ahora ademas guarda en una
  cache directa por id (65536 entradas) el registro que devuelve la propia funcion
  del juego, validando puntero e id en cada uso. En el arranque medido pasa de 0%
  a ~99.9% de aciertos (34,6 M de consultas, ~11 k al juego).
- `OPT_REGION_SLOT_CACHE`: la cache de `0x1414cb030` solo aceptaba claves <=255;
  con los cids actuales (hasta 6143) ampliada a 65536. Aciertos 450/12869 ->
  6866/10000.
- Diagnosticos desactivados en `sider.ini` de la copia: `fl26watch.lua` (muestreo
  de hilos) y `fl26cupdiag.lua`.
- DLL instalada: `fl26compcache.dll` compilada con zig 0.16 (103424 B). Respaldo
  del modulo y del ini: `D:/FL27-backups/opt-carga-20261214-183205`.

Medido en la copia (2): del lanzamiento al titulo ~91 s (6:38:20 -> 6:39:51);
el trabajo de compcache termina a los ~38 s. Antes el mismo arranque superaba los
2 minutos solo en compcache/indice de regulaciones.
