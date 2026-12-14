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
