# FL Mod Studio 0.4.1 — inicio rápido (FL26 y FL27)

> [English](../en/quick-start-0.4.1.md) · [hrvatski](../hr/quick-start-0.4.1.md) · **español** · [português](../pt/quick-start-0.4.1.md) · [français](../fr/quick-start-0.4.1.md)

Todo lo que necesitas para empezar con 0.4.1, en orden. 0.4.1 es una actualización de arreglos de
0.4.0. Cada página y opción a fondo está en la [guía de uso](mod-studio-guide.md); un zip de mundo
listo está en [Instalar un paquete listo](install-a-pack.md). ¿Vienes de 0.3.0 o anterior? Lee
también el [inicio rápido de 0.4.0](quick-start-0.4.0.md).

## 1. Antes de actualizar

- **Guarda una copia de tu carpeta de partidas guardadas y de tu carpeta vieja de Mod Studio**,
  como siempre.
- **Después de actualizar, instala otra vez los módulos: 1. Inicio → Instalar ahora.** Muchos
  arreglos están en nuestros módulos dentro del juego.
- **FL27: las partidas de League mode y Cup mode guardadas con 0.4.0 no cargan en 0.4.1.** Empieza
  la liga o la copa otra vez. **Las carreras de Master League no se ven afectadas.**
- **Una carrera en curso se queda con lo que tiene su partida guardada.** Las ligas, copas y clubes
  nuevos de un mundo actualizado llegan solo en una Master League nueva.
- **Football Life 2027: actualización 1.2.** 0.4.1 se probó en FL27 con la actualización 1.2.

## 2. Consigue 0.4.1

**Tienes 0.4.0 o 0.3.0:** **Ayuda → Buscar actualizaciones...** → **Descargar e instalar**. Mod
Studio se cierra, pone los archivos nuevos en su carpeta y se abre otra vez.

**Primera vez, o a mano:** descarga `FL26ModStudio-0.4.1.zip` de la
[última versión](https://github.com/Matozanato/FootballLife-new-leagues/releases/latest)
(md5 `d65f0bf516d9086fe703e92e0ca387a0`) y descomprímelo en una carpeta propia (por ejemplo
`Documents\FL26 Mod Studio`). No lo ejecutes desde dentro del zip, y deja `_internal` y `pack`
junto a `FL26ModStudio.exe`. Haz doble clic en `FL26ModStudio.exe`. Si Windows dice "Windows
protegió su PC": **Más información** → **Ejecutar de todas formas**. Tus ajustes, mundos y recetas
están en `%APPDATA%\FL26ModStudio`, así que se quedan.

**Elige el juego:** **5. Ajustes → Examinar...** → la carpeta con `FL_2026.exe` (FL26) o
`FL_2027.exe` (FL27), no `SiderAddons` → **Usar esta carpeta**. La primera vez, Mod Studio
descomprime las tablas del juego: un minuto o dos, espera.

## 3. Tu mundo después de actualizar

1. **1. Inicio → Instalar ahora** (los módulos de 0.4.1).
2. Un mundo que construyes tú: **2. Mi mundo → Construir e instalar** una vez. Los arreglos del
   Build llegan a tu mundo en su próximo Build.
3. Carga tu carrera y sigue jugando (FL27 League mode y Cup mode: empieza otra vez, sección 1).

Un mundo listo de un zip (GigaPack, un Modpack) no necesita Build. Cuando su autor te da una
versión nueva, instala el zip nuevo igual que la primera vez (sección 4).

## 4. GigaPack (Football Life 2027)

GigaPack by MatoZanato 1.0 es un mundo listo para **Football Life 2027**: 317 ligas y 5.239
clubes, en un solo zip, que instala Mod Studio, sin Build. Descargas, md5, lo que todavía no puede
hacer y los problemas conocidos: [GigaPack](../../docs/gigapack.md) (en inglés).

En resumen (FL27 con la actualización 1.2; antes cierra el juego y su launcher):

1. Mod Studio 0.4.1, y la carpeta del juego con `FL_2027.exe` (sección 2).
2. No descomprimas GigaPack. **1. Inicio → Importar un zip de mundo** → elige `GigaPack-1.0.zip` →
   **Instalar el mundo**. Espera a **Listo para jugar**. Si dice **Casi listo**, lista lo que hay
   que arreglar.
3. El botón verde **Iniciar el juego** en Mod Studio (o el launcher de FL27, no `FL_2027.exe`
   directamente) → **Master League** → **New game**. Solo una Master League nueva recibe las
   ligas nuevas.

¿Algo no va bien? [Errores más comunes con GigaPack](../../docs/gigapack.md#most-common-mistakes) (en inglés): zip descomprimido, una carrera vieja, la carpeta equivocada, una descarga incompleta.

## 5. Novedades de 0.4.1 y dónde encontrarlas

| Qué | Dónde |
|---|---|
| FL27: las partidas de League mode y Cup mode cargan otra vez (empiézalas de nuevo después de actualizar) | — |
| La página Ligas encuentra ligas también por país, y cada continente se abre y se cierra por separado | **2. Mi mundo → Ligas**, el campo **Buscar ligas o países** |
| CONMEBOL: **Asignar plazas de clasificación automáticamente** (las plazas de Colombia salen de toda la temporada) | **2. Mi mundo → Copas → Continental → CONMEBOL → Clasificación** |
| El módulo de otro mod que detiene uno de los nuestros aparece con su nombre, y con qué hacer | **1. Inicio** y **4. Herramientas → Diagnóstico**; activa o desactiva módulos en **4. Herramientas → Módulos Lua** |
| La comprobación de listo nombra un paquete de botas o guantes que está debajo de un mundo | **1. Inicio** |

Y muchos arreglos de lo que nos contasteis: el equipo del mes en un mundo grande, delanteros en el
banquillo de un club nuevo, equipaciones (Kit Server, Slotkits, tus propias equipaciones), ligas
divididas, caras de todos los jugadores nuevos y más. Todo, con quién lo reportó:
[changelog 0.4.1](../../docs/changelog/changelog-0.4.1.md) (en inglés).

## 6. ¿Algo va mal?

1. **4. Herramientas → Diagnóstico → Hacer las comprobaciones → Copiar un informe.**
2. En nuestro [Discord](https://discord.gg/StQqtk3G3M): **#support** → **Open a support ticket** en
   el mensaje fijado, con el informe, una captura de pantalla, `sider.log` y `sider.ini` (el menú
   **Juego** abre los dos).

Problemas conocidos: [problemas conocidos](../../docs/known-issues.md#open-in-mod-studio-041-2026-11-28) ·
qué cambió: [changelog 0.4.1](../../docs/changelog/changelog-0.4.1.md) ·
preguntas frecuentes: [FAQ](../../docs/faq.md)
