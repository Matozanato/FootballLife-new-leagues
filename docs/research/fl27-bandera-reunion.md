# Bandera de Reunión (FL27)

Reunión es un departamento de ultramar francés, pero en el mundo Fusion se muestra
con su bandera propia (Lo Mavéli: fondo azul, rayos amarillos y volcán rojo). El
país 302 de Country.bin y el mundo usan common/render/symbol/flag/flag_302*.png,
que eran una copia de la bandera francesa flag_208*.

La herramienta tools/fl27_reunion_flag.py GAME reconstruye los tres tamaños
(128, 256 y 512) con el marco gris y la sombra de las demás banderas, a partir de
tools/fl27_assets/reunion_lo_maveli.png (960x640, Wikimedia Commons, bandera no
oficial de La Reunión). Aplica el cambio sobre SiderAddons/livecpk/_FL26Fusion/common/
render/symbol/flag. Se cambió en la instalación activa; hay que reiniciar el juego
para que Sider recargue las texturas. El respaldo previo se reconstruye desde
flag_208*.png, que es la bandera francesa original. No se tocaron otros países ni
las banderas de clubes.


## Carpeta, liga y escudos (14/12, segunda corrección)

La bandera pequeña ya era correcta, pero la carpeta de país seguía usando la
bandera de su primera liga y el logo de la liga y los escudos de los clubes eran
placeholders. tools/fl27_reunion_art.py GAME genera:

- emb_9919_*: escudo de país con la bandera de Reunión; se enlaza con
  confctryemb 302:9919 en ambos fl26world.txt.
- emb_1395_*: logo del Championnat de La Réunion con la bandera y LIGUE RÉUNION.
- e_<id>_r/_l/_ll para los 57 equipos de Reunión de fl27icteams.txt, con la
  bandera y el número de club.

Respaldo D:/FL27-backups/reunion-art-20261214-113612. Requiere reiniciar Sider y
el juego para releer el mundo y las texturas.


La selección de Reunión en No-FIFA (equipo 81924, competición 2087) también
tenía el escudo y emblema con la bandera francesa. El mismo script copia la
tarjeta de flag_302 a e_081924_r/_l/_ll y a emb_2087_*; respaldo
D:/FL27-backups/reunion-sel-1797266341398.
