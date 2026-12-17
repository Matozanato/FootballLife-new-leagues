# Select Team: la raíz y los menús que no son ligas (FL27)

13/12/2026. Responde a si se pueden crear «slots tipo Europa» para Oceania, No-FIFA, CONIFA,
WUFA y el menú de Classics, con las mismas características, y cuántos hay.
Medido sobre `fl26confgroups.dll` y el `confgroups` del mundo instalado (3.013 slots útiles).

## Qué es real hoy

La raíz combina las filas del juego con grupos. Normalmente un grupo se abre en sus países y cada país en sus ligas; el país lleva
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

Otros grupos: CONMEBOL 531, CONCACAF 160, AFC 260, CAF 284, OFC 65, Regionales 14,
Sub 852, Clubes No-FIFA 52. Total 3.013 sin el centinela 123. El cargador anterior contaba 3.014 y 2.864 con país.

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
    Europa, África, Norte y Centroamérica, América del Sur, Asia,
    Oceania, No-FIFA, CONIFA, WUFA, Classics,
    Classic Teams nativo (5 y 6 si existen), Otros,
    Regionales, Sub, Clubes No-FIFA.

En Fusion, el filtro de copas internas descartaba Classic Teams por el texto de la fila.
Ahora conserva una fila por slot nativo presente, con nombre y equipos del juego. El grupo 12
es independiente. No se inventan filas en modos que omiten los clásicos. SPclassics confirma
0x05. Los equipos 900–910 coinciden byte por byte con Megapack y el pack Classics;
432 asignaciones en Fusion. Los slots 5, 6 y 123 no admiten mapeo de grupo.
Pruebas: 112 controles nativos, 70 del cargador y 47 sitios del EXE; 43 controles con la
base y otros 43 con Fusion (Nueva Zelanda OFC 166, distinguiendo nombres repetidos).

## Límites medidos

- `NG 14`: añadir más grupos de raíz es código y una línea de nombres; no hay tope de datos.
- `MAXSLOT 6400` es el tamaño de los vectores del DLL; el arranque confirma 6.400 posiciones y 13 bits.
- `NCTRY 1024` ids de país; `MAXR 8192` filas por lista.
- Pendiente tras reiniciar: comprobar en Exhibición el título, entrar en ambos Classics y volver a la raíz.

## 15/12/2026: las cinco selecciones mayores pasan a listas nativas

Los grupos 6 Oceania, 7 No-FIFA, 8 CONIFA, 13 WUFA y 9 Regionales e históricas ya no usan
151 competiciones de un equipo: `fl26confgroups` los dibuja como filas de lista de equipos
al estilo de las selecciones nativas a partir de la línea `confteams` del mundo, y las 151
ligas de un equipo se quitaron del mundo y de las tablas. Detalle en
[fl27-selection-lists.md](fl27-selection-lists.md). Las filas de grupo desaparecen de
Competition Info como competiciones de un equipo. Después se simplificaron igual las 852
ligas Sub del grupo 10 en 24 listas nativas por continente y categoría
[fl27-sub-selection-lists.md](fl27-sub-selection-lists.md).
