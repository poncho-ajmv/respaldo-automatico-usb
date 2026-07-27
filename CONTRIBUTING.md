# Cómo colaborar

Gracias por el interés. Este documento es corto a propósito.

## La regla de oro

> **El programa nunca borra, mueve ni modifica un archivo del disco de origen.**

No es una aspiración: es la única razón por la que alguien le confía el pendrive
a su abuela. Cualquier cambio que agregue una llamada capaz de borrar, mover o
modificar algo fuera de la carpeta de destino **se rechaza**, por más razonable
que suene el motivo.

Hay una prueba que audita el código fuente de `motor.py` **y de `interfaz.py`**
y falla si aparece una (`TestNoTocaElOrigen`, en `pruebas/test_motor.py`). Si tu cambio la hace fallar,
el problema es el cambio, no la prueba.

Las dos únicas excepciones, ambas dentro de la carpeta de destino y sobre
archivos que crea el propio programa: borrar los restos `.enproceso` de una copia
interrumpida, y renombrar el archivo provisorio al definitivo cuando termina de
copiarse bien.

## Antes de mandar un cambio

```bash
python3 -m unittest discover pruebas -v
```

Las 137 pruebas tienen que pasar. Si arreglás un bug, sumá una prueba que falle
sin tu arreglo: así nadie lo vuelve a romper dentro de un año.

Y comprobá que la prueba falla **antes** del arreglo. Una prueba que nunca se
vio en rojo no prueba nada.

## El estilo de la casa

- **El código, en español**: comentarios, nombres de variables y de funciones.
  Lo mantiene alguien que piensa en español.
- **Los textos de pantalla se escriben en español y se envuelven en `t()`**, que
  los traduce. La traducción vive en `sistema/textos.py`, en ningún otro lado.
- **Solo librería estándar.** Nada de `pip install`, ni de agregar nada a
  `sistema/python`: de ahí se sacaron a propósito `pip` y `setuptools`. El
  programa corre desde un pendrive en la computadora de un desconocido, sin
  internet, y no debe arrastrar licencias de terceros.
- **Python 3.7 o más nuevo.** Hay máquinas viejas dando vueltas. Una prueba
  relee todo el código con la gramática de 3.7 y falla si se cuela un walrus o
  una f-string con `=`. La CI corre 3.8 y 3.12, que es lo más viejo que las
  máquinas de GitHub todavía saben instalar.
- **Nada que la consola de Windows no pueda escribir.** Las pruebas de pantalla
  escriben en `cp850`: un carácter fuera de esa tabla —una flecha `←`, una
  comilla tipográfica— no queda feo, tumba el programa con `UnicodeEncodeError`
  a mitad de un menú. Si necesitás uno, degradalo como hace `consola.flecha()`.
- **Los comentarios explican el porqué, no el qué.** `# suma uno` no sirve;
  `# BaseException y no Exception: si no, un Ctrl+C dejaba el pedazo tirado` sí.
- **Sin emojis** en la interfaz: muchas consolas de Windows los muestran como
  cuadraditos.

## Cómo está organizado

| Archivo | De qué se ocupa |
|---|---|
| `sistema/motor.py` | Escanear, copiar, revisar, reportar. No sabe nada de pantallas. |
| `sistema/consola.py` | Colores, preguntas, barras. No sabe nada de copias. |
| `sistema/interfaz.py` | Las pantallas y el recorrido. Pega las dos cosas. |
| `sistema/textos.py` | Los idiomas. Solo datos: ni lógica ni pantallas. |

Las pantallas de la revisión devuelven todas `(acción, revisión)`, con las
constantes `SEGUIR` y `SALIR` de `interfaz.py`. Si agregás una rama nueva ahí,
respetá ese par: hay una prueba que lo verifica.

Si estás agregando lógica a `interfaz.py` que podría probarse sin una pantalla,
probablemente va en `motor.py`.

## Reportar un problema

Si el programa se cerró con un error, dejó un archivo `ERROR.txt` al lado de
`COMENZAR_WINDOWS.bat` (o en la carpeta de temporales del sistema). Adjuntalo:
sin eso el error es casi imposible de encontrar.

Contá también qué sistema operativo usás y qué estabas haciendo.

## Agregar un idioma

Tres pasos, todos dentro de `sistema/textos.py`:

1. Copiá el diccionario `INGLES`, ponele otro nombre y traducí la parte derecha.
   La parte izquierda —el texto en español— **no se toca nunca**: es la clave.
2. Sumalo a `TRADUCCIONES` con su código (`"fr"`, `"pt"`…).
3. Sumá `("fr", "Français")` a `IDIOMAS`. El nombre va escrito en ese idioma.

No hay que tocar ninguna pantalla. Lo que quede sin traducir sale en español en
vez de romperse, y `pruebas/test_textos.py` te dice exactamente qué falta.

**El `[y/n]` no se traduce nunca**, en ningún idioma. Hay una prueba que lo
verifica.

## Agregar tipos de archivo

Están todos juntos en el diccionario `CATEGORIAS`, arriba de `sistema/motor.py`.
Agregar una extensión es agregar una línea. Tené en cuenta que las categorías
`Fotos` y `Videos` descartan los archivos de menos de 20 KB, porque suelen ser
íconos y miniaturas.
