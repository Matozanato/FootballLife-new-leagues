[English](LAB.md) · [Português do Brasil](LAB.pt-BR.md) · [Español](LAB.es.md)

# Asciende a un club y programa el partido de vuelta

Usa Python 3.11 o posterior en una copia limpia de la rama engine. Ejecuta estos comandos desde la raíz del repositorio. El ejercicio funciona sin instalar Football Life y sin usar plantillas ni partidas guardadas.

~~~powershell
python -B verify_offline.py --python-only
Get-Content -Raw rules/example.json | python -IB rules/rules.py
~~~

## Interpreta el resultado

El [ejemplo](rules/example.json) empieza con 99001 y 99002 en primera división. Desciende 99002 y asciende 99003. En `[2, 2, 99001, 99003, 99004, 99002]`, los dos primeros números indican el tamaño de cada división. Los dos siguientes forman la nueva primera división. Los últimos corresponden a la segunda. En la ida, 99001 recibe a 99003. En la vuelta se invierte la localía.

Copia el ejemplo. Cambia flags a 0 y repite el segundo comando con la copia. El sistema debe rechazar la vuelta. Restablece 512 y cambia target a 3. El intercambio debe fallar porque un ascenso y un descenso mantienen dos participantes. Consulta las [reglas de inscripción y calendario](rules/README.md).

## Ejecuta las reglas en C

Abre Developer PowerShell x64 de Visual Studio 2022 con las herramientas de compilación de C++. Ejecuta `python -B verify_offline.py` desde la raíz. El [verificador](verify_offline.py) compila once programas en C en una carpeta temporal y ejecuta diez conjuntos de pruebas en Python. Si no se encuentra cl, abre la consola de desarrollo o ejecuta solo la parte de Python.

## Prepara tu temporada

1. [Crear un mundo y comprobar las diez tablas](WORLD.md) → [capacity/AUDIT.md](capacity/AUDIT.md)
2. [Elegir formatos nacionales y plazas estatales](countries/README.md) → [native/BRAZIL.md](native/BRAZIL.md)
3. [Sortear copas regionales y comprobar las fechas](native/verde.h) → [calendar/SEASON.md](calendar/SEASON.md)
4. [Recuperar la copa y cambiar clubes de división](persistence/README.md) → [join/README.md](join/README.md)
5. [Asignar plazas continentales y simular los mundiales](countries/routes_test.c) → [countries/WORLD_CUPS.md](countries/WORLD_CUPS.md)
6. [Compilar los módulos y entender la integración](runtime/README.md) → [native/HOST.md](native/HOST.md)

Los ejemplos verifican la clasificación, el calendario y la recuperación fuera del juego. La integración depende del módulo principal específico del juego. No instales la DLL de prueba como módulo de Football Life.

[Pruebas del comparador de bases](utilities/README.md)

[Enviar el calendario JSON al motor en C y comprobar los partidos](host/README.md)

[Crea y vuelve a leer dos divisiones y una copa con las herramientas de Studio](WORLD.md) · [test_pyramid.py](capacity/test_pyramid.py)
