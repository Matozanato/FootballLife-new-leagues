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

## Challenge: estado

Hecho: `acgl_round8` (fl26swiss.c) da los cuartos cuando la copa de grupos tiene 5 grupos:
tres primeros del Oeste y su mejor segundo; primeros y segundos del Este; sin cruzar
regiones. Queda inerte hasta cambiar los datos.

Falta: regulación de grupos a 20 clubes y eliminatoria a 8, `groups=5` y a una vuelta en
fl26world.txt y fl26cupmode.txt, pantalla del sorteo de 5 grupos, y comprobar que las semis
respetan el orden de los cuartos.
