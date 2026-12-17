# FL27 — Runbook: reconstruir el mundo desde el punto 97ee018 paso a paso

Reglas permanentes: documentar todo, todo el trabajo sobre la rama, backup
siempre antes de tocar nada. Punto ancla: commit 97ee018 (06/12, subido) +
mundo estable 1806 = livecpk/_FL26SouthAmerica.stable1806-20261208-163427
(1.806 ligas, 336 copas). Inventario de fusiones: docs/research/fl27-fusion-intent-from-97ee018.md.

## 0. Congelar antes de empezar (backup siempre)

1. Copia completa del mundo que se va a tocar (staging NUNCA sobre el preservado).
2. Copia de SiderAddons/modules clave (*.dll, *.lua, fl26cups.txt, fl26teams.txt) y sider.ini.
3. Manifiesto con hashes (sha256) de pesdb+world file. Guardado probado:
   D:/FL27-backups/master-20261209-082642.

## 1. Entorno del punto 97ee018 (sider)

El repo guarda el entorno en sider/ de ese commit. Restaurar sin lanzar el juego:

    git archive --format=zip 97ee018 sider | expandir en temp
    copiar sider/experimental/*.{dll,lua,txt} a SiderAddons/modules/
    copiar sider/*.{dll,lua,txt} encima (gana el top-level), salvo variantes fl26caps.*.lua

Ficheros clave de ese commit: fl26caps.lua (506.698 bytes, set
teams17300/coaches18000/regulations4096/teamwide15), fl26join.dll (96.256),
experimental/fl26swiss.dll+lua (PHKIND), experimental/fl26cup.lua.
Cerrar FL/sider antes: las DLL cargadas bloquean la copia.
sider.ini: lista de modulos de la era (con fl26cup; regs2600 solo si toca).
Catalogos: fl26cups.txt (24 filas, era 06/12) y fl26teams.txt se regeneran
por mundo, no se heredan de otro.

## 2. Caps (escalado correcto)

- El .zip no basta: el set de caps instalado en el juego debe salir del
  MISMO proyecto que el mundo (tools/patchset.py genera sider/fl26caps.lua).
- Punto estable: set del commit 97ee018 (teams17300, regulations4096,
  teamwide15, cidwide, regions). Mundo escalado: regenerar con teams=24000
  ANTES de construir, nunca mezclar caps de un mundo con tablas de otro.
- Instalar caps = copiar el fl26caps.lua generado a modules (con backup previo).

## 3. Crear paises/selecciones: el metodo documentado (dentro del build)

Fuente de verdad: tools/national_extra.py + tools/flatten_*.py.
Orden historico del pipeline combinado (build_world_combined):

1. Builder (leaguebuilder) construye el plan: clubes/ligas con ids propios
   por encima del maximo usado y cids fuera de la banda nativa 1..255.
2. add_national_groups.apply() — grupos nacionales base.
3. national_extra.apply(staging, base):
   - Tabla NATIONS (es, en, fid, grupo): 6 Oceania, 7 No-FIFA, 8 CONIFA,
     9 Regionales, 10 Sub, 12 WUFA (+ Classics en 12 fuera de esta tabla).
   - CONTINENT_LEVEL (fid -> continente/nivel) y TEMPLATE_PARENT
     (continente+nivel -> seleccion FIFA padre, p. ej. Irlanda).
   - clone(): tid nuevo correlativo, alt correlativo, nombre en los 20 slots,
     abreviatura 3 letras, fid en bits 2..10 de +0x46, bit nacional +0x53.
   - Plantilla: 26 jugadores del padre (3 porteros primero); jugador clonado
     con nombre "<en> NN", nacionalidad = fid, edad si es Sub.
   - Juventudes Sub-15/17/20/23 con el mismo fid y plantilla de edad.
   - Ordena Player.bin por pid al final.
4. flatten_nofifa_conifa.py: una competicion de un equipo por seleccion
   No-FIFA/CONIFA (fuera las filas contenedor 2907/2908).
5. flatten_selection_rows.py: a cada fila de un equipo le da un country id
   nuevo desde 370, copia su bandera (flag_NNN.png, _l, _ll), renombra
   competicion/equipo y deja confnames + confgroups coherentes.
6. Copas de este paquete (country_rules): youthcups (Youth League,
   Libertadores Sub-20, Intercontinental Sub-20), conifacups (6 continentales
   + Mundial), sub23cups (preolimpicos + Olimpico). Cada una con su propio
   allocator (cids >= 256, rids por encima del maximo).

Limites a respetar: Country.bin tiene 315 filas (fid max 321; fid son 9 bits,
techo 511 si se amplia). Los fids nuevos 322-361 van rowless como en el
estable (que usaba 414-467 sin fila). Slots de menu < 2048. Cids < 4096.

## 4. Fusion sobre la base estable (ruta acordada, sin reconstruir)

Partiendo de una COPIA del estable 1806 como staging:

1. Aplicar solo lo que falta (ver inventario en fl27-fusion-intent-from-97ee018.md),
   en este orden: reglas CONMEBOL pais por pais -> caps nuevo si el volumen lo exige
   -> selecciones nuevas (metodo seccion 3) -> trasplante de copas alineadas
   (tools/transplant_cups.py) -> copas CONIFA/Sub-23/juveniles -> Intercontinental
   por fases (tools/intercontinental_cups.py) -> recuperacion de piezas sueltas
   (tools/recover_missing.py) solo para lo genuinamente ausente.
2. Allocators SIEMPRE corregidos (commit e382ae3): grupo por seccion
   (CONIFA 8, NOFIFA 7, REGIONALES 9, SUB 10, WUFA 12, FIFA 6), cids desde 256,
   rids por encima del maximo. Nunca rellenar huecos nativos.
3. Tablas auxiliares Coach/Tactics/TacticsFormation: o regeneradas para el
   mundo final, o ausentes del livecpk (el juego usa las del datapack, probado).
   JAMAS reutilizar las de otro mundo (causa del crash al instalar el rebuild).

## 5. Instalar (sin mezclar mundos)

1. Cerrar FL/sider por completo (sin instancias residuales elevadas).
2. Copia con purga: robocopy /MIR del staging a livecpk destino (nunca /E sin purga).
3. modules/fl26world.txt = el del staging; sider.ini cpk.root al destino.
4. Verificar hash del world file destino == staging.

## 6. Verificacion obligatoria antes de darlo por bueno

- Patron: 0 ligas de 1 equipo en grupos 0-5; selecciones solo en 6-10/12.
- Cids nuevos >= 256; ningun cid nuevo en la banda nativa eliminada.
- Conteos: ligas/ccups/equipos/jugadores y 0 duplicados de nombre entre selecciones.
- Arranque: FL+sider vivos a los 30 s y sin evento 1000 nuevo; usuario entra a menus.
- Si crashea: NO reintentar variantes a ciegas. Pausa, log + evento, y biseccion
  por capas con el staging intacto (los backups por capa existen: conifa-backup-*,
  transplant-backup-*, recover-backup-*, intercontinental-backup-*).

## 7. Rollback

- Mundo anterior: copiar de vuelta la carpeta preservada (stable1806 / prevfull-*).
- Entorno: restaurar modules/sider.ini desde el backup de la seccion 0.
- Codigo: la rama fl27/conmebol-countries en GitHub (origin) es la copia de seguridad.
