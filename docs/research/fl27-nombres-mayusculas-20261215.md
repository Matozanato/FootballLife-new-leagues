# Nombres en mayúsculas (15-12-2026)

`tools/fl27_nombres_mayusculas.py --addons <SiderAddons> [--lista <txt>] [--apply]`; prueba `tools/test_nombres_mayusculas.py`.
Sustituye a `fl27_case_names.py`, que dejaba palabras cortas (`Corea DEL SUR`, `SAN Marino`) y escribía fuera de campo.

- `Country.bin`: campos de 70 bytes en +0x4E..+0x27E y +0x2CE..+0x4FE, con el código de país (10 bytes) en +0x2C4 en medio.
  Las filas creadas se escribieron a paso 70 sin saltar el código: quedaban restos de `AFGHANISTAN` y el nombre pisaba el
  código. Ahora llevan su nombre en todos los idiomas y un código de tres letras.
- `Team.bin`: se cambia cada cadena en su sitio; +0x372 (abreviatura) no se toca.
- Se conservan siglas (CONIFA, USA, PAOK, LASK...). En clubes solo cambian palabras conocidas (`CLUBES`).
- Las selecciones creadas escriben también sus nombres con este paso erróneo en `Team.bin`; no se ha reordenado.
- Copia: `D:\FL27-backups\nombres-mayusculas-20261215-103536`. Tres arranques correctos con Sider.
