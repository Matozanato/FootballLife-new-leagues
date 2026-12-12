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

## Diseño inicial AFC Champions League Elite (270/271; sustituido el 11/12)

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

## 11/12/2026 · Fusión con AFC Champions League Elite nativa

Instalada en FL27 copia (2). Respaldo de los doce archivos: `D:/FL27-backups/acle-20261211-222857`.
Para restaurar con FL27 cerrado: quitar el prefijo hasta el primer guion y devolver cada
archivo a modules, a la raíz de _FL26Fusion o a common/etc/pesdb según su prefijo.
Las DLL que estaban en uso se renombraron a *.acle-20261211-222857.old. Iniciar de nuevo
con FL 2027 start.exe. La sesión anterior seguía en ejecución durante la instalación.

- `tools/fl27_afc_elite.py --root <_FL26Fusion> --dll <ruta/fl26confgroups.dll> [--apply]`
  espera las tres DLL compiladas juntas y la base anterior. Las dos versiones de fl26world.txt
  difieren en fechas y ccup: se transforma cada una por separado.
- 32 originales de cid 8 recuperan las 83 inscripciones de las copias en 16 ligas y sus copas,
  preservando orden e id de fila. Las copias siguen en Team sin competir. Se actualiza fans.
  El filtro de Select Team omite el slot 70 al encontrar # fl27-acle-slot70-off en fl26cupconf.txt.
- CupSelect: una fila 8/2063, Clubes → AFC → Mayores. Las antiguas 4075 y 4076 salen de
  los catálogos; se conservan datos 270/271 para no reciclar identificadores. El motor instalado
  no exportaba fl26_swiss_tcup. No se depende de esas líneas para ejecutar la Elite.
- Reg 15 y réplicas 1039/2063, 16 por zona. Se conservan las otras seis filas antiguas;
  la tabla de fases de Modo Copa sólo apunta a dos. El pintor prepara cuatro cajas de cuatro
  por zona cuando ambas están en la misma página. ASSIGN usa el campo inicial ordenado; si el
  usuario no figura, sustituye al último de su liga en las 13 representadas, o a la última
  plaza oriental si no hay correspondencia. La previa nativa puede diferir del campo efectivo.
- LM: 32 líneas uefa con destino 5. La firma de las ligas y sus posiciones activa el motor.
  Primer año: plantel del diseño anterior. Después: puestos de las tablas guardadas,
  con el orden de siembra de la liga como respaldo. Los cupos reflejan esta edición, sin previas.
- fl27acle.h y fl26swiss.c: cada zona enfrenta dos bloques de ocho en rotación (frontera
  entre asociaciones). 64 partidos por zona, cuatro locales y cuatro visitantes, ocho rivales
  distintos. No replica un sorteo aleatorio. Las dos tablas deben tener 16 clubes y ocho
  partidos por fila. Reg 16: 1–8, 2–7, 3–6, 4–5 en cada zona a ida/vuelta;
  cuartos cruzados entre regiones, semifinales y final a partido único. Emparejamientos desde
  cuartos prefijados. Días Copa 62..90 cada cuatro, 95/102/109/114/119; LM 256/284/298/
  305/326/340/38/45 y 59/73/112/116/120.
- Pruebas: test_cupmode (alta, usuario externo, fecha y rechazo de duplicado), test_season_sum
  (calendario y octavos), test_first_afc y recorrido de 1049 hojas OK. test_confgroups:
  36 controles; segunda parte sin base de referencia. Relectura instalada: cero inscripciones
  de copias; los 32 participantes de la primera edición pertenecen a sus ligas.
- Pendiente en juego nuevo: buscar ACLE: en Sider y fl26cupmode.log, comprobar slot, cajas,
  avance por las ocho jornadas y 23 partidos KO, calendario al cruzar enero, usuario y segundo
  curso de LM. No confundir carga de DLL con prueba jugable.
