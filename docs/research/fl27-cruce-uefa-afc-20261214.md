# Cruce de las listas UEFA y AFC con el mundo FL27 (2026-12-14)

Fuentes: `Downloads/AFC.txt` (232 competiciones, 44 países) y `Downloads/UEFA teams.txt` (114, 34 países).
Mundo: `D:/SP Football Life 2027 - copia (2)` (líneas `league` de `modules/fl26world.txt` y entradas de
`CompetitionEntry.bin`). Cada competición de la lista se busca entre las ligas de su país: primero por el
nombre (traducido: Liga/League, grupo/Group, Nueva Gales del Sur/NSW…), y si no, por los clubes, con
comparación aproximada y solo en el mismo nivel. Equipo genérico = "Club <País> NN".

Estados:

- **FALTA**: no hay liga equivalente en el mundo; hay que crearla.
- **GENÉRICA**: la liga existe, pero sus equipos son genéricos; hay que poner los clubes reales.
- **DISTINTOS**: la liga existe con clubes reales, pero menos de la mitad coinciden con la lista.
- **REAL**: la liga existe y al menos la mitad de los clubes coinciden.

`ok/n` = clubes de la lista hallados en esa liga del mundo. `en juego` = clubes de la lista que ya existen
en la tabla de equipos con ese nombre exacto (normalizado), en cualquier liga.

## AFC.txt

| Estado | Competiciones | Clubes |
|---|---|---|
| FALTA | 135 | 1236 |
| GENÉRICA | 76 | 885 |
| DISTINTOS | 5 | 54 |
| REAL | 16 | 190 |

Una sola liga del mundo para varias de la lista (habría que partirla): 2560 ← Football Queensland Premier League + Football Queensland Premier League; 2576 ← China League Two - Northern Group + China League Two - Southern Group; 2464 ← Iran League 2 Group A + Iran League 2 Group B; 2600 ← Iran League 3 Group A + Iran League 3 Group B + Iran League 3 Group C; 2602 ← Iraqi Second Division League Group 1 + Iraqi First Division League Group 2; 2605 ← Tohoku Soccer League 2 North + Tohoku Soccer League 2 South; 2633 ← Uzbekistan First League - West + Uzbekistan First League - East + Uzbekistan First League - Center

| País | Nivel | Competición | Clubes | Estado | Liga del mundo (reg) | ok/n | en juego |
|---|---|---|---|---|---|---|---|
| Afghanistan | 1 | Afghanistan Champions League | 10 | FALTA | — | — | 0 |
| Afghanistan | 2 | Afghan Central Zone | 5 | FALTA | — | — | 0 |
| Afghanistan | 2 | Afghan Eastern and Southern Zone | 6 | FALTA | — | — | 1 |
| Afghanistan | 2 | Afghan North-Eastern Zone | 5 | FALTA | — | — | 0 |
| Afghanistan | 2 | Afghan Northern Zone | 5 | FALTA | — | — | 0 |
| Afghanistan | 2 | Afghan South-Western Zone | 4 | FALTA | — | — | 0 |
| Afghanistan | 2 | Afghan Western Zone | 5 | FALTA | — | — | 0 |
| Australia | 2 | Australian Championship | 16 | GENÉRICA | Australian Championship (2553, 12 clubes, 12 genéricos) | 0/16 | 9 |
| Australia | 3 | NPL Capital | 10 | GENÉRICA | NPL Capital (2554, 12 clubes, 12 genéricos) | 0/10 | 1 |
| Australia | 3 | NPL NNSW | 11 | GENÉRICA | NPL NNSW (2556, 12 clubes, 12 genéricos) | 0/11 | 1 |
| Australia | 3 | NPL NSW | 11 | REAL | NPL Nueva Gales del Sur (2457, 13 clubes, 0 genéricos) | 8/11 | 8 |
| Australia | 3 | NPL Queensland | 11 | REAL | NPL Queensland (2459, 11 clubes, 0 genéricos) | 10/11 | 10 |
| Australia | 3 | NPL South | 11 | GENÉRICA | NPL sur (2562, 12 clubes, 12 genéricos) | 0/11 | 0 |
| Australia | 3 | NPL Tasmania | 10 | GENÉRICA | NPL Tasmania (2565, 12 clubes, 12 genéricos) | 0/10 | 0 |
| Australia | 3 | NPL Victoria | 10 | REAL | NPL Victoria (2458, 10 clubes, 0 genéricos) | 7/10 | 6 |
| Australia | 3 | NPL West | 11 | GENÉRICA | NPL oeste (2568, 12 clubes, 12 genéricos) | 0/11 | 0 |
| Australia | 4 | Football NSW League 1 | 16 | REAL | Liga 1 de Nueva Gales del Sur (2460, 12 clubes, 0 genéricos) | 10/16 | 8 |
| Australia | 4 | Football Queensland Premier League | 13 | GENÉRICA | Football Queensland Liga premier (2560, 12 clubes, 12 genéricos) | 0/13 | 0 |
| Australia | 4 | Football West State League 1 | 12 | GENÉRICA | Football oeste Liga estatal 1 (2569, 12 clubes, 12 genéricos) | 0/12 | 0 |
| Australia | 4 | Northern League One | 10 | REAL | Liga 1 del Norte de Australia (2461, 10 clubes, 0 genéricos) | 10/10 | 9 |
| Australia | 4 | State League South Australia 1 | 12 | GENÉRICA | Liga estatal sur Australia 1 (2563, 12 clubes, 12 genéricos) | 0/12 | 0 |
| Australia | 4 | Victorian Premier League 1 | 14 | GENÉRICA | Victorian Liga premier 1 (2566, 12 clubes, 12 genéricos) | 0/14 | 1 |
| Australia | 5 | Football NSW League 2 | 15 | GENÉRICA | Football NSW Liga 2 (2555, 12 clubes, 12 genéricos) | 0/15 | 0 |
| Australia | 5 | Football Queensland Premier League | 12 | GENÉRICA | Football Queensland Liga premier (2560, 12 clubes, 12 genéricos) | 0/12 | 0 |
| Australia | 5 | Football West State League 2 | 12 | GENÉRICA | Football oeste Liga estatal 2 (2570, 12 clubes, 12 genéricos) | 0/12 | 0 |
| Australia | 5 | State League South Australia 2 | 24 | GENÉRICA | Liga estatal sur Australia 2 (2564, 12 clubes, 12 genéricos) | 0/24 | 0 |
| Australia | 5 | Victorian Premier League 2 | 14 | GENÉRICA | Victorian Liga premier 2 (2567, 12 clubes, 12 genéricos) | 0/14 | 0 |
| Australia | 5 | Zone Football League 1 | 12 | GENÉRICA | Zone Football Liga 1 (2557, 12 clubes, 12 genéricos) | 0/12 | 1 |
| Australia | 6 | Zone Football League 2 | 11 | GENÉRICA | Zone Football Liga 2 (2558, 12 clubes, 12 genéricos) | 0/11 | 0 |
| Australia | 7 | Zone Football League 3 | 12 | GENÉRICA | Zone Football Liga 3 (2559, 12 clubes, 12 genéricos) | 0/12 | 0 |
| Bahrain | 2 | Bahraini First Division League | 12 | REAL | Segunda división de Baréin (2462, 11 clubes, 0 genéricos) | 7/12 | 3 |
| Bangladesh | 2 | Bangladesh Championship League | 10 | GENÉRICA | Bangladesh Championship Liga (2571, 12 clubes, 12 genéricos) | 0/10 | 1 |
| Bangladesh | 3 | Dhaka Senior Division League | 17 | GENÉRICA | Dhaka Senior División Liga (2572, 12 clubes, 12 genéricos) | 1/17 | 0 |
| Bangladesh | 4 | Dhaka Second Division League | 14 | GENÉRICA | Dhaka Segunda división Liga (2573, 12 clubes, 12 genéricos) | 0/14 | 0 |
| Bhutan | 2 | Paro District League | 18 | FALTA | — | — | 1 |
| Bhutan | 2 | Punakha District League | 8 | FALTA | — | — | 0 |
| Bhutan | 2 | Thimphu District League | 10 | FALTA | — | — | 0 |
| Brunei | 2 | Liga Daerah Belait | 7 | FALTA | — | — | 0 |
| Brunei | 2 | Liga Daerah Brunei dan Muara | 12 | FALTA | — | — | 0 |
| Cambodia | 2 | Cambodian League 2 | 9 | FALTA | — | — | 1 |
| China | 3 | China League Two - Northern Group | 12 | GENÉRICA | China Liga Two (2576, 12 clubes, 12 genéricos) | 0/12 | 1 |
| China | 3 | China League Two - Southern Group | 12 | GENÉRICA | China Liga Two (2576, 12 clubes, 12 genéricos) | 0/12 | 0 |
| China | 4 | Chinese Champions League - Group A | 16 | GENÉRICA | Liga de campeones grupo A de China (2577, 12 clubes, 12 genéricos) | 0/16 | 0 |
| China | 4 | Chinese Champions League - Group B | 16 | GENÉRICA | Liga de campeones grupo B de China (2578, 12 clubes, 12 genéricos) | 0/16 | 0 |
| China | 4 | Chinese Champions League - Group C | 16 | GENÉRICA | Liga de campeones grupo C de China (2579, 12 clubes, 12 genéricos) | 0/16 | 0 |
| China | 4 | Chinese Champions League - Group D | 16 | GENÉRICA | Liga de campeones grupo D de China (2580, 12 clubes, 12 genéricos) | 0/16 | 0 |
| China | 4 | Chinese Champions League - Group E | 13 | FALTA | — | — | 0 |
| China | 5 | Fujian Football City League | 10 | FALTA | — | — | 0 |
| China | 5 | Guangdong City Super League | 10 | FALTA | — | — | 0 |
| China | 5 | Inner Mongolia Football Super League | 12 | FALTA | — | — | 0 |
| China | 5 | Jiangsu Football City League | 13 | FALTA | — | — | 0 |
| China | 5 | SFA Super League | 6 | FALTA | — | — | 0 |
| China | 5 | Shandong Provincial Club Championship | 14 | FALTA | — | — | 0 |
| China | 5 | Sichuan City Football League | 20 | FALTA | — | — | 0 |
| Chinese Taipei | 2 | Taiwan Football Challenge League | 10 | GENÉRICA | Taiwan Football Challenge Liga (2581, 12 clubes, 12 genéricos) | 0/10 | 2 |
| East Timor | 1 | LFA Primeira Divisão | 9 | REAL | Liga Futebol Timor-Leste (458, 10 clubes, 0 genéricos) | 9/9 | 2 |
| East Timor | 2 | LFA Segunda Divisão | 10 | FALTA | — | — | 1 |
| East Timor | 3 | Divisão de Ascensão de Timor-Leste A | 18 | FALTA | — | — | 0 |
| East Timor | 3 | Divisão de Ascensão de Timor-Leste B | 17 | FALTA | — | — | 0 |
| Guam | 1 | G-League Håya Division | 9 | FALTA | — | — | 0 |
| Guam | 2 | G-League Lagu Division | 6 | FALTA | — | — | 2 |
| Hong Kong | 2 | Hong Kong First Division | 14 | GENÉRICA | Hong Kong Primera división (2582, 12 clubes, 12 genéricos) | 0/14 | 0 |
| Hong Kong | 3 | Hong Kong Second Division League | 16 | GENÉRICA | Hong Kong Segunda división Liga (2583, 12 clubes, 12 genéricos) | 0/16 | 0 |
| Hong Kong | 4 | Hong Kong Third Division League | 16 | GENÉRICA | Hong Kong Tercera división Liga (2584, 12 clubes, 12 genéricos) | 0/16 | 1 |
| India | 3 | I-League 2 | 9 | GENÉRICA | I-Liga 2 (2585, 12 clubes, 12 genéricos) | 0/9 | 4 |
| India | 4 | I-League 3 | 18 | GENÉRICA | I-Liga 3 (2586, 12 clubes, 12 genéricos) | 0/18 | 0 |
| India | 5 | CFL Premier Division Group 1 | 13 | GENÉRICA | CFL Premier División grupo 1 (2587, 12 clubes, 12 genéricos) | 0/13 | 0 |
| India | 5 | CFL Premier Division Group 2 | 12 | GENÉRICA | CFL Premier División grupo 2 (2588, 12 clubes, 12 genéricos) | 0/12 | 1 |
| India | 5 | Delhi Premier League | 9 | FALTA | — | — | 1 |
| India | 5 | FAO Diamond League | 8 | GENÉRICA | FAO Diamond Liga (2591, 12 clubes, 12 genéricos) | 0/8 | 2 |
| India | 5 | Indrajit Namchoom Arunachal League | 10 | GENÉRICA | Indrajit Namchoom Arunachal Liga (2593, 12 clubes, 12 genéricos) | 0/10 | 0 |
| India | 5 | J&K Premier Football League | 17 | GENÉRICA | J&K Premier Football Liga (2589, 12 clubes, 12 genéricos) | 0/17 | 0 |
| India | 5 | Karnataka Super Division | 17 | GENÉRICA | Karnataka Super División (2590, 12 clubes, 12 genéricos) | 0/17 | 2 |
| India | 5 | Maharashtra State League | 10 | FALTA | — | — | 0 |
| India | 5 | Telugu Super League | 8 | GENÉRICA | Telugu Super Liga (2594, 12 clubes, 12 genéricos) | 0/8 | 1 |
| Indonesia | 3 | Liga Nusantara Group A | 7 | GENÉRICA | Liga Nusantara grupo A (2595, 12 clubes, 12 genéricos) | 0/7 | 0 |
| Indonesia | 3 | Liga Nusantara Group B | 8 | GENÉRICA | Liga Nusantara grupo B (2596, 12 clubes, 12 genéricos) | 0/8 | 0 |
| Indonesia | 3 | Liga Nusantara Group C | 8 | GENÉRICA | Liga Nusantara grupo C (2597, 12 clubes, 12 genéricos) | 0/8 | 0 |
| Iran | 3 | Iran League 2 Group A | 14 | DISTINTOS | Liga 2 de Irán grupo 2 (2464, 14 clubes, 0 genéricos) | 2/14 | 9 |
| Iran | 3 | Iran League 2 Group B | 14 | REAL | Liga 2 de Irán grupo 2 (2464, 14 clubes, 0 genéricos) | 12/14 | 7 |
| Iran | 4 | Iran League 3 Group A | 12 | GENÉRICA | Iran Liga 3 grupo 3 (2600, 12 clubes, 12 genéricos) | 0/12 | 0 |
| Iran | 4 | Iran League 3 Group B | 12 | GENÉRICA | Iran Liga 3 grupo 3 (2600, 12 clubes, 12 genéricos) | 0/12 | 0 |
| Iran | 4 | Iran League 3 Group C | 12 | GENÉRICA | Iran Liga 3 grupo 3 (2600, 12 clubes, 12 genéricos) | 0/12 | 0 |
| Iraq | 3 | Iraqi First Division League Group 1 | 9 | GENÉRICA | Primera división Liga grupo 1 de Irak (2601, 12 clubes, 12 genéricos) | 0/9 | 0 |
| Iraq | 3 | Iraqi First Division League Group 2 | 9 | GENÉRICA | Primera división Liga grupo 2 de Irak (2602, 12 clubes, 12 genéricos) | 0/9 | 0 |
| Iraq | 4 | Iraqi Second Division League Group 1 | 10 | GENÉRICA | Primera división Liga grupo 2 de Irak (2602, 12 clubes, 12 genéricos) | 0/10 | 0 |
| Iraq | 4 | Iraqi Second Division League Group 2 | 10 | FALTA | — | — | 0 |
| Japan | 4 | Japan Football League | 15 | REAL | Japan Football League (2465, 13 clubes, 0 genéricos) | 12/15 | 9 |
| Japan | 5 | Chugoku Soccer League | 10 | GENÉRICA | Chugoku Soccer Liga (2614, 12 clubes, 12 genéricos) | 0/10 | 0 |
| Japan | 5 | Hokkaido Soccer League | 8 | GENÉRICA | Hokkaido Soccer Liga (2603, 12 clubes, 12 genéricos) | 0/8 | 1 |
| Japan | 5 | Hokushinetsu Football League 1 | 8 | GENÉRICA | Hokushinetsu Football Liga 1 (2608, 12 clubes, 12 genéricos) | 0/8 | 0 |
| Japan | 5 | Kansai Adult Soccer League 1 | 8 | GENÉRICA | Kansai Adult Soccer Liga 1 (2612, 12 clubes, 12 genéricos) | 0/8 | 0 |
| Japan | 5 | Kanto Soccer League 1 | 9 | GENÉRICA | Kanto Soccer Liga 1 (2606, 12 clubes, 12 genéricos) | 0/9 | 0 |
| Japan | 5 | Kyushu Soccer League | 10 | GENÉRICA | Kyushu Soccer Liga (2616, 12 clubes, 12 genéricos) | 0/10 | 0 |
| Japan | 5 | Shikoku Soccer League | 8 | GENÉRICA | Shikoku Soccer Liga (2615, 12 clubes, 12 genéricos) | 0/8 | 0 |
| Japan | 5 | Tohoku Soccer League 1 | 10 | GENÉRICA | Tohoku Soccer Liga 1 (2604, 12 clubes, 12 genéricos) | 0/10 | 0 |
| Japan | 5 | Tokai Adult Soccer League 1 | 9 | GENÉRICA | Tokai Adult Soccer Liga 1 (2610, 12 clubes, 12 genéricos) | 0/9 | 0 |
| Japan | 6 | Ehime Prefectural League | 10 | FALTA | — | — | 0 |
| Japan | 6 | Fukuoka Prefectural League | 11 | FALTA | — | — | 0 |
| Japan | 6 | Hiroshima Prefectural League | 11 | FALTA | — | — | 0 |
| Japan | 6 | Hokkaido Central League | 4 | FALTA | — | — | 0 |
| Japan | 6 | Hokkaido Eastern League | 6 | FALTA | — | — | 0 |
| Japan | 6 | Hokushinetsu Football League 2 | 8 | GENÉRICA | Hokushinetsu Football Liga 2 (2609, 12 clubes, 12 genéricos) | 0/8 | 0 |
| Japan | 6 | Kagawa Prefectural League | 8 | FALTA | — | — | 0 |
| Japan | 6 | Kagoshima Prefectural League | 8 | FALTA | — | — | 0 |
| Japan | 6 | Kansai Adult Soccer League 2 | 8 | GENÉRICA | Kansai Adult Soccer Liga 2 (2613, 12 clubes, 12 genéricos) | 0/8 | 0 |
| Japan | 6 | Kanto Soccer League 2 | 10 | GENÉRICA | Kanto Soccer Liga 2 (2607, 12 clubes, 12 genéricos) | 0/10 | 1 |
| Japan | 6 | Kumamoto Prefectural League | 9 | FALTA | — | — | 0 |
| Japan | 6 | Miyazaki Prefectural League | 7 | FALTA | — | — | 0 |
| Japan | 6 | Nagasaki Prefectural League | 8 | FALTA | — | — | 0 |
| Japan | 6 | Oita Prefectural League | 8 | FALTA | — | — | 1 |
| Japan | 6 | Okayama Prefectural League | 9 | FALTA | — | — | 0 |
| Japan | 6 | Okinawa Prefectural League | 9 | FALTA | — | — | 0 |
| Japan | 6 | Saga Prefectural League | 9 | FALTA | — | — | 0 |
| Japan | 6 | Sapporo League | 6 | FALTA | — | — | 0 |
| Japan | 6 | Shimane Prefectural League | 6 | FALTA | — | — | 0 |
| Japan | 6 | Tohoku Soccer League 2 North | 8 | GENÉRICA | Tohoku Soccer Liga 2 (2605, 12 clubes, 12 genéricos) | 0/8 | 0 |
| Japan | 6 | Tohoku Soccer League 2 South | 7 | GENÉRICA | Tohoku Soccer Liga 2 (2605, 12 clubes, 12 genéricos) | 0/7 | 0 |
| Japan | 6 | Tokai Adult Soccer League 2 | 8 | GENÉRICA | Tokai Adult Soccer Liga 2 (2611, 12 clubes, 12 genéricos) | 0/8 | 0 |
| Japan | 6 | Tokushima Prefectural League | 11 | FALTA | — | — | 1 |
| Japan | 6 | Tottori Prefectural League | 6 | FALTA | — | — | 0 |
| Japan | 6 | Yamaguchi Prefectural League | 7 | FALTA | — | — | 0 |
| Japan | 7 | Aichi Prefectural League | 7 | FALTA | — | — | 1 |
| Japan | 7 | Akita Prefectural League | 8 | FALTA | — | — | 0 |
| Japan | 7 | Aomori Prefectural League | 9 | FALTA | — | — | 0 |
| Japan | 7 | Chiba Prefectural League | 12 | FALTA | — | — | 0 |
| Japan | 7 | Fukui Prefectural League | 7 | FALTA | — | — | 0 |
| Japan | 7 | Fukushima Prefectural League | 6 | FALTA | — | — | 0 |
| Japan | 7 | Gifu Prefectural League | 13 | FALTA | — | — | 0 |
| Japan | 7 | Gunma Prefectural League | 11 | FALTA | — | — | 0 |
| Japan | 7 | Hyogo Prefectural League | 7 | FALTA | — | — | 0 |
| Japan | 7 | Ibaraki Prefectural League | 7 | FALTA | — | — | 0 |
| Japan | 7 | Ishikawa Prefectural League | 8 | FALTA | — | — | 0 |
| Japan | 7 | Iwate Prefectural League | 8 | FALTA | — | — | 0 |
| Japan | 7 | Kanagawa Prefectural League | 12 | FALTA | — | — | 0 |
| Japan | 7 | Kyoto Prefectural League | 11 | FALTA | — | — | 0 |
| Japan | 7 | Miyagi Prefectural League | 7 | FALTA | — | — | 0 |
| Japan | 7 | Nagano Prefectural League | 7 | FALTA | — | — | 0 |
| Japan | 7 | Nara Prefectural League | 10 | FALTA | — | — | 0 |
| Japan | 7 | Niigata Prefectural League | 9 | FALTA | — | — | 0 |
| Japan | 7 | Osaka Prefectural League | 14 | FALTA | — | — | 0 |
| Japan | 7 | Saitama Prefectural League | 9 | FALTA | — | — | 0 |
| Japan | 7 | Shiga Prefectural League | 12 | FALTA | — | — | 0 |
| Japan | 7 | Shizuoka Prefectural League | 12 | FALTA | — | — | 0 |
| Japan | 7 | Tochigi Prefectural League | 7 | FALTA | — | — | 0 |
| Japan | 7 | Tokyo Prefectural League | 16 | FALTA | — | — | 0 |
| Japan | 7 | Toyama Prefectural League | 7 | FALTA | — | — | 1 |
| Japan | 7 | Wakayama Prefectural League | 6 | FALTA | — | — | 0 |
| Japan | 7 | Yamagata Prefectural League | 6 | FALTA | — | — | 0 |
| Japan | 7 | Yamanashi Prefectural League | 8 | FALTA | — | — | 0 |
| Jordan | 2 | Jordanian First Division League | 12 | REAL | Primera división de Jordania (2466, 12 clubes, 0 genéricos) | 12/12 | 7 |
| Jordan | 3 | Jordanian Second Division League - Group 1 | 7 | FALTA | — | — | 0 |
| Jordan | 3 | Jordanian Second Division League - Group 2 | 7 | FALTA | — | — | 0 |
| Kuwait | 2 | Kuwaiti Division One | 7 | FALTA | — | — | 1 |
| Kyrgyzstan | 2 | Kyrgyz First League | 16 | FALTA | — | — | 1 |
| Laos | 2 | Lao League 2 | 14 | FALTA | — | — | 0 |
| Lebanon | 3 | Lebanese Third Division | 24 | FALTA | — | — | 2 |
| Macau | 2 | Campeonato da 2ª Divisão do Futebol | 10 | GENÉRICA | Campeonato da 2ª Divisão do Futebol (2622, 12 clubes, 12 genéricos) | 0/10 | 0 |
| Malaysia | 3 | Liga A2 | 17 | FALTA | — | — | 0 |
| Malaysia | 4 | A Ligue Ch. League - Bangi | 9 | FALTA | — | — | 0 |
| Malaysia | 4 | A Ligue Ch. League - K. Lumpur | 10 | FALTA | — | — | 0 |
| Malaysia | 4 | A Ligue Ch. League - Subang | 6 | FALTA | — | — | 0 |
| Malaysia | 4 | Jerantut Super League A | 8 | FALTA | — | — | 0 |
| Malaysia | 4 | Jerantut Super League B | 7 | FALTA | — | — | 0 |
| Malaysia | 4 | MAHSA A3 Community League | 9 | FALTA | — | — | 0 |
| Malaysia | 4 | Negeri Sembilan Premier League A | 9 | FALTA | — | — | 0 |
| Malaysia | 4 | Negeri Sembilan Premier League B | 10 | FALTA | — | — | 1 |
| Malaysia | 4 | Pahang Amateur League | 14 | FALTA | — | — | 0 |
| Malaysia | 4 | Perlis Super League | 6 | FALTA | — | — | 0 |
| Malaysia | 4 | Putrajaya A3 Community League | 10 | FALTA | — | — | 0 |
| Maldives | 2 | FAM Second Division | 15 | GENÉRICA | FAM Segunda división (2623, 12 clubes, 12 genéricos) | 0/15 | 1 |
| Maldives | 3 | FAM Third Division | 11 | FALTA | — | — | 0 |
| Mongolia | 2 | Mongolian First League | 8 | FALTA | — | — | 0 |
| Myanmar | 2 | M League 2 | 10 | GENÉRICA | M Liga 2 (2625, 12 clubes, 12 genéricos) | 0/10 | 0 |
| Nepal | 1 | Nepal Super League | 7 | FALTA | — | — | 0 |
| Nepal | 2 | Martyr's Memorial A-Division League | 14 | FALTA | — | — | 9 |
| Nepal | 3 | Martyr's Memorial B-Division League | 14 | FALTA | — | — | 0 |
| Nepal | 4 | Martyr's Memorial C-Division League | 14 | FALTA | — | — | 0 |
| Northern Mariana Islands | 1 | Marianas Soccer League 1 | 5 | DISTINTOS | Marianas Soccer League 1 (1910, 30 clubes, 0 genéricos) | 0/5 | 0 |
| Northern Mariana Islands | 2 | Marianas Soccer League 2 | 8 | DISTINTOS | Marianas Soccer League 2 (1911, 30 clubes, 0 genéricos) | 0/8 | 0 |
| Oman | 2 | Oman First Division League | 13 | DISTINTOS | Primera división de Omán (2467, 8 clubes, 0 genéricos) | 3/13 | 3 |
| Pakistan | 2 | PFL | 7 | FALTA | — | — | 0 |
| Palestine | 1 | Gaza Strip League | 12 | FALTA | — | — | 0 |
| Saudi Arabia | 4 | Saudi Third Division League - Group A | 10 | REAL | Tercera división saudí grupo A (2468, 9 clubes, 0 genéricos) | 6/10 | 4 |
| Saudi Arabia | 4 | Saudi Third Division League - Group B | 10 | REAL | Tercera división saudí grupo B (2469, 9 clubes, 0 genéricos) | 8/10 | 8 |
| Saudi Arabia | 4 | Saudi Third Division League - Group C | 10 | REAL | Tercera división saudí grupo C (2470, 8 clubes, 0 genéricos) | 8/10 | 4 |
| Saudi Arabia | 4 | Saudi Third Division League - Group D | 10 | REAL | Tercera división saudí grupo D (2471, 10 clubes, 0 genéricos) | 8/10 | 7 |
| Singapore | 2 | SFL Division 1 | 8 | GENÉRICA | SFL Primera división (2627, 12 clubes, 12 genéricos) | 0/8 | 0 |
| Singapore | 3 | SFL Division 2 | 10 | GENÉRICA | SFL Segunda división (2628, 12 clubes, 12 genéricos) | 0/10 | 0 |
| Singapore | 4 | Island Wide League | 21 | GENÉRICA | Island Wide Liga (2629, 12 clubes, 12 genéricos) | 0/21 | 0 |
| South Korea | 3 | K3 League | 14 | REAL | K3 League (2472, 12 clubes, 0 genéricos) | 11/14 | 8 |
| South Korea | 4 | K4 League | 13 | GENÉRICA | K4 Liga (2630, 12 clubes, 12 genéricos) | 0/13 | 0 |
| South Korea | 5 | K5 League - Busan | 6 | FALTA | — | — | 0 |
| South Korea | 5 | K5 League - Chungbuk | 6 | FALTA | — | — | 0 |
| South Korea | 5 | K5 League - Daegu | 6 | FALTA | — | — | 0 |
| South Korea | 5 | K5 League - Daejeon | 6 | FALTA | — | — | 0 |
| South Korea | 5 | K5 League - Daejon | 6 | FALTA | — | — | 0 |
| South Korea | 5 | K5 League - Gangwon | 6 | FALTA | — | — | 0 |
| South Korea | 5 | K5 League - Gwangju | 6 | FALTA | — | — | 0 |
| South Korea | 5 | K5 League - Gyeongbuk | 6 | FALTA | — | — | 0 |
| South Korea | 5 | K5 League - Incheon | 6 | FALTA | — | — | 0 |
| South Korea | 5 | K5 League - Jeonbuk | 8 | FALTA | — | — | 1 |
| South Korea | 5 | K5 League - Jeonnam | 6 | FALTA | — | — | 0 |
| South Korea | 5 | K5 League - Sejong-Chungnam | 6 | FALTA | — | — | 0 |
| South Korea | 5 | K5 League - Seoul | 8 | FALTA | — | — | 0 |
| South Korea | 5 | K5 League - Ulsan | 5 | FALTA | — | — | 0 |
| Sri Lanka | 1 | Sri Lanka Super League | 10 | GENÉRICA | Sri Lanka Super League (1738, 12 clubes, 12 genéricos) | 0/10 | 2 |
| Sri Lanka | 2 | Sri Lanka Champions League | 14 | GENÉRICA | Sri Lanka Liga de campeones (2631, 12 clubes, 12 genéricos) | 0/14 | 1 |
| Syria | 2 | Syrian First Division - Group 1 | 7 | FALTA | — | — | 0 |
| Syria | 2 | Syrian First Division - Group 2 | 6 | FALTA | — | — | 1 |
| Syria | 2 | Syrian First Division - Group 3 | 6 | FALTA | — | — | 0 |
| Syria | 2 | Syrian First Division - Group 4 | 6 | FALTA | — | — | 0 |
| Syria | 2 | Syrian First Division - Group 5 | 6 | FALTA | — | — | 1 |
| Syria | 2 | Syrian First Division - Group 6 | 6 | FALTA | — | — | 0 |
| Tajikistan | 2 | Pyervaya Ligua | 14 | DISTINTOS | Primera liga de Tayikistán (2473, 9 clubes, 0 genéricos) | 6/14 | 0 |
| Thailand | 3 | Thai League 3 - Central | 12 | FALTA | — | — | 0 |
| Thailand | 3 | Thai League 3 - East | 11 | FALTA | — | — | 0 |
| Thailand | 3 | Thai League 3 - North | 12 | FALTA | — | — | 0 |
| Thailand | 3 | Thai League 3 - Northeast | 12 | FALTA | — | — | 0 |
| Thailand | 3 | Thai League 3 - South | 10 | FALTA | — | — | 1 |
| Thailand | 3 | Thai League 3 - West | 12 | FALTA | — | — | 0 |
| Turkmenistan | 2 | Birinji Liga | 6 | FALTA | — | — | 0 |
| United Arab Emirates | 3 | UAE Second Division League | 16 | REAL | Segunda división de Emiratos Árabes Unidos (2474, 14 clubes, 0 genéricos) | 13/16 | 9 |
| United Arab Emirates | 4 | UAE Third Division League | 17 | FALTA | — | — | 1 |
| Uzbekistan | 3 | Uzbekistan First League - Center | 10 | GENÉRICA | Primera liga de Uzbekistán (2633, 12 clubes, 12 genéricos) | 0/10 | 0 |
| Uzbekistan | 3 | Uzbekistan First League - East | 10 | GENÉRICA | Primera liga de Uzbekistán (2633, 12 clubes, 12 genéricos) | 0/10 | 0 |
| Uzbekistan | 3 | Uzbekistan First League - West | 9 | GENÉRICA | Primera liga de Uzbekistán (2633, 12 clubes, 12 genéricos) | 0/9 | 0 |
| Vietnam | 3 | Vietnamese Second Division - Group A | 7 | FALTA | — | — | 1 |
| Vietnam | 3 | Vietnamese Second Division - Group B | 7 | FALTA | — | — | 1 |
| Vietnam | 4 | Vietnamese Third Division - Group A | 6 | FALTA | — | — | 0 |
| Vietnam | 4 | Vietnamese Third Division - Group B | 6 | FALTA | — | — | 0 |
| Yemen | 2 | Yemeni Second Division | 17 | FALTA | — | — | 0 |

## UEFA teams.txt

| Estado | Competiciones | Clubes |
|---|---|---|
| FALTA | 20 | 243 |
| GENÉRICA | 52 | 680 |
| DISTINTOS | 2 | 26 |
| REAL | 40 | 569 |

Una sola liga del mundo para varias de la lista (habría que partirla): 2492 ← Kategoria e Tretë A + Kategoria e Tretë B; 2529 ← Treća crnogorska liga - North + Treća crnogorska liga - Center; 2455 ← 3. SNL East + 3. SNL West

| País | Nivel | Competición | Clubes | Estado | Liga del mundo (reg) | ok/n | en juego |
|---|---|---|---|---|---|---|---|
| Albania | 3 | Kategoria e Dytë A | 11 | GENÉRICA | Kategoria e Dytë A (2490, 12 clubes, 12 genéricos) | 0/11 | 0 |
| Albania | 3 | Kategoria e Dytë B | 11 | GENÉRICA | Kategoria e Dytë B (2491, 12 clubes, 12 genéricos) | 0/11 | 0 |
| Albania | 4 | Kategoria e Tretë A | 12 | GENÉRICA | Kategoria e Tretë (2492, 12 clubes, 12 genéricos) | 0/12 | 0 |
| Albania | 4 | Kategoria e Tretë B | 12 | GENÉRICA | Kategoria e Tretë (2492, 12 clubes, 12 genéricos) | 0/12 | 0 |
| Andorra | 2 | Lliga Grup Pirineu | 8 | GENÉRICA | Lliga Grup Pirineu (2493, 12 clubes, 12 genéricos) | 0/8 | 0 |
| Azerbaijan | 2 | I Liqa | 12 | DISTINTOS | I Liqa (2424, 11 clubes, 0 genéricos) | 0/12 | 5 |
| Azerbaijan | 3 | II Liqa | 12 | GENÉRICA | II Liqa (2494, 12 clubes, 12 genéricos) | 0/12 | 0 |
| Belgium | 4 | Flemish Division 2 VV A | 16 | REAL | Belgian Division 2 VV A (1750, 16 clubes, 0 genéricos) | 12/16 | 13 |
| Belgium | 4 | Flemish Division 2 VV B | 16 | REAL | Belgian Division 2 VV B (1751, 16 clubes, 0 genéricos) | 11/16 | 12 |
| Belgium | 4 | Walloon Division 2 FFA | 18 | GENÉRICA | Segunda división FFA de Bélgica (2495, 12 clubes, 12 genéricos) | 0/18 | 12 |
| Bulgaria | 3 | Treta Liga (North-East) | 17 | FALTA | — | — | 0 |
| Bulgaria | 3 | Treta Liga (North-West) | 13 | FALTA | — | — | 0 |
| Bulgaria | 3 | Treta Liga (South-East) | 18 | FALTA | — | — | 0 |
| Bulgaria | 3 | Treta Liga (South-West) | 18 | FALTA | — | — | 0 |
| Cyprus | 3 | Cypriot Third Division | 16 | FALTA | — | — | 0 |
| Cyprus | 4 | STOK Elite Division | 16 | GENÉRICA | STOK Elite División (2501, 12 clubes, 12 genéricos) | 0/16 | 0 |
| Czech Republic | 3 | 3rd Bohemian Football League A | 16 | REAL | Tercera liga de Bohemia A (2425, 16 clubes, 0 genéricos) | 14/16 | 12 |
| Czech Republic | 3 | 3rd Bohemian Football League B | 16 | REAL | Tercera liga de Bohemia B (2426, 16 clubes, 0 genéricos) | 16/16 | 13 |
| Czech Republic | 3 | Moravian-Silesian Football League | 18 | REAL | Liga de Moravia y Silesia (2427, 17 clubes, 0 genéricos) | 17/18 | 13 |
| Denmark | 4 | 3. division | 12 | GENÉRICA | 3. division (2502, 12 clubes, 12 genéricos) | 0/12 | 0 |
| Estonia | 2 | Esiliiga | 10 | GENÉRICA | Esiliiga (2503, 12 clubes, 12 genéricos) | 0/10 | 0 |
| Estonia | 3 | Esiliiga B | 10 | GENÉRICA | Esiliiga B (2504, 12 clubes, 12 genéricos) | 0/10 | 0 |
| Faroe Islands | 2 | 1. deild | 10 | FALTA | — | — | 0 |
| Faroe Islands | 3 | 2. deild | 11 | FALTA | — | — | 0 |
| Faroe Islands | 4 | 3. deild | 10 | FALTA | — | — | 0 |
| Finland | 2 | Ykkösliiga | 9 | GENÉRICA | Ykkösliiga (2508, 12 clubes, 12 genéricos) | 0/9 | 0 |
| Finland | 3 | Ykkönen | 12 | GENÉRICA | Ykkönen (2509, 12 clubes, 12 genéricos) | 0/12 | 0 |
| Finland | 4 | Kakkonen Group A | 9 | FALTA | — | — | 0 |
| Finland | 4 | Kakkonen Group B | 10 | FALTA | — | — | 0 |
| Finland | 4 | Kakkonen Group C | 10 | FALTA | — | — | 0 |
| Georgia | 2 | Erovnuli Liga 2 | 10 | REAL | Erovnuli Liga 2 (2428, 10 clubes, 0 genéricos) | 7/10 | 4 |
| Georgia | 3 | Liga 3 | 16 | REAL | Liga 3 de Georgia (2429, 16 clubes, 0 genéricos) | 14/16 | 7 |
| Georgia | 4 | Liga 4 | 16 | GENÉRICA | Liga 4 (2510, 12 clubes, 12 genéricos) | 1/16 | 0 |
| Georgia | 5 | Regionuli Liga A | 14 | FALTA | — | — | 0 |
| Georgia | 5 | Regionuli Liga B | 16 | FALTA | — | — | 0 |
| Georgia | 5 | Regionuli Liga C | 12 | FALTA | — | — | 1 |
| Greece | 3 | Gamma Ethniki - Group 1 | 10 | REAL | Gamma Ethniki grupo 1 (2430, 8 clubes, 0 genéricos) | 7/10 | 0 |
| Greece | 3 | Gamma Ethniki - Group 10 | 12 | GENÉRICA | Gamma Ethniki grupo 10 (2514, 12 clubes, 12 genéricos) | 0/12 | 0 |
| Greece | 3 | Gamma Ethniki - Group 2 | 11 | REAL | Gamma Ethniki grupo 2 (2431, 11 clubes, 0 genéricos) | 11/11 | 1 |
| Greece | 3 | Gamma Ethniki - Group 3 | 11 | REAL | Gamma Ethniki grupo 3 (2432, 10 clubes, 0 genéricos) | 9/11 | 2 |
| Greece | 3 | Gamma Ethniki - Group 4 | 11 | REAL | Gamma Ethniki grupo 4 (2433, 11 clubes, 0 genéricos) | 11/11 | 0 |
| Greece | 3 | Gamma Ethniki - Group 5 | 11 | REAL | Gamma Ethniki grupo 5 (2434, 10 clubes, 0 genéricos) | 9/11 | 1 |
| Greece | 3 | Gamma Ethniki - Group 6 | 12 | REAL | Gamma Ethniki grupo 6 (2435, 11 clubes, 0 genéricos) | 8/12 | 1 |
| Greece | 3 | Gamma Ethniki - Group 7 | 12 | GENÉRICA | Gamma Ethniki grupo 7 (2511, 12 clubes, 12 genéricos) | 0/12 | 0 |
| Greece | 3 | Gamma Ethniki - Group 8 | 12 | GENÉRICA | Gamma Ethniki grupo 8 (2512, 12 clubes, 12 genéricos) | 0/12 | 0 |
| Greece | 3 | Gamma Ethniki - Group 9 | 11 | GENÉRICA | Gamma Ethniki grupo 9 (2513, 12 clubes, 12 genéricos) | 0/11 | 0 |
| Iceland | 3 | 2. deild karla | 12 | GENÉRICA | 2. deild karla (2516, 12 clubes, 12 genéricos) | 0/12 | 0 |
| Iceland | 4 | 3. deild karla | 12 | GENÉRICA | 3. deild karla (2517, 12 clubes, 12 genéricos) | 0/12 | 0 |
| Iceland | 5 | 4. deild karla | 10 | GENÉRICA | 4. deild karla (2518, 12 clubes, 12 genéricos) | 0/10 | 0 |
| Iceland | 6 | 5. deild karla A | 8 | FALTA | — | — | 0 |
| Iceland | 6 | 5. deild karla B | 8 | FALTA | — | — | 0 |
| Ireland | 3 | FAI National League | 15 | GENÉRICA | FAI Liga nacional (2519, 12 clubes, 12 genéricos) | 0/15 | 0 |
| Israel | 3 | Liga Alef North | 17 | REAL | Liga Alef norte (2436, 16 clubes, 0 genéricos) | 13/17 | 6 |
| Israel | 3 | Liga Alef South | 18 | REAL | Liga Alef sur (2437, 16 clubes, 0 genéricos) | 14/18 | 6 |
| Israel | 4 | Liga Bet North A | 16 | GENÉRICA | Liga Bet norte A (2520, 12 clubes, 12 genéricos) | 0/16 | 0 |
| Israel | 4 | Liga Bet North B | 16 | GENÉRICA | Liga Bet norte B (2521, 12 clubes, 12 genéricos) | 0/16 | 0 |
| Israel | 4 | Liga Bet South A | 16 | GENÉRICA | Liga Bet sur A (2522, 12 clubes, 12 genéricos) | 0/16 | 0 |
| Israel | 4 | Liga Bet South B | 16 | GENÉRICA | Liga Bet sur B (2523, 12 clubes, 12 genéricos) | 0/16 | 0 |
| Kazakhstan | 3 | Kazakhstan Second League - Group A | 9 | FALTA | — | — | 0 |
| Kazakhstan | 3 | Kazakhstan Second League - Group B | 10 | FALTA | — | — | 1 |
| Kosovo | 3 | Liga e Dytë | 16 | GENÉRICA | Liga e Dytë (2525, 12 clubes, 12 genéricos) | 0/16 | 0 |
| Latvia | 2 | Latvia 1.liga | 14 | FALTA | — | — | 0 |
| Latvia | 3 | Latvia 2.liga | 10 | FALTA | — | — | 0 |
| Moldova | 2 | Liga 1 | 11 | GENÉRICA | Liga 1 (Moldavia) (2527, 12 clubes, 12 genéricos) | 0/11 | 0 |
| Moldova | 3 | Liga 2 | 15 | GENÉRICA | Liga 2 (Moldavia) (2528, 12 clubes, 12 genéricos) | 0/15 | 0 |
| Montenegro | 2 | Druga crnogorska liga | 10 | REAL | Segunda liga de Montenegro (2438, 10 clubes, 0 genéricos) | 10/10 | 7 |
| Montenegro | 3 | Treća crnogorska liga - Center | 14 | GENÉRICA | Treća crnogorska liga norte (2529, 12 clubes, 12 genéricos) | 0/14 | 0 |
| Montenegro | 3 | Treća crnogorska liga - North | 9 | GENÉRICA | Treća crnogorska liga norte (2529, 12 clubes, 12 genéricos) | 0/9 | 0 |
| Montenegro | 3 | Treća crnogorska liga - South | 8 | GENÉRICA | Treća crnogorska liga sur (2531, 12 clubes, 12 genéricos) | 0/8 | 0 |
| Netherlands | 4 | Derde Divisie A | 18 | REAL | Derde Divisie A (1757, 18 clubes, 0 genéricos) | 14/18 | 11 |
| Netherlands | 4 | Derde Divisie B | 18 | REAL | Derde Divisie B (1758, 18 clubes, 0 genéricos) | 12/18 | 13 |
| North Macedonia | 2 | 2. MFL | 14 | REAL | Segunda liga de Macedonia del Norte (2439, 14 clubes, 0 genéricos) | 12/14 | 2 |
| North Macedonia | 3 | 3. MFL - Region 1 | 12 | GENÉRICA | 3. MFL región 1 (2532, 12 clubes, 12 genéricos) | 0/12 | 0 |
| North Macedonia | 3 | 3. MFL - Region 2 | 9 | GENÉRICA | 3. MFL región 2 (2533, 12 clubes, 12 genéricos) | 0/9 | 0 |
| North Macedonia | 3 | 3. MFL - Region 3 | 12 | GENÉRICA | 3. MFL región 3 (2534, 12 clubes, 12 genéricos) | 0/12 | 0 |
| North Macedonia | 3 | 3. MFL - Region 4 | 14 | GENÉRICA | 3. MFL región 4 (2535, 12 clubes, 12 genéricos) | 0/14 | 0 |
| North Macedonia | 3 | 3. MFL - Region 5 | 13 | GENÉRICA | 3. MFL región 5 (2536, 12 clubes, 12 genéricos) | 0/13 | 0 |
| North Macedonia | 3 | 3. MFL - Region 6 | 13 | GENÉRICA | 3. MFL región 6 (2537, 12 clubes, 12 genéricos) | 0/13 | 0 |
| Northern Ireland | 3 | NCL Premier | 12 | GENÉRICA | NCL Premier (2538, 12 clubes, 12 genéricos) | 0/12 | 0 |
| Poland | 4 | III liga - Group I | 18 | REAL | III liga grupo 1 (2440, 16 clubes, 0 genéricos) | 16/18 | 11 |
| Poland | 4 | III liga - Group II | 17 | REAL | III liga grupo 2 (2441, 17 clubes, 0 genéricos) | 16/17 | 15 |
| Poland | 4 | III liga - Group III | 18 | REAL | III liga grupo 3 (2442, 16 clubes, 0 genéricos) | 16/18 | 14 |
| Poland | 4 | III liga - Group IV | 18 | REAL | III liga grupo 4 (2443, 16 clubes, 0 genéricos) | 16/18 | 14 |
| Portugal | 4 | Campeonato de Portugal - Serie A | 14 | REAL | Campeonato de Portugal A (1693, 12 clubes, 0 genéricos) | 11/14 | 9 |
| Portugal | 4 | Campeonato de Portugal - Serie B | 14 | REAL | Campeonato de Portugal B (1694, 14 clubes, 0 genéricos) | 14/14 | 10 |
| Portugal | 4 | Campeonato de Portugal - Serie C | 14 | REAL | Campeonato de Portugal C (1695, 13 clubes, 0 genéricos) | 12/14 | 7 |
| Portugal | 4 | Campeonato de Portugal - Serie D | 14 | REAL | Campeonato de Portugal D (1696, 13 clubes, 0 genéricos) | 10/14 | 6 |
| Romania | 3 | Liga III - Series I | 12 | REAL | Liga III serie 1 (2444, 12 clubes, 0 genéricos) | 10/12 | 2 |
| Romania | 3 | Liga III - Series II | 12 | REAL | Liga III serie 2 (2445, 12 clubes, 0 genéricos) | 11/12 | 3 |
| Romania | 3 | Liga III - Series III | 12 | REAL | Liga III serie 3 (2446, 12 clubes, 0 genéricos) | 12/12 | 2 |
| Romania | 3 | Liga III - Series IV | 12 | REAL | Liga III serie 4 (2447, 11 clubes, 0 genéricos) | 11/12 | 4 |
| Romania | 3 | Liga III - Series V | 12 | REAL | Liga III serie 5 (2448, 12 clubes, 0 genéricos) | 8/12 | 2 |
| Romania | 3 | Liga III - Series VI | 12 | REAL | Liga III serie 6 (2449, 12 clubes, 0 genéricos) | 11/12 | 1 |
| Romania | 3 | Liga III - Series VII | 12 | REAL | Liga III serie 7 (2450, 11 clubes, 0 genéricos) | 10/12 | 1 |
| Romania | 3 | Liga III - Series VIII | 12 | REAL | Liga III serie 8 (2451, 11 clubes, 0 genéricos) | 11/12 | 4 |
| Russia | 3 | Russian Second League Division A | 17 | REAL | Segunda liga rusa división A (2452, 10 clubes, 0 genéricos) | 11/17 | 7 |
| Russia | 3 | Russian Second League Division B1 | 15 | REAL | Segunda liga rusa división B1 (2453, 11 clubes, 0 genéricos) | 11/15 | 8 |
| Russia | 3 | Russian Second League Division B2 | 15 | REAL | Segunda liga rusa división B2 (2454, 11 clubes, 0 genéricos) | 10/15 | 7 |
| Scotland | 5 | Highland Football League | 18 | GENÉRICA | Highland Football Liga (2539, 12 clubes, 12 genéricos) | 0/18 | 0 |
| Scotland | 5 | Lowland League East | 16 | GENÉRICA | Lowland Liga este (2540, 12 clubes, 12 genéricos) | 0/16 | 0 |
| Scotland | 5 | Lowland League West | 17 | GENÉRICA | Lowland Liga oeste (2541, 12 clubes, 12 genéricos) | 0/17 | 0 |
| Slovakia | 3 | III. Liga Stred | 14 | GENÉRICA | III. Liga Stred (2543, 12 clubes, 12 genéricos) | 0/14 | 0 |
| Slovakia | 3 | III. Liga Východ | 14 | GENÉRICA | III. Liga Východ (2544, 12 clubes, 12 genéricos) | 0/14 | 0 |
| Slovakia | 3 | III. Liga Západ | 16 | GENÉRICA | III. Liga Západ (2542, 12 clubes, 12 genéricos) | 0/16 | 0 |
| Slovenia | 3 | 3. SNL East | 14 | DISTINTOS | 3. SNL (2455, 14 clubes, 0 genéricos) | 0/14 | 0 |
| Slovenia | 3 | 3. SNL West | 14 | REAL | 3. SNL (2455, 14 clubes, 0 genéricos) | 13/14 | 9 |
| Sweden | 3 | Ettan Norra | 16 | REAL | Ettan norte (2456, 9 clubes, 0 genéricos) | 9/16 | 14 |
| Sweden | 3 | Ettan Södra | 16 | GENÉRICA | Ettan Södra (2545, 12 clubes, 12 genéricos) | 0/16 | 8 |
| Ukraine | 3 | Ukrainian Second League A | 9 | GENÉRICA | Segunda liga A de Ucrania (2546, 12 clubes, 12 genéricos) | 0/9 | 0 |
| Ukraine | 3 | Ukrainian Second League B | 9 | GENÉRICA | Segunda liga B de Ucrania (2547, 12 clubes, 12 genéricos) | 0/9 | 0 |
| Wales | 3 | Ardal Leagues NE | 16 | GENÉRICA | Ardal Leagues NE (2548, 12 clubes, 12 genéricos) | 0/16 | 2 |
| Wales | 3 | Ardal Leagues NW | 16 | GENÉRICA | Ardal Leagues NW (2549, 12 clubes, 12 genéricos) | 0/16 | 0 |
| Wales | 3 | Ardal Leagues SE | 16 | GENÉRICA | Ardal Leagues SE (2550, 12 clubes, 12 genéricos) | 0/16 | 0 |
| Wales | 3 | Ardal Leagues SW | 16 | GENÉRICA | Ardal Leagues SW (2551, 12 clubes, 12 genéricos) | 0/16 | 0 |

Aviso: el emparejamiento por nombre puede fallar con gentilicios (p. ej. "Kuwaiti Division One" figura como FALTA, pero existe "Primera división de Kuwait", reg t2). Revisar los FALTA de nivel 1-2 antes de crear.

## Aplicado (2026-12-14)

Con `tools/fl27_listas_reales.py` (cruce, especificación y plan), `tools/fl27_listas_fusion.py` (ligas
existentes) y `tools/fl27_ligas_newlife.py --custom` (ligas nuevas):

- **Ligas existentes (204)**: 1458 equipos genéricos renombrados con los clubes reales y 383 equipos
  nuevos (57 con su plantilla de NewLife; el resto con jugadores inventados de NewLife del país). Salen de
  sus ligas 200 genéricos sobrantes. Cinco ligas sin dividir pasan a ser el primer grupo: Segunda
  división de Jordania (grupo 1), Primera división de Siria (grupo 1), Segunda y Tercera de Vietnam
  (grupo A) y Segunda liga de Kazajistán (grupo A).
- **Ligas nuevas (142)**: 1257 clubes y 27.649 jugadores. Regulaciones 5097, equipos 27.264.
- **Después**: las 346 competiciones de las listas están en el mundo con clubes reales, sin genéricos.
  Quedan sin colocar 24 clubes cuyo nombre ya es de un club de otra liga (Cardiff City australiano, filiales B o II, etc.).
- **Duplicadas genéricas quitadas** (liga, filas de Competition/Regulation/Entry, slot en confgroups/confsub y
  en 11 filtros de `fl26cupconf.txt`; copia `D:/FL27-backups/duplicadas-20261214-134324`), que repetían una liga real: I-Liga 2 (cid 3525) = I-League;
  Segunda división FFA de Bélgica (cid 3435) = Belgian Division 2 ACFF; Ettan Södra (cid 3485) = Ettan.
- Copias: `D:/FL27-backups/listas-fusion-20261214-133327` y `D:/FL27-backups/ligas-newlife-20261214-133736`.
