# FL27 — Copas pendientes (09/12/2026)

Mundo: `D:\SP Football Life 2027 - copia (2)\SiderAddons\livecpk\_FL26Fusion`.
Herramienta: `tools/fl27_copas_pendientes.py` (simulación por defecto, idempotente).

**Estado: APLICADO al mundo vivo el 09/12 16:08** (autorizado por el usuario; respaldo
`D:\FL27-backups\copas-pendientes-20261209-160843`). El juego carga: `sider.log` acepta las 193 tcups
sin errores. Falta entrar en Modo Copa para ver el catálogo en pantalla.

## Auditoría: casi todo existía ya

La auditoría anterior solo miró las líneas `ccup`. Estas copas están como
`sline fl26_swiss_tcup`, con referencias válidas, y `sider.log` registra las 191 tcups:

| Reg | Copa (nombre nuevo) | Participantes |
|---|---|---|
| 652 | Liga Juvenil de la UEFA | 50 campeones U19 |
| 653 | Copa Libertadores Sub-20 | 10 |
| 654 | Copa Intercontinental Sub-20 | campeones de 652 y 653 |
| 655-660 | Copas continentales CONIFA | Europa 35, Asia 23, África 15, Sudamérica 6, Norteamérica 7, Oceanía 5 |
| 661 | Copa Mundial de Fútbol CONIFA | 91 |
| 662 | Eurocopa Sub-21 (antes «Campeonato Europeo Sub-23») | 55 selecciones **Sub-23** |
| 663-667 | Asiática, Preolímpico Sudamericano, Africana, CONCACAF y Oceanía Sub-23 | selecciones Sub-23 |
| 668 | Torneo Olímpico de Fútbol | clasificados de 662-667 |

No hay selecciones Sub-21: la «UEFA U21» es la 662 renombrada, no una copa aparte.

## Lo que añade el parche

- **Copa Campeones** (reg 299, cid 4092): líder de la MLS (51) contra líder de la Liga MX (221), partido
  único, día 266. Adaptación: el real enfrenta al campeón de la MLS Cup con el Campeón de Campeones.
- **Copa Sur-Sudeste** (reg 298, cid 4091): 12 clubes por posición de los estaduales (SP, RJ, MG y RS
  3.º y 4.º; PR 2.º y 3.º; SC 2.º; ES 1.º). Eliminatoria directa (el formato real tiene grupos).
- Nombres en español de las 17 copas (regulación y `lpname`).
- 114 ficheros de emblema para las 19 copas, reutilizando los de confederación, CONIFA y Sub-20/23.
- `fl26cups.txt`: de 24 a 553 filas (19 nativas + todas las `ccup`/`tcup` con regulación).

## Presupuesto

| Recurso | Antes | Coste | Quedan |
|---|---|---|---|
| Regulaciones (4096) | 3791 | 2 | 303 |
| Ids de competición | ~730 libres | 2 | ~728 |
| tcups (tope 256 en la fuente `review/conmebol178`, DLL no verificada) | 191 | 2 | 63 |
| Ids de regulación 300-1023 | **0 libres** | — | usa 299 y 298 (quedan ids sueltos bajo 300) |

El último dato afecta a quien cree copas nuevas: una eliminatoria necesita id < 1024.

## Aplicar

Con FL/sider cerrados y ninguna otra sesión escribiendo:

```powershell
python tools/fl27_copas_pendientes.py --root "D:\SP Football Life 2027 - copia (2)\SiderAddons\livecpk\_FL26Fusion" --modules "D:\SP Football Life 2027 - copia (2)\SiderAddons\modules" --apply
```

Respalda en `D:\FL27-backups\copas-pendientes-<fecha>`. Después: lanzar con `FL 2027 start.exe`,
comprobar `sider.log` (193 tcups) y entrar en Modo Copa (`fl26cup.log`: `catalog=553`).

## Verificado

- Copia: round-trip de Competition/Regulation, 193 tcups bien formadas, segunda pasada sin cambios.
- `fl26cup.dll` cargada fuera del juego acepta las 553 filas (`fl26_cup_configure`).
- Simulación sobre el mundo vivo a las 16:08 hora local: aplica limpio.

## Pendiente (no tocado)

- 130 `ccup` de eliminatoria declaran `ko=<número>` sin fila de regulación (coincide con su cid:
  MLS Cup `ko=3093`, Copa do Nordeste, play-offs de la EURO…). Probablemente no se juegan.
- `sider.log`: 304 `ccup` leídas, 253 aceptadas.
- El menú Copa con 553 filas no se ha probado en pantalla; si falla, restaurar `fl26cups.txt` del respaldo.
