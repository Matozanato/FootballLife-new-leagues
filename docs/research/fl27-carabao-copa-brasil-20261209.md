# FL27: Carabao Cup de 92 y Copa do Brasil de 126 (09/12/2026)

Aplicado al mundo vivo (respaldo `D:\FL27-backups\carabao-copa-brasil-20261209-164642`) con
`tools/fl27_carabao_copa_brasil.py`. La DLL acepta las 226 copas fuera del juego.
**Sin verificar** en un arranque ni en partidos.

## Qué había

| copa | estado |
|---|---|
| Copa Argentina (reg 59, nissindiaz) | 64 clubes, funciona; no se toca |
| Copa do Brasil | las 12 fases regionales apuntaban a regulaciones inexistentes (`ko=3148…`) y `fl26swiss` las descartaba |
| Carabao Cup | no estaba en este mundo |

El motor `kcup` de nissindiaz (PR Matozanato #156) no está en la DLL instalada; las dos copas
usan `tcup`.

## Carabao Cup (reg 272, 92 clubes)

1. 72 clubes: Championship 24, League One 21, League Two 24, National League 3.
2. Entran los puestos 9-20 de la Premier League.
3. Entran los puestos 1-8.
4. Octavos, cuartos, semifinales a doble partido y final.

Sin sorteo norte/sur y sin plaza de Conference League para el campeón.

## Copa do Brasil (126 clubes)

- Fase previa (reg 735): 106 clubes de los estatales, cuatro rondas hasta 12.
- Fase final (reg 31, la propia del juego): esos 12 y los 20 de la Série A, desde dieciseisavos.
- Si un ganador de la previa ya está por la Série A, pasa su rival.
