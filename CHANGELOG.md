# Historial de cambios

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/).

## [Sin publicar]

### Arreglado

- **El Python portable de Windows quedaba incompleto al descargar el
  repositorio.** El patrón `*.py[cod]` del `.gitignore` también coincidía
  con los 19 módulos nativos `.pyd`, entre ellos `_sqlite3.pyd`. Estaban
  en la carpeta de trabajo original, pero Git no los incluía en un clon
  nuevo ni en el ZIP de GitHub. Ahora tienen una excepción explícita y
  una prueba comprueba que estén los 19.
- **Catorce pruebas fallaban con SQLite 3.51 aunque la copia estuviera
  bien.** Esa versión puede conservar `_indice_copia.db-wal` y
  `_indice_copia.db-shm` después de cerrar la conexión. El ayudante de
  las pruebas ahora reconoce todo archivo que pertenece al índice como
  metadato, en vez de contarlo como un documento respaldado.
- **Linux no encontraba pendrives montados dentro de la carpeta del
  usuario**, como `/run/media/ana/MEMORIA`. Solo miraba el primer nivel
  (`/run/media/ana`), que no es el punto de montaje real y no se puede
  recorrer sin cruzar al otro disco. Ahora reconoce ambos esquemas.

### Nuevo

- Dos pruebas de distribución y detección de discos. **139 pruebas en
  total.**

## [2.3.1] — 2026-07-26

### Arreglado

- **La flecha `←` podía tumbar el programa en Windows.** U+2190 no
  existe en cp850 ni en cp1252, las páginas de códigos de la consola de
  Windows. Cuando la salida no va a una ventana sino a una tubería o a
  un archivo, Python usa esa página de códigos, y el carácter no se ve
  raro: corta el programa con `UnicodeEncodeError` a mitad de dibujar un
  menú. Ahora la pone `consola.flecha()`, que la cambia por `<--`
  cuando la consola no la puede escribir. Lo encontró la primera corrida
  de GitHub Actions: los seis trabajos de Windows fallaban, doce pruebas
  cada uno, y Mac y Linux pasaban.
- **El mismo error, pero con los nombres de archivo de la persona.** La
  flecha era el caso fácil: un carácter nuestro, en nuestro código. El
  difícil lo pone el disco. Una sola carpeta llamada `写真` o `Café ☕`
  en cualquier rincón cortaba el escaneo por la mitad, sin que nadie
  hubiera escrito nada raro. Ahora el programa arranca blindando la
  salida: un nombre que la consola no pueda escribir se ve raro en
  pantalla, pero no se lleva puesto el respaldo.
- **Las copias guardadas en una carpeta de red de Windows aparecían
  todas como "no se pudo leer el estado".** `Path.as_uri()` traduce
  `\\NAS\respaldos` a `file://NAS/respaldos`, y SQLite rechaza cualquier
  URI que traiga una máquina en el lugar de la autoridad. En Mac y en
  Linux el recurso está montado en `/Volumes` y la URI sale normal, así
  que no pasaba nunca.
- **"Sin permiso para leerlo" cuando el archivo estaba abierto en
  Word.** Windows manda `ERROR_SHARING_VIOLATION` como `EACCES`, así que
  la persona cerraba el programa, lo abría como administrador —que es lo
  que el propio programa le sugiere— y fallaba igual. Ahora dice que
  cierre el archivo. Lo mismo con las rutas de más de 260 caracteres,
  que llegaban como "el archivo ya no está (lo borraron o movieron)".
- **Los restos `.enproceso` de los subárboles hondos no se borraban
  nunca en Windows**: el recorrido de limpieza no llevaba el prefijo de
  ruta larga y se cortaba en los 260 caracteres, y el manejador de
  errores que se traga todo hacía que no se notara. El `REPORTE.txt`
  tampoco se podía escribir en un destino hondo.

### Cambiado

- **En Windows, `os.path.ismount()` se pregunta solo donde puede dar que
  sí.** Esa función no son dos `stat` como en Mac o Linux: llama a
  `GetVolumePathName`, que sobre una unidad de red desconectada espera el
  timeout — una vez por carpeta, al recorrer un disco entero, son
  cientos de miles de llamadas. Ahora se pregunta únicamente cuando la
  carpeta está marcada como punto de reanálisis, que es lo que Windows
  usa para un volumen montado dentro de una carpeta. Y hay que seguir
  preguntando: es cierto que cada disco tiene su letra, pero un volumen
  montado en `C:\Datos` hace que el recorrido cruce igual, y si el
  destino queda alcanzable por dos caminos el programa termina copiando
  el respaldo adentro del respaldo.

### Nuevo

- **Las pruebas de pantalla ahora escriben en cp850**, la página de
  códigos de una consola de Windows en castellano. Cualquier carácter
  que Windows no pueda escribir revienta en Mac y en Linux también, en
  vez de aparecer tres días después en un pendrive ajeno.
- **Once pruebas más**, casi todas de cosas que solo se rompen en
  Windows y que hasta ahora hacía falta una máquina Windows para
  descubrir: que ninguna frase de ningún idioma se salga de cp850, que
  la flecha se degrade sola, que un respaldo con archivos llamados
  `写真.jpg` o `Café ☕.jpg` se copie entero con la consola en cp850, que
  una copia en una carpeta de red se pueda leer de verdad, que un
  archivo abierto en Word no se reporte como falta de permiso, que una
  ruta larga no se reporte como un archivo que desapareció, y que un
  volumen montado dentro de una carpeta se siga detectando sin pagar el
  `GetVolumePathName` en todas las demás. **137 pruebas en total.**
- **Una prueba relee todo el código con la gramática de 3.7**, que es la
  versión que promete el README. La CI corre 3.8 y 3.12 porque 3.7 ya no
  se puede instalar en las máquinas de GitHub, así que sin esto la
  promesa no la comprobaba nadie.

## [2.3] — 2026-07-26

### Cambiado

- **Al Python incluido se le sacaron `pip` y `setuptools`**, y los módulos que
  el programa no usa. Ni el programa ni las pruebas necesitan nada fuera de la
  librería estándar, y así el paquete deja de arrastrar licencias de terceros
  (MIT, Apache, MPL de `pip/_vendor`) que el README no declaraba, y los seis
  ejecutables de `pip/_vendor/distlib` que hacen saltar a algunos antivirus.
  De 1.472 archivos y 42 MB a 547 y 30 MB.

### Nuevo

- Cinco pruebas más: que leer el estado de un respaldo no cree archivos, que
  se distinga "cero" de "no pude leer", que una base rota no rompa nada, y que
  los archivos que fallaron por permisos se cuenten aparte y se recuperen si se
  arregla el permiso. **126 pruebas en total.**

### Arreglado

- **Una copia ilegible se mostraba como vacía.** Si el índice no se podía leer,
  la pantalla decía `copiados: 0` sobre un respaldo con miles de archivos.
  Ahora distingue "cero" de "no pude leerlo" y lo dice.
- **Mudarse de destino dejaba la carpeta nueva tirada.** La limpieza apuntaba
  al destino viejo, porque el flujo interno reasignaba la variable en su propio
  ámbito. Encima recreaba la carpeta vieja para volver a borrarla.
- **"Copiar de nuevo los que faltan" se ofrecía como recomendada aunque no
  pudiera funcionar.** Los archivos que ya habían fallado por permisos volvían
  a la cola, fallaban igual, y la pantalla no decía por qué. Ahora se muestra
  el motivo y deja de ser la opción recomendada cuando todos son de ese tipo.
- La lista de problemas de `revisar()` no tenía tope: con medio millón de
  archivos faltantes eran otra vez ~100 MB en una máquina de 2 GB.
- `abrir_indice_lectura()` no cerraba la conexión si la base estaba corrupta.
  En Windows un descriptor abierto impide expulsar el pendrive.
- Dos comentarios de `motor.py` que ya no decían la verdad, justo en el archivo
  donde se apoya la promesa del proyecto.
- `ERROR.txt` al `.gitignore`: lo escribe el manejador de errores en la raíz y
  contiene rutas personales.

## [2.2.1] — 2026-07-26

### Arreglado

- **Listar los respaldos ya no los modifica.** Para mostrar el estado de cada
  copia se abría su base de datos con la función que además la prepara para
  escribir: mirar la lista migraba y escribía en todos los respaldos viejos, y
  fallaba si el pendrive estaba protegido contra escritura o la copia vivía en
  un CD o una carpeta de red. Ahora se abre en modo inmutable, que no toca ni
  un byte. (El modo `ro` a secas no alcanzaba: con la base en modo WAL, SQLite
  igual creaba los archivos `-wal` y `-shm` al lado.)

### Cambiado

- **Las pantallas de la revisión devuelven todas lo mismo.** Antes cada una
  devolvía un objeto, `None` o la palabra `"salir"` según el caso, y quien las
  llamaba terminaba comparando un objeto contra un texto. Ahora todas devuelven
  el par `(acción, revisión)` con las constantes `SEGUIR` y `SALIR`.

### Nuevo

- `pruebas/test_interfaz.py`: 23 pruebas de las pantallas, que hasta ahora no
  tenían ninguna y eran donde había aparecido casi cada bug. Cubren la pantalla
  de falta de espacio con sus cuatro salidas, el bucle de la revisión, el
  parseo de la elección de tipos, el perfil de usuario bajo sudo, y que cancelar
  no deje una carpeta vacía tirada. **121 pruebas en total.**

## [2.2] — 2026-07-26

### Nuevo

- **Interfaz en español e inglés.** Arranca en el idioma de la computadora y se
  cambia desde `[8] Configuración`. Agregar un idioma es traducir un diccionario
  en `sistema/textos.py`: ninguna pantalla se toca.
- **Poder cambiar el destino cuando no entra**, sin volver a revisar el disco: el
  índice de lo ya encontrado se clona al lugar nuevo. Es la primera opción y la
  recomendada de la pantalla de falta de espacio.
- **Volver a revisar y comparar de nuevo** dentro del control final.

### Cambiado

- Las preguntas de sí o no muestran **siempre `[y/n]`**, en cualquier idioma.
  Escribir otra cosa vuelve a preguntar en vez de tomarse como un no.
- `[6]` pasa a ser "Revisar que no falte nada" y `[7]` Ayuda.

### Arreglado

- La pantalla "Resultado de la revisión" contaba el mismo archivo dos y tres
  veces: los aparecidos y los cambiados ya venían incluidos en los faltantes.
- Elegir los tipos a copiar dos veces seguidas dejaba cero archivos y cancelaba
  el escaneo entero.
- `revisar()` cargaba todas las filas en memoria: más de 100 MB con medio millón
  de archivos. Ahora recorre el cursor.
- La auditoría de la regla de oro ahora cubre también `interfaz.py`, que era
  donde vivía el único borrado sobre una carpeta elegida por el usuario.

## [2.1] — 2026-07-26

### Nuevo

- **Revisión final.** Al terminar de copiar, y también cuando se quiera desde la
  opción **[7]** del menú (que en 2.2 pasó a ser la **[6]**), el programa recorre archivo por archivo y muestra una
  tabla comparando lo que hay en el disco con lo que hay en la copia, categoría
  por categoría.
- **Huella digital de cada archivo, calculada mientras se copia.** Sale gratis:
  para copiar ya hay que leer todos los bytes del original. Permite después
  comprobar que la copia no se dañó leyendo solo la copia, sin volver a leer el
  disco original.
- **Revisar todo desde cero.** Vuelve a recorrer el disco y encuentra lo que las
  otras revisiones no pueden ver: los archivos que la primera vez no se pudieron
  leer por permisos, los que cambiaron y los que aparecieron después. Lo que ya
  está bien copiado no se toca.
- Un original editado después del respaldo vuelve a la cola, y quedan guardadas
  las dos versiones.

### Arreglado

- **Ctrl+C perdía la tanda en curso y duplicaba archivos.** `KeyboardInterrupt`
  hereda de `BaseException`, así que se escapaba antes de guardar: los archivos
  ya estaban escritos en el disco pero quedaban anotados como pendientes, y al
  continuar se copiaban de nuevo como `nombre_2`. La pantalla prometía justo lo
  contrario.
- **El cartel "NO FALTA NADA" salía en casos donde el programa no podía
  saberlo**: categorías excluidas por el usuario, índice vacío, o carpetas que
  el sistema no dejó leer.
- **En Mac y Linux el programa se copiaba a sí mismo.** La raíz `/` contiene a
  `/Volumes` y `/media`, así que sacar el pendrive de la lista de discos no
  servía de nada. Ahora no se cruzan puntos de montaje.
- El control byte a byte era inalcanzable justo cuando sirve: sobre una copia
  que aparenta estar completa.
- Elegir los tipos a copiar dos veces dejaba cero archivos pendientes.
- El lanzador de Windows truncaba el perfil del usuario con nombres terminados
  en dígito (`ana2`), porque `cmd.exe` leía el `2>` como redirección de errores.
- Con `sudo`, el respaldo terminaba en `/root`.
- En un Mac sin las herramientas de Xcode, el lanzador decía "el Python es muy
  viejo" en vez de ofrecer instalarlo.
- El `REPORTE.txt` se pisaba con datos parciales tras cada pasada.
- Escribir el reporte ya no puede tumbar el programa cuando el disco está lleno.
- Rutas de red UNC en Windows.

### Cambiado

- El umbral de 20 KB se aplica solo a fotos y videos. Los documentos se copian
  aunque pesen muy poco: un `.docx` recién creado ocupa 12 KB.
- El permiso de administrador pasó a ser opcional: se pregunta antes de pedirlo.
- Los colores se activan solo si la consola de verdad los soporta.
- Al recopiar un archivo dañado, el dañado **no se toca**: la copia nueva queda
  al lado como `nombre_2` y el REPORTE anota cuál era el sospechoso.
- Cuando el programa se cierra con un error inesperado, deja el detalle completo
  en `ERROR.txt`.
- `interfaz.py` se partió en `consola.py` (presentación) e `interfaz.py`
  (pantallas y recorrido).

## [2.0] — 2026-07-25

Primera versión publicada. Copia de seguridad portátil en USB con Python
embebido para Windows, índice SQLite para poder cortar y continuar, agrupación
de álbumes, y conservación de todos los archivos repetidos.

[2.3.1]: https://github.com/poncho-ajmv/respaldo-automatico-usb/releases/tag/v2.3.1
[2.3]: https://github.com/poncho-ajmv/respaldo-automatico-usb/releases/tag/v2.3
[2.2.1]: https://github.com/poncho-ajmv/respaldo-automatico-usb/releases/tag/v2.2.1
[2.2]: https://github.com/poncho-ajmv/respaldo-automatico-usb/releases/tag/v2.2
[2.1]: https://github.com/poncho-ajmv/respaldo-automatico-usb/releases/tag/v2.1
[2.0]: https://github.com/poncho-ajmv/respaldo-automatico-usb/releases/tag/v2.0
