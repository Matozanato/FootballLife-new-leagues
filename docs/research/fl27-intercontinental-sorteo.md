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

## Revisión de Fusion (13/12)

El registro de CupSelect muestra que se abre cid 1 como cid 36 y se toman
55 slots del filtro. Es una vista previa anterior a ASSIGN. El calendario
de cinco cruces no controla esas cajas. No hay evidencia de que el bit 28
de +0x308 quite el tercer puesto; se retiraron las escrituras especulativas.

La lista conserva sus índices originales para no intercambiar confederaciones:
CAF, OFC, AFC, CONMEBOL, CONCACAF y UEFA. Para nuevas ediciones la primera
pareja es 2 contra 1, después 0 contra el ganador. El otro lado empieza en
3 contra 4. Ambos ganadores juegan Challenger y el vencedor recibe a 5.
Se valida una plaza por confederación y la presencia del usuario antes de
pedir el calendario. No se reescribe la regulación al consultar una partida.
No migrar cuadros en curso que ya enfrentaron a CAF y OFC.

La maqueta de tools/fl27_festival.py permite comprobar los cruces antes
de conectar el controlador nativo CompeKnockout. No reemplaza tournament.bin.
