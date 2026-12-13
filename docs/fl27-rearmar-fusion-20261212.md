# FL27 · Fusion del 12 de diciembre de 2026

El punto de restauración es [worlds/fl27-20261212](../worlds/fl27-20261212).
La [foto del 9 de diciembre](fl27-mundo-actual-20261209.md) es histórica: sus
topes, módulos y totales ya no describen este mundo.

## Rearmar una copia

Se necesita Python 3.11+, una instalación compatible de FL27 con sus complementos
base y **dos piezas de la misma captura**:

1. El repositorio: dos versiones distintas de `fl26world.txt`, catálogo, carpetas,
   filtros, cuadros grandes, países, selecciones, rankings y manifiesto.
2. El archivo privado `fusion-20261212-172622.zip`. Guardar otra copia fuera del
   disco de juego. Incluye `sider.ini`, los Lua FL26 activos en orden de carga
   documentado en el manifiesto, DLL instaladas, tablas PESDB, nombres localizados,
   escudos y metadatos de `_FL26Fusion`. No incluye el ejecutable del juego,
   otros mods de Sider ni partidas. Git por sí solo no recupera esos recursos.

Desde la raíz del repositorio, en PowerShell:

```powershell
$foto = 'worlds/fl27-20261212'
$zip = 'D:\FL27-backups\fusion-20261212-172622.zip'
$salida = 'D:\FL27-work\restaurar-fusion'
python tools/fl27_snapshot.py stage $foto $zip $salida
if ($LASTEXITCODE) { throw 'Revisar la captura y el ZIP' }
python tools/fl27_cup_classify.py $salida
if ($LASTEXITCODE) { throw 'Revisar el catálogo de copas' }
python tools/fl27_audit_world.py $salida
```

La salida debe ser una ruta inexistente. Para verificar sin conservar la
extracción, sustituir `stage` por `verify` en el primer comando y omitir los
dos comandos de auditoría: se leen también los gráficos, pero no se escriben. `stage` coteja SHA-256 del ZIP y de los
archivos de configuración, lee los miembros con verificación CRC y comprueba
las huellas individuales de los módulos y tablas. No escribe en el juego.
Los recursos de `common/render` están cubiertos por el hash del ZIP completo.
No intercambiar las dos copias del mundo ni ejecutar de nuevo los generadores
incrementales encima de esta captura.

Con FL27 y Sider cerrados, duplicar primero la instalación de destino. En la
copia, sustituir `SiderAddons/livecpk/_FL26Fusion` por el directorio restaurado,
copiar el contenido de `SiderAddons/modules` sobre el correspondiente y recuperar
`sider.ini` si la base tiene los mismos complementos. Si difieren, integrar la
raíz `_FL26Fusion` y las líneas `lua.module` indicadas en `manifest.json` en su
orden original, una sola vez. Iniciar con `FL 2027 start.exe`. Para revertir,
volver a la instalación previa. No mezclar tablas y módulos de distintas fechas.

Para una foto posterior, usar rutas **nuevas**, con el juego cerrado:

```powershell
python tools/fl27_snapshot.py capture 'worlds/otra-fecha' 'D:\FL27-backups\otra-fecha.zip' 'D:\Mi copia FL27'
```

## Qué comparar

- 2.991 líneas `league`, 320 `ccup`, 62 `gset` en `modules/fl26world.txt`.
  Las 1.052 entradas del menú Copa incluyen otros formatos: no equivalen a 1.052
  copas creadas por `ccup`. El validador coteja catálogo y carpetas, con 12 avisos.
- Inglaterra: Premier y Championship nativas (17 y 79); League One 365, cid
  265, 24 clubes; League Two 366. Las dos listas de selección saltaban del
  slot 226 al 228 antes de agrupar por país. El intento con el slot 3099 también dio
  `master 0 visible 0 clubs 0`. Se recuperaron el slot 227, el orden y los
  filtros originales. Añadir `serveslot 227 365` en los dos mundos permite
  que `fl26clubs` sirva directamente la lista de la regulación. Comprobado en
  juego: selección de club operativa, 98 filas en Inglaterra, League One en
  posición 4 y League Two en la 5, 24 clubes cada una. La traza (`trace=1`)
  distingue posición maestra y visible (0 = ausente) y cuenta clubes. Al
  regenerar, conservar la directiva con el slot real de la liga 365.
- Niveles 8–11: 8/16/15/46 ligas, 85 nombres cortos, con clubes de relleno.
  Los conjuntos 61 y 62 cubren 15 de 16 divisiones del nivel 9 y 15 de 46 del 11.
  Probar un cambio de temporada antes de dar por verificados los intercambios.
- FA Cup, Carabao, Community Shield, play-offs, EFL Trophy, FA Trophy, FA Vase
  y NLS Cup. Las cuatro últimas tienen campos reducidos de 48. Comprobar sorteo,
  grupos, eliminatorias y final en juego. El registro del menú no prueba el avance.
- Brasil: Série C/D, estatales y Copa do Brasil. Validar en partida el salto de
  temporada, las plazas regionales y los cuadros. Carabao y Copa do Brasil:
  pruebas aisladas de 92/128 usuarios, siete rondas y 91/127 cruces.
- Colombia, CONMEBOL, Intercontinental, Mundial de Clubes, AFC Elite y selecciones:
  revisar clasificación, calendario y guardado/carga de Liga Máster en una copia.

## Investigación y mantenimiento

- [Inglaterra, Brasil y topes](research/fl27-inglaterra-brasil-limites.md),
  [capacidad del motor](research/fl27-ampliar-limites-20261209.md) y
  [diagnóstico de cierres](research/fl27-crash-diagnosis-20261209.md).
- [Contrato para añadir o retirar copas](research/fl27-copas-clasificacion.md),
  [Modo Copa](research/fl27-modo-copa.md),
  [Carabao y Brasil](research/fl27-carabao-copa-brasil-20261209.md).
- [CONMEBOL](developers/fork/conmebol.md), [Brasil C/D](developers/fork/brasil-serie-c-d.md),
  [Argentina](developers/fork/argentina.md), [Colombia](research/fl27-tcup-colombia.md).
  Integración de Nissin en `f691110e`; se conservan las variantes de la beta.
- [Rutas de clasificación](research/fl27-vias-clasificacion-20261209.md),
  [juveniles y AFC](research/fl27-juveniles-aclelite-20261209.md),
  [menús](fl27-menus-20261209.md) y [rankings](fl27-rankings.md).

Pruebas desde la raíz: `python tools/test_confgroups_dll.py` (definir `ZIG` y
`FL27_EXE`), `python tools/test_chain_groups.py`, `python tools/test_fl27_big_rounds.py`,
`python tools/test_fl27_cupmode_big.py`, `python tools/test_fl27_cupmode_check.py`,
`python tools/test_fl27_cup_dates.py` y `python tools/test_fl27_cup_names.py`.

## Actualizaciones posteriores a Fusion · 13 de diciembre

Con el juego y Sider cerrados, extraer en SiderAddons/modules en este orden:

1. D:/FL27-backups/acle-native-1797126525917/acle-native.zip
   (SHA-256 3964706405BB423C3C080F6BD3588E9852453B7A6C93500FED4A0B45A7E33E0F).
   Sustituye al panel antiguo. El sorteo AFC usa filas nativas y fl27acleteams.txt.
2. D:/FL27-backups/ic-calendar-1797167664696/ic-calendar.zip
   (SHA-256 45842C319093D5AF72C71B62D85C74C45BEC02815623C061D5D9809EE300185D).
   Incluye fl26cupmode.dll y fl26swiss.dll; restaurarlas juntas. rollback.zip en
   la misma carpeta devuelve ambas a la versión inmediatamente anterior.

Arrancar con FL 2027 start.exe y crear una Copa nueva. Ver la prueba UEFA en
[Modo Copa](research/fl27-modo-copa.md#2026-12-13--intercontinental-resultados-y-estadísticas-desde-la-apertura).
Para AFC, A–D representan Oeste (1039), E–H Este (2063). Comprobar dos mensajes
de 64 fixtures en sider.log. Desplazamiento, transición a octavos y renovación
en Liga Máster requieren comprobación en partida.

Para la ampliación global del 13/12, aplicar al final los dos paquetes de
[FL27 Mundo ×2](research/fl27-mundo-x2.md#ampliación-global-instalada-en-disco).
