# FL27: eliminatorias de 64avos y 32avos (09/12/2026)

Se puede. Herramienta: `tools/fl27_eliminatoria.py` (sin `--apply` solo muestra el cuadro).

| primera ronda | equipos | cruces totales | rondas |
|---|---|---|---|
| 32avos de final | 64 | 63 | 6 |
| 64avos de final | 128 | 127 | 7 |
| previa + 64avos | 129 a 161 | hasta 160 | 8 |

Límites del motor `tcup`: 160 cruces y 8 rondas por copa, 256 copas en el mundo (hay 226).

Ejemplo (64avos con semifinales a ida y vuelta, en el menú de la Premier League):

```powershell
python tools/fl27_eliminatoria.py --root "D:\SP Football Life 2027 - copia (2)\SiderAddons\livecpk\_FL26Fusion" --modules "D:\SP Football Life 2027 - copia (2)\SiderAddons\modules" --nombre "Copa de la Pirámide" --liga 17 --equipos 17:1-20,79:1-24,365:1-21,366:1-24,367:1-24,368:1-15 --cada 10 --ida-vuelta semifinales
```

Probado en una copia del mundo: la DLL acepta las dos copas de prueba (128 y 64 equipos).
Sin probar en pantalla.
