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

## Qué falta para que sean «igual que Europa»

- **Classics** tiene 12 slots y **ningún país**: sus 12 filas salen directamente, una por
  competición. Es el único de los cinco sin nivel de país.
- **CONIFA** tiene 91 slots pero solo **6 ids de país**: al abrir el grupo se ven 6 filas y
  dentro de cada una se mezclan competiciones de selecciones distintas. Lo mismo, en menor
  medida, en No-FIFA (31/24) y WUFA (4/3).
- La causa es que la fila intermedia se agrupa por `country` (id de Country.bin), no por
  competición. Para que cada selección o clásico tenga su propia fila hacen falta ids de país
  distintos (Country.bin y bandera) o un modo «una fila por slot» por grupo.

No es un problema de capacidad: el tope real de slots de Select Team es **4.096** (la región
fija de 0x5a25e bytes da 17 por slot; 6.400 no cabe sin moverla). Hoy hay 3.014 usados y el
máximo instalado es 3.200: quedan 186 libres; con 4.096 quedarían 1.082.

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
