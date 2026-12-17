# FL27 — Fusionar el mundo grande con lo declarado en limits.md (208ec0c)

Revision en frio (09/12/2026), sin lanzar el juego. Compara D:/Fusion/world
(rebuild 2.138 ligas) contra los techos medidos del estable en
docs/research/limits.md del commit 208ec0c (rama share-2026-12).

## Numeros frente a frente

| Que | Estable (limits.md) | Fusion/world | Techo declarado |
|---|---|---|---|
| Lineas league | 1.806 | 2.138 | slots 2.048 |
| Equipos | 15.341 | 16.321 filas | 17.300 (set 97ee018) |
| Jugadores | 3.613.638 | 486.521 | 3.922.257 |
| Filas Competition | 2.824 | 3.240 | cids 4.096 |
| Cids distintos / max | 2.627 | 3.236 / 4095 | 4.096 ids |
| Filas Regulation | 3.525 | 3.790 | 4.096 |
| Slots distintos / max | 1.811 / 1.908 | 1.407 / 1.494 | 2.048 |
| Competiciones con entradas | 2.603 | 2.867 | header 255/temporada |
| Country.bin | 315 (reserva 400) | 512 (decision usuario: dejar asi) | 400 segun limits.md |

## Conclusion de compatibilidad

En numeros el mundo grande cabria en el set de caps del estable (teams17300):
equipos 16.321 < 17.300, regulations 3.790 < 4.096, cids 3.236 < 4.096,
slots 1.407 < 2.048, jugadores muy por debajo.

CORRECCION (09/12/2026, vault 683): la prueba en la copia limpia (2) lo
refuta. Con caps17300 (97ee018) el mundo fusionado (2.170 ligas) crashea
BEX64 ucrtbase+0x11858 a los ~80-85 s en 4 sesiones, tambien sin fl26cup y
con joindll/catlist ya arreglados. Con el set caps24000 (con el que se
construyo el mundo) la sesion sigue viva pasados 150 s. El set de caps y el
mundo forman un par: ESTE mundo exige teams24000/regulations4096. Que los
conteos queden bajo los techos no basta para cambiar de set.
Pendiente: sesion larga del usuario en la copia (2) antes de instalar en pruebas.

Conflictos reales a la hora de fusionar:

1. Slots: la numeracion del estable (hasta 1.908, 1.811 ocupados) y la del
   rebuild (465..1.494) se solapan. No se pueden sumar tal cual: al mundo
   grande le quedan 641 slots libres (<2048), suficientes para injertar lo
   unico que solo tiene el estable (32 ligas Sub-17 de clubes + variantes).
2. Regulations: quedan 306 filas libres. Las 32 ligas Sub-17 entran, pero
   cualquier injerto grande posterior exige ampliar caps (regenerar set).
3. Country: limits.md declara reserva de 400; el staging lleva 512 por
   decision del usuario. Si el motor dimensiona la lista de paises en 400,
   sobran 112 filas: la opcion segura es recortar a 400 (fids 322..399 con
   fila; 414-467 rowless como en el estable). Decision pendiente, no aplicada.
4. Jugadores: el estable trae 3,6M de plantillas reales; la fusion trae
   paquetes de 26-30 por club (486k). Son dos profundidades distintas:
   fusionar plantillas reales exige remapeo pid/asignacion equipo a equipo
   (patron P9), no basta copiar Player.bin.
5. Serveslot (fl26clubs): limits.md midio 1.553 slots servidos con
   MAX_CFG 2048. Toda liga del mundo fusionado debe quedar servida; se
   verifica en el log de arranque (conteo de ligas pasadas competition id 255).

## Receta de fusion (esto con eso)

1. Base: D:/Fusion/world (el grande). Entorno: set caps24000 (el de la
   construccion del mundo; 17300 de 97ee018 descartado, ver correccion) o
   caps regenerado a la medida si se supera algun techo (regulations es el
   primero que se agota).
2. Injertar solo lo exclusivo del estable: 32 ligas Sub-17 (clubes) en slots
   libres >= 362 con grupo 10, cids >= 256 libres, regs correlativos nuevos;
   y los 3 equipos variantes solo si no son renombres (DR Congo, Sportivo 2 de Mayo, U. Catolica del Ecuador).
3. Copas: el grande ya es superconjunto (0 exclusivas del estable; +5 fases Intercontinental).
4. Country: mantener 512 en staging; antes de instalar, decidir 400 vs 512
   con una sola prueba en la copia limpia (2).
5. Instalar SOLO en la copia limpia (2) con /MIR, caps + modulos de la misma
   era que el mundo, y verificar: patron de grupos, serveslot, hashes, arranque.
6. Documentar cada paso en esta carpeta de docs y en el vault antes de darlo por hecho.
