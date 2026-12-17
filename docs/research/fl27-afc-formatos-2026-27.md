# Copas AFC: formato real 2026-27 y lo que hay en FL27 (14/12)

Fuente: artículos 2026-27 de en.wikipedia.org (ACL Two, Challenge League, ACL Elite) y
the-afc.com, leídos el 14/12/2026. Los grupos salen de un resumen automático: contrastar
antes de cargar altas.

| Copa | Real | FL27 hoy |
|---|---|---|
| Elite | previa 4 cruces; 2 tablas de 16, 8 partidos; 8 por región a octavos | Fase de liga igual; en LM sin previa |
| Champions League 2 (2285) | previa 3 cruces; 8 grupos de 4 ida y vuelta; octavos, cuartos y semis ida y vuelta; final única | 8 grupos de 4; sin previa en LM |
| Challenge (2292) | previa; 5 grupos de 4 (3 Oeste, 2 Este) a una vuelta; cuartos y semis ida y vuelta; final | 8 grupos de 4 (32 clubes) |

## Previas (una sola partida)

- Elite: Al Jazira–Al-Ittihad, Pakhtakor–Al-Hussein, Gangwon–Gamba Osaka, Adelaide–Công An Hà Nội.
- Two: East Bengal–Al-Arabi, Arkadag–Goa, Persib–Manila Digger. Los perdedores pasan a la Challenge.

## Grupos

- Two: A Al Wahda, Al-Kuwait, Nasaf, Al-Khaldiya · B Al Jazira, Arkadag, Al-Muharraq, Gol Gohar ·
  C Al Taawoun, Al-Rayyan, Al-Nahda, Al-Faisaly · D Al-Shorta, Al-Hussein, Al-Seeb, East Bengal ·
  E Persib, FC Seoul, Melbourne Victory, Viettel · F Lion City, BG Pathum, Adelaide, Tai Po ·
  G Machida, Shanghai Shenhua, Svay Rieng, Tampines · H Gangwon, Phnom Penh Crown, Kitchee, Kuching.
- Challenge: A Al-Ansar, Al-Ittihad Ahli, Ahal, Paro · B Homs Al-Fidaa, Nejmeh, Istiklol, Al-Arabi ·
  C Al-Qadsia, Fortis, Goa, Regar-TadAZ · D Borneo, Tainan City, Yangon United, One Taguig (retirado) ·
  E Manila Digger, Shan United, Kasuka, Hang Yuan.

## Challenge: instalada el 14/12, sin ver en partida

`python tools/fl27_afc_challenge.py JUEGO SALIDA` deja en SALIDA la base (2292 con 20
clubes y 5 grupos, 2293 con 8), los dos fl26world.txt y fl26cupmode.txt. Van con las DLL
(`acgl_*`: vuelta única y, en LM, 12 del Oeste a A-C y 8 del Este a D-E). Respaldo `D:\FL27-backups\afc-challenge-20261214-085421`; copia en
`D:\FL27-work\afc-20261214`. En Modo Copa sortea el juego, sin separar zonas.
Solo vale para carreras nuevas. Sin ver en partida: sorteo de 5 grupos, calendario y cuartos.

## Previas en Liga Master (14/12, sin ver en partida)

`lpre` ya admite regulaciones de 1024 o más mientras sus cruces quepan en 16 bits.
`tools/fl27_afc_prelims.py` añade las de Two (reg 3233, 3 cruces) y Challenge (reg 3234,
9 cruces): un partido, día 225; la fase de grupos se rellena el día 227.

Con el mismo cambio quedan activas las previas ya escritas de Sudamericana, CAF y
Libertadores. Fuera: la de reg 2280, que apunta a la copa 2289, inexistente en el mundo.
La Elite sigue sin previa: arma su campo al empezar la temporada.


## Panel de sorteo (14/12)

La Copa Challenge abre la plantilla de ocho grupos (cid 5) y el juego dibujaba las
ocho cajas aunque la competición solo tiene cinco grupos sorteados. league_hide_from
oculta desde la caja 5 en cid 1810, de modo que el sorteo muestra A-E y no las tres
cajas vacías. Es presentación: no cambia grupos, altas ni calendario.


## AFC Champions League Two en el panel del Elite (14/12)

La Two sigue con sus ocho grupos de cuatro, pero el sorteo usa ahora la misma
película privada del Elite (fl27acl2.bin, derivada de la de Elite) y la misma
familia de dibujo: ocho cajas de cuatro clubes en cuatro columnas y dos filas.
Cada caja se titula Grupo A-H. La variante de pantalla es 3176; la ruta de la
copa no cambia ni sus grupos. acl2_boxes oculta las filas 4-15 de cada panel y
solo dibuja los 32 clubes del sorteo. El Elite conserva su propia variante.
