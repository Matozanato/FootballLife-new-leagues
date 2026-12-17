# Mundial Sub-15 · Fusion

Ejecutar `python tools/fl27_festival.py "<SiderAddons>" Fusion.html`.
Lee Team.bin, fl26world.txt y fl26cupnations.txt. Maqueta local sin datos de partidas.
El sorteo aleatorio es una simulación; los cinco bloques de origen se conservan en disco.

- 759–763: 8+8+8+5 grupos de seis y tres de cinco. Cuatro páginas de ocho
  en orden A–AF, con I/V/AA de cinco. 465 encuentros en cinco jornadas.
- 764–769: un puesto por categoría. A–E: 32; F: 29. Tres pases directos
  propuestos para F. 90 dependencias de puestos en el fichero original.
- Referencia: [Wikipedia, 2026 FIFA U-15 World Cup & Festival, revisión 1388632385](https://en.wikipedia.org/w/index.php?oldid=1388632385), grupos K y W. Baréin (82019) ocupa K4; Bahamas (82403) permanece en W6. Los 32 grupos de la fuente suman 189 participantes distintos.

## Parche posterior al ZIP del 12/12

Ejecutar `python tools/fl27_fix_u15.py "<SiderAddons original>" "<salida vacía>"`.
El manifiesto y los ficheros de worlds/fl27-20261212 son la instantánea anterior.
El generador prepara dos fl26world.txt, fl26cups.txt, fl26cupfolders.txt y
CompetitionRegulation.bin. Instalar juntos con fl26swiss.dll de esta revisión.

Los masters 759–763 pasan a 3831–3835 para dejar intactas las ligas 1783–1787
y 2807–2811. Las 32 filas usan master + 1024 × (índice + 1), con padre e índice
explícitos. ko=master en esas cinco fases permite al cargador identificar
invitados y fechas sin avanzar a una eliminatoria local. A–F apuntan a las
regulaciones 764–769 y sus 189 entradas usan las nuevas filas, no los antiguos
ids de otro mundo. No se migran partidas iniciadas con los ids anteriores.

Arranque del 13/12: Swiss acepta los cinco bloques y las cinco fechas de cada
uno, y las categorías A–E. La 769 sigue fuera porque 29 no es potencia de dos.
El arranque no demuestra que Información permita recorrer los 32 grupos ni
que las 465 fechas de partido se hayan jugado. Validar en una edición nueva.

## Entrada única de Modo Copa (13/12)

Sobre la instalación migrada, ejecutar `python tools/fl27_u15_menu.py SiderAddons staging`.
El catálogo y las carpetas exponen solo 3172/3831, en Selecciones → Global → Sub 15.
Las otras fases son internas. Desplegar también fl26cupmode, fl26confgroups,
fl26swiss y su Lua. Iniciar una edición nueva. Los 32 grupos siguen el orden
publicado; el equipo elegido conserva su plaza. En el módulo de Sider fl26swiss,
U abre la consulta, flechas cambian grupo o bloque, Fin muestra AF y C alterna
entre grupos y categorías. Es una consulta de Sider, no la pantalla nativa de Información.

Swiss espera 189 filas distintas con los partidos de grupo completados. La llave
se reconstruye desde los resultados; fl27festival.h determina los cruces y los
destinos de ganadores y perdedores. F recibe 29 sextos: T, G y F pasan directamente.
Las pruebas simulan resultados y registro. En el arranque real se cargaron los
cinco bloques y la 769 con 29 participantes. Falta evidencia de una partida completa.

## Sesión incompleta al confirmar (13/12)

El primer intento real de 3172 cargó 3831 y ocho hijos. La selección de equipos
filtraba 189 plazas, pero ASSIGN no encontró el primer grupo del segundo bloque
y la ruta genérica registró 8×4. Los cinco padres y sus 32 hijos deben compartir
el cid 3172 en CompetitionRegulation.bin; se mantienen los ids de regulación.
fl27_u15_menu.py genera también esta tabla. FL27_U15_REGULATIONS apunta a la tabla
WESYS para que test_cupmode.py filtre la sesión por cid: 9 filas antes, 37 después.

La vista temporal usa ocho paneles por página (dos mitades de cada grupo),
empieza en el bloque del usuario y cambia al cambiar la página o la composición
del sorteo nativo. Se conserva el reparto publicado, no se vuelve a barajar.
El test de dibujo usa un renderer simulado. Validar en una Copa nueva con
fl26cupmode.log: U15: page, single draw y START; en sider.log buscar la lista
de la temporada. Las partidas anteriores no se reconstruyen.

### Navegación L/R (13/12)

La página ya no depende de cambios en los clubes de la pantalla genérica.
L/R del teclado o LB/RB de XInput recorren las ocho páginas en ambos sentidos
sin reasignar equipos. El título indica grupo, mitad y página. El último registro
anterior al cambio mostró la página 8/8 con 24 consultas de equipos.

### Revisión con captura de 8/8 (13/12)

La primera vista mostraba AC y AD partidos en horizontal y mandos sin equipo.
Ahora cada columna lleva el mismo grupo arriba y abajo; draw_rows limita las
filas visibles a las que se dibujan (67 vacías en las ocho páginas). Se consulta
el adaptador XInput 1.3 del juego antes del de Windows, los cuatro puertos y
dos callbacks de pantalla. Entradas: L/R, izquierda/derecha, RePág/AvPág,
LB/RB, gatillos o cruceta. En Sub-15 repetir sorteo avanza sin alterar clubes.
Diagnóstico: draw input ... frame=60, direction y rendered; la mera instalación
de los punteros no prueba que se haya recibido un botón.

### Una tabla por grupo (13/12)

Referencia: [Wikipedia en español](https://es.wikipedia.org/wiki/Copa_Mundial_y_Festival_de_F%C3%BAtbol_Sub-15_de_2026).
Las tablas A–AF suman 189: 29 de seis e I, V y AA de cinco. La sesión anterior
confirmó START con 189 selecciones y 32 grupos activos; aquí cambia la presentación.

Generar el recurso privado con python tools/fl27_u15_draw.py GAME staging/modules/fl27acle.
La variante 3172 carga fl27u15.bin con cuatro paneles visibles y seis filas
c_team_0..5 por panel. Se dibujan cuatro grupos por página, del A al AF. Si no
existe la sexta fila se conserva el modo compatible con dos paneles por grupo.
Comprobar en sider.log «U15 layout ... 4x6» y en fl26cupmode.log «4 panels».
Se verificaron AP2 recompuesto, selección Lua, 32 encabezados y tres huecos
ocultos con el renderer de prueba. No se importan resultados al sorteo.
