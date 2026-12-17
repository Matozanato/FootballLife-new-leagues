# FL27: Country Classics Siglo XX (14/12/2026)

Petición: añadir una categoría nueva de clásicos de países del siglo XX con
Colombia, Argentina, Brazil, España, Inglaterra, Italia, Francia y Alemania.

## Qué se creó

Una liga/categoría nueva en el grupo 12 (Classics), llamada **Country Classics
Siglo XX**, con ocho selecciones:

- Colombia Siglo XX
- Argentina Siglo XX
- Brazil Siglo XX
- España Siglo XX
- Inglaterra Siglo XX
- Italia Siglo XX
- Francia Siglo XX
- Alemania Siglo XX

- Competición: cid **4261**, código FL_COUNTRY_XX.
- Regulación: **36094**, tipo liga, 8 equipos, grupo 12.
- Slot: **3150** (confgroups ... 3150:12), detrás de Clubes Clásicos 7/7.
- Equipos nuevos: **93326..93333**.
- La liga lleva exhibition=1 y cada equipo T_POOL=0x07, igual que los
  clásicos nativos: aparece en Select Team pero no entra en una temporada de
  Master League.
- Los escudos son las banderas doradas de las selecciones clásicas existentes
  (83635..83648).

## Plantillas

Se usan los jugadores clásicos reales que ya trae el mundo en los equipos
900-910, elegidos por país y posición. No son onces históricos exactos: son
selecciones de leyendas disponibles en la base.

Dos excepciones:

- Francia y Alemania solo tienen un portero leyenda en 900-910; el segundo
  puesto lo ocupa el portero actual de su selección (Mike Maignan y Manuel
  Neuer).
- Colombia solo tiene cuatro leyendas en 900-910 (Higuita, Iván Córdoba,
  Valderrama y Falcao). Los otros 19 puestos salen de la selección actual de
  Colombia. Para una Colombia estrictamente del siglo XX habría que crear los
  jugadores que faltan (Asprilla, Rincón, Adolfo Valencia, etc.).

Los jugadores se reutilizan por id: se les añade una inscripción en la nueva
selección sin quitarlos de su equipo de leyendas. Así conservan nombre, cara,
datos y nacionalidad.

## Respaldo y pruebas

Respaldo: D:/FL27-backups/country-xx-20261214-122946 (Team.bin,
PlayerAssignment.bin, Competition*, regulación, entradas y los dos
fl26world.txt).

    python tools/test_country_xx.py

FL27 arranca con Sider: fl26joindll pasa a 2993 ligas y 19 solo de exhibición,
fl26confgroups a 3015 slots y fl26comptab mapea 36094 -> row ... slot 3150.
Reiniciar el juego para recargar el mundo y los escudos.


## Actualización 14/12/2026 (selecciones nativas)

Las ocho selecciones se pasaron a las líneas nationals de Europa (5) y
América del Sur (3) y se eliminó su liga (cid 4261): ahora se comportan como
selecciones nativas y no tienen liga. Ver docs/research/fl27-native-nationals.md.
