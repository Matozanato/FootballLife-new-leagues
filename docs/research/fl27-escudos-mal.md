# FL27: escudos mal puestos (revisión del 10/12/2026)

Lista sacada del juego (`livecpk\_FL26Fusion`, 18 784 clubes): escudos que son una bandera o que
comparten imagen con un club de otro nombre. Guayaquil City (73482) y su sub-19 (81330) ya están
arreglados con el escudo de `Downloads\Logos`.

## Estado (10/12, tarde)

| Grupo | Qué se hizo | Herramienta |
|---|---|---|
| 1. Bandera en lugar del escudo | 31 clubes nativos: escudo del dt15, versión clara u oscura (la que se lee mejor en los dos fondos), en los tres tamaños del principal. 3 copias (CF Monterrey 66810, Club Racing 71927, São Paulo 83010) toman el de su gemelo. Sin fuente: Cádiz CF (4308) y The Old Boys (4971). | `fl27_placeholder_crests.py --from-variants`, `fl27_pack_crests.py` |
| 2. Clásicos «año + club» | Los 112 llevan el escudo de su club actual (tabla `CLASSICS`). | `fl27_placeholder_crests.py --classics` |
| 3. Círculos de tres letras | Sin fuente local; siguen así. | — |
| 4. Al-Saqer (76882) | No estaba mal: lleva el escudo del juego (halcón dorado de trazo fino, el mismo que el original de Fusion del 01/12; el pase de genéricos le quitó un «SAQ» provisional). Igual su Sub-17 y Sub-20. | — |
| Clubes con año en el nombre | 1922 Akşehir Spor Kulübü, 1976 FC Phoenix (y Sub-17/Sub-20) y 1908 Szentlőrinci AC son clubes reales, no clásicos: `--classics` no los toca y llevan su escudo real. | — |

Esos clubes nativos traen en el dt15 solo las versiones clara y oscura (`_r_w`, `_r_b`), que es lo que el
juego lee para ellos (ver `mkcrests.GAME_VARIANTS`), así que en el juego la bandera seguramente no se
veía; ahora el principal también es el escudo. Las selecciones quedan fuera: su bandera es su escudo.
Copias en `D:\FL27-backups\escudos-banderas-20261210-162309`.

## 1. Clubes con la bandera de su país en lugar del escudo (36)

- 120 Juventus FC
- 157 Gamba Osaka
- 193 Sporting CP
- 201 Birmingham City
- 211 EA Guingamp
- 237 Modena FC
- 238 Palermo FC
- 245 SC Heerenveen
- 251 FC Utrecht
- 336 Hellas Verona
- 389 Nottingham Forest
- 1196 KAA Gent
- 1237 Racing Club
- 1242 CA Rosario Central
- 1255 São Paulo FC
- 1261 Olimpia Asunción
- 1778 CF Monterrey
- 1929 Club Atlético Lanús
- 1945 Trabzonspor
- 2019 Zulte Waregem
- 2071 Randers FC
- 2078 LASK Linz
- 2450 América Mineiro
- 2460 Criciúma EC
- 2541 CD O'Higgins
- 2545 Huachipato FC
- 4123 FC Metz
- 4151 Columbus Crew
- 4308 Cádiz CF
- 4370 Grenoble Foot 38
- 4971 The Old Boys
- 5189 Slavia Prague
- 5317 Falkirk FC
- 66810 CF Monterrey
- 71927 Club Racing
- 83010 São Paulo Futebol Clube

Sin contar ML Default Europe/Latinamerica/Asia ni World Selection, que son equipos por defecto.

## 2. Equipos clásicos («año + club») con un escudo que no es el suyo (96 de 115)

Deberían llevar el escudo del club (p. ej. «2006 Colo Colo» el de Colo-Colo).


- 83535 1956 Real Madrid: bandera
- 83536 1960 Real Madrid: bandera
- 83537 1998 Real Madrid: bandera
- 83538 2002 Real Madrid: escudo de Suwon Samsung Bluewings
- 83539 2014 Real Madrid: escudo de Suwon Samsung Bluewings
- 83540 2017 Real Madrid: escudo de Al-Ain
- 83542 1992 FC Barcelona: bandera
- 83543 1997 FC Barcelona: bandera
- 83544 2006 FC Barcelona: bandera
- 83545 2009 FC Barcelona: bandera
- 83546 2011 FC Barcelona: bandera
- 83547 2015 FC Barcelona: bandera
- 83548 2014 Atlético de Madrid: bandera
- 83549 2004 Valencia: bandera
- 83550 1968 Manchester United: bandera
- 83553 2012 Manchester City: bandera
- 83554 2023 Manchester City: bandera
- 83555 1969 AC Milan: bandera
- 83556 1989 AC Milan: bandera
- 83557 1994 AC Milan: bandera
- 83558 2003 AC Milan: bandera
- 83559 2007 AC Milan: bandera
- 83560 1965 Inter de Milán: bandera
- 83561 1998 Inter de Milán: bandera
- 83562 2010 Inter de Milán: bandera
- 83563 1985 Juventus: bandera
- 83564 1996 Juventus: bandera
- 83565 2003 Juventus: bandera
- 83566 1987 Napoli: bandera
- 83567 2001 AS Roma: bandera
- 83568 2000 SS Lazio: bandera
- 83569 1974 Bayern Múnich: bandera
- 83570 1976 Bayern Múnich: bandera
- 83571 2001 Bayern Múnich: escudo de Honvéd
- 83572 2013 Bayern Múnich: escudo de Honvéd
- 83573 2020 Bayern Múnich: escudo de FC Zürich
- 83574 1997 Borussia Dortmund: escudo de Grasshopper Club Zürich
- 83575 1975 Borussia Mönchengladbach: escudo de Viktoria Plzeň
- 83576 1983 Hamburgo: escudo de Steaua Bucureşti
- 83577 1966 Peñarol: bandera
- 83578 1987 Peñarol: bandera
- 83579 1988 Nacional: bandera
- 83580 1989 Atlético Nacional: escudo de CD Guadalajara
- 83581 2016 Atlético Nacional: escudo de CD Guadalajara
- 83583 1987 América de Cali: escudo de River Plate
- 83585 1991 Colo Colo: bandera
- 83586 2002 Olimpia: bandera
- 83593 1995 Ajax: bandera
- 83594 2004 Arsenal: bandera
- 83595 2010 Atlético de Madrid: escudo de River Plate
- 83596 2013 Atlético Mineiro: escudo de River Plate
- 83597 2002 Bayer Leverkusen: bandera
- 83598 1968 Benfica: bandera
- 83599 2000 Boca Juniors: escudo de Kiyovu Sport
- 83600 2007 Boca Juniors: escudo de Kiyovu Sport
- 83601 2004 Bolívar: escudo de Difaa Hassani Jadidi
- 83602 2013 Borussia Dortmund: escudo de Difaa Hassani Jadidi
- 83603 2006 Chelsea: escudo de AS Forces Armées Royales
- 83604 2012 Chelsea: escudo de AS Forces Armées Royales
- 83605 2006 Colo Colo: escudo de Zamalek Sporting Club
- 83606 2012 Corinthians: escudo de Ismaily Sporting Club
- 83607 1997 Cruzeiro: escudo de Club Sportif Sfaxien
- 83608 2010 Deportivo Guadalajara: escudo de Club Sportif Sfaxien
- 83609 2001 Deportivo La Coruña: escudo de Hawks Football Club
- 83610 1991 Estrella Roja de Belgrado: escudo de Hearts of Oak SC
- 83611 2009 Estudiantes: escudo de Al-Amal SC Atbara
- 83612 2000 Galatasaray: escudo de Dynamos Harare FC
- 83613 1995 Grêmio: escudo de AS Stade Mandji
- 83614 1984 Independiente: escudo de US d'Oyem
- 83615 2010 Internacional: bandera
- 83616 2015 Juventus: escudo de AS Bakaridjan
- 83617 2008 LDU Quito: escudo de Petrojet Football Club
- 83618 2005 Liverpool: escudo de Assiut Petroleum
- 83619 2008 Liverpool: escudo de Tanta Sporting Club
- 83623 1993 Olympique de Marsella: bandera
- 83624 1999 Palmeiras: escudo de RS Berkane
- 83625 2013 Paris Saint-Germain: escudo de RS Berkane
- 83626 1999 Parma: bandera
- 83627 2004 Porto: bandera
- 83628 1988 PSV Eindhoven: bandera
- 83629 1958 Real Madrid: bandera
- 83630 1996 River Plate: escudo de Renaissance FC
- 83631 2015 River Plate: escudo de Renaissance FC
- 83632 2014 San Lorenzo: escudo de Real de Banjul
- 83633 2011 Santos: escudo de JS Talangaï
- 83634 1992 São Paulo: escudo de JS Talangaï
- 84033 1997 Sporting Cristal: bandera
- 84034 2015 Tigres: bandera
- 84035 1994 Universidad Católica: escudo de River Plate
- 84036 1996 Universidad de Chile: escudo de River Plate
- 84037 2011 Universidad de Chile: bandera
- 84038 2001 Valencia: bandera
- 84039 1998 Vasco da Gama: escudo de Kiyovu Sport
- 84040 1994 Vélez Sarsfield: escudo de Kiyovu Sport
- 84041 2006 Villarreal: escudo de Difaa Hassani Jadidi
- 84042 2009 Wolfsburgo: escudo de Difaa Hassani Jadidi

## 3. Escudos genéricos de círculo con tres letras

Vienen así del paquete OFC (no son escudos reales) y se repiten entre clubes distintos: «CLU» en los
24 «Sri Lanka Club 01…24», 73672 Deportivo Italiano, 84045 Alto Perú…; «MAR» (73676 Mar de Fondo,
84138 Margveti, 84232 Marmorek, 84479 Marconi Stallions); «SAL», «SPO», «BEN», «BAN», «PAR», «POL», y
muchos clubes 84xxx de Rumanía, Grecia, Israel, Arabia, Irán, Australia y Montenegro.

## 4. Escudo casi vacío

- 76882 Al-Saqer Football Club

## Otros equipos con bandera (no son clubes reales)

CLASSIC EXTRA 001–254 y los combinados de marcas (Nike Stars, Adidas Stars…, PES United, Liga Master).
