# Select Team: la raíz y los menús que no son ligas (FL27)

13/12/2026. Responde a si se pueden crear «slots tipo Europa» para Oceania, No-FIFA, CONIFA,
WUFA y el menú de Classics, con las mismas características, y cuántos hay.
Medido sobre `fl26confgroups.dll` y el `confgroups` del mundo instalado (3.014 slots).

## Qué es real hoy

La raíz de Select Team no son slots sueltos: son **grupos**. El DLL emite, en este orden,
las filas de grupo y después las filas del juego (selecciones nacionales, «Otros», Classic
Teams nativo). Cada grupo se abre en sus países y cada país en sus ligas; el país lleva
bandera, emblema, recuento y League Info a la derecha. Eso es exactamente «tipo Europa».

Hay **14 grupos** y los cinco pedidos ya existen como fila de raíz:

| Grupo | Slots | Países con fila | Ligas/competiciones |
|---|---:|---:|---:|
| 0 UEFA (referencia) | 646 | 55 | 646 |
| 6 Oceania | 11 | 11 | 11 |
| 7 No-FIFA | 31 | 24 | 31 |
| 8 CONIFA | 91 | 6 | 91 |
| 13 WUFA | 4 | 3 | 4 |
| 12 Classics | 12 | 0 | 12 |
| **Los cinco** | **149** | **44** | **149** |

Otros grupos: CONMEBOL 532, CONCACAF 160, AFC 260, CAF 284, OFC 65, Regionales 14,
Sub 852, Clubes No-FIFA 52. Total 3.014 slots; 2.879 con país y 248 regiones.

## Cómo quedan «igual que Europa» (hecho)

El cargador `fl26confgroups.lua` ya tenía un modo directo para No-FIFA y CONIFA: pone el país del
slot a -1 y la fila es la competición, con su nombre y su emblema. Se extendió a los cinco:
Oceania (6), No-FIFA (7), CONIFA (8), Classics (12) y WUFA (13). Cada uno lista **una fila por
competición**, sin una fila de país intermedia que mezclaría 91 selecciones CONIFA en 6 países o
escondería los 12 clásicos tras un país inexistente.

- Oceania: 11 filas. No-FIFA: 31. CONIFA: 91. WUFA: 4. Classics: 12. Total 149.
- Clubes No-FIFA (11) conserva el nivel de país: un país con dos divisiones necesita su fila «+».
- Selecciones Sub (10) conserva continente → país → Sub.
- El modo es reversible: basta quitar el grupo de `direct_group` en el cargador.

## Orden de la raíz (cambiado)

El orden ya no es el número de grupo: `GORD` en `tools/native/fl26confgroups.c` lo fija.

    UEFA, CONMEBOL, CONCACAF, AFC, CAF, OFC,
    Oceania, No-FIFA, CONIFA, WUFA, Classics,
    Regionales, Sub, Clubes No-FIFA,
    (filas del juego: selecciones, Otros, Classic Teams nativo)

Los cinco quedan después de Asia y antes de las filas nativas. El número de grupo del
`confgroups` no cambia; solo cambia el orden en pantalla. Verificado con
`test_confgroups.py` (36) y `test_confgroups_dll.py` (70), sin fallos.

## Límites medidos

- `NG 14`: añadir más grupos de raíz es código y una línea de nombres; no hay tope de datos.
- `MAXSLOT 6400` es el tamaño de los vectores del DLL; los slots reales siguen siendo 3.200.
- `NCTRY 1024` ids de país; `MAXR 8192` filas por lista.
- Pendiente de ver en partida: orden, recuentos y que Classics/CONIFA se comporten como se
  decida (por país o una fila por competición).
