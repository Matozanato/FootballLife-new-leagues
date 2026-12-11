# GigaPack: instálalo, juégalo, cámbialo

> [English](../en/gigapack.md) · [hrvatski](../hr/gigapack.md) · **español** · [português](../pt/gigapack.md) · [français](../fr/gigapack.md)

GigaPack by MatoZanato es un mundo listo para **Football Life 2027**: 317 ligas y 5.239 clubes, con
sus equipaciones, escudos, logos y marcadores. Entra en el juego con **FL Mod Studio**. Todo lo que
necesitas está en esta página, en orden. **Lee cada paso hasta el final antes de hacer clic.** Si
ves algo distinto de lo que dice **Deberías ver**, para y mira en
[7. Errores más comunes](#7-errores-más-comunes).

> **Las tres reglas que más se rompen:**
> 1. **No descomprimas GigaPack.** Mod Studio lee el zip él mismo.
> 2. **Empieza una Master League NUEVA** (New game). Continue en una carrera vieja nunca recibe las
>    ligas nuevas.
> 3. **Inicia el juego con el botón verde Iniciar el juego de Mod Studio** (o el launcher de FL27),
>    no con doble clic en `FL_2027.exe`.

## 1. Lo que necesitas

- **Football Life 2027 con la actualización 1.2**, en Windows. Ábrelo una vez hasta el menú
  principal y ciérralo. (Mod Studio 0.4.1 se probó en 1.2.) GigaPack es solo para FL27, no para
  Football Life 2026.
- **Espacio libre:** el zip ocupa unos 6,3 GB, e instalado el mundo ocupa unos 7,5 GB más en el
  disco del juego. Deja al menos 15 GB libres ahí.
- **Dos descargas** (las dos gratis):

| Archivo | Enlace | md5 |
|---|---|---|
| FL Mod Studio 0.4.1 | [Versión en GitHub](https://github.com/Matozanato/FootballLife-new-leagues/releases/tag/modstudio-0.4.1) (`FL26ModStudio-0.4.1.zip`) | `d65f0bf516d9086fe703e92e0ca387a0` |
| GigaPack 1.0 | [MediaFire](https://www.mediafire.com/file/f6vthj3k0i0gers/GigaPack-1.0.zip/file) | `bbe4637e1bf1e7e49400869fcdb812d1` |

Las únicas descargas oficiales son estas y el post de GigaPack en nuestro
[Discord](https://discord.gg/StQqtk3G3M). Si pagaste por GigaPack, te estafaron.

**¿La descarga está completa?** Clic derecho en `GigaPack-1.0.zip` → **Propiedades**: el tamaño
debe ser de unos **6,28 GB** (6.750.536.745 bytes). Menos significa que la descarga se cortó:
descárgalo otra vez. Para estar seguro, abre el **Símbolo del sistema** (Command Prompt) en la
carpeta del zip y escribe `certutil -hashfile GigaPack-1.0.zip MD5`: debe mostrar
`bbe4637e1bf1e7e49400869fcdb812d1`.

## 2. Instala Mod Studio

1. Cierra el juego y su launcher.
2. Clic derecho en `FL26ModStudio-0.4.1.zip` → **Extraer todo...** → **Extraer**, en una carpeta
   propia (por ejemplo `Documents\FL26 Mod Studio`). Este zip (Mod Studio) SÍ se descomprime;
   GigaPack no.
3. Abre esa carpeta y haz doble clic en `FL26ModStudio.exe`. No lo ejecutes desde dentro del zip ni
   saques `FL26ModStudio.exe` de su carpeta (`_internal` y `pack` tienen que quedarse a su lado).
4. Si Windows dice "Windows protegió su PC": **Más información** → **Ejecutar de todas formas**.

**Deberías ver:** se abre la ventana de Mod Studio.

**Dile a Mod Studio dónde está tu juego:**

1. **5. Ajustes** → **Examinar...**.
2. Elige la carpeta que tiene `FL_2027.exe` (la carpeta principal del juego, no `SiderAddons` ni
   una carpeta dentro de ella) → **Usar esta carpeta**.
3. La primera vez, Mod Studio descomprime las tablas del juego: un minuto o dos. Espera.

**Deberías ver:** una línea verde `Encontrado: FL_2027.exe, Sider en ..., sider.ini.` Si en su
lugar ves una lista con • delante, dice qué falla en esa carpeta: lo más probable es que elegiste
la equivocada.

## 3. Instala GigaPack

1. **1. Inicio** → **Importar un zip de mundo**.
2. Elige `GigaPack-1.0.zip` (el zip tal cual lo descargaste) → **Instalar el mundo**.
3. ¿Tenías una beta de GigaPack? Pregunta si la reemplaza: **Sí** (tus partidas guardadas no se
   tocan).
4. **Espera.** Es un mundo grande: tarda un rato, y la ventana de Mod Studio puede dejar de
   responder un momento. **No la cierres**, termina sola.

**Deberías ver:** `✓ Listo para jugar: pulsa Iniciar el juego y empieza una Master League nueva`,
y una ventana **Listo para jugar** con una lista de marcas. No hace falta Build. Si dice **Casi
listo**, lista lo que hay que arreglar: haz lo que dice.

Mod Studio también te enseña estos pasos: **Ayuda** → **Instalar un Modpack, paso a paso**.

## 4. Juega

1. Pulsa el botón verde **Iniciar el juego** arriba a la derecha en Mod Studio. Espera al menú del
   juego.
2. **Master League** → **New game** (no Continue).
3. En **Select Team**, baja: las ligas nuevas están bajo sus países. Elige un club y juega.

Una carrera nueva tarda más o menos un minuto más en empezar que en el juego sin mods, y cada día
unos segundos más. Es normal con 317 ligas.

## 5. Cambia GigaPack (ligas, clubes, jugadores, equipaciones)

GigaPack viene listo, así que primero lo haces editable. Luego lo cambias y lo construyes otra vez.
**Hazlo en este orden**: lo que cambies antes del paso 3 no se guarda.

1. **Cierra el juego.**
2. **2. Mi mundo**: la tarjeta de GigaPack tiene que estar verde (en el juego). Si no lo está, pulsa
   **Activar** en su tarjeta.
3. **Hacerlo editable...** arriba en **2. Mi mundo** → **Sí**. Mod Studio primero copia el mundo
   entero (así que necesita más o menos ese mismo espacio libre otra vez), y luego puedes cambiarlo.
4. Haz tus cambios en las pestañas de **2. Mi mundo**:
   - **Ligas**: quita una liga (elígela → **Quitar**; varias a la vez: **Más → Nombre del mundo y
     archivo...**, elígelas con Ctrl+clic y luego **Quitar**), añade una o cambia una
     (**Editar liga...**).
   - **Clubes**: elige la liga y luego **Editar club** (nombre, escudo, foto del entrenador,
     estadio).
   - **Jugadores**: la **Valoración** y el **Nombre** de un jugador; **Fichar jugadores...** y
     **Traspasar a...** mueven jugadores entre clubes.
   - **Equipaciones** y **Estadios**.

   Nada de esto llega todavía al juego.
5. Pestaña **Construcción** → **Construir e instalar**. Un mundo tan grande tarda unos minutos:
   espera hasta que diga que terminó. Solo entonces tus cambios están en el juego.
6. **Iniciar el juego** → **Master League** → **New game**. Una carrera guardada antes se queda con
   el mundo con el que empezó.

Mod Studio también te enseña estos pasos: **Ayuda** → **Editar un Modpack, paso a paso**.

**¿Cambiaste de idea?** **4. Herramientas → Puntos de restauración** tiene GigaPack tal como vino:
**Restaurar esta copia** lo vuelve a dejar como mundo listo.

Cada página y opción a fondo: [guía de uso](mod-studio-guide.md).

## 6. Actualizaciones, otro mundo, el juego sin mods

- **Un Mod Studio nuevo:** **Ayuda → Buscar actualizaciones...** → **Descargar e instalar**. Luego
  **1. Inicio → Instalar ahora**.
- **Una versión nueva de GigaPack:** haz [3. Instala GigaPack](#3-instala-gigapack) con el zip
  nuevo. Pregunta si reemplaza el viejo: **Sí**. Luego una Master League **nueva**.
- **Otro mundo en el juego:** cada mundo es una tarjeta en **2. Mi mundo**; la verde está en el
  juego. **Activar** en otra tarjeta pone ese mundo en el juego. Cada mundo guarda sus carreras.
- **Volver al juego sin mods:** **Juego** → **Devolver Sider a antes de Mod Studio...** No se borra
  nada. Tus carreras se quedan con el mundo en el que se hicieron.

## 7. Errores más comunes

| Qué pasó | Qué hacer |
|---|---|
| Descomprimiste GigaPack y copiaste sus carpetas al juego | Borra las carpetas que descomprimiste y copiaste (Mod Studio no sabe de ellas), guarda `GigaPack-1.0.zip` y haz [3. Instala GigaPack](#3-instala-gigapack). ¿No sabes qué copiaste dónde? Abre un ticket (sección 8) antes de borrar nada. |
| No hay ligas nuevas en Select Team | Continuaste una carrera vieja. Empieza una Master League **nueva** (**New game**). Una carrera empezada antes de GigaPack (o en una beta de GigaPack) nunca recibe las ligas nuevas. |
| Hiciste doble clic en `FL_2027.exe` | Cierra el juego e inícialo con el botón verde **Iniciar el juego** de Mod Studio (o el launcher de FL27). |
| `... no es un zip de mundo, un paquete de ligas ni la NewLife Database` | Elegiste el archivo equivocado o el zip está roto. Comprueba su tamaño y md5 ([1. Lo que necesitas](#1-lo-que-necesitas)) y descárgalo otra vez si no coinciden. |
| `No hay espacio para la copia de ...` | Libera espacio en el disco que nombra y prueba otra vez. |
| `No hay sider.ini en SiderAddons.` | Mod Studio mira la carpeta equivocada. En **5. Ajustes** elige la carpeta con `FL_2027.exe` ([2. Instala Mod Studio](#2-instala-mod-studio)). |
| La ventana de Mod Studio dejó de responder durante la instalación | No la cierres. Un mundo tan grande tarda; sigue sola. |
| Tus cambios no están en el juego | ¿Pulsaste primero **Hacerlo editable...** y al final **Construir e instalar**? Luego una Master League **nueva** ([5. Cambia GigaPack](#5-cambia-gigapack-ligas-clubes-jugadores-equipaciones)). |
| **1. Inicio** dice que otro mod o una DLL paró uno de nuestros módulos | Haz lo que dice: nombra el módulo o la DLL (por ejemplo `dinput8.dll`) y qué sacar de la carpeta del juego. |
| El juego se cierra al arrancar | Inícialo una vez más con **Iniciar el juego**. Si sigue cerrándose: **Juego** → **Iniciar el juego sin mods (modo seguro)...** para ver si el juego en sí funciona, y luego abre un ticket (sección 8). |
| Tu carrera vieja (de antes de GigaPack) desapareció | Se guarda con el mundo en el que se hizo: **2. Mi mundo** → **Activar** en la tarjeta de ese mundo la trae de vuelta. |

## 8. ¿Sigues atascado?

1. En Mod Studio: **4. Herramientas → Diagnóstico → Hacer las comprobaciones → Copiar un informe.**
2. En nuestro [Discord](https://discord.gg/StQqtk3G3M): **#support** → **Open a support ticket** en
   el mensaje fijado. Manda el informe, una captura, `sider.log` y `sider.ini` (el menú **Juego**
   abre los dos). Lee primero el mensaje fijado: ahí está la mayoría de las respuestas.

Lo que GigaPack todavía no puede hacer, sus problemas conocidos, lo que se probó y quién lo hizo:
[GigaPack: detalles y créditos](../../docs/gigapack.md) (en inglés).
