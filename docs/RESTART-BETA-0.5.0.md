# Reinicio desde beta-0.5.0 (09/12/2026)

Esta es la rama unica de trabajo a partir de ahora. Todo el trabajo nuevo va aqui.
Base: upstream Matozanato/FootballLife-new-leagues branch beta-0.5.0,
commit c2ea7dba (03/12/2026): "Ask before an install of the modules leaves
FL 2027 careers of the old caps set behind".

## Por que se reinicia

El mundo anterior se reconstruyo desde un build limpio y las piezas se
injertaron despues (conifa_expand a0d7df6, recover_missing afc30bf), mezclando
numeraciones de dos bases y dejando tablas auxiliares de otro mundo al
instalar. Sintoma: FL_2027 se cierra (BEX64/A V segun el entorno). El detalle
completo esta en docs/research/fl27-fusion-intent-from-97ee018.md y en el
vault (entradas 673-677).

## Ramas anteriores (archivadas, no borradas)

- fl27/conmebol-countries (GitHub, punta b5c0770): la linea del mundo 1.108/2.138, con el inventario y el runbook.
- fl27/share-2026-12 (GitHub, punta remota 208ec0c): snapshot del mundo estable 1.806.
- fl27/concacaf-nl (GitHub, punta remota 97ee018): ultimo commit publicado antes del reinicio; entrada 657 del vault (PHKIND resuelto, registro de temporada pendiente).
- Resto de ramas locales fl27/* y review/*: trabajo exploratorio, sin uso.

## Reglas permanentes

1. Documentar todo en el repo (docs/research) y en el vault, en cada cambio.
2. Todo sobre esta rama. Nada de ramas paralelas de trabajo.
3. Backup siempre antes de tocar: copia del mundo, del entorno sider y manifiesto de hashes.
4. Caps por proyecto: generar el set con tools/patchset.py para ESTE mundo e instalarlo junto a el; nunca reutilizar caps de otro mundo.
5. Instalaciones con purga (robocopy /MIR): nunca copiar un mundo encima de otro.
6. Una sola verificacion por cambio, con el patron comprobado (grupos 6-10, cids >= 256 en lo nuevo, hashes, arranque). Si crashea: pausa y diagnostico, sin reintentos a ciegas.

## Punto de partida en el juego

Mundo instalado para revision: estable 1.806
(livecpk/_FL26SouthAmerica.stable1806-20261208-163427) con el entorno de
sider restaurado desde el commit 97ee018. Respaldo maestro de lo critico:
D:/FL27-backups/master-20261209-082642.

## Siguiente paso

Construir desde esta base siguiendo docs/research/fl27-runbook-from-scratch.md,
fusionando sobre el estable (no reconstruyendo), con el inventario de
docs/research/fl27-fusion-intent-from-97ee018.md como lista de deseos.
