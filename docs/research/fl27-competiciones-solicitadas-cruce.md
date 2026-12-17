# Competiciones solicitadas frente al mundo FL27

Total 384: 48 presentes, 11 parecidas, 325 faltan.

## Límites (medidos el 2026-12-09 en copia (2), mundo fusionado reagrupado)

| Recurso | En uso | Tope | Libre | ¿Cabe la lista? |
|---|---|---|---|---|
| Regulaciones (CompetitionRegulation) | 3.790 | 4.096 (caps regulations4096) | **306** | **Justo**: ~300 ligas nuevas a 1 regulación cada una, sin copas ni fases |
| Slots de Select Team | 1.523 | 2.048 (slots2048) | 433 | Sí |
| Ids de competición (cid) | 3.237 | 4.096 | 859 | Sí |
| Equipos (Team.bin) | 16.321 | 24.000 | 7.679 | Sí (~300 ligas × 12-16 ≈ 4.000) |
| Jugadores (Player.bin) | 486.521 | 3.598.865 | — | Sí (~100.000) |
| Ids de liga para fl26join | 2.183 | MAX_IDS del DLL instalado | **ya falla** ("bad id list") | **No**: hay que ampliar fl26join antes |

Conclusión: el tope que manda es **regulaciones** (306 libres). Las ligas que de verdad faltan (unas 298) solo caben con
una regulación cada una y sin copas nuevas, sin margen para nada más. Además, fl26join ya no se instala con 2.183 ids,
y crecer a ~2.480 lo empeora: hay que arreglar su lista de ids (ID_SLOTS/MAX_IDS) antes de construir.

Equivalencias detectadas (existen con otro nombre o sin dividir en grupos), a confirmar antes de construir:
- Otro nombre: Liga Prom = Liga Prom Tigo (Panamá), Elite Two = MTN Elite Two (Camerún),
  Motsepe Foundation Championship = National First Division (Sudáfrica),
  League 2 LNFA Centre-East/West = Ligue 2 Centre-Est/Ouest (Argelia), LIASCE ~ Liga Transcomer (Costa Rica),
  Liga de Ascenso de Nicaragua ~ Segunda División (Nicaragua), Primera C ~ Primera División C (Paraguay),
  Segunda Federacion 1-5 = Segunda Federación Grupo 1-5 (España), Campeonato de Portugal A-D (nivel 3 en el mundo, 4 en la lista).
- Sin dividir: Nigeria National League (pedidos 4 grupos), Ethiopian Higher League (A/B), Ettan (Norra/Södra),
  Liga de Fútbol Nacional de Panamá (Este/Oeste), Ligue Professionnelle 2 Tunisie (A/B), NBC Championship (Tanzania A/B).

| Confederación | Presentes | Parecidas | Faltan |
|---|---|---|---|
| UEFA | 4 | 4 | 95 |
| CONMEBOL | 4 | 0 | 3 |
| CONCACAF | 24 | 3 | 7 |
| AFC | 3 | 1 | 103 |
| CAF | 1 | 0 | 115 |
| OFC | 12 | 3 | 2 |

## Presente

| Conf. | País | Competición | Nivel | En el mundo | Nivel | Clubes | Ese nivel ya tiene |
|---|---|---|---|---|---|---|---|
| OFC | Cook Islands | Cook Islands Round Cup | 1 | Cook Islands Round Cup | 1 | 12 | Cook Islands Round Cup, Mustonen Construction Premiership |
| OFC | Fiji | Fiji Senior League | 2 | Fiji Senior League | 2 | 10 | Fiji Senior League |
| OFC | Kiribati | Kiribati National Championship | 1 | Kiribati National Championship | 1 | 30 | Kiribati National Championship |
| OFC | New Caledonia | Promotion d'Honneur - Grande Terre | 2 | Promotion d'Honneur - Grande Terre | 2 | 10 | Promotion d'Honneur - Grande Terre, Promotion d'Honneur - Groupe Nord, Promotion d'Honneur - Groupe Sud |
| OFC | New Caledonia | Promotion d'Honneur - Groupe Nord | 2 | Promotion d'Honneur - Groupe Nord | 2 | 8 | Promotion d'Honneur - Grande Terre, Promotion d'Honneur - Groupe Nord, Promotion d'Honneur - Groupe Sud |
| OFC | Papua New Guinea | Papua New Guinea Premier Soccer League | 1 | Papua New Guinea Premier Soccer League | 1 | 12 | PNG National Soccer League, Papua New Guinea Premier Soccer League |
| OFC | Samoa | Upolu First Division | 2 | Upolu First Division | 2 | 8 | Upolu First Division |
| OFC | Solomon Islands | HFA Super League | 2 | HFA Super League | 2 | 15 | HFA Super League |
| OFC | Tahiti | Ligue 2 | 2 | Ligue 2 Tahiti | 2 | 8 | Ligue 2 Tahiti |
| OFC | Tonga | Tonga Major League | 1 | Tonga Major League | 1 | 12 | Tonga Major League |
| OFC | Tonga | Tonga Division 1 | 2 | Tonga Division I | 2 | 8 | Tonga Division I |
| OFC | Tuvalu | NPF League | 1 | NPF League | 1 | 30 | NPF League |
| CONCACAF | Bahamas | BFA Senior League | 1 | BFA Senior League | 1 | 12 | Bahamas Premier League, BFA Senior League |
| CONCACAF | Bermuda | Cingular Wireless Premier Division | 1 | Cingular Wireless Premier Division | 1 | 10 | Bermuda Premier Division, Cingular Wireless Premier Division |
| CONCACAF | Bonaire | Liga FFB | 1 | Liga FFB | 1 | 30 | Liga FFB |
| CONCACAF | British Virgin Islands | BVIFA National Football League | 1 | BVIFA National League | 1 | 12 | BVIFA National League, BVIFA National Football League |
| CONCACAF | Canada | Alberta Premier League | 2 | Alberta Premier League | 2 | 9 | Alberta Premier League, British Columbia Premier League, Ontario Premier League, Prairies Premier League ... |
| CONCACAF | Canada | British Columbia Premier League | 2 | British Columbia Premier League | 2 | 8 | Alberta Premier League, British Columbia Premier League, Ontario Premier League, Prairies Premier League ... |
| CONCACAF | Canada | Ontario Premier League | 2 | Ontario Premier League | 2 | 12 | Alberta Premier League, British Columbia Premier League, Ontario Premier League, Prairies Premier League ... |
| CONCACAF | Canada | Prairies Premier League | 2 | Prairies Premier League | 2 | 8 | Alberta Premier League, British Columbia Premier League, Ontario Premier League, Prairies Premier League ... |
| CONCACAF | Cayman Islands | Cayman Islands Premier League | 1 | Cayman Islands Premier League | 1 | 12 | Cayman Islands Premier League, CIFA Premier League |
| CONCACAF | Cuba | Liga Nacional de Cuba | 1 | Liga Nacional de Cuba | 1 | 16 | Cuban Premier League, Liga Nacional de Cuba |
| CONCACAF | El Salvador | Liga de Ascenso de El Salvador | 2 | Liga de Ascenso de El Salvador | 2 | 24 | Liga de Ascenso de El Salvador |
| CONCACAF | French Guiana | French Guiana Régional 1 | 1 | French Guiana Régional 1 | 1 | 30 | French Guiana Régional 1 |
| CONCACAF | Guadeloupe | Guadeloupe Division of Honour | 1 | Guadeloupe Division of Honour | 1 | 30 | Guadeloupe Division of Honour |
| CONCACAF | Guatemala | Liga Primera Gana777 | 2 | Liga Primera Gana777 | 2 | 20 | Liga Primera Gana777 |
| CONCACAF | Martinique | Martinique Championnat National | 1 | Martinique Championnat National | 1 | 30 | Martinique Championnat National |
| CONCACAF | Mexico | Premier A | 4 | Liga Premier A | 4 | 20 | Liga Premier Serie B, Liga Premier A |
| CONCACAF | Mexico | Premier B | 5 | Liga Premier B | 5 | 10 | Liga Premier B |
| CONCACAF | Montserrat | Montserrat Championship | 1 | Montserrat Championship | 1 | 12 | Montserrat Championship |
| CONCACAF | Saint Martin | Saint-Martin Senior League | 1 | Saint-Martin Senior League | 1 | 30 | Saint-Martin Senior League |
| CONCACAF | Sint Maarten | Sint Maarten Premier League | 1 | Sint Maarten Premier League | 1 | 30 | Sint Maarten Premier League |
| CONCACAF | Turks and Caicos Islands | Provo Premier League | 1 | Provo Premier League | 1 | 8 | Turks and Caicos Premier League, Provo Premier League |
| CONCACAF | United States | MLS Next Pro East | 3 | MLS Next Pro East | 3 | 16 | MLS Next Pro, MLS Next Pro East, MLS Next Pro West |
| CONCACAF | United States | MLS Next Pro West | 3 | MLS Next Pro West | 3 | 14 | MLS Next Pro, MLS Next Pro East, MLS Next Pro West |
| CONCACAF | US Virgin Islands | USVISF Premier League | 1 | USVISF Premier League | 1 | 8 | US Virgin Islands Premier League, USVISF Premier League |
| CONMEBOL | Argentina | Primera C Metropolitana | 4 | Primera C Metropolitana Zona A | 4 | 14 | Primera C Metropolitana Zona A, Primera C Metropolitana Zona B, Torneo Argentino del Interior, Torneo Argentino del Interior Zona 2 ... |
| CONMEBOL | Argentina | Torneo Promocional Amateur | 5 | Torneo Promocional Amateur | 5 | 8 | Torneo Promocional Amateur, Torneo Promocional Amateur Zona B, Regional Norte, Regional Norte Zona 2 ... |
| CONMEBOL | Perú | Liga 3 | 3 | Liga 3 | 3 | 9 | Liga 3, Liga 3 Grupo 2, Liga 3 Grupo 3, Liga 3 Grupo 4 ... |
| CONMEBOL | Venezuela | Liga FUTVE 3 | 3 | Liga FUTVE 3 | 3 | 19 | Tercera Interregional 1, Tercera Interregional 2, Tercera Interregional 3, Tercera Interregional 4 ... |
| UEFA | Belgium | Flemish Division 2 VV A | 4 | Belgian Division 2 VV A | 4 | 16 | Belgian Division 2 VV A, Belgian Division 2 VV B, Belgian Division 2 ACFF |
| UEFA | Belgium | Flemish Division 2 VV B | 4 | Belgian Division 2 VV B | 4 | 16 | Belgian Division 2 VV A, Belgian Division 2 VV B, Belgian Division 2 ACFF |
| UEFA | Netherlands | Derde Divisie A | 4 | Derde Divisie A | 4 | 18 | Derde Divisie A, Derde Divisie B |
| UEFA | Netherlands | Derde Divisie B | 4 | Derde Divisie B | 4 | 18 | Derde Divisie A, Derde Divisie B |
| AFC | Guam | Guam Soccer League | 1 | Guam Soccer League | 1 | 12 | Guam Soccer League |
| AFC | Northern Mariana Islands | Marianas Soccer League 1 | 1 | Marianas Soccer League 1 | 1 | 30 | Marianas Soccer League 1, Marianas Soccer League 2 |
| AFC | Sri Lanka | Sri Lanka Super League | 1 | Sri Lanka Super League | 1 | 12 | Sri Lanka Super League |
| CAF | Kenya | Kenyan National Super League | 2 | Kenyan National Super League | 2 | 21 | Kenyan National Super League |

## Parecida

| Conf. | País | Competición | Nivel | En el mundo | Nivel | Clubes | Ese nivel ya tiene |
|---|---|---|---|---|---|---|---|
| OFC | New Caledonia | Promotion d'Honneur - Groupe Sud (Poule A) | 2 | Promotion d'Honneur - Groupe Sud | 2 | 12 | Promotion d'Honneur - Grande Terre, Promotion d'Honneur - Groupe Nord, Promotion d'Honneur - Groupe Sud |
| OFC | New Caledonia | Promotion d'Honneur - Groupe Sud (Poule B) | 2 | Promotion d'Honneur - Groupe Sud | 2 | 12 | Promotion d'Honneur - Grande Terre, Promotion d'Honneur - Groupe Nord, Promotion d'Honneur - Groupe Sud |
| OFC | New Zealand | Southern League | 3 | Southern League | 2 | 12 | Central League 2, Canterbury Premiership League, ODT Southern Men's Premier League, NRFL Conference |
| CONCACAF | Canada | LS Pro | 2 | LS Pro | 1 | 12 | Alberta Premier League, British Columbia Premier League, Ontario Premier League, Prairies Premier League ... |
| CONCACAF | Canada | Ontario Premier League 1 | 3 | Ontario Premier League 1 | 1 | 12 | Ontario Premier League 2, Ligue 2 Québec |
| CONCACAF | United States | USL League One | 3 | USL League One | 4 | 17 | MLS Next Pro, MLS Next Pro East, MLS Next Pro West |
| UEFA | Portugal | Campeonato de Portugal - Serie A | 4 | Campeonato de Portugal A | 3 | 12 | Liga 3 North, Liga 3 South |
| UEFA | Portugal | Campeonato de Portugal - Serie B | 4 | Campeonato de Portugal B | 3 | 14 | Liga 3 North, Liga 3 South |
| UEFA | Portugal | Campeonato de Portugal - Serie C | 4 | Campeonato de Portugal C | 3 | 13 | Liga 3 North, Liga 3 South |
| UEFA | Portugal | Campeonato de Portugal - Serie D | 4 | Campeonato de Portugal D | 3 | 13 | Liga 3 North, Liga 3 South |
| AFC | Northern Mariana Islands | Marianas Soccer League 2 | 2 | Marianas Soccer League 2 | 1 | 30 |  |

## Falta

| Conf. | País | Competición | Nivel | En el mundo | Nivel | Clubes | Ese nivel ya tiene |
|---|---|---|---|---|---|---|---|
| OFC | Tahiti | Ligue 2 Moorea | 3 | FALTA |  |  |  |
| OFC | Tahiti | Ligue 2 Raiatea | 3 | FALTA |  |  |  |
| CONCACAF | Canada | Ligue1 Québec | 3 | FALTA |  |  | Ontario Premier League 2, Ligue 2 Québec |
| CONCACAF | Costa Rica | Liga Transcomer | 2 | FALTA |  |  | LIASCE |
| CONCACAF | Guatemala | Liga de Fútbol Segunda División | 3 | FALTA |  |  |  |
| CONCACAF | Nicaragua | Segunda División de Nicaragua | 2 | FALTA |  |  | Liga de Ascenso de Nicaragua |
| CONCACAF | Panama | Liga Prom Tigo | 2 | FALTA |  |  | Liga Prom |
| CONCACAF | Panama | Liga de Fútbol Nacional Este | 3 | FALTA |  |  | Liga de Fútbol Nacional |
| CONCACAF | Panama | Liga de Fútbol Nacional Oeste | 3 | FALTA |  |  | Liga de Fútbol Nacional |
| CONMEBOL | Paraguay | Primera División C | 4 | FALTA |  |  | Primera C, Pre Copa Concepción, Pre Copa San Pedro, Pre Copa Cordillera ... |
| CONMEBOL | Uruguay | Primera División Amateur | 3 | FALTA |  |  | Primera Divisional C, C Inicial Serie B, C Inicial Serie C, C Torneo Final |
| CONMEBOL | Uruguay | Liga Metropolitana Amateur | 4 | FALTA |  |  | Divisional D |
| UEFA | Albania | Kategoria e Dytë A | 3 | FALTA |  |  |  |
| UEFA | Albania | Kategoria e Dytë B | 3 | FALTA |  |  |  |
| UEFA | Albania | Kategoria e Tretë | 4 | FALTA |  |  |  |
| UEFA | Andorra | Lliga Grup Pirineu | 2 | FALTA |  |  |  |
| UEFA | Azerbaijan | I Liqa | 2 | FALTA |  |  |  |
| UEFA | Azerbaijan | II Liqa | 3 | FALTA |  |  |  |
| UEFA | Belgium | Walloon Division 2 FFA | 4 | FALTA |  |  | Belgian Division 2 VV A, Belgian Division 2 VV B, Belgian Division 2 ACFF |
| UEFA | Bulgaria | Treta Liga (North-East) | 3 | FALTA |  |  |  |
| UEFA | Bulgaria | Treta Liga (South-East) | 3 | FALTA |  |  |  |
| UEFA | Bulgaria | Treta Liga (North-West) | 3 | FALTA |  |  |  |
| UEFA | Bulgaria | Treta Liga (South-West) | 3 | FALTA |  |  |  |
| UEFA | Cyprus | Cypriot Third Division | 3 | FALTA |  |  |  |
| UEFA | Cyprus | STOK Elite Division | 4 | FALTA |  |  |  |
| UEFA | Czech Republic | 3rd Bohemian Football League A | 3 | FALTA |  |  |  |
| UEFA | Czech Republic | 3rd Bohemian Football League B | 3 | FALTA |  |  |  |
| UEFA | Czech Republic | Moravian-Silesian Football League | 3 | FALTA |  |  |  |
| UEFA | Denmark | 3. division | 4 | FALTA |  |  |  |
| UEFA | Estonia | Esiliiga | 2 | FALTA |  |  |  |
| UEFA | Estonia | Esiliiga B | 3 | FALTA |  |  |  |
| UEFA | Faroe Islands | 1. division men | 2 | FALTA |  |  |  |
| UEFA | Faroe Islands | 2. division men | 3 | FALTA |  |  |  |
| UEFA | Faroe Islands | 3. division men | 4 | FALTA |  |  |  |
| UEFA | Finland | Ykkösliiga | 2 | FALTA |  |  |  |
| UEFA | Finland | Ykkönen | 3 | FALTA |  |  |  |
| UEFA | Georgia | Erovnuli Liga 2 | 2 | FALTA |  |  |  |
| UEFA | Georgia | Liga 3 | 3 | FALTA |  |  |  |
| UEFA | Georgia | Liga 4 | 4 | FALTA |  |  |  |
| UEFA | Greece | Gamma Ethniki - Group 1 | 3 | FALTA |  |  |  |
| UEFA | Greece | Gamma Ethniki - Group 2 | 3 | FALTA |  |  |  |
| UEFA | Greece | Gamma Ethniki - Group 3 | 3 | FALTA |  |  |  |
| UEFA | Greece | Gamma Ethniki - Group 4 | 3 | FALTA |  |  |  |
| UEFA | Greece | Gamma Ethniki - Group 5 | 3 | FALTA |  |  |  |
| UEFA | Greece | Gamma Ethniki - Group 6 | 3 | FALTA |  |  |  |
| UEFA | Greece | Gamma Ethniki - Group 7 | 3 | FALTA |  |  |  |
| UEFA | Greece | Gamma Ethniki - Group 8 | 3 | FALTA |  |  |  |
| UEFA | Greece | Gamma Ethniki - Group 9 | 3 | FALTA |  |  |  |
| UEFA | Greece | Gamma Ethniki - Group 10 | 3 | FALTA |  |  |  |
| UEFA | Greece | Gamma Ethniki - Group 11 | 3 | FALTA |  |  |  |
| UEFA | Iceland | 2. deild karla | 3 | FALTA |  |  |  |
| UEFA | Iceland | 3. deild karla | 4 | FALTA |  |  |  |
| UEFA | Iceland | 4. deild karla | 5 | FALTA |  |  |  |
| UEFA | Ireland | FAI National League | 3 | FALTA |  |  |  |
| UEFA | Israel | Liga Alef North | 3 | FALTA |  |  |  |
| UEFA | Israel | Liga Alef South | 3 | FALTA |  |  |  |
| UEFA | Israel | Liga Bet North A | 4 | FALTA |  |  |  |
| UEFA | Israel | Liga Bet North B | 4 | FALTA |  |  |  |
| UEFA | Israel | Liga Bet South A | 4 | FALTA |  |  |  |
| UEFA | Israel | Liga Bet South B | 4 | FALTA |  |  |  |
| UEFA | Kazakhstan | Kazakhstan Second League | 3 | FALTA |  |  |  |
| UEFA | Kosovo | Liga e Dytë | 3 | FALTA |  |  |  |
| UEFA | Latvia | LVBET Līga | 2 | FALTA |  |  |  |
| UEFA | Moldova | Liga 1 | 2 | FALTA |  |  |  |
| UEFA | Moldova | Liga 2 | 3 | FALTA |  |  |  |
| UEFA | Montenegro | Druga crnogorska liga | 2 | FALTA |  |  |  |
| UEFA | Montenegro | Treća crnogorska liga - North | 3 | FALTA |  |  |  |
| UEFA | Montenegro | Treća crnogorska liga - Center | 3 | FALTA |  |  |  |
| UEFA | Montenegro | Treća crnogorska liga - South | 3 | FALTA |  |  |  |
| UEFA | North Macedonia | 2. MFL | 2 | FALTA |  |  |  |
| UEFA | North Macedonia | 3. MFL - Region 1 | 3 | FALTA |  |  |  |
| UEFA | North Macedonia | 3. MFL - Region 2 | 3 | FALTA |  |  |  |
| UEFA | North Macedonia | 3. MFL - Region 3 | 3 | FALTA |  |  |  |
| UEFA | North Macedonia | 3. MFL - Region 4 | 3 | FALTA |  |  |  |
| UEFA | North Macedonia | 3. MFL - Region 5 | 3 | FALTA |  |  |  |
| UEFA | North Macedonia | 3. MFL - Region 6 | 3 | FALTA |  |  |  |
| UEFA | Northern Ireland | NCL Premier | 3 | FALTA |  |  |  |
| UEFA | Poland | III liga - Group I | 4 | FALTA |  |  |  |
| UEFA | Poland | III liga - Group II | 4 | FALTA |  |  |  |
| UEFA | Poland | III liga - Group III | 4 | FALTA |  |  |  |
| UEFA | Poland | III liga - Group IV | 4 | FALTA |  |  |  |
| UEFA | Romania | Liga III - Series I | 3 | FALTA |  |  |  |
| UEFA | Romania | Liga III - Series II | 3 | FALTA |  |  |  |
| UEFA | Romania | Liga III - Series III | 3 | FALTA |  |  |  |
| UEFA | Romania | Liga III - Series IV | 3 | FALTA |  |  |  |
| UEFA | Romania | Liga III - Series V | 3 | FALTA |  |  |  |
| UEFA | Romania | Liga III - Series VI | 3 | FALTA |  |  |  |
| UEFA | Romania | Liga III - Series VII | 3 | FALTA |  |  |  |
| UEFA | Romania | Liga III - Series VIII | 3 | FALTA |  |  |  |
| UEFA | Russia | Russian Second League Division A | 3 | FALTA |  |  |  |
| UEFA | Russia | Russian Second League Division B1 | 3 | FALTA |  |  |  |
| UEFA | Russia | Russian Second League Division B2 | 3 | FALTA |  |  |  |
| UEFA | Scotland | Highland Football League | 5 | FALTA |  |  |  |
| UEFA | Scotland | Lowland League East | 5 | FALTA |  |  |  |
| UEFA | Scotland | Lowland League West | 5 | FALTA |  |  |  |
| UEFA | Slovakia | III. Liga Západ | 3 | FALTA |  |  |  |
| UEFA | Slovakia | III. Liga Stred | 3 | FALTA |  |  |  |
| UEFA | Slovakia | III. Liga Východ | 3 | FALTA |  |  |  |
| UEFA | Slovenia | 3. SNL | 3 | FALTA |  |  |  |
| UEFA | Sweden | Ettan Norra | 3 | FALTA |  |  | Ettan |
| UEFA | Sweden | Ettan Södra | 3 | FALTA |  |  | Ettan |
| UEFA | Ukraine | Ukrainian Second League A | 3 | FALTA |  |  |  |
| UEFA | Ukraine | Ukrainian Second League B | 3 | FALTA |  |  |  |
| UEFA | Wales | Ardal Leagues NE | 3 | FALTA |  |  |  |
| UEFA | Wales | Ardal Leagues NW | 3 | FALTA |  |  |  |
| UEFA | Wales | Ardal Leagues SE | 3 | FALTA |  |  |  |
| UEFA | Wales | Ardal Leagues SW | 3 | FALTA |  |  |  |
| AFC | Afghanistan | Afghanistan Champions League | 1 | FALTA |  |  | Afghanistan Premier League |
| AFC | Australia | Australian Championship | 2 | FALTA |  |  |  |
| AFC | Australia | NPL Capital | 3 | FALTA |  |  |  |
| AFC | Australia | NPL NSW | 3 | FALTA |  |  |  |
| AFC | Australia | Football NSW League 1 | 4 | FALTA |  |  |  |
| AFC | Australia | Football NSW League 2 | 5 | FALTA |  |  |  |
| AFC | Australia | NPL NNSW | 3 | FALTA |  |  |  |
| AFC | Australia | Northern League One | 4 | FALTA |  |  |  |
| AFC | Australia | Zone Football League 1 | 5 | FALTA |  |  |  |
| AFC | Australia | Zone Football League 2 | 6 | FALTA |  |  |  |
| AFC | Australia | Zone Football League 3 | 7 | FALTA |  |  |  |
| AFC | Australia | NPL Queensland | 3 | FALTA |  |  |  |
| AFC | Australia | Football Queensland Premier League | 4 | FALTA |  |  |  |
| AFC | Australia | Football Queensland Premier League 2 | 5 | FALTA |  |  |  |
| AFC | Australia | NPL South | 3 | FALTA |  |  |  |
| AFC | Australia | State League South Australia 1 | 4 | FALTA |  |  |  |
| AFC | Australia | State League South Australia 2 | 5 | FALTA |  |  |  |
| AFC | Australia | NPL Tasmania | 3 | FALTA |  |  |  |
| AFC | Australia | NPL Victoria | 3 | FALTA |  |  |  |
| AFC | Australia | Victorian Premier League 1 | 4 | FALTA |  |  |  |
| AFC | Australia | Victorian Premier League 2 | 5 | FALTA |  |  |  |
| AFC | Australia | NPL West | 3 | FALTA |  |  |  |
| AFC | Australia | Football West State League 1 | 4 | FALTA |  |  |  |
| AFC | Australia | Football West State League 2 | 5 | FALTA |  |  |  |
| AFC | Bahrain | Bahraini Second Division | 2 | FALTA |  |  |  |
| AFC | Bangladesh | Bangladesh Championship League | 2 | FALTA |  |  |  |
| AFC | Bangladesh | Dhaka Senior Division League | 3 | FALTA |  |  |  |
| AFC | Bangladesh | Dhaka Second Division League | 4 | FALTA |  |  |  |
| AFC | Bangladesh | Dhaka Third Division League | 5 | FALTA |  |  |  |
| AFC | Cambodia | Cambodian League 2 | 2 | FALTA |  |  |  |
| AFC | China | China League Two | 3 | FALTA |  |  |  |
| AFC | China | Chinese Champions League Group A | 4 | FALTA |  |  |  |
| AFC | China | Chinese Champions League Group B | 4 | FALTA |  |  |  |
| AFC | China | Chinese Champions League Group C | 4 | FALTA |  |  |  |
| AFC | China | Chinese Champions League Group D | 4 | FALTA |  |  |  |
| AFC | Chinese Taipei | Taiwan Football Challenge League | 2 | FALTA |  |  |  |
| AFC | Hong Kong | Hong Kong First Division | 2 | FALTA |  |  |  |
| AFC | Hong Kong | Hong Kong Second Division League | 3 | FALTA |  |  |  |
| AFC | Hong Kong | Hong Kong Third Division League | 4 | FALTA |  |  |  |
| AFC | India | I-League 2 | 3 | FALTA |  |  |  |
| AFC | India | I-League 3 | 4 | FALTA |  |  |  |
| AFC | India | CFL Premier Division Group 1 | 5 | FALTA |  |  |  |
| AFC | India | CFL Premier Division Group 2 | 5 | FALTA |  |  |  |
| AFC | India | J&K Premier Football League | 5 | FALTA |  |  |  |
| AFC | India | Karnataka Super Division | 5 | FALTA |  |  |  |
| AFC | India | FAO Diamond League | 5 | FALTA |  |  |  |
| AFC | India | Maharashtra State League | 5 | FALTA |  |  |  |
| AFC | India | Indrajit Namchoom Arunachal League | 5 | FALTA |  |  |  |
| AFC | India | Telugu Super League | 5 | FALTA |  |  |  |
| AFC | Indonesia | Liga Nusantara Group A | 3 | FALTA |  |  |  |
| AFC | Indonesia | Liga Nusantara Group B | 3 | FALTA |  |  |  |
| AFC | Indonesia | Liga Nusantara Group C | 3 | FALTA |  |  |  |
| AFC | Iran | Iran League 2 Group 1 | 3 | FALTA |  |  |  |
| AFC | Iran | Iran League 2 Group 2 | 3 | FALTA |  |  |  |
| AFC | Iran | Iran League 3 Group 1 | 4 | FALTA |  |  |  |
| AFC | Iran | Iran League 3 Group 2 | 4 | FALTA |  |  |  |
| AFC | Iran | Iran League 3 Group 3 | 4 | FALTA |  |  |  |
| AFC | Iraq | Iraqi First Division League Group 1 | 3 | FALTA |  |  |  |
| AFC | Iraq | Iraqi First Division League Group 2 | 3 | FALTA |  |  |  |
| AFC | Japan | Japan Football League | 4 | FALTA |  |  |  |
| AFC | Japan | Hokkaido Soccer League | 5 | FALTA |  |  |  |
| AFC | Japan | Tohoku Soccer League 1 | 5 | FALTA |  |  |  |
| AFC | Japan | Tohoku Soccer League 2 | 6 | FALTA |  |  |  |
| AFC | Japan | Kanto Soccer League 1 | 5 | FALTA |  |  |  |
| AFC | Japan | Kanto Soccer League 2 | 6 | FALTA |  |  |  |
| AFC | Japan | Hokushinetsu Football League 1 | 5 | FALTA |  |  |  |
| AFC | Japan | Hokushinetsu Football League 2 | 6 | FALTA |  |  |  |
| AFC | Japan | Tokai Adult Soccer League 1 | 5 | FALTA |  |  |  |
| AFC | Japan | Tokai Adult Soccer League 2 | 6 | FALTA |  |  |  |
| AFC | Japan | Kansai Adult Soccer League 1 | 5 | FALTA |  |  |  |
| AFC | Japan | Kansai Adult Soccer League 2 | 6 | FALTA |  |  |  |
| AFC | Japan | Chugoku Soccer League | 5 | FALTA |  |  |  |
| AFC | Japan | Shikoku Soccer League | 5 | FALTA |  |  |  |
| AFC | Japan | Kyushu Soccer League | 5 | FALTA |  |  |  |
| AFC | Jordan | Jordanian First Division League | 2 | FALTA |  |  |  |
| AFC | Jordan | Jordanian Second Division League | 3 | FALTA |  |  |  |
| AFC | Kuwait | Kuwaiti Division One | 2 | FALTA |  |  |  |
| AFC | Kyrgyzstan | Kyrgyz First League | 2 | FALTA |  |  |  |
| AFC | Laos | Lao League 2 | 2 | FALTA |  |  |  |
| AFC | Lebanon | Lebanese Third Division | 3 | FALTA |  |  |  |
| AFC | Macau | Campeonato da 2ª Divisão do Futebol | 2 | FALTA |  |  |  |
| AFC | Maldives | FAM Second Division | 2 | FALTA |  |  |  |
| AFC | Mongolia | Mongolian First League | 2 | FALTA |  |  |  |
| AFC | Myanmar | M League 2 | 2 | FALTA |  |  |  |
| AFC | Oman | Oman First Division League | 2 | FALTA |  |  |  |
| AFC | Saudi Arabia | Saudi Third Division League - Group A | 4 | FALTA |  |  |  |
| AFC | Saudi Arabia | Saudi Third Division League - Group B | 4 | FALTA |  |  |  |
| AFC | Saudi Arabia | Saudi Third Division League - Group C | 4 | FALTA |  |  |  |
| AFC | Saudi Arabia | Saudi Third Division League - Group D | 4 | FALTA |  |  |  |
| AFC | Singapore | SFL Division 1 | 2 | FALTA |  |  |  |
| AFC | Singapore | SFL Division 2 | 3 | FALTA |  |  |  |
| AFC | Singapore | Island Wide League | 4 | FALTA |  |  |  |
| AFC | South Korea | K3 League | 3 | FALTA |  |  |  |
| AFC | South Korea | K4 League | 4 | FALTA |  |  |  |
| AFC | Sri Lanka | Sri Lanka Champions League | 2 | FALTA |  |  |  |
| AFC | Syria | Syrian First Division | 2 | FALTA |  |  |  |
| AFC | Tajikistan | Tajikistan First League | 2 | FALTA |  |  |  |
| AFC | United Arab Emirates | UAE Second Division League | 3 | FALTA |  |  |  |
| AFC | United Arab Emirates | UAE Third Division League | 4 | FALTA |  |  |  |
| AFC | Uzbekistan | Uzbekistan First League | 3 | FALTA |  |  |  |
| AFC | Vietnam | Vietnamese Second Division | 3 | FALTA |  |  |  |
| AFC | Vietnam | Vietnamese Third Division | 4 | FALTA |  |  |  |
| AFC | Yemen | Yemeni Second Division | 2 | FALTA |  |  |  |
| CAF | Algeria | Ligue 2 Centre-Est | 2 | FALTA |  |  | League 2 LNFA Centre-West, League 2 LNFA Centre-East |
| CAF | Algeria | Inter-Régions Est | 3 | FALTA |  |  |  |
| CAF | Algeria | Inter-Régions Centre-Est | 3 | FALTA |  |  |  |
| CAF | Algeria | Inter-Régions Sud-Est | 3 | FALTA |  |  |  |
| CAF | Algeria | Ligue 2 Centre-Ouest | 2 | FALTA |  |  | League 2 LNFA Centre-West, League 2 LNFA Centre-East |
| CAF | Algeria | Inter-Régions Ouest | 3 | FALTA |  |  |  |
| CAF | Algeria | Inter-Régions Centre-Ouest | 3 | FALTA |  |  |  |
| CAF | Algeria | Inter-Régions Sud-Ouest | 3 | FALTA |  |  |  |
| CAF | Angola | Segundona - Grupo A | 2 | FALTA |  |  |  |
| CAF | Angola | Segundona - Grupo B | 2 | FALTA |  |  |  |
| CAF | Botswana | Botswana First Division North | 2 | FALTA |  |  |  |
| CAF | Botswana | Botswana First Division South | 2 | FALTA |  |  |  |
| CAF | Burkina Faso | BF Ligue 2 | 2 | FALTA |  |  |  |
| CAF | Burundi | Burundi Ligue B | 2 | FALTA |  |  |  |
| CAF | Cameroon | MTN Elite Two | 2 | FALTA |  |  | Elite Two |
| CAF | Congo DR | Ligue 2 Centre-Sud | 2 | FALTA |  |  |  |
| CAF | Congo DR | Ligue 2 Est | 2 | FALTA |  |  |  |
| CAF | Congo DR | Ligue 2 Ouest | 2 | FALTA |  |  |  |
| CAF | Egypt | Egyptian Second Division B - Group A | 3 | FALTA |  |  |  |
| CAF | Egypt | Egyptian Second Division B - Group B | 3 | FALTA |  |  |  |
| CAF | Egypt | Egyptian Second Division B - Group C | 3 | FALTA |  |  |  |
| CAF | Egypt | Egyptian Second Division B - Group D | 3 | FALTA |  |  |  |
| CAF | Egypt | Egyptian Second Division B - Group E | 3 | FALTA |  |  |  |
| CAF | Egypt | Egyptian Second Division B - Group F | 3 | FALTA |  |  |  |
| CAF | Ethiopia | Ethiopia Higher League A | 2 | FALTA |  |  | Ethiopian Higher League |
| CAF | Ethiopia | Ethiopia Higher League B | 2 | FALTA |  |  | Ethiopian Higher League |
| CAF | Ethiopia | Ethiopian League 1 A | 3 | FALTA |  |  |  |
| CAF | Ethiopia | Ethiopian League 1 B | 3 | FALTA |  |  |  |
| CAF | Ethiopia | Ethiopian League 1 C | 3 | FALTA |  |  |  |
| CAF | Ethiopia | Ethiopian League 1 D | 3 | FALTA |  |  |  |
| CAF | Gabon | LINAF National Foot 2 | 2 | FALTA |  |  |  |
| CAF | Gabon | LINAF Division 3 - Poule A | 3 | FALTA |  |  |  |
| CAF | Gabon | LINAF Division 3 - Poule B | 3 | FALTA |  |  |  |
| CAF | Gambia | GFA League Second Division | 2 | FALTA |  |  |  |
| CAF | Ghana | Ghana Division One - Zone 1 | 2 | FALTA |  |  |  |
| CAF | Ghana | Ghana Division One - Zone 2 | 2 | FALTA |  |  |  |
| CAF | Ghana | Ghana Division One - Zone 3 | 2 | FALTA |  |  |  |
| CAF | Guinea | Ligue 2 Pro | 2 | FALTA |  |  |  |
| CAF | Ivory Coast | Ligue 2 MTN - Poule A | 2 | FALTA |  |  |  |
| CAF | Ivory Coast | Ligue 2 MTN - Poule B | 2 | FALTA |  |  |  |
| CAF | Ivory Coast | Ligue 3 MTN - Poule A | 3 | FALTA |  |  |  |
| CAF | Ivory Coast | Ligue 3 MTN - Poule B | 3 | FALTA |  |  |  |
| CAF | Ivory Coast | Ligue 3 MTN - Poule C | 3 | FALTA |  |  |  |
| CAF | Ivory Coast | Ligue 3 MTN - Poule D | 3 | FALTA |  |  |  |
| CAF | Kenya | Kenyan National Division 1 - Zone A | 3 | FALTA |  |  |  |
| CAF | Kenya | Kenyan National Division 1 - Zone B | 3 | FALTA |  |  |  |
| CAF | Kenya | Kenyan National Division 1 - Zone C | 3 | FALTA |  |  |  |
| CAF | Kenya | Kenyan National Division 1 - Zone D | 3 | FALTA |  |  |  |
| CAF | Liberia | Liberian Second Division | 2 | FALTA |  |  |  |
| CAF | Mali | Ligue Régionale de Football de Bamako A | 2 | FALTA |  |  |  |
| CAF | Mali | Ligue Régionale de Football de Bamako B | 2 | FALTA |  |  |  |
| CAF | Mali | Ligue Régionale de Football de Gao | 2 | FALTA |  |  |  |
| CAF | Mali | Ligue Régionale de Football de Kayes | 2 | FALTA |  |  |  |
| CAF | Mali | Ligue Régionale de Football de Kidal | 2 | FALTA |  |  |  |
| CAF | Mali | Ligue Régionale de Football de Koulikoro | 2 | FALTA |  |  |  |
| CAF | Mali | Ligue Régionale de Football de Mopti | 2 | FALTA |  |  |  |
| CAF | Mali | Ligue Régionale de Football de Ségou | 2 | FALTA |  |  |  |
| CAF | Mali | Ligue Régionale de Football de Sikasso | 2 | FALTA |  |  |  |
| CAF | Mali | Ligue Régionale de Football de Tombouctou | 2 | FALTA |  |  |  |
| CAF | Morocco | Ligue Nationale Amateur | 3 | FALTA |  |  |  |
| CAF | Morocco | Amateur League I - Groupe Nord | 4 | FALTA |  |  |  |
| CAF | Morocco | Amateur League I - Groupe Sud | 4 | FALTA |  |  |  |
| CAF | Morocco | Amateur League II - Groupe Nord Est | 5 | FALTA |  |  |  |
| CAF | Morocco | Amateur League II - Groupe Nord Ouest | 5 | FALTA |  |  |  |
| CAF | Morocco | Amateur League II - Groupe Sahara | 5 | FALTA |  |  |  |
| CAF | Morocco | Amateur League II - Groupe Sud | 5 | FALTA |  |  |  |
| CAF | Niger | Ligue Nationale - Groupe A | 2 | FALTA |  |  |  |
| CAF | Niger | Ligue Nationale - Groupe B | 2 | FALTA |  |  |  |
| CAF | Nigeria | Nigeria National League - Group A | 2 | FALTA |  |  | Nigeria National League |
| CAF | Nigeria | Nigeria National League - Group B | 2 | FALTA |  |  | Nigeria National League |
| CAF | Nigeria | Nigeria National League - Group C | 2 | FALTA |  |  | Nigeria National League |
| CAF | Nigeria | Nigeria National League - Group D | 2 | FALTA |  |  | Nigeria National League |
| CAF | Senegal | Senegal Ligue 2 | 2 | FALTA |  |  |  |
| CAF | Senegal | Senegal Nationale 1 A | 3 | FALTA |  |  |  |
| CAF | Senegal | Senegal Nationale 1 B | 3 | FALTA |  |  |  |
| CAF | Senegal | Senegal Nationale 1 C | 3 | FALTA |  |  |  |
| CAF | Senegal | Senegal Nationale 1 D | 3 | FALTA |  |  |  |
| CAF | Senegal | Senegal Nationale 2 - Poule A | 4 | FALTA |  |  |  |
| CAF | Senegal | Senegal Nationale 2 - Poule B | 4 | FALTA |  |  |  |
| CAF | Senegal | Senegal Nationale 2 - Poule C | 4 | FALTA |  |  |  |
| CAF | Senegal | Senegal Nationale 2 - Poule D | 4 | FALTA |  |  |  |
| CAF | Senegal | Senegal Nationale 2 - Poule E | 4 | FALTA |  |  |  |
| CAF | Senegal | Senegal Nationale 2 - Poule G | 4 | FALTA |  |  |  |
| CAF | Senegal | Senegal Nationale 2 - Poule H | 4 | FALTA |  |  |  |
| CAF | South Africa | National First Division | 2 | FALTA |  |  | Motsepe Foundation Championship |
| CAF | South Africa | Second Division - Eastern Cape | 3 | FALTA |  |  |  |
| CAF | South Africa | Second Division - Free State | 3 | FALTA |  |  |  |
| CAF | South Africa | Second Division - Gauteng | 3 | FALTA |  |  |  |
| CAF | South Africa | Second Division - KwaZulu Natal | 3 | FALTA |  |  |  |
| CAF | South Africa | Second Division - Limpopo | 3 | FALTA |  |  |  |
| CAF | South Africa | Second Division - Mpumalanga | 3 | FALTA |  |  |  |
| CAF | South Africa | Second Division - North West | 3 | FALTA |  |  |  |
| CAF | South Africa | Second Division - Northern Cape | 3 | FALTA |  |  |  |
| CAF | South Africa | Second Division - Western Cape | 3 | FALTA |  |  |  |
| CAF | Tanzania | Tanzanian First League - Group A | 2 | FALTA |  |  | NBC Championship League |
| CAF | Tanzania | Tanzanian First League - Group B | 2 | FALTA |  |  | NBC Championship League |
| CAF | Togo | Deuxième Division - Zone Nord | 2 | FALTA |  |  |  |
| CAF | Togo | Deuxième Division - Zone Sud | 2 | FALTA |  |  |  |
| CAF | Tunisia | Ligue Professionnelle 2 - Groupe A | 2 | FALTA |  |  | Ligue Professionnelle 2 Tunisie |
| CAF | Tunisia | Ligue Professionnelle 2 - Groupe B | 2 | FALTA |  |  | Ligue Professionnelle 2 Tunisie |
| CAF | Uganda | FUFA Big League | 2 | FALTA |  |  |  |
| CAF | Uganda | Buganda Region League | 3 | FALTA |  |  |  |
| CAF | Uganda | Ugandan Eastern Region League | 3 | FALTA |  |  |  |
| CAF | Uganda | Kampala Region League | 3 | FALTA |  |  |  |
| CAF | Uganda | Kitara Region League | 3 | FALTA |  |  |  |
| CAF | Uganda | North Eastern Region League | 3 | FALTA |  |  |  |
| CAF | Uganda | Northern Region League | 3 | FALTA |  |  |  |
| CAF | Uganda | Western Region League | 3 | FALTA |  |  |  |
| CAF | Uganda | West-Nile Region League | 3 | FALTA |  |  |  |
| CAF | Zambia | National Division One North | 2 | FALTA |  |  |  |
| CAF | Zambia | National Division One South | 2 | FALTA |  |  |  |
| CAF | Zimbabwe | Zimbabwe Division One Central | 2 | FALTA |  |  |  |
| CAF | Zimbabwe | Zimbabwe Division One Eastern | 2 | FALTA |  |  |  |
| CAF | Zimbabwe | Zimbabwe Division One Northern | 2 | FALTA |  |  |  |
| CAF | Zimbabwe | Zimbabwe Division One Southern | 2 | FALTA |  |  |  |
