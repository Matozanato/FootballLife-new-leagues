# FL27 — Todo lo que se pretendia fusionar desde 97ee018 (06/12) hasta hoy (09/12)

Punto ancla: commit 97ee018 (06/12, subido a GitHub) + entrada 657 del vault
("PHKIND si resuelve las fases; falta el registro de temporada"). El mundo de
ese momento es el estable de 1.806 ligas (_FL26SouthAmerica.stable1806-20261208-163427,
contenido 05/12 22:03; limites medidos en 208ec0c, 03/12).

Logica acordada: ese mundo estable es la base. Todo lo de abajo debia
fusionarse SOBRE el, no reconstruirse desde el plan. Estado = que hay que
conciliar con la base estable (el rebuild 2.138 fue el camino equivocado).

## 1. Menu de copas / fl26swiss (contexto previo, Dec 7)

- 277ea91 07/12 17:39 — mapear el flujo del menu de copas y sondear registro, switch y bloque de temporada.
- ad9b702 07/12 17:50 — fase de liga de 16 clubes (tabla suiza de 16 y seleccion por tamano en fl26swiss).
- Problema conocido previo (vault §1): el menu de copa se rompe por cid nativo
  (switch 0x1315cc0). Era el estado de partida, no un dano nuevo.

## 2. CONMEBOL pais por pais (PR #178), nucleo de la fusion (07/12 noche)

Entrada 658 del vault. Colombia manda (nuestro mundo: Liga I/II, Torneo BetPlay,
C Especial, 27 grupos); del PR solo formato, reglas y plazas.

- e197a06 Argentina: 19 ligas de Santa Fe, escudos, clave country_rules. Fixes: a775cac (nombres tolerados), 5821257 (buscadores nombre corto/largo), 8b50c06 (el escritor ya no borra lineas de otros paises).
- b513bb2 Peru: Liga 1, Liga 2 y 3, Copa Peru y copas; import generico de country_rules.
- c3de942 Uruguay: Primera (Apertura/Intermedio/Clausura), Segunda, C y D, OFI, Copa Nacional de Selecciones; soporte src_dir en emblemas. Fixes 98a1371/ebcb83b (no fallar sin ligas OFI).
- 322c163 Paraguay: Apertura/Clausura, Intermedia, B Metropolitana y Nacional, departamentales, Interligas, Copa Paraguay y Supercopa.
- 92d215c Venezuela: FUTVE en dos mitades y cuadrangulares, FUTVE 2, Tercera, Copa Venezuela y Supercopa.
- 2e1bf93 Bolivia: Division Profesional, Copa Bolivia, Copa Simon Bolivar (9 asociaciones) y play-off de descenso.
- 60fb147 Ecuador: LigaPro Serie A 2026 y reforma 2027, Serie B, Ascenso Nacional, 22 provinciales, Copa Ecuador y Supercopa.
- 762e565 Chile: Primera con plazas, Copa de la Liga, Copa Chile en 8 grupos, Primera B, Segunda, Tercera A y B, ANFA. Nombres homologados con "Chile" (03b3daa).
- d9b981a + 74037b1 + 4a6074b + 1a040fc Colombia: Liga I/II, Copa BetPlay, Superliga y plazas; Primera C del PR (zonas Centro/Caribe/Santanderes, 88 a fase final); Torneo BetPlay sobre nuestra Primera B; movimientos 2/2 entre BetPlay y C Especial y 15/15 entre C Especial y los 27 grupos; descenso por promedio a 3 anos (bajan 2); C Especial sube 2 a la B.
- 132da7c reglas comunes CONMEBOL: calendario real, menus, orden de listas, emblemas, escudos y plantillas.

## 3. Megamundo y escalado del build (08/12)

- 51a7cd2 margen de plazas para 50 ligas de 20 clubes; 53a06ae 30 jugadores por club nuevo; 5b942de caps con 24000 equipos (teams=24000, regulations=4096, cidwide); 6854eb3 menus/copas por encima del reg 2000 en mundos grandes.
- Mundos construidos: 706 ligas con Academy + 44 Sub-19 (entrada 659, manana 08/12) y mundo completo 1.108 ligas (entrada 662, tarde 08/12; respaldo prevfull-20261208-204218). El activo durante esos builds seguia siendo el estable 1.806 (entrada 660).

## 4. Copas juveniles (08/12 17:08, 1fd1f84)

- UEFA Youth League (50 campeones U19 europeos), Copa Libertadores Sub-20 (10 CONMEBOL) e Intercontinental Sub-20 a partido unico entre campeones (tcup 654).

## 5. Selecciones CONIFA / WUFA / Sub: inventario y recuperacion

- 030e488 plan CONIFA con inventario y carpetas por continente; cec06ff seccion WUFA y dudas resueltas.
- bd6af2d 37 selecciones CONIFA + seccion WUFA preparadas en national_extra (enfoque dentro del build); 666f75b conteos (37+4) y padre Irlanda en plantillas.
- a0d7df6 (17:02) CAMBIO DE ENFOQUE: conifa_expand recupera tras el build las selecciones que el plan perdia (931 + 6). Fixes: 061f272 next_id, 1bcacf1 roster por porteros, b597a48 cidwide, 31d8e06 alias cidwide, a7990e1 rowless por bit nacional + cuadro de 64, 6e6552e cuadro de 64 en youthcups, 50ab5ec continentes (Sudan del Sur, Reunion, Malvinas). Reglas de talla: selecciones 26; ligas nuevas 30 (d1d3f5a corrige a 697c3d5); 40 solo clubes clasicos.
- e382ae3 (09/12) correccion aprendida: grupo de menu por seccion (CONIFA 8, NOFIFA 7, REGIONALES 9, SUB 10, WUFA 12) y allocator de cids desde 256 / rids por encima del maximo. El injerto original metia las selecciones en grupos 0-5.

## 6. Copas CONIFA y Sub-23 (08/12)

- f3be7d3 Copa Oceania de ConIFA (la que faltaba) + las continentales: Europa 35, Asia 23, Africa 15, Norteamerica 7, Sudamerica 6, Oceania 5, y Mundial CONIFA de 91.
- 178bc9a clasificatorios Sub-23 continentales (UEFA 55, AFC 46, CONMEBOL 10, CAF 54, CONCACAF 34, OFC 12) y Torneo Olimpico Sub-23 de 16.

## 7. Copas alineadas con la realidad (08/12 20:21, e4a75e9)

Trasplante desde el estable de versiones alineadas: CONCACAF Champions Cup, Central American Cup, Caribbean Cup y CFU Club Shield; creadas Leagues Cup (MLS+Liga MX), Shopee Cup (clubes ASEAN) y ASEAN Hyundai Cup (selecciones); 17 clasificatorios al Mundial 2026 con la region de su propia confederacion (nada bajo UEFA). Auditoria de formatos CONCACAF en la entrada 669.

## 8. Ligas ausentes reales: revision y consolidacion (08/12)

- 697c3d5 revision de 191 competiciones nuevas; 1052737 consolidacion: de 190 unicas, 54 ya estan en el construido, 22 alias no se crean, 2 solo existen en el estable (Ligue1 Quebec y Liga FUTVE 3) y 112 ausentes reales por crear por tandas con datos reales, plantillas de 30 (d1d3f5a). Espacio en caps verificado (equipos 14210/24000, regs 2499/4096, slots libres >=1583 antes de CONIFA).
- 8e242c8 + e9d5c85 renombres: Primera C Metropolitana Zona A y Zona B (Argentina).

## 9. Recuperacion de lo perdido del estable (08/12 20:55, afc30bf + 668650a)

recover_missing clono del estable al rebuild: 1.173 equipos que faltaban, 91 ligas (11 Classics/Country/Brands al grupo 12) y 211 copas (Euro/AFCON/Copa America 2027, Gold Cup, OFC, MLS Cup, playoffs). Sobre la BASE ESTABLE este punto se invierte: el estable ya los tiene; lo que falta arriba es lo nuevo de los puntos 2-8 y 10.

## 10. Intercontinental de mayores por fases (08/12 21:03, 2108ff3)

Formato real 2026, cada fase con su copa alimentando a la siguiente (token <ko>:0):
play-off African-Asian-Pacific (campeon AFC vs OFC), African-Asian-Pacific Cup (CAF vs ganador), Derby of the Americas (Libertadores vs CONCACAF), Challenger Cup (ganadores) y FIFA Intercontinental Cup (ganador vs campeon UCL). La Sub-20 ya existia (tcup 654).

## 11. Diagnostico y entorno (09/12)

- Entradas 673-674: crash BEX64 del v2 atribuido a grupos 0-5 y cids nativos; mundo reconstruido (2.138 ligas/341 copas) instalado y despues crasheando tambien en uso real.
- Deriva de entorno detectada: caps y modulos DLL/Lua posteriores al estable (caps set 24000 del 08/12 13:12, fl26swiss/cup/join del 06-07/12, fl26cup anadido). El estable solo, con el entorno actual, crashea AV c0000005 en +0x159ecf0 a los ~30 s.
- Restaurado el entorno del commit 97ee018 (caps, join, swiss, cup) con respaldo en modules-drift-backup-20261209-97ee018; mundo estable instalado para revision del usuario.
- Leccion de metodo: los backups de conifa guardan solo 6 tablas (sin Coach/Tactics); varias pruebas mezclaron tablas de mundos distintos y no fueron concluyentes. Las instalaciones deben purgar (MIR), nunca copiar encima.

## Estado frente a la base estable (que queda por fusionar sobre 97ee018)

Ya en el estable: Classics (432 equipos/11 ligas), No-FIFA (32), Regionales (14), CONIFA base (57), Sub (852), sus ligas/copas historicas y su Intercontinental tcup.
A fusionar sobre el estable: reglas CONMEBOL pais por pais (punto 2), juveniles (4), CONIFA/WUFA/Sub nuevas y sus copas (5-6), copas alineadas y clasificatorios 2026 (7), las 112 ligas ausentes + 2 del estable por tandas (8), Intercontinental por fases (10) y la subida de Country.bin si se quiere fila para fids 322-361 (opcional: el estable ya usaba 414-467 sin fila).
