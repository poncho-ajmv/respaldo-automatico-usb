# -*- coding: utf-8 -*-
"""
consola.py  -  Primitivas de pantalla de SEGURIDAD DOCUMENTOS
============================================================
Todo lo que tiene que ver con COMO se ve el programa: colores,
preguntas, barras de progreso, titulos. Ninguna logica de copia
vive aca.

Los colores se activan solo si la consola de verdad los entiende.
En Windows 7 y 8, o cuando la salida se manda a un archivo, quedan
desactivados y el texto sale limpio en vez de llenarse de basura
como  [96m .

Copyright (C) 2026  poncho_ajmv
Publicado bajo GNU General Public License v2.0 (ver LICENSE).
"""

import os
import re
import sys

from textos import t
from typing import Optional, Sequence

_SIN_COLOR = re.compile(r"\033\[[0-9;]*m")

ANCHO = 72

LOGO = r"""
  _____ ______ _____ _    _ _____  _____ _____          _____
 / ____|  ____/ ____| |  | |  __ \|_   _|  __ \   /\   |  __ \
| (___ | |__ | |  __| |  | | |__) | | | | |  | | /  \  | |  | |
 \___ \|  __|| | |_ | |  | |  _  /  | | | |  | |/ /\ \ | |  | |
 ____) | |___| |__| | |__| | | \ \ _| |_| |__| / ____ \| |__| |
|_____/|______\_____|\____/|_|  \_\_____|_____/_/    \_\_____/
"""


# ------------------------------------------------------------------
#  Deteccion de color
# ------------------------------------------------------------------

def _consola_soporta_color() -> bool:
    """True solo si la terminal entiende de verdad los codigos ANSI.

    Antes esto se resolvia con os.system(""), que funciona en Windows 10
    pero no en Windows 7 ni 8, y ademas ensucia la salida cuando se
    redirige a un archivo.
    """
    if os.environ.get("NO_COLOR"):
        return False
    try:
        if not sys.stdout.isatty():
            return False
    except Exception:
        return False

    if os.name == "nt":
        try:
            import ctypes
            kernel32 = ctypes.windll.kernel32
            handle = kernel32.GetStdHandle(-11)          # STD_OUTPUT_HANDLE
            modo = ctypes.c_uint32()
            if not kernel32.GetConsoleMode(handle, ctypes.byref(modo)):
                return False
            ENABLE_VIRTUAL_TERMINAL_PROCESSING = 0x0004
            return bool(kernel32.SetConsoleMode(
                handle, modo.value | ENABLE_VIRTUAL_TERMINAL_PROCESSING))
        except Exception:
            return False

    return os.environ.get("TERM", "") not in ("", "dumb")


HAY_COLOR = _consola_soporta_color()


class C:
    """Codigos de color. Si la consola no los soporta, quedan vacios."""
    if HAY_COLOR:
        R = "\033[0m"
        B = "\033[1m"
        CYAN = "\033[96m"
        VERDE = "\033[92m"
        AMAR = "\033[93m"
        ROJO = "\033[91m"
        GRIS = "\033[90m"
        AZUL = "\033[94m"
    else:
        R = B = CYAN = VERDE = AMAR = ROJO = GRIS = AZUL = ""


# ------------------------------------------------------------------
#  Dibujo
# ------------------------------------------------------------------

def limpiar() -> None:
    """Limpia la pantalla sin lanzar un proceso por cada banner, y sin
    escupir "TERM environment variable not set" cuando TERM no existe."""
    if not HAY_COLOR:
        print("\n" * 3)
        return
    sys.stdout.write("\033[H\033[2J\033[3J")
    sys.stdout.flush()


def linea(car: str = "=") -> None:
    print(C.CYAN + car * ANCHO + C.R)


def centrar(texto: str, color: str = "") -> None:
    print(color + texto.center(ANCHO) + C.R)


def banner() -> None:
    limpiar()
    linea("=")
    print(C.CYAN + C.B + LOGO + C.R)
    centrar("D O C U M E N T O S", C.CYAN + C.B)
    print()
    centrar(t("Copia de seguridad portatil") + "  ·  "
            + t("por") + " poncho_ajmv", C.GRIS)
    linea("=")
    centrar(t("MODO SOLO COPIA: nunca borra ni mueve tus archivos"), C.VERDE)
    linea("-")
    print()


def titulo(texto: str) -> None:
    print()
    print(C.B + C.AMAR + "  " + texto + C.R)
    print(C.GRIS + "  " + "-" * (len(texto) + 2) + C.R)


def gris(texto: str) -> None:
    print(C.GRIS + "  " + texto + C.R)


def aviso(texto: str) -> None:
    print(C.AMAR + "  " + texto + C.R)


def error(texto: str) -> None:
    print(C.ROJO + "  " + texto + C.R)


def exito(texto: str) -> None:
    print(C.VERDE + "  " + texto + C.R)


def barra(actual: int, total: int, ancho: int = 38) -> str:
    """Barra de progreso. Ojo al usarla dentro de un %-30s: la cadena
    trae codigos de color invisibles, asi que el relleno se calcula
    sobre caracteres que no se ven y la linea queda desalineada.
    Concatenala aparte, o medila con ancho_visible()."""
    if total <= 0:
        return "[" + " " * ancho + "]        "
    p = min(1.0, float(actual) / total)
    lleno = int(ancho * p)
    return "[" + C.VERDE + "#" * lleno + C.GRIS + "." * (ancho - lleno) + C.R \
           + "] %5.1f%%" % (p * 100)


def ruta_corta(ruta: str, ancho: int = 58) -> str:
    """Acorta una ruta larga sin cortar por la mitad de una carpeta.

    Cortar a lo bruto con ruta[-58:] partia por la mitad de una
    palabra y dejaba cosas como "ers\\Marta\\Boda\\foto.jpg", que
    parecen un error del programa. Asi se ve
    "...\\Marta\\Boda de Marta\\foto.jpg".
    """
    if len(ruta) <= ancho:
        return ruta
    sep = "\\" if "\\" in ruta else "/"
    partes = ruta.split(sep)
    salida = partes[-1]
    for parte in reversed(partes[:-1]):
        if len(parte) + len(sep) + len(salida) + 3 > ancho:
            break
        salida = parte + sep + salida
    return "..." + sep + salida


def ancho_visible(texto: str) -> int:
    """Largo del texto sin contar los codigos de color."""
    return len(_SIN_COLOR.sub("", texto))


def blindar_salida() -> None:
    """Que un nombre de archivo raro no pueda tumbar el programa.

    La flecha era el caso facil: un caracter nuestro, en nuestro codigo.
    El dificil lo pone el disco de la persona. El programa imprime
    nombres de archivo y de carpeta mientras copia, y los mensajes de
    error los escribe Windows en el idioma del sistema. Una sola carpeta
    llamada  写真  o  Café ☕  en cualquier rincon del disco alcanza para
    cortar el escaneo por la mitad con UnicodeEncodeError, cuando la
    salida no va a una ventana sino a un archivo o a una tuberia.

    backslashreplace, y no replace: si un nombre no se puede escribir,
    que al menos se lea  \\u5199  y no un signo de pregunta. Perder un
    caracter en pantalla es un detalle; perder el respaldo entero
    porque alguien nombro una carpeta en japones, no.

    Se llama al arrancar. Es lo unico del programa que toca sys.stdout.
    """
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(errors="backslashreplace")
        except (AttributeError, ValueError, OSError):
            # AttributeError: Python 3.6, o una salida que no es un
            # TextIOWrapper. En los dos casos no hay nada que hacer y
            # tampoco hay que romper por eso.
            pass


def flecha() -> str:
    """La flecha  ←  , o  "<--"  si la consola no la puede escribir.

    U+2190 no existe en cp1252 ni en cp850, que es lo que usa Windows
    cuando la salida no va a una ventana sino a un archivo o a una
    tuberia. Ahi la flecha no se ve fea: revienta el programa entero con
    UnicodeEncodeError en medio de dibujar el menu. Le pasaba a las
    pruebas automaticas de Windows, que corren con la salida redirigida.

    Se calcula en cada llamada y no una sola vez al importar, porque
    sys.stdout puede cambiar despues (las pruebas lo reemplazan, y el
    lanzador de Windows recien fija la pagina de codigos al arrancar).
    """
    try:
        "←".encode(getattr(sys.stdout, "encoding", None) or "utf-8")
        return "←"
    except (LookupError, UnicodeEncodeError, TypeError, ValueError):
        return "<--"


# ------------------------------------------------------------------
#  Preguntas
# ------------------------------------------------------------------

def pausa(msg: Optional[str] = None) -> None:
    try:
        input("\n  " + C.GRIS + (msg or t("Presiona ENTER para continuar..."))
              + C.R)
    except (EOFError, KeyboardInterrupt):
        pass


def preguntar(msg: str,
              opciones: Optional[Sequence[str]] = None,
              defecto: Optional[str] = None) -> Optional[str]:
    """Pregunta hasta obtener una respuesta valida.

    Devuelve None si el usuario corta con Ctrl+C o cierra la entrada.
    """
    while True:
        try:
            r = input("\n  " + C.B + msg + C.R + " ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return None
        if not r and defecto is not None:
            return defecto
        if opciones is None or r in opciones:
            return r
        error(t("Opcion no valida. Escribe una de: %s") % ", ".join(opciones))


def si_no(msg: str, defecto: str = "y") -> bool:
    """Pregunta de si o no. Unicamente y o n.

    Cualquier otra cosa NO se interpreta como un no: se vuelve a
    preguntar. Alguien que lee todo el programa en castellano puede
    escribir "s" sin pensar, y tomar eso como un "no" en silencio seria
    una trampa: podria cancelar una copia que la persona queria hacer.
    """
    while True:
        r = preguntar(msg + C.GRIS + " [y/n]" + C.R, None, defecto)
        if r is None:
            return False
        r = r.strip().lower()
        if r in ("y", "yes"):
            return True
        if r in ("n", "no"):
            return False
        error(t("Escribi  y  para si,  o  n  para no."))


def pedir_ruta(msg: str) -> Optional[str]:
    """Pide una carpeta y la valida. Acepta rutas arrastradas, que
    llegan entre comillas y a veces con espacios al final."""
    r = preguntar(msg)
    if not r:
        return None
    r = r.strip().strip('"').strip("'").rstrip()
    if not os.path.isdir(r):
        print()
        error(t("Esa carpeta no existe o no se puede abrir."))
        pausa()
        return None
    return r
