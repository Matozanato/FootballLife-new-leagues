# FL27: barrido visual (emblemas, banderas, escudos y Classics) — 15/12/2026

Petición: completar la mayor cantidad de recursos gráficos (logos de copas y sus
carpetas, logos de ligas y escudos de equipos, tamaños pequeños para sorteos),
escudos de los Clubes Clásicos según su año, mejorar banderas que se veían mal y
hacer el dorado de las banderas clásicas un borde fino (grueso, no ancho), sin
tintar ni cambiar los colores reales de la bandera (p. ej. Argentina).  También
se pidió el último escudo de PES United (PES Theorist wiki) y banderas de mejor
calidad para 317 (San Pedro y Miquelón), 319 (Crimea) y 320 (Saba).

## 1. Emblemas: 100 % de los cid referenciados

`tools/fl27_emblem_sweep.py --root <livecpk> --apply` encontró **494 cid sin
emblema** de **5.044 referenciados** (competiciones, ligas, catálogo de copas,
carpetas de copas, emblemas de grupo/carpetas de país).  Se rellenaron:

- **290 de fuentes reales**: 86 de `Data/dt15_x64.cpk` (logos nativos del juego,
  con todas sus variantes, incluidas `_s1/_s2` si existen), 196 del mundo estable
  `D:/Fusion/stable1806` y 8 de `_FL26ArgentinaPack.old`.
- **97 copias de torneo madre**: fases del Mundial Sub-15 (por categoría A-F o
  Mundial Sub-15), AFC Asian Cup/Qualifying, Eurocopas/Africanas/Asiáticas
  juveniles, Mundial 2026, AFC Champions League Elite - Liga, fases de grupos de
  los Mundiales juveniles, Final Intercontinental, Torneo de Toulon, etc.
- **107 placeholders propios** con `mkemblems.py` (escudo de color con iniciales):
  sobre todo las 86 ligas inglesas nuevas (niveles 9-11 y condados) y algunas
  copas/fases sin arte local; todos con las 6 variantes.

Todos los cid referenciados tienen las **6 variantes** `_l/_ll` (256/512) y
`_b_l/_b_ll` (fondo claro) y `_w_l/_w_ll` (fondo oscuro), también para sorteos y
tablas.  Las 993 copas de `fl26cups.txt`/`fl26cupfolders.txt` tienen emblema;
en el árbol de Modo Copa la fila de carpeta usa el emblema de su copa.  No se
pisó ningún archivo existente.  Manifiesto:
`D:/FL27-backups/emblem-sweep-20261215-102102/manifest.tsv`.

## 2. Banderas de país

`tools/fl27_flags_sweep.py --root <livecpk> --apply`:

- **flag_100** (Saint-Martin) faltaba; se copiaron sus tres tamaños de
  `stable1806`.
- Las banderas sintéticas de CONIFA/No-FIFA **321-361** se sustituyeron por
  banderas reales de Wikimedia Commons (38 archivos fuente en
  `tools/fl27_assets/flags/<fid>.png`; descarga a 1024 px y montaje con el marco
  gris de `lbassets.country_flag` en 128/256/512).  Incluye 317 (San Pedro y
  Miquelón), 319 (Crimea) y 320 (Saba), pedidas aparte en mejor calidad.
- Para las 6 entidades sin bandera oficial descargable se dibujó una bandera
  sobria propia: 322 Irish Travellers (tricolor con rueda), 323 Rouet-Provence,
  325 Mariya, 327 Girl Power FA, 342 Ni-Wakati Sports FC y 352 SNBM.
- Resultado: las 355 `fid` usadas por equipos/ligas tienen los 3 tamaños; respaldo
  `D:/FL27-backups/flags-sweep-20261215-102919` (el segundo pase tras añadir
  317/319/320; el primero es `flags-sweep-20261215-102414`).

## 3. Banderas doradas clásicas (borde fino, colores intactos)

`tools/fl27_classic_flags.py` se actualizó al mundo nuevo (lee las carpetas 767
y 769 de `confsubteams 12`) y rehízo el marco:

- antes el dorado era un marco ancho (~4,5 % por lado) con brillo y velo blanco
  que alteraban el color de la bandera;
- ahora es un **borde metálico fino** (~2,2 % por lado: 3 px a 128, 6 a 256, 11 a
  512), con dos hairline oscuros y sin velo, sin blanco de fondo y **sin tocar
  los píxeles interiores de la bandera**.  La bandera real se toma de
  `flag_<fid>_ll.png` (Argentina queda con su celeste/blanco y sol originales);
  Yugoslavia y URSS siguen dibujadas.
- Se regeneraron las 110 selecciones (102 de Country Clásicas + 8 de Classics
  Siglo XX).  Respaldo `D:/FL27-backups/classic-flags-20261215-102551`.
  `test_graphics_sweep.py` comprueba con una bandera sólida que el centro
  conserva exactamente el color original.

## 4. Escudos de Clubes Clásicos por año

`tools/fl27_classic_year_crests.py --root <livecpk> --apply` usa el historial de
FootyLogos (fichas ya descargadas en `tools/fl27_assets/classic_crests/footylogos.json`):
para cada equipo `AAAA Club` de la carpeta 766 elige la variante histórica cuyo
periodo incluye el año; si la versión actual ya era la de ese año (`since` <=
año) se queda como estaba.  Los SVG históricos se rasterizan con Chrome headless
y los masters de 512 px quedan en `tools/fl27_assets/classic_crests/masters/`.

- **38 de 143** equipos (21 clubes) cambiaron a su escudo histórico: AC Milan
  1969/1989/1990, AS Roma 2001, Ajax 1973/1995, Al-Nassr 2000, Atlético 2010/2014,
  Bayern 1974/1976/2001/2013, Deportivo 2001, Barcelona 1992/1997, Inter
  1965/1998/2010, Juventus 1985/1996/2003/2015, Liverpool 2005/2008, Man City
  2012, Man United 1968, Mónaco 2004, Napoli 1987/1989, Lyon 2008, Marsella 1993,
  PSG 2013, Real Madrid 1956/1958/1960, Lazio 2000 y Wolfsburgo 2009.
- Los 105 restantes conservan el escudo actual porque FootyLogos no tiene una
  variante histórica de ese año (muchos clubes sudamericanos, africanos y
  asiáticos no tienen historial allí) o porque su escudo actual ya coincide con
  el del año.  No se inventan escudos falsos para esos casos.
- Respaldo `D:/FL27-backups/classic-year-crests-20261215-102805`.

## 5. Escudos de Marcas Clásicas (40) y PES United

Los 40 equipos de la carpeta 768 tenían todos el mismo archivo (la bandera de
Francia, resto de un pase de banderas).  `tools/fl27_brand_crests.py --root
<livecpk> --apply` crea 40 escudos distintos:

- 24 marcas con logo de FootyLogos (Nike, Adidas, Puma, New Balance, Umbro,
  Kappa, Joma, Macron, Castore, Hummel, Le Coq Sportif, Under Armour, Mizuno,
  Errea, Lotto, Diadora, Kelme, Uhlsport, Mitre, Penalty, Topper, Givova, Jako,
  Capelli) en roundel con anillo y disco de contraste;
- 15 marcas sin logo en FootyLogos con roundel propio de nombre/iniciales y
  estrella;
- **PES United** usa directamente su **último escudo (2008-2020)** de PES
  Theorist (`Logo_of_PES_United_(2008-2020).png`, 512 px RGBA, descargado vía
  la API de Fandom y su imagen), guardado en
  `tools/fl27_assets/brands/pes-united.png`, sin roundel.

Respaldo `D:/FL27-backups/brand-crests-20261215-103552`; logos fuente en
`tools/fl27_assets/brands/`.

## Pruebas y estado

- `python tools/test_graphics_sweep.py`: OK — 5.044 emblemas referenciados con
  las 6 variantes; 355 banderas usadas completas y flag_100/321-361 presentes;
  48.202 equipos activos con escudo; 40 Marcas Clásicas distintas; 143 Clubes
  Clásicos con 38 históricos (y casos AC Milan, Real Madrid, Bayern y Ajax
  distintos entre años); 110 banderas doradas, color interior intacto y borde
  fino.
- `python tools/test_confgroups_dll.py` (150 C + exe/cargador, 72 checks),
  `test_confgroups.py` (36), `test_classic_lists.py`,
  `test_selection_lists.py` y `test_sub_selection_lists.py`: OK.
- Instalado en `D:/SP Football Life 2027 - copia (2)/SiderAddons/livecpk/_FL26Fusion`;
  solo cambian imágenes (no hace falta tocar tablas ni mundo).  Reiniciar el
  juego/Sider para recargar texturas.
- Pendiente de ver en pantalla (no se lanzó el juego en esta tarea): logos nuevos
  en menús, sorteos y Modo Copa, escudos históricos de Classics, banderas
  doradas finas, banderas 317/319/320 y escudos de marcas/PES United.


## Corrección 15/12/2026: PNG paletizados (por qué seguían faltando copas y competiciones)

El livecpk del juego solo pinta los PNG sueltos de emblemas/escudos/banderas en
**RGBA de 8 bits (colortype 6)**; los copiados de `Data/dt15_x64.cpk` y de algunos
mundos fuente venían **paletizados (colortype 3, bit depth 8/1)** y el juego los
mostraba en blanco.  Por eso las copas/competiciones nativas (Champions, Europa,
Conference, copas nacionales...) seguían sin logo.

- `fl27_emblem_sweep.py`: `as_rgba8` convierte al copiar/crear; se convirtieron
  **388 archivos** de emblema (382 del barrido en 104 cid, incluido `dt15`, y 6
  heredados del cid 2087).  El cid 45 (Amistoso internacional) tenía los 6
  emblemas nativos en blanco; se le generó un placeholder propio.
- `flag/`: **1.116 archivos** no RGBA convertidos a RGBA en su sitio (933
  `flag_<fid>` usados y 183 escudos `e_<id>`; p. ej. selecciones/crest de
  Reunión 81924).  Lista de muestra: `D:/FL27-backups/flag-crest-rgba-converted-20261215.txt`.
- `fl27_flags_sweep.py` también convierte `flag_100` al copiarlo.
- `test_graphics_sweep.py` comprueba ahora que las 30.264 variantes de los 5.044
  emblemas y las 1.065 banderas usadas son PNG RGBA de 8 bits (7,6 s).  Resultado:
  OK; 5.044 emblemas referenciados sin faltas ni variantes no-RGBA.


## Corrección 15/12/2026: escudos de clubes que faltaban (900-910)

`Team.bin` tiene **48.874 equipos**; 48.863 tenían `e_<id>_r[_l|_ll].png` y
faltaban exactamente los **11 Classic Teams nativos 900-910** (Rainmakers,
Fireblast, Warmstorm, Powerball, Wildcats, Screambeem, Meanmachine, Predators,
Thunderstrike, Monsters y Titans Classics).  Sus tres tamaños estaban dentro de
`Data/dt15_x64.cpk` como PNG paletizados; `tools/fl27_native_crests.py --root
<livecpk> --apply` los extrae, los convierte a RGBA y los escribe (33 archivos).
Ahora los **48.874 equipos de Team.bin** tienen `_r`, `_r_l` y `_r_ll`; los 11
nativos 900-910 están en RGBA.  `test_graphics_sweep.py` comprueba los 48.874.

## Ampliación 15/12/2026: 61 escudos históricos más (Clubes Clásicos)

Tras el barrido FootyLogos quedaban **105 equipos** con el escudo actual.  Se
revisaron uno a uno: **22 ya eran correctos** (FootyLogos ya indicaba que el
escudo no había cambiado en ese año) y de los **83 restantes** se resolvieron
**61 con fuentes históricas verificables**; **22 conservan el escudo actual**
porque su escudo no cambió o no hay una variante histórica limpia.

- `tools/fl27_assets/classic_crests/extra_crests.json`: catálogo curado por
  id de equipo (periodo, fuente, archivo origen, URL y master).  Lo consume
  `fl27_classic_year_crests.py` después de FootyLogos; los 38 masters de
  FootyLogos no se tocan.
- Fuentes de los 61 nuevos masters (`masters/extra__<id>__<club>.png`, 512 px
  RGBA): **Logopedia** 48 (fichas cronológicas, con revisión visual y descarte
  de variantes/aniversarios/wordmarks), **WorldSoccerPins** 9 (versiones de
  alta resolución para Peñarol 1962-67/1987-90, Independiente 1983-87, River
  1993-98/2014-22, Sporting Cristal 1997-2018, Tigres 2015-16, Villarreal
  1995-2009 y Nacional 1988-89), **Wikimedia Commons** 2 (Al-Ahly 1952-2007 SVG
  y Once Caldas 2004-2009 SVG), **Wikipedia FR** 1 (ES Sétif 2014-2020) y
  **SeekLogo** 1 (Al Sadd 1999-2012 sin las estrellas doradas añadidas en 2012).
- Casos corregidos respecto al primer parseo automático de Logopedia:
  América de México 1987 (wordmark → escudo), Atlético Mineiro 2013 (variante
  centenario → escudo 2006-2016), Colo Colo 1991 y Santos 2011 y Pachuca 2017 y
  Auckland City 2014 (variantes → escudo principal), LDU Quito 2008
  (LDU-2008.png 2008-09), Palmeiras 1999 (1999-2002), Vélez Sarsfield 1994
  (bulldog 1996 → escudo 1994-97), Gamba Osaka 2008 (wordmark → escudo SVG),
  San Lorenzo 2014 (se descarta la ronda ASLA: el escudo actual del juego ya es
  el 2007-2015 que llevó en la final de la Libertadores 2014).
- **44 equipos conservan el escudo actual**: 22 confirmados por FootyLogos +
  15 con periodo abierto en Logopedia (Hamburgo, Atlético Nacional, Urawa,
  Corinthians, Internacional, Schalke, Sevilla, U. de Chile x2, Millonarios
  2017, Raja, Kashima, Al-Ain, Pohang, Sanfrecce) + San Lorenzo 2014 + Étoile
  du Sahel 2007 (escudo sin cambios desde 1956), TP Mazembe 2010 (el actual ya
  es el 2010-2015), Moghreb Tétouan 2014 (1991-2021), Olimpia 2002 (mismo
  emblema redondo; la camiseta del centenario añadía 1902-2002), Universidad
  Católica 1994 (escudo oficial CDUC) y Mamelodi Sundowns 2016 (el juego usa el
  diseño pre-2020; solo cambia el número de estrellas: 2 en el actual).
- Calidad: masters extra pasados por `square_im` a 512 RGBA; fondo blanco
  recortado en Al Sadd y Monterrey (JPG original de 440x608, se conserva su
  baja resolución); Espérance 2011 parte de 120 px de Logopedia.
- Aplicado a `SiderAddons/livecpk/_FL26Fusion`; respaldo en
  `D:/FL27-backups/classic-year-crests-20261215-120352`.
- `test_graphics_sweep.py`: OK — 144 Clubes Clásicos con 100 históricos
  (38 FootyLogos + 62 extra) y 44 con el actual; todos los masters existen y
  coinciden píxel a píxel con `e_<id>_r_ll.png`. (15/12/2026: añadido 2015 Santa Fe,
  id 116584, en la carpeta 766; su escudo es el actual y no tiene variante histórica;
  2018 Al-Ain corregido con su escudo 2014-2023 de una estrella.)
