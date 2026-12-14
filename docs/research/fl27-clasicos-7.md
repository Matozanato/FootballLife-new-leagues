# FL27: Clubes Clásicos 7/7 (14/12/2026)

Petición: añadir otro slot de clubes clásicos con los 34 campeones del mundo de
clubes de la lista del usuario, comprobando antes que no estuvieran ya.

## Duplicados

Ya estaban en las seis ligas existentes, con el mismo año y club:

| Pedido | Equipo | Liga |
|---|---|---|
| 2006 Al Ahly | 83588 | Clubes Clásicos 1/7 |
| 2007 Urawa Red Diamonds | 83590 | Clubes Clásicos 6/7 |
| 2013 Atlético Mineiro | 83596 | Clubes Clásicos 1/7 |

Se dejan en su liga actual; no se duplican en la 7/7. Los otros 31 entran en la
liga nueva.

## Liga nueva

- Nombre: **Clubes Clásicos 7/7** (se renombran las seis anteriores a 1/7..6/7).
- Competición: cid **4260**, código FL_CLASSIC_CLUBS_7.
- Regulación: **36093**, tipo liga, 31 equipos, grupo 12.
- Slot de menú: **3149** (confgroups ... 3149:12), después de los slots de
  las otras ligas clásicas y fuera de los slots que usan las copas.
- Equipos nuevos: **93295..93325**.

El script tools/fl27_classic_clubs7.py lee
docs/research/data/fl27-clasicos-pedidos-7.txt, salta los tres duplicados,
elige cid/regulación/slot libres (incluyendo los ids de fl26cups.txt,
fl26cupfolders.txt, fl26cupconf.txt y los cup/ccup/rcal del mundo), clona cada
equipo que falta y escribe las dos copias de fl26world.txt.

Cada equipo nuevo se clona de la plantilla actual del mismo club (o de una
plantilla real del mismo país cuando la copia del mundo solo tiene relleno).
Necaxa y Pachuca usan plantilla mexicana real porque sus copias del mundo son
de relleno; el escudo sí es el suyo (77549 y 77557). Guangzhou Evergrande no
existe ya en las tablas: se usa la plantilla de un club chino y un escudo propio
(tools/fl27_assets/guangzhou_evergrande.png).

## Comportamiento clásico nativo

La 7/7 lleva exhibition=1: como los Classic Teams nativos, es para Kick Off y
exhibición y **no entra en una temporada de Master League**, así que sus
jugadores no envejecen ni se mueven en una carrera. Además el byte T_POOL de
cada equipo nuevo queda en 0x07: el nibble alto a cero (ningún grupo Other) y
el bajo en 7, la ficha que llevan los clásicos nativos y los CLASSIC EXTRA.

Las ligas 1/7..6/7 conservan su comportamiento actual (siguen siendo ligas de
carrera); solo la nueva 7/7 queda en modo exhibición. Si se quiere que las seis
anteriores también dejen de entrar en carrera, basta añadirles exhibition=1
en sus líneas league.

## Respaldo y pruebas

Respaldo: D:/FL27-backups/classic-clubs7-20261214-121224 (tablas y los dos
fl26world.txt). La 7/7 se verifica con:

    python tools/test_classic_clubs7.py

También arranca FL27 con Sider: fl26joindll registra 2992 ligas y 18 solo de
exhibición (una más que antes), fl26confgroups pasa a 3014 slots y
fl26comptab mapea 36093 -> row ... slot 3149. Hay que reiniciar el juego para
que Sider recargue el mundo y los escudos.
