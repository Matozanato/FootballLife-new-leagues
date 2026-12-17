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

## Cuadro fijo en el sorteo (13/12)

La Intercontinental ya no abre la pantalla de grupos de la AFCON (cid 36). El
cid 1 se desvía a la familia de sorteo 5 y a la variante 3174, que carga
fl27ic.bin: cinco cajas de dos filas.

- Caja 1: AFC - OFC (camino 2-1).
- Caja 2: CAF - Ganador 1 (camino 0-6).
- Caja 3: CONMEBOL - CONCACAF (camino 3-4).
- Caja 4: Ganador 2 - Ganador 3 (Challenger, 7-8).
- Caja 5: Ganador 4 - UEFA (final, 9-5).

Los seis clubes salen de nations 1 y se colocan con ic_place según su
confederación: CAF 0, OFC 1, AFC 2, CONMEBOL 3, CONCACAF 4, UEFA 5. Los cuatro
puestos de ganador son registros sintéticos "Ganador 1..4" (ids 0x3ff0-0x3ff3)
que devuelve acle_draw_record. No hay sorteo aleatorio: el cuadro lo fija el
camino y lo crea ic_play; el OK solo confirma. Una página, sin L/R. El resumen F consulta las rondas ya creadas.

Generar el panel con python tools/fl27_ic_draw.py GAME staging/modules/fl27acle.
Instalar fl26cupmode.dll, fl27acle.lua, fl27icteams.txt y fl27acle/fl27ic.bin. Respaldo
D:/FL27-backups/icdraw-1797221192842. Prueba: test_cupmode.py dibuja cinco
paneles de dos filas y los cuatro "Ganador"; el motor ya probaba el camino.

La maqueta de tools/fl27_festival.py permite comprobar los cruces antes
de conectar el controlador nativo CompeKnockout. No reemplaza tournament.bin.

## Llave completa antes de jugar (14/12)

El registro «IC: no page id» con groups=NULL corresponde al sorteo real sin
grupos. La variante 3174 presta al dibujante cinco cruces y una página temporal
y restaura los vectores originales. fl27icpath.h es la ruta compartida con
Swiss. El AP2 une los cinco cruces con cuatro conectores de tres tramos.
Las diez filas se resuelven antes del alta de temporada: seis nombres del
Team.bin instalado y cuatro referencias a vencedores. Solo el usuario lleva mando.

Entrar por Copa Intercontinental FIFA (1), no por Final Intercontinental FIFA
(54, solo dos clubes). Comprobar «Intercontinental layout ... 5x2» en Sider y
«IC: bracket rows=3ff» en CupMode; la máscara acredita diez consultas, no la
visibilidad ni el color de las líneas. La prueba simula la página vacía,
PSG y otro campeón UEFA elegido por el usuario.

## Avance, título y conectores (14/12, tarde)

- Con el usuario en la final no había partido suyo en la agenda hasta acabar el
  Challenger, y el hub no avanzaba (hipótesis por los registros: días 62 y 69
  creados, 76 y 83 nunca). `ic_advance` crea ahora al empezar el cruce de
  entrada del usuario con un rival provisional (primer club de la otra rama);
  `ic_play` escribe el ganador real en el partido no jugado. Hasta entonces el
  calendario y Fase eliminatoria muestran el rival provisional.
- La caja 2 se titula «2 Africa-Asia-Oceania» (cadena larga por puntero).
- Los conectores llevan color propio (multiplicar a cero, sumar blanco).
  Sin confirmar en partida, igual que el avance. Empezar una Copa nueva.


## Reserva de las cinco fechas e Info por fases (14/12)

El avance provisional del usuario crea su final con un rival supuesto para que
el hub tenga un partido al que avanzar. Para que el resto de la llave se simule
de verdad, cada tick del dia reserva las cinco plazas desde el dia 0 con el club
vacio del juego: asi existen los partidos del 62, 69, 76 y 83 aunque el usuario
este sembrado en la final. Al terminar cada ronda, ic_play escribe el ganador
real en el partido aun no jugado (sustituye el rival provisional o el hueco);
nunca toca un partido jugado. Diagnostico: «IC tick day ... advance=... final=1»
y «Intercontinental stage ... opponent set». El periodo de pruebas cubre
ic_advance, el respaldo de fechas y el rechazo a reemplazar un partido jugado en
test_season_sum; el registro real debe confirmar los cinco partidos creados y la
simulacion de la Challenger antes de la final.

En Informacion del torneo, para la regulacion 1 en Modo Copa, kolist_test
responde lista en vez del arbol nativo y kct_handler rotula las rondas:
«Fase 1», «Fase 2 y 3», «Fase 4» y «Final». ic_pages usa cuatro paginas (1, 2, 1
y 1 cruces) y kcpg_break agrupa los dos partidos del dia 69 en la pagina de las
fases 2 y 3. Se conserva el overlay F para el resumen de fases. Falta verlo en
partida.


## Corrección de conectores y programa con rivales provisionales (14/12 bis)

Los 12 conectores usaban el símbolo de la plate de sprite 17 (id 14) insertado
en sprite 22, donde ese símbolo no existe; por eso no se dibujaban aunque el
color y los flags estuvieran presentes. Ahora copian el símbolo local de la
celda rect de sprite 22 (id 3) y llevan flag 0x652e con nombre propio icline_i y
color gris claro e6e6e6, como una plate coloreada de entryMemberList.bin.

La reserva con el club vacío 0xffffffff en la Challenger hacía fallar la creación
del partido del día 76 y dejaba la confirmación del sorteo sin avanzar. Ahora
ic_reserve rellena los puestos futuros con ic_guess (clubes reales de la ruta);
todos los partidos se crean con equipos válidos y, al conocerse los ganadores
reales, ic_play los sustituye en el partido no jugado. El diagnóstico sigue
siendo «IC tick day ... advance=... final=...» y «Intercontinental stage ... opponent set».
