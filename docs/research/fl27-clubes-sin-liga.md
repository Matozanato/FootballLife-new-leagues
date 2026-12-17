# FL27: clubes que no juegan ninguna competición (revisión del 10/12/2026)

Del `CompetitionEntry.bin` del mundo (`livecpk\_FL26Fusion`): 411 clubes sin ninguna entrada de competición
(sin contar Classics 900–910, ML Default, World Selection ni CLASSIC EXTRA). Muchos son clubes nativos del juego
(con escudo, equipaciones y licencia) cuya liga del mundo juega con una copia creada por el constructor.

Comprobado también: ningún club juega en una liga de otro país, ninguno está en dos ligas, las ligas de clásicos
solo tienen clásicos y el `clubs=` de cada liga coincide con sus entradas. Al-Saqer (76882) es saudí (23 de 30
jugadores saudíes) y está en la Saudi First Division con el resto de saudíes: está en su sitio.

## Qué se hace con ellos: `tools/fl27_native_swap.py` (10/12, noche)

Las copias que juegan la liga de un nativo llevan casi todas una plantilla de relleno: el 100 % de los nombres
sale de las listas de `fillernames.py` ("Sebastien Bernard", "Liam Singh"...). Los nativos tienen la real. Por eso
el nativo se queda con su plantilla y recibe todas las entradas de la copia (misma fila, competición y puesto:
liga, copa y continental), y su id sustituye a la de la copia en las líneas del mundo que no son `league`
(`fans`, `sline` de sorteos reales, `jline`). La copia se queda sin competición.

- **28 parejas** (`PAIRS`): los 21 nativos de la sección 1 y 7 cuya copia tiene otro nombre: 199←81722 FK Žalgiris,
  1216←81744 Fotbal Club FCSB, 1261←66486 Club Olimpia (liga 343), 1733←81711 HJK, 2283←77688 Bolívar,
  4326←81697 Qarabağ FK, 9030←81669 Wydad Athletic Club.
- **EFL League One** (cid 265) tenía 21 clubes: entran 82891 Leicester City, 82892 Oxford United y 82893 Sheffield
  Wednesday (30 jugadores reales, escudo real, equipaciones del paquete) en los puestos 22–24, la regulación y
  `clubs=` pasan a 24. El play-off (puestos 3–6) no cambia. La Carabao pasa de 89 a 92 clubes.
- Ensayo: 56 entradas pasan al nativo, 36 ids cambian en el mundo, 3 clubes añadidos. Una segunda pasada no
  escribe nada.
- **Aplicado el 10/12 a las 22:12** sobre el mundo estable de la sesión de ligas (977298bd). Copia de seguridad en
  `D:\FL27-backups\nativos-20261210-221220`. Comprobado: una segunda pasada no escribe nada, League One tiene 24
  clubes en los puestos 1–24, ninguna copia juega y no queda ninguna id de copia en el mundo, todas las ligas
  tienen `clubs=` igual a sus entradas y ningún club está en dos ligas. Después la sesión de copas vuelve a pasar
  `fl27_carabao_kcup.py` y `fl27_cup_names.py` e instala las copas grandes.

Queda fuera:

- **The Old Boys** (4971) no tiene ningún jugador: en una liga colgaría el juego.
- **Žalgiris**: el escudo del nativo y el de la copia son provisionales.
- **Paraguay tiene dos primeras divisiones**: la cid 343 (11 clubes reales, enlazada con la copa) y la 449
  (12 clubes de relleno, sin descensos). La continental 1807 lleva el Olimpia (69466) y el Guaraní (73503) de la 449.
- **Parejas no nativas** (club sin liga con plantilla real, copia de relleno jugando), revisadas el 11/12:
  - **Aplicadas** (`OTHERS`, 11/12 07:44, respaldo `D:\FL27-backups\nativos-20261211-074435`): 82900 Inter de
    Concepción, 82909 ABC (la de 29 jugadores; la 83301 de 40 mezcla relleno), 83415 Vizela (la plantilla actual;
    la 82920 es antigua), 83315 El Paso Locomotive, 83316 Las Vegas Lights, 83421 Chimbarongo, 83422 Rancagua,
    83423 Quintero Unido, 83424 Futuro. 10 entradas, 16 ids (`fans`, `ghome`, un `sline` de sorteo).
  - **Paraguay, fuera**: 83362 Paraguarí y 83363 Resistencia serían terceras copias. 66505 Paraguarí Atlético
    Club y 66497 Resistencia Sport Club ya juegan con plantilla real la Intermedia de verdad (cid 344); las copias
    de relleno están en las ligas duplicadas (694 y 848).
  - **Perú** (11/12 08:18, respaldo `D:\FL27-backups\nativos-20261211-081842`): la fusión de la Liga 1 en la
    cid 502 (fl27_fusion_ligas.py) se quedó con las copias de relleno de esa liga y dejó sin competición al
    Alianza Lima nativo, que la 346 ya tenía. Ahora 2287 toma el sitio de 69666 (Liga 1, 767, 1807), y
    83377 Cusco y 83379 Cajamarca (Liga 1), 83383 Ayacucho, 83384 Deportivo Santos y 83385 Pirata (Liga 2, 347)
    el de sus copias de relleno: 13 entradas, 16 ids. Fuera: 83381 Comerciantes FC (sus equipaciones son de
    Liga 2, pero no está claro que sea el AD Comerciantes 66608 que la juega).
  - En la sección 2 hay más por confirmar uno a uno (Nacional de Manaus no es Manaus FC, por ejemplo).

## 1. Una copia juega su liga (102)

| Club sin liga | Copia que juega | Liga |
|---|---|---|
| 134 Dynamo Kyiv | 81763 Dynamo Kyiv | Ukrainian Premier League |
| 1262 Club Nacional | 68797 Nacional | Primera División |
| 1264 Club América | 66808 Club América | Liga MX |
| 1265 Cruz Azul | 66809 CD Cruz Azul | Liga MX |
| 1706 FC Basel 1893 | 81758 FC Basel 1893 | Swiss Super League |
| 1756 Legia Warszawa | 81738 Legia Warszawa | Ekstraklasa |
| 1778 CF Monterrey | 66810 CF Monterrey | Liga MX |
| 1782 Tigres UANL | 66811 Tigres de la UANL | Liga MX |
| 2092 FC RFS | 81721 FC RFS | Virslīga |
| 2216 Sporting Cristal | 69668 Sporting Cristal | Liga 1 |
| 2287 Club Alianza Lima | 66584 Club Alianza Lima | Liga 1 Peru |
| 2502 The Strongest | 65772 The Strongest | División Profesional |
| 2525 HNK Hajduk Split | 81702 HNK Hajduk Split | SuperSport HNL |
| 2659 Independiente Del Valle | 70136 Independiente del Valle | LigaPro Serie A |
| 4347 FC Sheriff Tiraspol | 81723 FC Sheriff Tiraspol | Super Liga Moldova |
| 4965 FC Lugano | 81759 FC Lugano | Swiss Super League |
| 5242 Molde FK | 81734 Molde FK | Eliteserien |
| 5288 Rakow Czestochowa | 81739 Raków Częstochowa | Ekstraklasa |
| 5325 IF Elfsborg | 81755 IF Elfsborg | Allsvenskan |
| 5458 SD Aucas | 70134 Aucas | LigaPro Serie A |
| 9033 Esperance Tunis | 81670 Espérance Tunis | Ligue Professionnelle 1 Tunisie |
| 82890 Deportivo Táchira FC | 77887 Deportivo Táchira | Liga FUTVE |
| 82900 Inter de Concepción | 66475 Inter Concepción | Tercera B Chile Sur |
| 82909 ABC Futebol Clube | 80562 ABC | Brasileirao Serie D 08 |
| 82913 Aragua FC | 73616 Aragua | Liga FUTVE 2 Oriental |
| 82914 Barquisimeto SC | 73618 Barquisimeto | Liga FUTVE 2 Occidental |
| 82915 Monagas SC B | 73625 Monagas B | Liga FUTVE 2 Oriental |
| 82916 Real Frontera SC | 73626 Real Frontera | Liga FUTVE 2 Occidental |
| 82917 Ureña SC | 73627 Ureña | Liga FUTVE 2 Occidental |
| 82918 Yaracuyanos FC | 73628 Yaracuyanos | Liga FUTVE 2 Occidental |
| 82920 Futebol Clube de Vizela | 68149 de Vizela | Liga Portugal 2 |
| 82927 1º de Mayo | 83425 1º de Mayo | Copa Simón Bolívar |
| 82928 Chaco FC | 83426 Chaco FC | Copa Simón Bolívar |
| 82929 Mineros Potosí | 83427 Mineros Potosí | Copa Simón Bolívar |
| 82930 Nueva Santa Cruz | 83428 Nueva Santa Cruz | Copa Simón Bolívar |
| 82931 CNSC Academia | 83429 CNSC Academia | Copa Simón Bolívar |
| 82932 San Juan FC | 83430 San Juan FC | Copa Simón Bolívar |
| 82933 Tiquipaya FC | 83431 Tiquipaya FC | Copa Simón Bolívar |
| 82934 Unión Central Tarija | 83432 Unión Central Tarija | Copa Simón Bolívar |
| 82977 Independência Futebol Clube | 66071 Independência | Brasileirao Serie D 02 |
| 82980 Plácido de Castro Futebol Club | 72954 Plácido de Castro | Campeonato Acreano A2 |
| 82990 Miguelense Futebol Clube | 72957 Miguelense | Campeonato Alagoano A2 |
| 82993 Santa Cruz Futebol Clube | 66060 Santa Cruz | Brasileirao Serie C |
| 82997 União Futebol Clube | 66292 União | Campeonato Paranaense |
| 83012 Ypiranga Clube | 66062 Ypiranga | Brasileirao Serie C |
| 83051 Marília Futebol Clube | 73174 Marília | Campeonato Paulista A3 |
| 83078 Paulistano Futebol Clube | 73096 Paulistano | Campeonato Mato-Grossense A2 |
| 83086 Ivinhema Futebol Clube | 66117 Ivinhema | Brasileirao Serie D 11 |
| 83124 Patos | 66277 de Patos | Campeonato Paraibano |
| 83130 Treze Futebol Clube | 80563 Treze | Brasileirao Serie D 09 |
| 83157 Ipojuca | 73202 Ipojuca AC | Campeonato Pernambucano A2 |
| 83163 Flamengo | 66390 Flamengo Futebol Clube | Campeonato Paulista |
| 83164 Fluminense | 73026 Fluminense Futebol Clube | Campeonato Catarinense A2 |
| 83173 São Gonçalo Futebol Clube | 73012 São Gonçalo | Campeonato Carioca A2 |
| 83178 Monte Roraima Futebol Clube | 66065 Monte Roraima | Brasileirao Serie D 01 |
| 83189 Novo Horizonte | 73077 Novo Horizonte Futebol Clube | Campeonato Goiano A3 |
| 83209 Santa Catarina Clube | 80571 Santa Catarina | Brasileirao Serie D 15 |
| 83301 ABC Futebol Clube | 80562 ABC | Brasileirao Serie D 08 |
| 83315 El Paso Locomotive | 66889 El Paso Locomotive FC | USL Championship |
| 83316 Las Vegas Lights | 66890 Las Vegas Lights FC | USL Championship |
| 83328 Arsenal de Sarandí | 71698 Arsenal Fútbol Club de Sarandí | Primera B Metropolitana |
| 83333 Comunicaciones | 71705 Club Comunicaciones | Primera B Metropolitana |
| 83334 Deportivo Armenio | 71706 Club Deportivo Armenio | Primera B Metropolitana |
| 83336 Sportivo Italiano | 71709 Club Sportivo Italiano | Primera B Metropolitana |
| 83337 Villa Dálmine | 71710 Club Villa Dálmine | Primera B Metropolitana |
| 83340 Real Pilar | 71717 Real Pilar Fútbol Club | Primera B Metropolitana |
| 83341 A.B.B. | 73385 ABB | División Profesional |
| 83349 CS Emelec | 73480 Emelec | LigaPro Serie A |
| 83350 Delfín SC | 73481 Delfín | LigaPro Serie A |
| 83352 Orense SC | 73488 Orense | LigaPro Serie A |
| 83353 22 de Julio FC | 73490 22 de Julio | LigaPro Serie B |
| 83354 Cumbayá FC | 73493 Cumbayá | LigaPro Serie B |
| 83355 Gualaceo SC | 73496 Gualaceo | LigaPro Serie B |
| 83358 Deportivo Recoleta | 66492 Club Deportivo Recoleta | Primera Division Paraguay |
| 83361 Guaireña FC | 66503 Guaireña Fútbol Club | Division Intermedia |
| 83362 Paraguarí AC | 70447 CD Paraguarí | Clubes de las Ligas A |
| 83363 Resistencia SC | 73525 Resistencia | División Intermedia |
| 83377 Cusco FC | 73552 Cusco | Liga 1 |
| 83379 FC Cajamarca | 66589 Fútbol Club Cajamarca | Liga 1 Peru |
| 83381 Comerciantes FC | 66605 Comerciantes | Liga 1 Peru |
| 83383 Ayacucho FC | 66614 Ayacucho Fútbol Club | Liga 2 Peru |
| 83384 Deportivo Santos FC | 66624 Club Deportivo Santos FC | Liga 2 Peru |
| 83385 Pirata FC | 66622 Pirata Fútbol Club | Liga 2 Peru |
| 83386 Albion FC | 73574 Albion | Primera División |
| 83387 Cerro Largo FC | 73577 Cerro Largo | Primera División |
| 83390 Danubio FC | 73581 Danubio | Primera División |
| 83401 Anzoátegui FC | 73603 Anzoátegui | Liga FUTVE |
| 83402 Caracas FC | 73605 Caracas | Liga FUTVE |
| 83404 Monagas SC | 73610 Monagas | Liga FUTVE |
| 83405 Portuguesa FC | 73611 Portuguesa | Liga FUTVE |
| 83406 Trujillanos FC | 73612 Trujillanos | Liga FUTVE |
| 83408 Aragua FC | 73616 Aragua | Liga FUTVE 2 Oriental |
| 83409 Barquisimeto SC | 73618 Barquisimeto | Liga FUTVE 2 Occidental |
| 83410 Monagas SC B | 73625 Monagas B | Liga FUTVE 2 Oriental |
| 83411 Real Frontera SC | 73626 Real Frontera | Liga FUTVE 2 Occidental |
| 83412 Ureña SC | 73627 Ureña | Liga FUTVE 2 Occidental |
| 83413 Yaracuyanos FC | 73628 Yaracuyanos | Liga FUTVE 2 Occidental |
| 83415 Futebol Clube de Vizela | 68149 de Vizela | Liga Portugal 2 |
| 83421 Chimbarongo FC | 66449 Chimbarongo Fútbol Club | Tercera A Chile |
| 83422 Deportes Rancagua | 66455 Club Deportes Rancagua | Tercera A Chile |
| 83423 Quintero Unido | 66448 Club Quintero Unido | Tercera A Chile |
| 83424 Futuro FC | 66453 Futuro Fútbol Club | Tercera A Chile |

## 2. Un club de nombre parecido juega su liga, por confirmar (50)

| Club sin liga | Parecido que juega | Liga |
|---|---|---|
| 1733 HJK Helsinki | 80891 HJK Helsinki U19 | Finlandia Sub-19 |
| 82892 Oxford United | 78323 Oxford City | National League North |
| 82896 Buenos Aires de Parral | 66471 Buenos Aires | Tercera B Chile Sur |
| 82899 Deportivo Pumanque | 66482 Pumanque | Tercera B Chile Sur |
| 82901 República Independiente de Hualqui | 66481 República Independiente | Tercera B Chile Sur |
| 82902 Tricolor de Paine | 66469 Tricolor Municipal | Tercera B Chile Norte |
| 82903 Vecinos FC | 81553 Vecinos F. C. | Primera C 17 |
| 82912 Nacional de Manaus | 66066 Manaus | Brasileirao Serie D 01 |
| 82919 Ávila FC | 73629 Atlético Ávila | Liga FUTVE 2 Oriental |
| 82922 Paços de Ferreira | 68214 P. Ferreira | Liga 3 North |
| 82923 SC São João de Ver | 68213 S. João Ver | Liga 3 North |
| 82924 SC Covilhã | 68216 Sp. Covilhã | Liga 3 South |
| 82926 Magia FC | 75077 Magia F. C. | Primera C 07 |
| 82982 Sport Clube Humaitá | 66073 Humaitá | Brasileirao Serie D 02 |
| 82988 Jacyobá Atlético Clube | 72958 Jacyobá | Campeonato Alagoano A2 |
| 83004 Mazagão Atlético Clube | 72963 Mazagão | Campeonato Amapaense A2 |
| 83028 Horizonte Futebol Clube | 73077 Novo Horizonte Futebol Clube | Campeonato Goiano A3 |
| 83052 Pinheiro Atlético Clube | 73085 Pinheiro-MA | Campeonato Maranhense A2 |
| 83056 Timon | 73089 Timon-MA | Campeonato Maranhense A2 |
| 83059 Viana | 73086 Viana-MA | Campeonato Maranhense A2 |
| 83079 Primavera Atlético Clube | 66076 Primavera-MT | Brasileirao Serie D 03 |
| 83087 Jardim | 66302 Belo Jardim Futebol Clube | Campeonato Pernambucano |
| 83103 Três Lagoas Sport Club | 66255 Atlético Clube Três Corações | Campeonato Mineiro |
| 83117 Tuna Luso Brasileira | 66087 Tuna Luso | Brasileirao Serie D 05 |
| 83135 Galo Maringá | 66058 Maringá | Brasileirao Serie C |
| 83145 Central Sport Club | 66104 Central | Brasileirao Serie D 08 |
| 83146 Caruaru | 73198 Caruaru City | Campeonato Pernambucano A2 |
| 83156 Ipojuca Atlético Clube | 73202 Ipojuca AC | Campeonato Pernambucano A2 |
| 83167 Palmeira Futebol Clube | 73213 Palmeira-RN | Campeonato Potiguar A2 |
| 83190 Passo Fundo | 72988 Primeiro Passo Vitória da Conq | Campeonato Baiano A2 |
| 83191 Pelotas | 66137 Brasil de Pelotas | Brasileirao Serie D 16 |
| 83195 Football Club Riograndense | 73066 Riograndense-RG | Campeonato Gaucho A3 |
| 83197 Farroupilha | 73054 Brasil de Farroupilha | Campeonato Gaucho A2 |
| 83225 Primavera | 66076 Primavera-MT | Brasileirao Serie D 03 |
| 83226 São Bernardo | 73170 EC São Bernardo | Campeonato Paulista A3 |
| 83304 Nacional de Manaus | 66066 Manaus | Brasileirao Serie D 01 |
| 83305 Magia FC | 75077 Magia F. C. | Primera C 07 |
| 83306 Vecinos FC | 81553 Vecinos F. C. | Primera C 17 |
| 83317 Lexington Sporting Club | 66891 Lexington SC | USL Championship |
| 83320 Racing de Córdoba | 71736 Central Córdoba (R) | Primera C Metropolitana Zona B |
| 83326 Güemes | 71688 Güemes (SdE) | Primera Nacional Zona B |
| 83327 Midland | 71693 Ferrocarril Midland | Primera Nacional Zona B |
| 83335 Dock Sud | 71708 Club Sportivo Dock Sud | Primera B Metropolitana |
| 83338 Deportivo Laferrere | 71712 Dep. Laferrere | Primera B Metropolitana |
| 83339 Deportivo Merlo | 71713 Dep. Merlo | Primera B Metropolitana |
| 83356 Vinotinto FC | 73500 Vinotinto del Ecuador | LigaPro Serie B |
| 83414 Ávila FC | 73629 Atlético Ávila | Liga FUTVE 2 Oriental |
| 83417 Paços de Ferreira | 68214 P. Ferreira | Liga 3 North |
| 83418 SC São João de Ver | 68213 S. João Ver | Liga 3 North |
| 83419 SC Covilhã | 68216 Sp. Covilhã | Liga 3 South |

## 3. Ni él ni una copia juegan liga (259)

Nativos (id < 65536) primero.

- 9030 Wydad Casablanca (país 76)
- 2283 Bolívar La Paz (país 145)
- 1261 Olimpia Asunción (país 150)
- 4326 FK Qarabağ (país 195)
- 4971 The Old Boys (país 204)
- 199 Zalgiris Vilnius (país 219)
- 1216 FCSB (país 229)
- 82906 CD Guadalajara (país 124)
- 82907 Club Atlético La Paz (país 124)
- 82908 Club Atlético Morelia (país 124)
- 83311 CD Guadalajara (país 124)
- 83314 Colorado Springs (país 135)
- 82904 San Martín de San Juan (país 144)
- 83307 Argentino (país 144)
- 83308 Central Córdoba (país 144)
- 83309 Justo José de Urquiza (país 144)
- 83310 Leandro N. Alem (país 144)
- 83318 Central Norte (país 144)
- 83319 Estudiantes de Caseros (país 144)
- 83321 Ferro (país 144)
- 83322 Mitre de Santiago (país 144)
- 83323 Gimnasia de Jujuy (país 144)
- 83324 San Martín de Tucumán (país 144)
- 83325 Gimnasia y Tiro (país 144)
- 83329 Argentino de Merlo (país 144)
- 83330 Argentino de Quilmes (país 144)
- 83331 Brown de Adrogué (país 144)
- 83332 Talleres de Escalada (país 144)
- 83342 Club Deportivo Aurora (país 145)
- 82910 ASA de Arapiraca (país 146)
- 82911 CS Alagoano (país 146)
- 82975 Galvez Esporte Clube (país 146)
- 82978 Internacional Sport Club (país 146)
- 82979 Nauás Esporte Clube (país 146)
- 82981 São Francisco Futebol Clube (país 146)
- 82983 Santa Cruz Acre Esporte Clube (país 146)
- 82985 FF Sport Nova Cruz (país 146)
- 82986 Igaci Futebol Clube (país 146)
- 82987 Ipanema Atlético Clube (país 146)
- 82989 Jaqueirense Sport Club (país 146)
- 82991 Murici Sport Clube (país 146)
- 82992 Ouricuri (país 146)
- 82994 Sport Clube Santo Antônio (país 146)
- 82995 Penedense (país 146)
- 82996 Teotônio Esporte Clube (país 146)
- 82998 Universal Futebol Clube (país 146)
- 82999 Zumbi Esporte Clube (país 146)
- 83000 Guarany Atlético Clube (país 146)
- 83001 Independente Esporte Clube (país 146)
- 83002 Lagoa Esporte Clube (país 146)
- 83003 Londrina (país 146)
- 83005 Nacional Esporte Clube (país 146)
- 83006 Oratório Recreativo Clube (país 146)
- 83007 Portuguesa de Desportos do Ama (país 146)
- 83008 Santos Futebol Clube (país 146)
- 83009 e Recreativa São José (país 146)
- 83010 São Paulo Futebol Clube (país 146)
- 83011 Trem Desportivo Clube (país 146)
- 83025 Vitória (país 146)
- 83026 Floresta Esporte Clube (país 146)
- 83027 Fortaleza Esporte Clube (país 146)
- 83029 Maracanã Esporte Clube (país 146)
- 83030 Maranguape Futebol Clube (país 146)
- 83031 Quixadá Futebol Clube (país 146)
- 83032 Ceres Esporte Clube (país 146)
- 83033 Goiatuba Esporte Clube (país 146)
- 83034 Itaberaí Esporte Clube (país 146)
- 83035 Itauçu Esporte Clube (país 146)
- 83036 Jaraguá Esporte Clube (país 146)
- 83037 Morrinhos Futebol Clube (país 146)
- 83038 Piracanjuba Esporte Clube (país 146)
- 83039 Pires do Rio Futebol Clube (país 146)
- 83040 São Luís Atlético Clube (país 146)
- 83041 Trindade Atlético Clube (país 146)
- 83043 Umuarama Esporte Clube (país 146)
- 83044 União Esportiva Inhumas (país 146)
- 83045 Uruaçu Futebol Clube (país 146)
- 83046 Cordino Esporte Clube (país 146)
- 83047 Coroatá Futebol Clube (país 146)
- 83048 Juventude (país 146)
- 83049 JV Lideral Futebol Clube (país 146)
- 83050 Luminense Atlético Clube (país 146)
- 83053 Sabiá Futebol Clube (país 146)
- 83054 Santa Inês (país 146)
- 83055 São José de Ribamar Esporte Cl (país 146)
- 83057 Timon Esporte Clube (país 146)
- 83058 Tuntum Esporte Clube (país 146)
- 83061 Cáceres Esporte Clube (país 146)
- 83062 Cáceres Esporte Clube Ltda (país 146)
- 83063 Chapada Futebol Clube (país 146)
- 83064 Operário (país 146)
- 83065 Clube Recreativo Atlético Camp (país 146)
- 83066 Clube Sport Sinop (país 146)
- 83067 Comercial Esporte Clube (país 146)
- 83068 Cuiabá Esporte Clube (país 146)
- 83069 Jaciara (país 146)
- 83070 Juara Atlético Clube (país 146)
- 83071 e Recreativa Juventude (país 146)
- 83072 Mixto Esporte Clube (país 146)
- 83073 Nova Mutum Esporte Clube (país 146)
- 83074 Nova Xavantina Esporte Clube (país 146)
- 83075 Operário Várzea-Grandense (país 146)
- 83076 Várzea Grande Esporte Clube (país 146)
- 83077 Parecis Sociedade Esportiva (país 146)
- 83080 Rondonópolis Esporte Clube (país 146)
- 83081 Santa Cruz Esporte Clube (país 146)
- 83082 Costa Rica Esporte Clube (país 146)
- 83083 Coxim Atlético Clube (país 146)
- 83084 Clube de Regatas Aquidauana (país 146)
- 83088 Jateiense (país 146)
- 83089 Maracaju Atlético Clube (país 146)
- 83090 Misto Esporte Clube (país 146)
- 83091 Náutico Futebol Clube (país 146)
- 83092 Naviraiense (país 146)
- 83093 Operário Atlético Clube (país 146)
- 83094 Pantanal Futebol Clube (país 146)
- 83095 Paranaibense (país 146)
- 83096 Ponta Porã Sociedade Esportiva (país 146)
- 83097 Pontaporanense (país 146)
- 83098 Pantanal (país 146)
- 83099 Riachuelo Futebol Clube (país 146)
- 83100 Rio Pardo (país 146)
- 83101 São Gabriel Esporte Clube (país 146)
- 83102 Sidrolândia (país 146)
- 83111 União Recreativa dos Trabalhad (país 146)
- 83116 Santa Rosa Esporte Clube (país 146)
- 83123 Sapé (país 146)
- 83126 Pombal Esporte Clube (país 146)
- 83127 Pombal (país 146)
- 83128 Serra Branca Esporte Clube (país 146)
- 83129 Sousa Esporte Clube (país 146)
- 83137 Petrolina (país 146)
- 83140 Cumaru (país 146)
- 83141 Recife (país 146)
- 83142 Pernambucano (país 146)
- 83143 Vicência (país 146)
- 83147 Chã Grande Futebol Clube (país 146)
- 83148 Chã Grande (país 146)
- 83149 Facilnet Futebol Clube (país 146)
- 83150 Garanhuns (país 146)
- 83151 Ferroviário Esporte Clube do C (país 146)
- 83153 Guarany Esporte Clube (país 146)
- 83155 Íbis Sport Club (país 146)
- 83158 Pesqueira Futebol Clube (país 146)
- 83159 Rio Negro Esporte Clube (país 146)
- 83160 Tiradentes (país 146)
- 83161 Bangu Atlético Clube (país 146)
- 83162 Boavista-RJ (país 146)
- 83165 Vasco (país 146)
- 83166 Macau Esporte Clube (país 146)
- 83168 Piranhas (país 146)
- 83169 Potyguar Seridoense (país 146)
- 83170 Potiguar Esporte Clube (país 146)
- 83171 Quinho Futebol Clube (país 146)
- 83172 Real Sociedade Independente (país 146)
- 83174 Visão Celeste Esporte Clube (país 146)
- 83177 Sampaio (país 146)
- 83180 River Esporte Clube (país 146)
- 83181 Lajeadense (país 146)
- 83182 Clube Futebol com Vida SAF (país 146)
- 83183 Elite Clube Desportivo (país 146)
- 83184 Igrejinha (país 146)
- 83185 Inter de Santa Maria (país 146)
- 83186 Milan (país 146)
- 83187 Mundo Novo (país 146)
- 83188 Novo Hamburgo (país 146)
- 83192 São Gabriel (país 146)
- 83194 Estrela Futebol Clube (país 146)
- 83196 Marau (país 146)
- 83206 Criciúma Esporte Clube (país 146)
- 83207 Joinville Esporte Clube (país 146)
- 83210 Propriá (país 146)
- 83217 Porto da Folha (país 146)
- 83220 Botafogo-SP (país 146)
- 83221 Capivariano (país 146)
- 83222 Mirassol (país 146)
- 83223 Novorizontino (país 146)
- 83224 Ponte Preta (país 146)
- 83227 Embuguaçuano Esporte Clube (país 146)
- 83228 Força Jovem Esporte Clube (país 146)
- 83229 Guaraí (país 146)
- 83230 Gurupi Esporte Clube (país 146)
- 83231 Ipiranga de Aliança Esporte Cl (país 146)
- 83232 Kaburé Esporte Clube (país 146)
- 83233 Miracema Esporte Clube (país 146)
- 83234 Miranorte (país 146)
- 83235 São Valério (país 146)
- 83236 Sociedade Desportiva Sparta (país 146)
- 83237 Tocantinópolis Esporte Clube (país 146)
- 83238 Tocantins Esporte Clube (país 146)
- 83239 União Atlético Clube (país 146)
- 83302 ASA de Arapiraca (país 146)
- 83303 CS Alagoano (país 146)
- 83343 Barra de Santa Catarina (país 146)
- 83344 Botafogo da Paraíba (país 146)
- 83345 Ypiranga de Erechim (país 146)
- 82897 Deportes Iberia (país 147)
- 82898 Deportes Nacimiento (país 147)
- 83347 Deportes Puerto Montt (país 147)
- 83348 Trasandino de Los Andes (país 147)
- 83351 Libertad FC (país 149)
- 83357 Atlético FC (país 149)
- 83359 Sportivo San Lorenzo (país 150)
- 83360 General Caballero de Mallorquín (país 150)
- 83378 FBC Melgar (país 151)
- 83380 UTC Cajamarca (país 151)
- 83382 ADA Jaén (país 151)
- 82935 Divisional C 01 (país 152)
- 82936 Divisional C 02 (país 152)
- 82937 Divisional C 03 (país 152)
- 82938 Divisional C 04 (país 152)
- 82939 Divisional C 05 (país 152)
- 82940 Divisional C 06 (país 152)
- 82941 Divisional C 07 (país 152)
- 82942 Divisional C 08 (país 152)
- 82943 Divisional C 09 (país 152)
- 82944 Divisional C 10 (país 152)
- 82945 Divisional C 11 (país 152)
- 82946 Divisional C 12 (país 152)
- 82947 Divisional C 13 (país 152)
- 82948 Divisional C 14 (país 152)
- 82949 Divisional C 15 (país 152)
- 82950 Divisional C 16 (país 152)
- 82951 Divisional C 17 (país 152)
- 82952 Divisional C 18 (país 152)
- 82953 Divisional C 19 (país 152)
- 82954 Divisional C 20 (país 152)
- 82955 Divisional C 21 (país 152)
- 82956 Divisional C 22 (país 152)
- 82957 Divisional C 23 (país 152)
- 82958 Divisional C 24 (país 152)
- 82959 Divisional C 25 (país 152)
- 82960 Divisional C 26 (país 152)
- 82961 Divisional C 27 (país 152)
- 82962 Divisional C 28 (país 152)
- 82963 Divisional D 01 (país 152)
- 82964 Divisional D 02 (país 152)
- 82965 Divisional D 03 (país 152)
- 82966 Divisional D 04 (país 152)
- 82967 Divisional D 05 (país 152)
- 82968 Divisional D 06 (país 152)
- 82969 Divisional D 07 (país 152)
- 82970 Divisional D 08 (país 152)
- 82971 Divisional D 09 (país 152)
- 82972 Divisional D 10 (país 152)
- 82973 Divisional D 11 (país 152)
- 82974 Divisional D 12 (país 152)
- 83388 Club Atlético Cerro (país 152)
- 83389 Club Atlético Progreso (país 152)
- 83391 Racing de Montevideo (país 152)
- 83403 Deportivo Rayo Zuliano (país 153)
- 83407 UCV FC (país 153)
- 82891 Leicester City (país 204)
- 82893 Sheffield Wednesday (país 204)
- 82895 Tondela (país 228)
- 82921 Portimonense (país 228)
- 82925 Vitória de Sernache (país 228)
- 83416 Portimonense (país 228)
- 83420 Vitória de Sernache (país 228)
