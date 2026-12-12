# Clasificación de copas en el menú (patrón obligatorio)

Toda copa visible en Modo Copa está registrada en **cinco sitios**. Si
falta uno, la copa no aparece clasificada; si el de carpetas está mal, el
parser rechaza el archivo entero y el menú pierde **todas** las carpetas
(`load_folders` en `tools/native/fl26cupfolders.h` devuelve 0 y no se
instala el menú clasificado).

| # | Archivo | Línea | Clave |
|---|---------|-------|-------|
| 1 | `fl26world.txt` | `ccup <master> ko=<ko> groups=.. entry=.. name=..` (o tcup) | regs del master y del ko en pesdb |
| 2 | `fl26cupmode.txt` | `cup <master> <ko> <tplMain> <tplKo> <groups> <cid>` | **cid = último campo** |
| 3 | `fl26cupconf.txt` | `<cid> <conf> <slots de ligas elegibles>` | conf: 0 UEFA, 1 CONMEBOL… |
| 4 | `fl26cups.txt` | `cup <cid> <master> name=<Nombre>` | **cid ≤ 4095** (el Lua rechaza el catálogo entero si no) |
| 5 | `fl26cupfolders.txt` | `folder <Nivel1>\|<Nivel2>\|<Nivel3>\|<ignorado>\|<cid>\|<master>\|<Nombre>` | cid único |

Reglas que impone el parser (no negociables):

- El número de líneas `folder` debe ser **exacto** al del catálogo
  (`fl26cups.txt` tras deduplicar por cid en `fl26_cup_configure`).
- El `reg` de cada carpeta debe ser el del catálogo para ese cid (en las
  copas de constructores recientes, el master; algunas nativas guardan el
  knockout o una réplica — no tocar las que ya funcionan).
- Un cid de competición **> 4095 nunca puede entrar en el menú de copas**:
  para una copa nueva se elige siempre un cid libre ≤ 4095 (quedan pocos:
  al 2026-12-12, 1190-1198 en el rango 256-4094). Las ligas sí pueden
  pasarse (no pasan por el catálogo).

## Alta de una copa (checklist)

1. Competiciones y regs en pesdb (master/gpos/ko) con cid libre ≤ 4095
   para el master; entradas de los equipos del campo.
2. Línea ccup/tcup en ambos `fl26world.txt`.
3. Línea en `fl26cupmode.txt` con la plantilla que exista para su forma
   (1 grupo: 3/4; 4: 44/45 o 104/43; 6: 41/42; 8 clubes: 9/10; 12: 34/35;
   eliminatoria directa: 46/46).
4. Línea en `fl26cupconf.txt` con los slots de las ligas elegibles.
5. Fila en `fl26cups.txt`: `cup <cid> <master> name=<Nombre>`.
6. Carpeta en `fl26cupfolders.txt`:
   `folder Nacional|<País>|Mayores|Copa|<cid>|<master>|<Nombre>`
   (clubes) o `folder Selecciones|...` (selecciones).
7. **Validar**: `python tools/fl27_cup_classify.py <juego>` debe decir OK
   (también acepta la carpeta `modules` de un stage).
8. Desplegar los seis archivos juntos (con respaldo), reiniciar y buscar
   en `sider.log` el registro de la copa y ningún error de carpetas.

## Baja de una copa

Quitar en el mismo orden inverso: carpeta, catálogo, conf, cupmode y la
línea ccup del mundo (las filas de pesdb pueden quedar; retirar el código
con el patrón `retire()` de `fl27_copas_pendientes.py` si estorba).
Validar y reiniciar igual. Nunca dejar una carpeta sin su fila de
catálogo ni al revés: el conteo debe seguir cuadrando.

## Incidente del 2026-12-12 (por qué este documento)

Las copas inglesas nuevas (EFL Trophy, FA Trophy, FA Vase, NLS Cup) se
crearon con cids 4252+ y carpetas con el knockout en el campo cid, sin
filas en `fl26cups.txt`. El conteo carpeta/catálogo dejó de cuadrar
(1052 contra 1048) y el menú de copas perdió todo el encarpetado.
Recuperación: revertir los tres txt al respaldo anterior (1048=1048) y
recolocar las copas en cids 1198-1195 con sus cinco registros
(`tools/fl27_england_cups_cidfix.py`), verificado con
`tools/fl27_cup_classify.py`.

## Cierre del incidente (2026-12-12, desplegado)

Corregido y desplegado con respaldo `D:\FL27-backups\cups-cidfix-20261212-142333`:
las cuatro copas inglesas pasaron a cids 1198 (EFL Trophy), 1197 (FA
Trophy), 1196 (FA Vase) y 1195 (NLS Cup), con sus cinco registros (pesdb,
`fl26cupmode.txt`, `fl26cupconf.txt`, `fl26cups.txt` y
`fl26cupfolders.txt`). Validación previa: 1052 catálogo = 1052 carpetas.
Arranque verificado: `fl26cup: folders: hooks=1`, CupSelect instalado,
«cup 36085/36087/36089/36091 … 8 groups, 48 entries» y sin errores de Lua.
El menú de copas conserva el encarpetado completo y las cuatro copas
aparecen bajo Nacional ▸ Inglaterra ▸ Mayores ▸ Copa.