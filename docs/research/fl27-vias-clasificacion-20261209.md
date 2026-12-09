# FL27: vías de clasificación a copas continentales (09/12/2026)

Herramienta: `tools/fl27_clasificacion.py` (sin `--apply` solo muestra el cambio). El motor ya
admite todas estas vías en las líneas `uefa` y `ccup`; no hace falta otra DLL.

| vía | en la herramienta | en el mundo |
|---|---|---|
| puesto de liga | `puesto:LIGA:N` | `LIGA:N` |
| ganador de copa nacional o de copa de liga | `campeon:COPA` | `COPA:0` |
| subcampeón (solo copas `tcup`) | `subcampeon:COPA` | `COPA:250` |

Si el ganador o subcampeón ya está clasificado, la plaza pasa a la liga de `--respaldo`.
Apertura/Clausura: con `--playoffs` pasan los dos finalistas de cada play-off; sin él, los dos
primeros de cada tabla. El resto de plazas va a la tabla anual (`--anual`). Si una liga juega
las dos mitades dentro de una sola tabla (`lhalf`), no hay tabla propia por mitad y esta vía
sin play-offs no sirve.

Las plazas se sustituyen, no se añaden: cada copa conserva su tamaño.

Ejemplo, ganador de la Carabao Cup a la Conference League:

```powershell
python tools/fl27_clasificacion.py --root "D:\SP Football Life 2027 - copia (2)\SiderAddons\livecpk\_FL26Fusion" --modules "D:\SP Football Life 2027 - copia (2)\SiderAddons\modules" --europa --cambiar 17:9=campeon:272 --respaldo 17
```

Probado en simulación sobre el mundo y aplicado en una copia. Sin probar en partida: la plaza
se reparte al cambiar de temporada.

## Fallo corregido: el tercer puesto quedaba como campeón

El motor guarda como campeón al ganador del último cruce, y 19 copas (juveniles y Sub-23)
terminaban con el partido por el tercer puesto. `tools/fl27_fix_final_ultima.py` puso la final
la última y actualizó 21 referencias; los 226 cuadros enfrentan a los mismos equipos que antes.
Aplicado al mundo vivo (respaldo `D:\FL27-backups\final-ultima-20261209-165513`).
Si se reconstruye el mundo desde una versión anterior, hay que volver a ejecutarlo.
