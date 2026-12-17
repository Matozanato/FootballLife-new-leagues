# FL27: escudos provisionales y cómo cambiarlos por los reales

Estado al 10/12/2026 (juego `D:\SP Football Life 2027 - copia (2)`, raíz `livecpk\_FL26Fusion`).

## Cuatro tipos de provisional

Un archivo suelto `common/render/symbol/flag/e_<id>_r[_l|_ll].png` gana siempre al escudo del cpk, así que
un provisional tapa el escudo real aunque este exista en `Data/dt15_x64.cpk`.

| Tipo | Quién lo dibuja | Cómo se reconoce (`tools/fl27_placeholder_crests.py`) |
|---|---|---|
| Anillo con el número o la abreviatura | `tools/mkcrests.py` | `is_placeholder(img, id)`: los colores que `mkcrests.colours(id)` da a ese id |
| Anillo con los colores de otro id | `mkcrests.py`, cuando el club tenía otro id | `is_any_placeholder(img)`: anillo con saturación 0.62 y brillo 0.55, relleno con 0.42 y 0.93, mismo tono |
| Escudo con banda y tres letras | `tools/shieldcrest.py` | `is_shield(img)`: la banda sobresale del escudo (47–66 % de alto) con transparencia encima y debajo |
| Bandera del país | pase de Fusion | `is_flag(img)`: caja 3:2 fija (1–99 % de ancho, 16–84 % de alto) con marco gris claro (222,222,222) de w/32; no cuenta en selecciones |

`is_generated(img, id)` agrupa los cuatro. Los puntos de muestra evitan la etiqueta: con 128 px, una
etiqueta de 5 cifras tapa el punto lateral del anillo.

## Receta (en este orden; cada paso hace copia de los provisionales en `D:\FL27-backups`)

1. `python tools/fl27_placeholder_crests.py <juego> --apply`: el escudo del `dt15` encima del
   provisional, solo en ids del juego (< 65536) con el mismo nombre en el mundo y en el `Team.bin` base.
2. `python tools/fl27_pack_crests.py <juego> --apply`: desde `D:\Fusion\OFCGigapack.zip` y
   `D:\GigaPack-1.0.zip`, por mismo id (mismo país, nombres con una palabra en común), por mismo nombre
   (único, mismo paréntesis) o desde el gemelo del mundo. Repetir hasta que diga 0: un club que recibe
   escudo puede dárselo a su gemelo.
3. `python tools/fl27_pack_crests.py <juego> --variants --apply`: las variantes clara/oscura (`_r_w`,
   `_r_b`) que siguen provisionales con el principal ya real.
4. `python tools/fl27_placeholder_crests.py <juego> --from-variants --apply`: un club nativo cuyo dt15 trae
   solo las versiones clara/oscura recibe como principal la que se lee mejor en fondo claro y oscuro.
5. `python tools/fl27_placeholder_crests.py <juego> --classics --apply`: los equipos clásicos («1956 Real
   Madrid») llevan el escudo de su club actual (tabla `CLASSICS`).
6. `--twin <destino>=<origen>` (en `fl27_placeholder_crests.py`) para los gemelos que el nombre no une
   (70137 «Liga de Quito» ← 1907 «LDU Quito»).

## Resultado del 10/12

- 20 clubes desde `dt15` (LaLiga, Alavés, The Strongest) + 9 que tenían escudo genérico (Partizan,
  Estrella Roja, Omonia, Bolívar, CF Montréal, Vancouver, Qarabağ, Sheriff, Pafos).
- 1614 clubes desde el paquete OFC o un gemelo; 2700 variantes clara/oscura.
- Quedan 9036 clubes con provisional (de 18 784) sin escudo en ninguna fuente local: sobre todo
  categorías inferiores (Brasil 933, Uruguay 760, España 725, Perú 591, Argentina 585, Ecuador 395).
- Guayaquil City (73482) lleva el escudo del Barcelona SC, y el paquete OFC también: necesita otra fuente.

## Equipaciones (instaladas el 10/12)

`common\kits.lua` lee `SiderAddons\content\kits\map.txt` (`<id>, "<carpeta>"`; quita los comentarios con
`#`) y, en cada carpeta, `order.ini`/`gk_order.ini` con las equipaciones y su `config.txt`. Antes estaba
vacía: ningún club tenía equipación propia.

`python tools/fl27_pack_kits.py <juego> --apply` copia las equipaciones del paquete
(`SiderAddons/content/kit-server/` del zip, 5298 clubes en el OFC) para los clubes del mundo que son
clubes del paquete, con las reglas de los escudos (mismo id en el mismo país con un nombre parecido, o
el único homónimo del país), y escribe sus líneas en un bloque `# fl27_pack_kits: begin/end` de
`map.txt`. Las carpetas van en ASCII («Atletico Ottawa»): el paquete tiene tildes en 1512 rutas y
Lua abre las rutas en la página de códigos ANSI; los nombres de archivo ya eran ASCII. Un club con
línea propia fuera del bloque la conserva.

Resultado: 5718 clubes (5699 del OFC y 19 del GigaPack), 5230 carpetas, 119 893 archivos, 3,7 GB.
Copia del `map.txt` anterior en `D:\FL27-backups\equipaciones-20261210-123204`. Para quitarlas:
borrar el bloque de `map.txt` y la carpeta `content\kits\_FL26Megapack*`.

## Lo que el paquete trae y aún no está en el juego

- Marcadores (`scoreboard-server`, 352 competiciones), trofeos y caras (`character0`): sin revisar.
