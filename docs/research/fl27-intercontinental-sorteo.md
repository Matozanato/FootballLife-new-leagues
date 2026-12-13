# Intercontinental: sorteo, siembra y calendario (13/12/2026)

## Lo que ya funciona

- Copa 1 (`Copa Intercontinental FIFA`) usa el kcup de fl26swiss: seis clubes y cinco
  eliminatorias (apertura, African-Asian-Pacific, Derby of the Americas, Challenger, final).
- `fl26_cupmode_ic_place` siembra por confederación: UEFA (2) -> plaza 5 (final),
  CONMEBOL (4) -> 3, CONCACAF (6) -> 4, AFC (3) -> 2, CAF (5) -> 0, OFC (7) -> 1.
- Registro real: `Intercontinental: user 77932 confed 2 takes place 5 (final)`,
  `draw: reg 1 prepared 6 clubs, user at 5` y `debut stage 5, ready=1`. La siembra en la
  final sí ocurre en el ASSIGN.

## Causas de lo que falla

1. **Pantalla equivocada.** `cup 1 (cid 1) goes to the draw screen as cid 36`: la copa se
   clonó de la 46/46 y abre la pantalla de grupos (cid 36), no una llave. Por eso el
   camino de la imagen no se ve y la plaza 5 no se distingue.
2. **Fechas sin tender.** `dates: reg 1's case at 0x157f86f is not as expected`: el case
   del calendario para la regulación 1 en FL27 empieza `48 89 74 24 48 48 8d 35 ...`,
   distinto de `CASE_HEAD`; el stub de fechas no se instala y el hub no recibe los días.
   El kcup sí escribe los partidos (días 62, 69, 69, 76, 83), pero el calendario del hub
   queda con las fechas del juego.
3. **Tercer puesto.** Viene de la fila de fase nativa de la copa 1 (rondas del bracket
   original). El bracket nativo se salta (`FIFA: reg 1 reserved ...`), pero la fila de
   fase conserva esa ronda. Hay que quitarla de la fila (rondas) o no dibujarla.

## Plan

- Abrir la copa 1 en una pantalla de llave (o AP2 propio de cinco cruces) con el camino
  de la imagen; mantener la plaza 5 marcada como final.
- Adaptar el case de fechas de la regulación 1 (nueva firma) para que el hub reciba los
  días 62..83 y "Avanzar tiempo" funcione.
- Quitar la ronda de tercer puesto de la fila de fase antes de tender el bracket.
- Verificar en Copa nueva: usuario UEFA en la final, cinco cruces, sin tercer puesto,
  avance de día y segunda temporada.

## Correcciones aplicadas (13/12, 17:35)

- **Tercer puesto**: la marca es el bit 28 de `rec+0x308` de la regulación
  (`docs/research/research-findings.md`). `on_teams` lo quita en la regulación 1
  en Modo Copa y lo registra como `third place removed (reg 1)`.
- **Diagnóstico del kcup**: `fl26_swiss_ic_user_tick` ahora registra por qué no
  crea los cruces (regulación 1 ausente o día fuera de 0..83).

El cuadro nativo (`tournament.bin`, "Tabla del torneo") muestra los seis clubes y
las cajas de Final/Tercer puesto. Para que las cinco eliminatorias aparezcan hace
falta que el kcup cree sus rondas al abrir la pantalla; el diagnóstico dirá si el
tick se salta por el día o por la regulación.

## Sorteo propio de Champions y Europa en Modo Copa (13/12, 17:46)

`league_sort` (fl26cupmode.c) reordena una sola vez los 36 clubes de la fila nativa
(1027/1029) que la pantalla ya lee, con Fisher-Yates y semilla de `GetTickCount`.
La guarda es el hash del campo, así que mover el cursor no re-sortea. Solo cid 2 y 3;
AFC (cid 8) sale antes por `acle_boxes` y no pasa por aquí. El tercer puesto también
se quita al abrir la Tabla del torneo (`third place removed at the tournament table`).
Verificado offline: test_cupmode completo, recurso AFC intacto (378BC8B0750E1EB7).
## Siembra y cruces al abrir la Tabla (13/12, 18:20)

`build_knockout` para la regulación 1 ya no depende de que la copa se haya
inicializado en START: al abrir la Tabla del torneo lee los seis clubes de la
regulación, aplica `ic_place` (UEFA -> plaza 5, final; CONMEBOL -> 3; CONCACAF ->
4; AFC -> 2; CAF -> 0; OFC -> 1), los escribe de vuelta, borra el bit 28 (tercer
puesto) y pide al kcup los cinco cruces. Sirve también para partidas cargadas.

El panel sigue siendo el nativo `tournament.bin` (4 plazas visibles + Final +
tercer puesto). Para reproducir el camino de la imagen hace falta un AP2 propio
con cinco cruces; el texto de cada cruce lo pone el juego desde las rondas, no el
recurso, así que el trabajo pendiente es el enlace de datos, no solo el dibujo.
