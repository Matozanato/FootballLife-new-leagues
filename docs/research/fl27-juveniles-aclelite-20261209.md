# FL27: torneos juveniles, circuito olímpico y AFC Champions League Elite (09/12/2026)

Estado: **aplicado al mundo vivo** (respaldo `D:\FL27-backups\juveniles-acle-20261209-162452`).
La DLL `fl26swiss.dll` cargada fuera del juego aceptó las 223 copas y las tablas de grupo.
**Sin verificar:** arranque del juego con el cambio, sorteo y partidos en pantalla, Modo Copa.

## Hallazgo

Los juveniles del mundo (785, 786, 867–878) eran líneas `ccup` con `ko=0` (o con un
`ko` sin regulación): `fl26swiss` no las lee, así que no se jugaban.

## Qué hace `tools/fl27_juveniles_aclelite.py`

Cada torneo pasa a ser dos tcups: fase de grupos (regulación nueva, admite empate) y
eliminatoria (la regulación antigua, conserva competición y fila de catálogo).

| reg | torneo | clasifica a |
|---|---|---|
| 867 | Eurocopa Sub-17 (16) | Mundial Sub-17: 11 |
| 868 | Copa Asiática Sub-17 (16) | Mundial Sub-17: 8 |
| 871 | Copa Africana de Naciones Sub-17 (16) | Mundial Sub-17: 10 |
| 872 | Campeonato Sub-17 de CONCACAF (16) | Mundial Sub-17: 8 |
| 873 | Sudamericano Sub-17 (10) | Mundial Sub-17: 7 |
| 874 | Campeonato Sub-17 de Oceanía (8) | Mundial Sub-17: 3 |
| 869 | Eurocopa Sub-19 (8) | Mundial Sub-20: 4 |
| 870 | Copa Asiática Sub-20 (16) | Mundial Sub-20: 4 |
| 875 | Copa Africana de Naciones Sub-20 (16) | Mundial Sub-20: 4 |
| 876 | Campeonato Sub-20 de CONCACAF (16) | Mundial Sub-20: 4 |
| 877 | Sudamericano Sub-20 (10) | Mundial Sub-20: 4 |
| 878 | Campeonato Sub-20 de Oceanía (8) | Mundial Sub-20: 2 |
| 785 | Mundial Sub-20 (24; anfitriones Azerbaiyán y Uzbekistán) | |
| 786 | Mundial Sub-17 (48; anfitrión Qatar) | |

## Circuito olímpico

Ya existía y se juega: 662 Eurocopa Sub-21, 663 Copa Asiática Sub-23, 664 Preolímpico
Sudamericano, 665 Copa Africana Sub-23, 666 CONCACAF Sub-23 y 667 Oceanía alimentan las
16 plazas del 668 Torneo Olímpico de Fútbol. No se tocó.

## AFC Champions League Elite (regs 270 eliminatoria, 271 fase de liga)

32 clubes reales de 2026-27 en dos ligas de 16, 8 partidos (4 en casa), sin cruces entre
clubes del mismo país; los 8 primeros de cada región pasan a octavos a ida y vuelta, y
cuartos, semifinales y final a partido único. Los cruces desde cuartos son una suposición.
Los 4 ganadores de la fase previa entran directamente. La Champions asiática nativa
(competición 8) sigue existiendo.

## Límites tras aplicar

Regulaciones 3809/4096, tcups 223/256, tablas de grupo hasta 234/255 (quedan 21).

## Pendiente

- Los juveniles se juegan cada temporada (no cada 2 años).
- Sin emblemas (ni los juveniles antiguos tenían, ni hay emblema de la competición 8).
- Las tablas de grupo no tienen entrada propia en el menú.
- Muchas copas nacionales se muestran con su nombre en inglés: `fl26cup.dll` ignora el `name=` del
  catálogo y usa el nombre de la regulación.

## Copas nacionales en el Modo Copa

Añadidas las copas y supercopas nacionales (las que nombra una liga con `cup=`/`scup=` y las de
código `*_CUP`/`*_SUPER`): el catálogo pasa de 570 a 1060 filas (máximo 4096). Respaldo:
`D:\FL27-backups\catalogo-copas-20261209-162743`. Sin verificar en pantalla.

## Torneo de Esperanzas de Toulon

`tools/fl27_toulon.py`: tenía una eliminatoria sin regulación. Ahora son 2 grupos de 4 (regulación
273, días 153/156/159) y tercer puesto y final entre los 1.º y 2.º de grupo (regulación 750,
día 164). Aplicado al mundo vivo (respaldo `D:\FL27-backups	oulon-20261209-165834`);
aceptado por la DLL en copia, sin probar en partida.
