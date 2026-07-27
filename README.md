# SEGURIDAD DOCUMENTOS

**Respaldo automático en USB de fotos, videos y documentos importantes.**
Para gente que no sabe de computadoras.

![Licencia](https://img.shields.io/badge/licencia-GPL--2.0-blue)
![Python](https://img.shields.io/badge/python-3.7%2B-green)
![Plataformas](https://img.shields.io/badge/Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)
![Sin dependencias](https://img.shields.io/badge/dependencias-ninguna-brightgreen)

> **In English:** Automatic USB backup of photos, videos and important
> documents, for non-technical people. Copy this
> folder to a flash drive, plug it into any computer, and double-click one file.
> It finds every photo, video, document, spreadsheet, presentation and audio file
> on the machine and copies them into a single organized folder. It never
> deletes, moves or modifies the originals — there is no delete call anywhere in
> the codebase, and a test enforces that. A bundled Windows Python means nothing
> has to be installed. **The interface is available in Spanish and English** — it
> picks up the system language and can be switched from the Settings menu. The
> documentation, the launchers and the code itself are in Spanish.

---

## Qué hace

Busca en la computadora **75 tipos de archivo** y hace una **copia** en la
carpeta que elijas: en la misma USB, en el Escritorio o en otro disco.

| Categoría | Ejemplos |
|---|---|
| Fotos | jpg · png · heic · raw · psd · svg |
| Videos | mp4 · mov · mkv · avi · webm |
| Documentos | doc · docx · pdf · txt · rtf · odt |
| Presentaciones | ppt · pptx · odp · key |
| Hojas de cálculo | xls · xlsx · csv · ods · numbers |
| Audio | mp3 · wav · m4a · flac |
| Comprimidos | zip · rar · 7z |

### La promesa

> **NUNCA borra, mueve ni modifica los archivos originales.**

No es una intención: en `motor.py` no existe ninguna llamada que borre o mueva
archivos del origen, y hay una prueba automática que revisa el código fuente y
falla si alguien llegara a agregarla.

---

## Cómo se usa

1. Copiá esta carpeta entera a un pendrive.
2. Enchufá el pendrive en la computadora que querés respaldar.
3. Doble clic:

| Sistema | Archivo |
|---|---|
| Windows | `COMENZAR_WINDOWS.bat` |
| macOS | `COMENZAR_MAC.command` *(si no abre: clic derecho › Abrir › Abrir)* |
| Linux | `./COMENZAR_LINUX.sh` |

4. Elegí la opción **[1] COPIAR TODO** y seguí las preguntas.

**En Windows no hace falta instalar nada**: la carpeta `sistema/python` trae un
Python 3.11 que corre desde la propia USB. Mac y Linux ya vienen con Python.

### El menú

| | |
|---|---|
| **[1]** | **Copiar todo** — revisa todos los discos. Nada queda afuera. |
| **[2]** | Copia rápida — solo las carpetas personales: Escritorio, Documentos, Descargas, Imágenes, Videos, Música, Escaneos, OneDrive, Dropbox y Google Drive. Reconoce los nombres en varios idiomas. |
| **[3]** | Elegir una carpeta a mano |
| **[4]** | Solo revisar — cuenta y pesa todo sin copiar nada |
| **[5]** | Continuar una copia que quedó a medias |
| **[6]** | **Revisar que no falte nada** — el control final sobre una copia ya hecha |
| **[7]** | Ayuda |
| **[8]** | **Configuración** — idioma de la interfaz |
| **[0]** | Salir |

### Cómo queda organizado

```
SEGURIDAD/Respaldo_26-07-2026_14h30/
├── Fotos/
│   ├── Vacaciones Cancun 2019/     ← las carpetas con 10 archivos
│   ├── Boda de Marta/                 o más se copian enteras
│   ├── navidad.jpg                 ← las sueltas van todas juntas
│   ├── navidad_2.jpg               ← nombre repetido: se guardan las dos
│   └── navidad_3.jpg
├── Videos/
├── Documentos/
├── Presentaciones/
├── Hojas_de_calculo/
├── Audio/
├── Comprimidos/
└── REPORTE.txt                     ← detalle de todo lo que pasó
```

También podés elegir que conserve las carpetas originales de la PC.

---

## Cómo está pensado

**Nunca descarta nada por estar repetido.** Si aparecen cinco archivos llamados
`navidad.jpg`, se guardan los cinco: `navidad.jpg`, `navidad_2.jpg`,
`navidad_3.jpg`… Preferimos que sobre una copia repetida a que falte una foto de
la familia.

**Se puede cortar y continuar.** El avance se guarda en una base SQLite dentro de
la copia. Si se corta la luz o cerrás la ventana, la opción [5] sigue desde donde
quedó.

**No deja archivos rotos disfrazados de buenos.** Cada archivo se copia con
terminación `.enproceso` y recién al terminar se renombra. Si el corte pasa justo
en la mitad, ese pedazo se borra solo en la próxima vuelta y el archivo se copia
entero.

**No se saltea nada en silencio.** Si el sistema no lo deja leer una carpeta
—típico en macOS sin Acceso Total al Disco—, el programa la registra y te avisa
en pantalla y en el `REPORTE.txt` exactamente cuáles no pudo leer. Una copia
incompleta que se cree completa es peor que no tener copia.

**Si el disco se llena, frena.** Avisa antes de arrancar si no entra y ofrece
**guardar en otro lugar**, que es la salida recomendada: se elige otro disco y la
copia sigue, sin volver a revisar la computadora — el índice de lo ya encontrado
se lleva solo al destino nuevo. Si aun así se llena en el medio, corta de
inmediato en vez de generar un error por cada archivo que falta.

**Verifica al final, y cierra el círculo.** Al terminar recorre archivo por
archivo y muestra una tabla comparando lo que hay en el disco con lo que hay en
la copia, categoría por categoría. Si falta algo ofrece tres caminos: copiar de
nuevo solo lo que falta (instantáneo), revisar todo desde cero, o comparar el
contenido byte a byte.

Revisar desde cero vuelve a recorrer el disco y encuentra lo que las otras no
pueden ver: **los archivos que la primera vez no se pudieron leer**. El caso
típico es cerrar el programa, volver a abrirlo como administrador —o darle
Acceso Total al Disco en macOS— y recuperar esas carpetas. Lo que ya está bien
copiado no se toca.

**Habla dos idiomas.** Arranca en el idioma de la computadora y se cambia desde
`[8] Configuración`. Agregar un tercero es traducir un diccionario en
`sistema/textos.py` y sumar una línea: no hay que tocar ninguna pantalla. Una
excepción deliberada: las preguntas de sí o no muestran **siempre `[y/n]`**, en
cualquier idioma.

**La huella digital sale gratis.** Mientras copia, el programa calcula el hash
de cada archivo con los bytes que ya está leyendo de todos modos. Guardado en el
índice, permite comprobar después que la copia no se corrompió **leyendo solo la
copia**, sin volver a leer el disco original: la mitad del trabajo, y detecta
daño real, no solo archivos ausentes.

### Qué queda afuera

- Carpetas del sistema: Windows, Archivos de programa, temporales, cachés.
- **Fotos y videos de menos de 20 KB** — son íconos y miniaturas.
- Archivos vacíos.

Los documentos se copian aunque pesen muy poco: un `.docx` recién creado ocupa
12 KB y un `.csv` con datos importantes puede ocupar 300 bytes.

---

## Estructura

```
.
├── COMENZAR_WINDOWS.bat     lanzadores
├── COMENZAR_MAC.command
├── COMENZAR_LINUX.sh
├── LEEME_PRIMERO.txt        instrucciones para quien recibe la USB
├── README.md                esta página
├── LICENSE                  GPL-2.0
├── .gitignore               ignora los respaldos y el índice
├── .gitattributes           fuerza CRLF en el .bat
├── .github/workflows/       las pruebas en Windows, Mac y Linux
├── CONTRIBUTING.md          cómo colaborar, y la regla de oro
├── CHANGELOG.md
├── sistema/
│   ├── motor.py             escanear, copiar, revisar, reportar
│   ├── consola.py           colores, preguntas, barras de progreso
│   ├── interfaz.py          las pantallas y el recorrido
│   ├── textos.py            los idiomas
│   └── python/              Python 3.11 embebido para Windows
└── pruebas/
    ├── test_motor.py
    ├── test_interfaz.py
    └── test_textos.py
```

`motor.py` no importa nada de la interfaz: se puede usar como biblioteca.

---

## Desarrollo

Sin dependencias, sin entorno virtual, sin nada que instalar:

```bash
python3 -m unittest discover pruebas -v
```

Las 139 pruebas cubren, entre otras cosas, que los originales queden intactos,
que los nombres repetidos no se pisen, que una copia interrumpida continúe donde
quedó, que las bases de versiones anteriores se migren, que las carpetas
ilegibles queden registradas, que el disco lleno corte de inmediato, que el
control profundo detecte un archivo dañado del mismo peso, que revisar desde
cero recupere lo que la primera pasada no pudo leer, que Ctrl+C guarde el
avance sin duplicar nada, y que el programa nunca afirme que no falta nada
cuando en realidad no puede saberlo.

Hay un grupo aparte para lo que **solo se rompe en Windows**, que es la máquina
que el autor no tiene: que un respaldo con archivos llamados `写真.jpg` se copie
entero con la consola en `cp850`, que una copia guardada en una carpeta de red
se pueda leer, que un archivo abierto en Word no se reporte como falta de
permiso, y que una ruta de más de 260 caracteres no se reporte como un archivo
que desapareció.

`test_interfaz.py` prueba las pantallas sin abrir ninguna: reemplaza las tres
funciones que hablan con el usuario por un guion de teclas y después comprueba
que el estado haya quedado como corresponde. Escribe en `cp850` —la página de
códigos de una consola de Windows en castellano— así que un carácter que
Windows no sepa escribir falla también en Mac y en Linux.

---

## Licencia

Publicado bajo la **GNU General Public License v2.0** — la misma que el kernel de
Linux. Ver [`LICENSE`](LICENSE).

Podés usarlo, copiarlo y modificarlo libremente. Si lo distribuís, modificado o
no, tenés que hacerlo bajo esta misma licencia y entregar el código fuente. Nadie
puede tomar este trabajo, cerrarlo y venderlo como software propietario.

### Sobre el Python incluido

La carpeta `sistema/python` contiene **CPython 3.11 para Windows x64**, obra de
la Python Software Foundation, bajo la **PSF License** — su texto viaja en
`sistema/python/LICENSE.txt`. No es código de este proyecto y su licencia es
independiente de la GPL que cubre el resto.

Se le quitaron `pip`, `setuptools` y los módulos que el programa no usa
(`tkinter`, `idlelib`, `venv`, `test`, `distutils`, `lib2to3`): el programa
funciona **solo con la librería estándar**, y así el paquete no arrastra
licencias de terceros ni los ejecutables de `pip` que hacen saltar a algunos
antivirus. Quedan 547 archivos y 30 MB.

Va incluido a propósito: la gracia del programa es funcionar en la computadora de
cualquiera, sin instalar nada y sin conexión a internet.

---

Hecho por **poncho_ajmv**.
