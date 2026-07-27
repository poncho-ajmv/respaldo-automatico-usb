# -*- coding: utf-8 -*-
"""
motor.py  -  Nucleo de SEGURIDAD DOCUMENTOS
============================================================
REGLA DE ORO DE ESTE ARCHIVO:
    Este modulo SOLO SABE COPIAR Y LEER.
    No existe ninguna funcion que borre, mueva o modifique
    los archivos originales. Ni siquiera esta programada.
    Es imposible perder un archivo del disco original.

    Las unicas excepciones estan DENTRO de la carpeta de
    destino, sobre archivos que crea este mismo programa:
      - _limpiar_parciales() borra los restos ".enproceso"
        de una copia que se corto.
      - descartar_destino_vacio() saca el indice y la carpeta
        de un respaldo que quedo sin un solo archivo. Usa
        os.rmdir, que falla si adentro hay cualquier cosa.
    La prueba TestNoTocaElOrigen cuenta cada una.
============================================================
Solo libreria estandar de Python 3.7+

Copyright (C) 2026  poncho_ajmv
Publicado bajo GNU General Public License v2.0 (ver LICENSE).
"""

import errno
import hashlib
import json
import os
import pathlib
import shutil
import sqlite3
import time
import unicodedata
from datetime import datetime
from typing import Callable, Dict, List, Optional, Sequence, Tuple

__all__ = [
    "CATEGORIAS", "DestinoNoEscribible", "SinOrigenesGuardados",
    "ResultadoEscaneo", "ResultadoRevision",
    "escanear", "copiar", "escribir_reporte", "totales_pendientes",
    "revisar", "revisar_desde_cero", "recuperar_faltantes",
    "origenes_guardados", "omitir_categorias", "reintentar_errores",
    "clonar_indice", "indice_vacio", "devolver_omitidos",
    "abrir_indice_lectura",
    "descartar_destino_vacio",
    "estado_copia", "copias_anteriores",
    "carpetas_personales", "carpeta_conocida", "discos_disponibles",
    "espacio_libre", "humano",
]

VERSION = "2.3.1"

NOMBRE_INDICE = "_indice_copia.db"
SUFIJO_PARCIAL = ".enproceso"     # marca de copia a medias
UMBRAL_ALBUM = 10                 # carpetas con esta cantidad o mas
                                  # de archivos se copian enteras
VERSION_ESQUEMA = 3

# Tamano minimo por categoria.
#
# El filtro existe para descartar iconos, miniaturas y sprites, que son
# imagenes. Un documento chico, en cambio, casi siempre es un documento
# de verdad: un .docx recien creado pesa ~12 KB, y un .csv o un .txt con
# datos que importan puede pesar 300 bytes. Por eso el umbral grande se
# aplica SOLO a Fotos y Videos; del resto se descartan unicamente los
# archivos vacios, que no tienen nada adentro para perder.
TAM_MINIMO_POR_CATEGORIA = {
    "Fotos": 20 * 1024,
    "Videos": 20 * 1024,
}
TAM_MINIMO_DEFECTO = 1

CATEGORIAS = {
    "Fotos": {
        ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tif", ".tiff",
        ".heic", ".heif", ".webp", ".raw", ".cr2", ".nef", ".arw",
        ".dng", ".psd", ".svg",
    },
    "Videos": {
        ".mp4", ".avi", ".mov", ".wmv", ".mkv", ".flv", ".mpg",
        ".mpeg", ".m4v", ".3gp", ".webm", ".mts", ".m2ts", ".vob",
    },
    "Documentos": {
        # Word y textos
        ".doc", ".docx", ".docm", ".dot", ".dotx", ".dotm",
        ".pdf", ".txt", ".rtf", ".odt", ".pages", ".wpd", ".wps",
    },
    "Presentaciones": {
        # PowerPoint y equivalentes
        ".ppt", ".pptx", ".pptm", ".pps", ".ppsx", ".ppsm",
        ".pot", ".potx", ".potm", ".odp", ".key",
    },
    "Hojas_de_calculo": {
        # Excel y equivalentes
        ".xls", ".xlsx", ".xlsm", ".xlsb", ".xlt", ".xltx", ".xltm",
        ".csv", ".ods", ".numbers",
    },
    "Audio": {
        ".mp3", ".wav", ".m4a", ".wma", ".aac", ".ogg", ".flac",
    },
    "Comprimidos": {
        ".zip", ".rar", ".7z",
    },
}

EXCLUIR_CARPETAS = {
    "windows", "winsxs", "program files", "program files (x86)",
    "programdata", "appdata", "$recycle.bin", "recycler",
    "system volume information", "recovery", "perflogs",
    "node_modules", "__pycache__", ".git", ".svn", ".cache",
    "cache", "caches", "temp", "tmp", "msocache", "onedrivetemp",
    "site-packages", "venv", ".venv", "library", "applications",
    ".trash", "lost+found", "proc", "sys", "dev",
}

MAPA_EXT = {e: c for c, exts in CATEGORIAS.items() for e in exts}


class DestinoNoEscribible(Exception):
    """La carpeta de destino no acepta escritura.

    Casos tipicos: pendrive con la pestania de proteccion puesta,
    carpeta de solo lectura, o disco lleno desde el arranque.
    """


class ResultadoEscaneo(object):
    """Lo que devuelve escanear(): el resumen por categoria mas los
    avisos que el usuario tiene que ver si o si."""

    __slots__ = ("resumen", "total_archivos", "total_bytes",
                 "carpetas_ilegibles", "salteados_por_tamano",
                 "actualizados")

    def __init__(self, resumen, total_archivos, total_bytes,
                 carpetas_ilegibles, salteados_por_tamano, actualizados=0):
        self.resumen = resumen
        self.total_archivos = total_archivos
        self.total_bytes = total_bytes
        self.carpetas_ilegibles = carpetas_ilegibles
        self.salteados_por_tamano = salteados_por_tamano
        # Archivos ya copiados que cambiaron desde la vez pasada
        self.actualizados = actualizados


# ------------------------------------------------------------------
#  Utilidades
# ------------------------------------------------------------------

def humano(nbytes: Optional[float]) -> str:
    """Convierte bytes a algo legible: 1536 -> '1.5 KB'."""
    n = float(nbytes or 0)
    for u in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or u == "TB":
            return "%.1f %s" % (n, u)
        n /= 1024.0
    return "%.1f TB" % n


def ruta_larga(p: str) -> str:
    """Windows: permite rutas de mas de 260 caracteres.

    Las rutas de red (\\\\servidor\\recurso) llevan otro prefijo. Sin esa
    distincion, copiar desde una unidad de red fallaba siempre.
    """
    if os.name != "nt":
        return p
    p = os.path.abspath(p)
    if p.startswith("\\\\?\\"):
        return p
    if p.startswith("\\\\"):
        return "\\\\?\\UNC" + p[1:]
    return "\\\\?\\" + p


def es_subruta(hijo: str, padre: str) -> bool:
    """True si 'hijo' esta dentro de 'padre'.

    Compara por componentes de ruta, no por texto: asi '/datos_viejos'
    no cuenta como si estuviera dentro de '/datos'.
    """
    try:
        h = os.path.normcase(os.path.abspath(hijo))
        p = os.path.normcase(os.path.abspath(padre))
    except (OSError, ValueError):
        return False
    return h == p or h.startswith(p.rstrip(os.sep) + os.sep)


def espacio_libre(carpeta: str) -> Optional[int]:
    """Bytes libres donde caeria 'carpeta', aunque todavia no exista."""
    try:
        objetivo = carpeta
        while objetivo and not os.path.exists(objetivo):
            padre = os.path.dirname(objetivo)
            if padre == objetivo:
                break
            objetivo = padre
        return shutil.disk_usage(objetivo).free
    except Exception:
        return None


def discos_disponibles() -> List[str]:
    """Lista de unidades/puntos de montaje que existen."""
    encontrados = []
    if os.name == "nt":
        for letra in "CDEFGHIJKLMNOPQRSTUVWXYZ":
            ruta = letra + ":\\"
            if os.path.exists(ruta):
                encontrados.append(ruta)
    else:
        encontrados.append("/")
        for base in ("/Volumes", "/media", "/mnt", "/run/media"):
            if os.path.isdir(base):
                try:
                    for d in sorted(os.listdir(base)):
                        p = os.path.join(base, d)
                        if not os.path.isdir(p):
                            continue
                        if os.path.ismount(p):
                            encontrados.append(p)
                            continue
                        # Linux suele montar los pendrives en
                        # /media/usuario/USB o /run/media/usuario/USB.
                        # El primer nivel es solo la carpeta del usuario;
                        # listar unicamente ese nivel dejaba el disco real
                        # afuera y el escaneo no podia entrar porque evita
                        # cruzar puntos de montaje a proposito.
                        for nombre in sorted(os.listdir(p)):
                            montaje = os.path.join(p, nombre)
                            if os.path.isdir(montaje) \
                                    and os.path.ismount(montaje):
                                encontrados.append(montaje)
                except OSError:
                    pass
    return encontrados


def tam_minimo(categoria: str) -> int:
    return TAM_MINIMO_POR_CATEGORIA.get(categoria, TAM_MINIMO_DEFECTO)


# Windows marca con este atributo las carpetas que en realidad son
# otra cosa: un volumen montado adentro de una carpeta, o una junction.
FILE_ATTRIBUTE_REPARSE_POINT = 0x400


def _es_otro_disco(carpeta: str, subcarpeta: str) -> bool:
    """True si 'subcarpeta' es el punto de montaje de otro disco.

    En Windows se pregunta solo cuando la carpeta esta marcada como
    punto de reanalisis. No es un atajo cosmetico: ismount() de Windows
    no son dos stat como en POSIX, llama a GetVolumePathName, que sobre
    una unidad de red desconectada se queda esperando el timeout.
    Preguntarlo una vez por carpeta al recorrer un disco entero son
    cientos de miles de llamadas.

    Y preguntarlo hace falta igual: es cierto que cada disco tiene su
    letra y que os.walk("C:\\") no se mete en D: solo, pero Windows deja
    montar un volumen DENTRO de una carpeta NTFS vacia (C:\\Datos), y ahi
    el recorrido cruza igual. Peor todavia si el destino del respaldo
    resulta alcanzable por dos caminos: la proteccion de no copiarse a
    si mismo compara texto de rutas, no volumenes, y el programa
    terminaria copiando el respaldo adentro del respaldo.
    """
    p = os.path.join(carpeta, subcarpeta)
    try:
        if os.name == "nt":
            atributos = os.stat(p, follow_symlinks=False).st_file_attributes
            if not atributos & FILE_ATTRIBUTE_REPARSE_POINT:
                return False
        return os.path.ismount(p)
    except (OSError, ValueError, AttributeError):
        return False


# Nombres reales de las carpetas importantes en distintos idiomas.
# Windows muestra "Escritorio" pero por dentro la carpeta suele
# llamarse "Desktop"; en equipos viejos o de otros idiomas puede
# estar de las dos formas. Por eso se buscan todas las variantes.
CARPETAS_CLAVE = [
    ("Escritorio",   ["desktop", "escritorio", "area de trabalho", "bureau",
                      "scrivania", "schreibtisch"]),
    ("Documentos",   ["documents", "documentos", "mis documentos",
                      "my documents", "documenti", "dokumente"]),
    ("Descargas",    ["downloads", "descargas", "transferencias",
                      "telechargements", "download"]),
    ("Imagenes",     ["pictures", "imagenes", "mis imagenes", "my pictures",
                      "fotos", "immagini", "bilder", "images"]),
    ("Videos",       ["videos", "movies", "mis videos", "my videos",
                      "peliculas", "filme"]),
    ("Musica",       ["music", "musica", "mi musica", "my music", "musique"]),
    ("OneDrive",     ["onedrive"]),
    ("Dropbox",      ["dropbox"]),
    ("Google Drive", ["google drive", "googledrive", "my drive"]),
    ("Escaneos",     ["scans", "escaneos", "escaneados", "fax"]),
]

_PERFILES_IGNORADOS = {"public", "publico", "default", "default user",
                       "all users", "todos los usuarios", "shared",
                       "guest", "invitado", "defaultuser0"}


def _sin_acentos(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", texto)
                   if not unicodedata.combining(c)).lower().strip()


def carpetas_personales() -> List[Tuple[str, str, str]]:
    """
    Devuelve [(ruta, etiqueta, usuario), ...] con las carpetas donde
    la gente guarda sus cosas, de todos los usuarios de la maquina.
    Reconoce los nombres en varios idiomas.
    """
    bases = []
    if os.name == "nt":
        for letra in "CDEFGH":
            u = letra + ":\\Users"
            if os.path.isdir(u):
                bases.append(u)
            u2 = letra + ":\\Documents and Settings"   # Windows XP
            if os.path.isdir(u2):
                bases.append(u2)
    else:
        for u in ("/Users", "/home"):
            if os.path.isdir(u):
                bases.append(u)

    resultado = []
    vistas = set()
    for base in bases:
        try:
            usuarios = sorted(os.listdir(base))
        except OSError:
            continue
        for usuario in usuarios:
            if _sin_acentos(usuario) in _PERFILES_IGNORADOS:
                continue
            perfil = os.path.join(base, usuario)
            if not os.path.isdir(perfil):
                continue
            try:
                hijos = os.listdir(perfil)
            except OSError:
                continue
            for hijo in hijos:
                ruta = os.path.join(perfil, hijo)
                if not os.path.isdir(ruta) or ruta.lower() in vistas:
                    continue
                normal = _sin_acentos(hijo)
                for etiqueta, variantes in CARPETAS_CLAVE:
                    if normal in variantes:
                        vistas.add(ruta.lower())
                        resultado.append((ruta, etiqueta, usuario))
                        break
    return resultado


def carpeta_conocida(perfil: str, etiqueta_buscada: str) -> Optional[str]:
    """Busca una carpeta concreta (Escritorio, Descargas...) sin
    importar el idioma en que este el sistema."""
    variantes = dict(CARPETAS_CLAVE).get(etiqueta_buscada, [])
    try:
        for hijo in os.listdir(perfil):
            if _sin_acentos(hijo) in variantes:
                ruta = os.path.join(perfil, hijo)
                if os.path.isdir(ruta):
                    return ruta
    except OSError:
        pass
    # A veces esta dentro de OneDrive
    for od in ("OneDrive", "OneDrive - Personal"):
        sub = os.path.join(perfil, od)
        if os.path.isdir(sub):
            try:
                for hijo in os.listdir(sub):
                    if _sin_acentos(hijo) in variantes:
                        ruta = os.path.join(sub, hijo)
                        if os.path.isdir(ruta):
                            return ruta
            except OSError:
                pass
    return None


# ------------------------------------------------------------------
#  Indice (base de datos)
# ------------------------------------------------------------------

_COLUMNAS_ARCHIVOS = [
    ("ruta", "TEXT UNIQUE"),
    ("carpeta", "TEXT"),
    ("categoria", "TEXT"),
    ("tamano", "INTEGER"),
    ("modificado", "REAL"),
    ("estado", "TEXT DEFAULT 'pendiente'"),
    ("destino", "TEXT"),
    ("error", "TEXT"),
    ("huella", "TEXT"),
]


def abrir_indice(carpeta_destino: str) -> sqlite3.Connection:
    """Abre (o crea) la base del respaldo y la deja al dia.

    Lanza DestinoNoEscribible si la carpeta no acepta escritura, en vez
    del error crudo de sqlite3 que nadie entiende.
    """
    try:
        os.makedirs(ruta_larga(carpeta_destino), exist_ok=True)
        con = sqlite3.connect(os.path.join(carpeta_destino, NOMBRE_INDICE))
        con.execute("PRAGMA journal_mode=WAL")
        con.execute("PRAGMA synchronous=NORMAL")
        _crear_tablas(con)
        _migrar(con)
        con.commit()
        return con
    except (sqlite3.OperationalError, sqlite3.DatabaseError, OSError) as e:
        raise DestinoNoEscribible(
            "No se puede escribir en:\n    %s\n\n  Motivo: %s"
            % (carpeta_destino, e))


def _crear_tablas(con: sqlite3.Connection) -> None:
    con.execute("""
        CREATE TABLE IF NOT EXISTS archivos (
            id         INTEGER PRIMARY KEY,
            ruta       TEXT UNIQUE,
            carpeta    TEXT,
            categoria  TEXT,
            tamano     INTEGER,
            modificado REAL,
            estado     TEXT DEFAULT 'pendiente',
            destino    TEXT,
            error      TEXT,
            huella     TEXT
        )""")
    con.execute("""
        CREATE TABLE IF NOT EXISTS info (
            clave TEXT PRIMARY KEY,
            valor TEXT
        )""")
    con.execute("""
        CREATE TABLE IF NOT EXISTS omisiones (
            id     INTEGER PRIMARY KEY,
            ruta   TEXT,
            motivo TEXT
        )""")
    # Copias que aparecieron daniadas y se volvieron a copiar al lado.
    # No se borra ninguna de las dos: se anota cual era la sospechosa.
    con.execute("""
        CREATE TABLE IF NOT EXISTS daniados (
            id     INTEGER PRIMARY KEY,
            copia  TEXT,
            origen TEXT
        )""")


def _migrar(con: sqlite3.Connection) -> None:
    """Pone al dia las bases creadas por versiones anteriores.

    IMPORTANTE: las columnas que falten se agregan ANTES de crear los
    indices. Al reves (como estaba antes) la opcion "continuar copia
    anterior" reventaba con 'no such column: carpeta'.
    """
    existentes = {fila[1] for fila in
                  con.execute("PRAGMA table_info(archivos)").fetchall()}
    for nombre, tipo in _COLUMNAS_ARCHIVOS:
        if nombre not in existentes:
            # UNIQUE no se puede agregar con ALTER TABLE; se cae solo
            # en bases nuevas, donde la columna ya viene creada.
            tipo_simple = tipo.replace(" UNIQUE", "")
            try:
                con.execute("ALTER TABLE archivos ADD COLUMN %s %s"
                            % (nombre, tipo_simple))
            except sqlite3.OperationalError:
                pass

    con.execute("CREATE INDEX IF NOT EXISTS ix_estado ON archivos(estado)")
    con.execute("CREATE INDEX IF NOT EXISTS ix_carpeta ON archivos(carpeta)")
    con.execute("INSERT OR REPLACE INTO info VALUES ('version_esquema', ?)",
                (str(VERSION_ESQUEMA),))


def guardar_info(con: sqlite3.Connection, clave: str, valor) -> None:
    con.execute("INSERT OR REPLACE INTO info VALUES (?,?)", (clave, str(valor)))
    con.commit()


def leer_info(con: sqlite3.Connection, clave: str, defecto=None):
    f = con.execute("SELECT valor FROM info WHERE clave=?", (clave,)).fetchone()
    return f[0] if f else defecto


def copias_anteriores(carpeta_base: str) -> List[str]:
    """Busca copias sin terminar dentro de una carpeta."""
    salida = []
    try:
        for d in sorted(os.listdir(carpeta_base), reverse=True):
            p = os.path.join(carpeta_base, d)
            if os.path.isdir(p) and os.path.exists(os.path.join(p, NOMBRE_INDICE)):
                salida.append(p)
    except OSError:
        pass
    return salida


def _uri_de_archivo(ruta: str) -> str:
    """La ruta como URI file:, incluidas las carpetas de red de Windows.

    Path.as_uri() traduce  \\\\NAS\\respaldos\\x.db  a
    "file://NAS/respaldos/x.db", y ese "NAS" queda en el lugar de la
    autoridad de la URI. sqlite solo acepta autoridad vacia o
    "localhost": con cualquier otra corta con "invalid uri authority" y
    no abre nada. El resultado era que TODA copia guardada en una
    carpeta de red aparecia como "no se pudo leer el estado".

    La forma correcta es autoridad vacia y la ruta empezando por dos
    barras: file:////NAS/respaldos/x.db
    """
    return _sin_autoridad(pathlib.Path(os.path.abspath(ruta)).as_uri())


def _sin_autoridad(uri: str) -> str:
    """Pasa la maquina de la autoridad de la URI a la ruta.

    Va aparte para poder probarlo desde Mac y desde Linux, donde no hay
    forma de construir una ruta \\\\NAS\\... de verdad.
    """
    if uri.startswith("file://") and not uri.startswith("file:///"):
        return "file:////" + uri[len("file://"):]
    return uri


def abrir_indice_lectura(carpeta_destino: str) -> Optional[sqlite3.Connection]:
    """Abre el indice SIN tocarlo. Devuelve None si no se puede.

    abrir_indice() no solo abre: crea la carpeta, activa el modo WAL,
    agrega columnas que falten y escribe la version del esquema. Eso
    esta bien cuando se va a copiar, pero convertia el simple hecho de
    MIRAR la lista de respaldos en una escritura sobre todos ellos, y
    hacia fallar el listado cuando el pendrive estaba protegido contra
    escritura o el respaldo vivia en un CD o en una carpeta de red de
    solo lectura. Leer no deberia escribir.
    """
    ruta = os.path.join(carpeta_destino, NOMBRE_INDICE)
    if not os.path.exists(ruta):
        return None

    # OJO: el modo "ro" a secas NO alcanza. La base esta en modo WAL, y
    # para leer una base WAL sqlite necesita crear los archivos -shm y
    # -wal al lado, asi que "solo lectura" igual escribia en el disco.
    # Con immutable=1 se le promete que el archivo no va a cambiar y
    # sqlite lee directo, sin tocar nada.
    #
    # Esa promesa solo es cierta si no quedo un -wal de una corrida que
    # se corto por la mitad: ahi hay datos que solo estan en el WAL y
    # leer sin el daria numeros viejos. En ese caso se abre normal.
    hay_wal = os.path.exists(ruta + "-wal")
    try:
        base = _uri_de_archivo(ruta)
        uri = base + ("?mode=ro" if hay_wal else "?mode=ro&immutable=1")
        con = sqlite3.connect(uri, uri=True)
    except (sqlite3.Error, ValueError, OSError):
        return None
    try:
        con.execute("SELECT 1 FROM archivos LIMIT 1")
        return con
    except sqlite3.Error:
        # En Windows un descriptor abierto sobre la base impide
        # expulsar el pendrive: se cierra si o si.
        con.close()
        return None


def estado_copia(carpeta_destino: str) -> Tuple[Dict[str, int], int, bool]:
    """(conteo_por_estado, bytes_pendientes, se_pudo_leer). Solo lectura.

    El tercer valor NO es un detalle. Antes, cuando el indice no se
    podia leer, esto devolvia todo en cero, y la pantalla le mostraba
    a la persona "copiados: 0" sobre un respaldo con miles de archivos
    adentro. Un programa de respaldo que informa cero cuando en
    realidad no sabe es el mismo pecado que este proyecto se propuso
    evitar en todas las demas pantallas.
    """
    d = {"pendiente": 0, "copiado": 0, "error": 0, "omitido": 0}
    bytes_pend = 0
    con = abrir_indice_lectura(carpeta_destino)
    if con is None:
        return d, bytes_pend, False
    try:
        for estado, n, b in con.execute(
                "SELECT estado, COUNT(*), SUM(tamano) FROM archivos "
                "GROUP BY estado"):
            d[estado] = n
            if estado == "pendiente":
                bytes_pend = b or 0
        return d, bytes_pend, True
    except sqlite3.Error:
        return d, bytes_pend, False
    finally:
        con.close()


def omitir_categorias(carpeta_destino: str,
                      categorias_a_copiar: Sequence[str]) -> int:
    """Deja pendientes solo las categorias elegidas. Devuelve cuantos
    archivos quedaron omitidos.

    Toca UNICAMENTE los pendientes. Es importante: sin ese filtro, al
    reanudar una copia esto marcaba como omitidos archivos que ya
    estaban copiados, y despues desaparecian del reporte y de la
    verificacion como si nunca hubieran existido.
    """
    cats = tuple(categorias_a_copiar)
    if not cats:
        return 0
    con = abrir_indice(carpeta_destino)
    n = con.execute(
        "UPDATE archivos SET estado='omitido' "
        "WHERE estado='pendiente' AND categoria NOT IN (%s)"
        % ",".join("?" * len(cats)), cats).rowcount
    con.commit()
    con.close()
    return n


def clonar_indice(destino_viejo: str, destino_nuevo: str) -> None:
    """Copia el indice de un destino a otro.

    Sirve para cambiar de lugar de guardado sin volver a revisar el
    disco entero, que es lo caro: el escaneo de una computadora llena
    puede tardar una hora, y lo que cambia es solo donde se escribe.

    Usa la API de backup de sqlite y no una copia de archivo, porque el
    modo WAL deja parte de los datos en archivos aparte y copiar solo
    el .db daria una base incompleta.
    """
    if os.path.exists(os.path.join(destino_nuevo, NOMBRE_INDICE)) \
            and not indice_vacio(destino_nuevo):
        raise DestinoNoEscribible(
            "ahi ya hay una copia con archivos y no se puede pisar")
    viejo = abrir_indice(destino_viejo)
    nuevo = abrir_indice(destino_nuevo)
    try:
        viejo.backup(nuevo)
        # Los archivos que se hubieran alcanzado a copiar viven en el
        # destino anterior: vuelven a la cola para escribirse en el
        # nuevo. Los originales no se tocan, como siempre.
        nuevo.execute("UPDATE archivos SET estado='pendiente', destino=NULL, "
                      "huella=NULL WHERE estado='copiado'")
        nuevo.commit()
    finally:
        viejo.close()
        nuevo.close()


def indice_vacio(carpeta_destino: str) -> bool:
    """True si en esa carpeta no se llego a copiar ni un archivo."""
    con = abrir_indice(carpeta_destino)
    n = con.execute("SELECT COUNT(*) FROM archivos "
                    "WHERE estado='copiado'").fetchone()[0]
    con.close()
    return n == 0


def totales_pendientes(carpeta_destino: str) -> Tuple[int, int]:
    """Cuantos archivos y cuantos bytes quedan por copiar."""
    con = abrir_indice(carpeta_destino)
    n, b = con.execute(
        "SELECT COUNT(*), SUM(tamano) FROM archivos "
        "WHERE estado='pendiente'").fetchone()
    con.close()
    return n, (b or 0)


def devolver_omitidos(carpeta_destino: str) -> int:
    """Devuelve a la cola lo que se habia excluido a mano.

    Hace falta para poder cambiar de opinion sobre que tipos copiar:
    sin esto, elegir dos veces iba restando hasta dejar cero archivos.
    """
    con = abrir_indice(carpeta_destino)
    n = con.execute("UPDATE archivos SET estado='pendiente' "
                    "WHERE estado='omitido'").rowcount
    con.commit()
    con.close()
    return n


def descartar_destino_vacio(carpeta_destino: str) -> bool:
    """Saca la carpeta de respaldo que quedo sin usar al mudarse.

    Solo borra el indice que creo este mismo programa, y despues usa
    os.rmdir, que por definicion falla si adentro quedo cualquier otra
    cosa. Es decir: es imposible que se lleve por delante un archivo
    del usuario, aunque se la llame con la carpeta equivocada.
    """
    try:
        if not indice_vacio(carpeta_destino):
            return False
        for nombre in os.listdir(carpeta_destino):
            if not nombre.startswith(NOMBRE_INDICE):
                return False
        for nombre in os.listdir(carpeta_destino):
            os.remove(os.path.join(carpeta_destino, nombre))
        os.rmdir(carpeta_destino)
        padre = os.path.dirname(carpeta_destino)
        if os.path.isdir(padre) and not os.listdir(padre):
            os.rmdir(padre)
        return True
    except OSError:
        return False


def reintentar_errores(carpeta_destino: str) -> int:
    """Devuelve a la cola los archivos que habian fallado."""
    con = abrir_indice(carpeta_destino)
    n = con.execute("UPDATE archivos SET estado='pendiente', error=NULL "
                    "WHERE estado='error'").rowcount
    con.commit()
    con.close()
    return n


# ------------------------------------------------------------------
#  FASE 1 - Escanear (SOLO LEE, no toca nada)
# ------------------------------------------------------------------

def escanear(origenes: Sequence[str],
             carpeta_destino: str,
             progreso: Optional[Callable] = None,
             excluir: Sequence[str] = ()) -> ResultadoEscaneo:
    """Recorre los origenes y anota en la base que hay para copiar.

    No copia ni modifica nada. Las carpetas que el sistema no deja leer
    quedan registradas en la tabla 'omisiones' para poder avisarle al
    usuario: antes se descartaban en silencio y la copia salia
    incompleta sin que nadie se enterara.
    """
    con = abrir_indice(carpeta_destino)

    # De donde salieron los archivos queda anotado: sin esto, "revisar
    # todo desde cero" no sabria que discos volver a recorrer.
    guardar_info(con, "origenes", json.dumps(list(origenes)))
    guardar_info(con, "excluir", json.dumps(list(excluir)))

    # Los avisos de carpetas ilegibles son de ESTA pasada. Si no se
    # limpian, al revisar de nuevo se acumularian los de la vez pasada
    # y seguirian apareciendo carpetas que ya se pudieron leer.
    con.execute("DELETE FROM omisiones")

    vistos = nuevos = 0
    total_bytes = 0
    salteados_tamano = 0
    actualizados = 0
    buffer: List[tuple] = []
    ilegibles: List[Tuple[str, str]] = []
    ilegibles_vistas = set()

    def anotar_ilegible(err: OSError) -> None:
        ruta = getattr(err, "filename", None) or "(desconocida)"
        if ruta in ilegibles_vistas:
            return
        ilegibles_vistas.add(ruta)
        motivo = err.strerror or err.__class__.__name__
        if err.errno in (errno.EACCES, errno.EPERM):
            motivo = "sin permiso para leerla"
        ilegibles.append((ruta, motivo))

    vetadas = [carpeta_destino] + list(excluir)

    for origen in origenes:
        if not os.path.exists(origen):
            continue
        for carpeta, subcarpetas, archivos in os.walk(origen,
                                                      onerror=anotar_ilegible):
            subcarpetas[:] = [
                d for d in subcarpetas
                if d.lower() not in EXCLUIR_CARPETAS
                and not d.startswith("$")
                # No cruzar a otro disco. En Mac y Linux la raiz "/"
                # contiene a /Volumes, /media y /mnt, asi que sin esto
                # el recorrido de "/" se metia en la propia USB y el
                # programa se copiaba a si mismo, respaldos anteriores
                # incluidos. Cada disco se recorre desde su raiz, que
                # es como corresponde. En Mac ademas evita contar dos
                # veces los archivos, que se ven por /Users y otra vez
                # por /System/Volumes/Data.
                and not _es_otro_disco(carpeta, d)
            ]
            # Nunca escanear la propia carpeta de destino ni la carpeta
            # del programa: si no, se copiaria a si mismo, en bucle.
            if any(es_subruta(carpeta, v) for v in vetadas):
                subcarpetas[:] = []
                continue

            for nombre in archivos:
                vistos += 1
                if progreso and vistos % 500 == 0:
                    progreso(vistos, nuevos, total_bytes, carpeta)

                ext = os.path.splitext(nombre)[1].lower()
                cat = MAPA_EXT.get(ext)
                if cat is None:
                    continue
                ruta = os.path.join(carpeta, nombre)
                try:
                    st = os.stat(ruta_larga(ruta))
                except OSError as e:
                    anotar_ilegible(e)
                    continue
                except ValueError:
                    continue
                if st.st_size < tam_minimo(cat):
                    salteados_tamano += 1
                    continue

                buffer.append((ruta, carpeta, cat, st.st_size, st.st_mtime))
                total_bytes += st.st_size
                nuevos += 1

                if len(buffer) >= 400:
                    actualizados += _volcar(con, buffer)
                    buffer = []

    if buffer:
        actualizados += _volcar(con, buffer)

    if ilegibles:
        con.executemany("INSERT INTO omisiones (ruta, motivo) VALUES (?,?)",
                        ilegibles)
    con.commit()
    if progreso:
        progreso(vistos, nuevos, total_bytes, "")

    resumen = con.execute(
        "SELECT categoria, COUNT(*), SUM(tamano) FROM archivos "
        "WHERE estado != 'omitido' "
        "GROUP BY categoria ORDER BY SUM(tamano) DESC").fetchall()
    totales = con.execute(
        "SELECT COUNT(*), SUM(tamano) FROM archivos "
        "WHERE estado != 'omitido'").fetchone()
    con.close()
    return ResultadoEscaneo(resumen, totales[0], (totales[1] or 0),
                            ilegibles, salteados_tamano, actualizados)


def _volcar(con: sqlite3.Connection, buffer: List[tuple]) -> int:
    """Anota lo encontrado. Devuelve cuantos archivos ya copiados
    cambiaron desde la vez pasada.

    Un archivo que se edito despues del respaldo tiene otro peso u otra
    fecha. Sin esto, el INSERT OR IGNORE lo daba por copiado para
    siempre y la copia se quedaba con la version vieja sin avisar. Al
    volver a la cola se copia de nuevo; como el nombre ya esta ocupado
    queda como nombre_2, asi que quedan guardadas las dos versiones.
    Fiel a la regla de la casa: nunca se descarta nada.
    """
    con.executemany(
        "INSERT OR IGNORE INTO archivos "
        "(ruta, carpeta, categoria, tamano, modificado) "
        "VALUES (?,?,?,?,?)", buffer)
    cambiados = con.executemany(
        "UPDATE archivos SET tamano=?, modificado=?, estado='pendiente', "
        "destino=NULL, huella=NULL, error=NULL "
        "WHERE ruta=? AND estado IN ('copiado', 'error') "
        "AND (tamano != ? OR modificado != ?)",
        [(t, m, r, t, m) for (r, _c, _cat, t, m) in buffer]).rowcount
    con.commit()
    return max(0, cambiados)


# ------------------------------------------------------------------
#  FASE 2 - Copiar (COPIA. Nunca mueve. Nunca borra del origen.)
# ------------------------------------------------------------------

def _subcarpeta_destino(directorio_origen: str) -> str:
    unidad, resto = os.path.splitdrive(directorio_origen)
    prefijo = ("Disco_" + unidad.replace(":", "").replace("\\", "")) if unidad else "raiz"
    resto = resto.replace("\\", "/").strip("/")
    partes = [p for p in resto.split("/") if p not in ("", ".", "..")]
    return os.path.join(prefijo, *partes) if partes else prefijo


def _mapa_albumes(con: sqlite3.Connection,
                  umbral: int = UMBRAL_ALBUM) -> Dict[Tuple[str, str], str]:
    """
    Busca las carpetas que tienen 'umbral' archivos o mas del mismo
    tipo. Esas son albumes (un viaje, un evento, un proyecto) y se
    copian enteras, con su nombre de carpeta, en vez de desarmarse.

    Devuelve {(carpeta_origen, categoria): nombre_de_carpeta_destino}
    """
    filas = con.execute(
        "SELECT carpeta, categoria, COUNT(*) FROM archivos "
        "WHERE carpeta IS NOT NULL AND estado != 'omitido' "
        "GROUP BY carpeta, categoria HAVING COUNT(*) >= ? "
        "ORDER BY carpeta", (umbral,)).fetchall()

    mapa = {}
    usados = {}          # (categoria, nombre) -> carpeta que se lo quedo
    for carpeta, categoria, _n in filas:
        nombre = os.path.basename(carpeta.rstrip("\\/")) or "Disco"
        nombre = _limpiar_nombre(nombre)
        clave = (categoria, nombre.lower())
        if clave in usados and usados[clave] != carpeta:
            # Dos carpetas distintas con el mismo nombre: le agregamos
            # el nombre de la carpeta padre para diferenciarlas.
            padre = os.path.basename(os.path.dirname(carpeta.rstrip("\\/")))
            nombre = _limpiar_nombre((padre + "_" + nombre) if padre else nombre)
            n, base = 2, nombre
            while (categoria, nombre.lower()) in usados:
                nombre = "%s_%d" % (base, n)
                n += 1
        usados[(categoria, nombre.lower())] = carpeta
        mapa[(carpeta, categoria)] = nombre
    return mapa


def _limpiar_nombre(nombre: str) -> str:
    for c in '<>:"/\\|?*':
        nombre = nombre.replace(c, "_")
    nombre = nombre.strip(". ")
    return nombre[:60] or "Carpeta"


def _nombre_libre(dir_dest: str, nombre_archivo: str,
                  contadores: Dict[tuple, int]) -> str:
    """
    Busca un nombre que no exista todavia. NUNCA pisa ni descarta:
    si ya hay un 'foto.jpg', el siguiente sera 'foto_2.jpg', despues
    'foto_3.jpg', y asi al infinito.

    'contadores' recuerda por donde iba cada nombre para no tener que
    revisar desde el 2 cada vez (importante con miles de repetidos).
    """
    destino = os.path.join(dir_dest, nombre_archivo)
    if not os.path.exists(ruta_larga(destino)):
        return destino

    base, ext = os.path.splitext(nombre_archivo)
    clave = (dir_dest, base.lower(), ext.lower())
    n = contadores.get(clave, 2)
    while True:
        candidato = os.path.join(dir_dest, "%s_%d%s" % (base, n, ext))
        if not os.path.exists(ruta_larga(candidato)):
            contadores[clave] = n + 1
            return candidato
        n += 1


def _limpiar_parciales(carpeta_destino: str) -> int:
    """
    Borra los restos de copias que quedaron a medias por un corte.
    Solo toca archivos terminados en .enproceso, que son creados por
    este mismo programa. Jamas toca nada del disco original.
    """
    borrados = 0
    # ruta_larga tambien en el recorrido, no solo en el remove: sin el
    # prefijo, en Windows el recorrido se corta en los 260 caracteres y
    # los restos de los subarboles hondos (los que deja plano=False, que
    # copia el arbol original entero) no se borraban nunca. El onerror
    # que se traga todo hacia que no se notara.
    for carpeta, _sub, archivos in os.walk(ruta_larga(carpeta_destino),
                                           onerror=lambda e: None):
        for n in archivos:
            if n.endswith(SUFIJO_PARCIAL):
                try:
                    os.remove(ruta_larga(os.path.join(carpeta, n)))
                    borrados += 1
                except OSError:
                    pass
    return borrados


TAM_BLOQUE = 1024 * 1024


def _nueva_huella():
    """blake2b es mas rapido que sha1 en Python y viene de fabrica."""
    return hashlib.blake2b(digest_size=16)


def _copiar_archivo(origen: str, destino: str) -> str:
    """Copia un archivo y devuelve su huella digital.

    La huella sale gratis: para copiar ya hay que leer todos los bytes
    del original, asi que calcularla sobre la marcha no agrega ni una
    lectura de disco. Guardada en la base, permite despues comprobar
    que la copia no se corrompio SIN tener que volver a leer el
    original: alcanza con leer la copia. Es la mitad del trabajo.
    """
    h = _nueva_huella()
    with open(ruta_larga(origen), "rb") as ent, \
            open(ruta_larga(destino), "wb") as sal:
        while True:
            bloque = ent.read(TAM_BLOQUE)
            if not bloque:
                break
            h.update(bloque)
            sal.write(bloque)
    # Conserva fecha de creacion, modificacion y permisos, igual que
    # hacia shutil.copy2.
    shutil.copystat(ruta_larga(origen), ruta_larga(destino))
    return h.hexdigest()


def _huella_de(ruta: str) -> str:
    """Huella de un archivo que ya existe."""
    h = _nueva_huella()
    with open(ruta_larga(ruta), "rb") as f:
        for bloque in iter(lambda: f.read(TAM_BLOQUE), b""):
            h.update(bloque)
    return h.hexdigest()


MUY_LARGO = "la ruta es demasiado larga"
DEMASIADO_GRANDE = ("el archivo es mas grande de lo que admite el formato "
                    "del disco destino (FAT32 no acepta mas de 4 GB)")

# Codigos de Windows. No tienen equivalente en errno: Windows los mete
# todos en ENOENT o EACCES, asi que sin esta tabla la persona ve "el
# archivo ya no esta (lo borraron o movieron)" cuando en realidad la
# ruta paso los 260 caracteres, o "sin permiso para leerlo" cuando en
# realidad el archivo esta abierto en Word. Justo en Windows, que es
# donde esos dos casos pasan todo el tiempo.
WINERROR = {
    32:  "el archivo esta abierto en otro programa: cerralo y reintenta",
    33:  "el archivo esta abierto en otro programa: cerralo y reintenta",
    111: MUY_LARGO,     # ERROR_BUFFER_OVERFLOW
    206: MUY_LARGO,     # ERROR_FILENAME_EXCED_RANGE
    223: DEMASIADO_GRANDE,   # ERROR_FILE_TOO_LARGE
}


def _mensaje_error(e: Exception) -> str:
    """Traduce los errores del sistema a algo que se entienda."""
    if isinstance(e, OSError):
        # Primero Windows: su errno es demasiado grueso y miente.
        propio = WINERROR.get(getattr(e, "winerror", None))
        if propio:
            return propio
        if e.errno == errno.ENOSPC:
            return "el disco de destino se lleno"
        if e.errno == errno.EFBIG:
            return DEMASIADO_GRANDE
        if e.errno in (errno.EACCES, errno.EPERM):
            return "sin permiso para leerlo"
        if e.errno == errno.ENOENT:
            return "el archivo ya no esta (lo borraron o movieron)"
        if e.errno == errno.ENAMETOOLONG:
            return MUY_LARGO
    return str(e)[:250]


def copiar(carpeta_destino: str,
           lote: int = 200,
           progreso: Optional[Callable] = None,
           detener: Optional[Callable[[], bool]] = None,
           plano: Optional[bool] = None) -> dict:
    """
    Copia los pendientes en tandas. Graba el avance despues de cada
    tanda, asi que se puede cortar y continuar sin perder nada.
    Usa _copiar_archivo(): LEE el original y ESCRIBE una copia nueva,
    sacando de paso la huella digital con los bytes que ya pasan.

    plano=True  -> todos los archivos juntos dentro de cada tipo
    plano=False -> conserva las carpetas originales

    Si el disco de destino se llena, corta de inmediato y devuelve
    sin_espacio=True. Antes seguia intentando y generaba un error por
    cada uno de los miles de archivos que faltaban.
    """
    con = abrir_indice(carpeta_destino)

    # La forma de acomodar se decide una vez y queda guardada,
    # asi al continuar una copia interrumpida no se mezclan estilos.
    guardado = leer_info(con, "plano")
    if guardado is None:
        plano = True if plano is None else plano
        guardar_info(con, "plano", "1" if plano else "0")
    else:
        plano = (guardado == "1")

    albumes = _mapa_albumes(con) if plano else {}

    # Limpia restos de un corte anterior antes de arrancar
    _limpiar_parciales(carpeta_destino)

    total = con.execute(
        "SELECT COUNT(*) FROM archivos WHERE estado='pendiente'").fetchone()[0]

    copiados = renombrados = fallidos = 0
    bytes_ok = 0
    contadores: Dict[tuple, int] = {}
    sin_espacio = False
    cancelado = False
    inicio = time.time()

    while not (sin_espacio or cancelado):
        if detener and detener():
            cancelado = True
            break
        filas = con.execute(
            "SELECT id, ruta, carpeta, categoria, tamano FROM archivos "
            "WHERE estado='pendiente' ORDER BY id LIMIT ?", (lote,)).fetchall()
        if not filas:
            break

        cambios = []
        errores = []
        for fid, ruta, carpeta_orig, categoria, tamano in filas:
            if detener and detener():
                cancelado = True
                break
            try:
                if plano:
                    album = albumes.get((carpeta_orig, categoria))
                    if album:
                        # Carpeta con muchos archivos: se copia entera
                        dir_dest = os.path.join(carpeta_destino, categoria, album)
                    else:
                        dir_dest = os.path.join(carpeta_destino, categoria)
                else:
                    dir_dest = os.path.join(
                        carpeta_destino, categoria,
                        _subcarpeta_destino(os.path.dirname(ruta)))
                os.makedirs(ruta_larga(dir_dest), exist_ok=True)
                nombre = os.path.basename(ruta)

                # NUNCA se pisa ni se descarta un archivo: si el nombre
                # ya existe, este se guarda como nombre_2, nombre_3, etc.
                archivo_dest = _nombre_libre(dir_dest, nombre, contadores)
                if os.path.basename(archivo_dest) != nombre:
                    renombrados += 1

                # Se copia con nombre provisorio y recien al terminar se
                # renombra. Si se corta la luz a mitad de un archivo, no
                # queda un archivo roto haciendose pasar por bueno.
                provisorio = archivo_dest + SUFIJO_PARCIAL
                try:
                    huella = _copiar_archivo(ruta, provisorio)
                    os.replace(ruta_larga(provisorio), ruta_larga(archivo_dest))
                except BaseException:
                    # BaseException y no Exception: si no, un Ctrl+C a
                    # mitad de un archivo dejaba el pedazo tirado.
                    # El pedazo a medias se borra ya mismo: si el disco
                    # se lleno, cada byte que liberemos ayuda.
                    try:
                        os.remove(ruta_larga(provisorio))
                    except OSError:
                        pass
                    raise

                cambios.append(("copiado", archivo_dest, huella, fid))
                copiados += 1
                bytes_ok += tamano
            except KeyboardInterrupt:
                # Ctrl+C. Se sale del bucle SIN perder la tanda: los
                # cambios se graban unas lineas mas abajo.
                #
                # Antes esto no se atrapaba (KeyboardInterrupt no es
                # Exception, es BaseException), asi que la excepcion
                # salia de copiar() antes del commit: los archivos ya
                # estaban escritos en el disco pero quedaban anotados
                # como pendientes, y al continuar se copiaban de nuevo
                # con nombre _2. La pantalla prometia justo lo
                # contrario: "el avance se guarda".
                cancelado = True
                break
            except Exception as e:
                cambios.append(("error", None, None, fid))
                errores.append((_mensaje_error(e), fid))
                fallidos += 1
                if isinstance(e, OSError) and e.errno == errno.ENOSPC:
                    sin_espacio = True

            if progreso:
                progreso(copiados + fallidos, total,
                         bytes_ok, os.path.basename(ruta))
            if sin_espacio:
                break

        if cambios:
            con.executemany(
                "UPDATE archivos SET estado=?, destino=?, huella=? "
                "WHERE id=?", cambios)
        if errores:
            con.executemany("UPDATE archivos SET error=? WHERE id=?", errores)
        con.commit()

    con.close()
    return {
        "copiados": copiados,
        "renombrados": renombrados,
        "errores": fallidos,
        "bytes": bytes_ok,
        "segundos": time.time() - inicio,
        "sin_espacio": sin_espacio,
        "cancelado": cancelado,
    }


# ------------------------------------------------------------------
#  FASE 3 - Verificar
# ------------------------------------------------------------------

class SinOrigenesGuardados(Exception):
    """La copia no anoto de que discos salio. Pasa con las copias
    hechas por versiones anteriores del programa."""


class ResultadoRevision(object):
    """Informe completo de una revision de la copia."""

    __slots__ = ("por_categoria", "ok", "faltan", "distintos", "problemas",
                 "bytes_faltantes", "profundo", "sin_huella",
                 "omitidos", "ilegibles", "perdidos", "con_error")

    def __init__(self, por_categoria, ok, faltan, distintos, problemas,
                 bytes_faltantes, profundo, sin_huella,
                 omitidos=0, ilegibles=(), perdidos=0, con_error=0):
        self.por_categoria = por_categoria   # [(cat, en_disco, en_copia)]
        self.ok = ok
        self.faltan = faltan
        self.distintos = distintos
        self.problemas = problemas           # [(tipo, ruta_origen, id)]
        self.bytes_faltantes = bytes_faltantes
        self.profundo = profundo
        self.sin_huella = sin_huella
        # Cosas que NO son un fallo, pero que impiden afirmar que la
        # copia tenga todo lo que hay en la computadora.
        self.omitidos = omitidos             # el usuario los excluyo
        self.ilegibles = list(ilegibles)     # el sistema no los dejo leer
        # Originales que el usuario borro de la computadora despues de
        # hacer el respaldo. No son un fallo de la copia.
        self.perdidos = perdidos
        # Archivos que YA se intentaron copiar y fallaron con un motivo
        # concreto (casi siempre permisos). Reintentarlos sin cambiar
        # nada vuelve a fallar: van aparte para no ofrecerlos como si
        # alcanzara con apretar el boton otra vez.
        self.con_error = con_error

    @property
    def total_disco(self) -> int:
        return sum(n for _c, n, _b in self.por_categoria)

    @property
    def total_copia(self) -> int:
        return sum(b for _c, _n, b in self.por_categoria)

    @property
    def sin_fallas(self) -> bool:
        """Todo lo que se intento copiar esta bien copiado."""
        return self.faltan == 0 and self.distintos == 0

    @property
    def completa(self) -> bool:
        """Se puede afirmar que en la copia esta TODO lo que hay en la
        computadora.

        Es mas exigente que sin_fallas a proposito. Si el usuario
        excluyo categorias, si hubo carpetas que el sistema no dejo
        leer, o si el indice esta vacio, no hay ninguna falla que
        mostrar... y sin embargo faltan archivos. Decirle a alguien
        "no falta nada" cuando no lo sabemos es la peor mentira que
        puede decir un programa de respaldo.
        """
        return (self.sin_fallas
                and self.omitidos == 0
                and not self.ilegibles
                and self.total_disco > 0)

    @property
    def motivo_incompleta(self) -> Optional[str]:
        """Por que no se puede afirmar que este todo. None si esta todo."""
        if self.total_disco == 0:
            return "esta copia no tiene ningun archivo anotado"
        if not self.sin_fallas:
            return ("faltan %d archivos"
                    % (self.faltan + self.distintos))
        if self.ilegibles:
            return ("hubo %d carpeta(s) que el sistema no dejo leer"
                    % len(self.ilegibles))
        if self.omitidos:
            return ("vos elegiste no copiar %d archivos" % self.omitidos)
        return None


def revisar(carpeta_destino: str,
            profundo: bool = False,
            progreso: Optional[Callable] = None) -> ResultadoRevision:
    """Comprueba archivo por archivo que la copia este completa.

    profundo=False  ->  compara nombre y peso. Tarda segundos y agarra
                        lo que falta y lo que quedo cortado por la mitad.

    profundo=True   ->  compara la huella digital. Detecta corrupcion de
                        verdad. Como la huella se calculo mientras se
                        copiaba, alcanza con leer la copia: NO hay que
                        volver a leer el disco original. Es la mitad del
                        trabajo que hacia la version anterior.
    """
    con = abrir_indice(carpeta_destino)
    # Se recorre el cursor en vez de traer todo con fetchall(): con
    # medio millon de archivos eso eran mas de 100 MB de golpe, y estas
    # computadoras suelen tener 2 GB en total.
    total = con.execute(
        "SELECT COUNT(*) FROM archivos WHERE estado != 'omitido'").fetchone()[0]
    filas = con.execute(
        "SELECT id, ruta, destino, tamano, categoria, estado, huella, error "
        "FROM archivos WHERE estado != 'omitido' ORDER BY id")
    omitidos = con.execute(
        "SELECT COUNT(*) FROM archivos WHERE estado='omitido'").fetchone()[0]
    ilegibles = con.execute(
        "SELECT ruta, motivo FROM omisiones ORDER BY id").fetchall()

    en_disco: Dict[str, int] = {}
    en_copia: Dict[str, int] = {}
    # La lista se acota: con medio millon de archivos faltantes (un
    # disco de destino desconectado, por ejemplo) eran otra vez ~100 MB
    # en una maquina de 2 GB. Para mostrar y para reintentar alcanza
    # con estos; el conteo de arriba sigue siendo el real.
    TOPE_PROBLEMAS = 5000
    problemas: List[Tuple[str, str, int]] = []
    ok = faltan = distintos = sin_huella = perdidos = con_error = 0
    bytes_faltantes = 0

    for i, (fid, origen, destino, tamano, cat, estado, huella, err) in \
            enumerate(filas, 1):
        # Sin el modulo, con 200.000 archivos esto son 200.000
        # escrituras a pantalla y el dibujo tarda mas que la revision.
        if progreso and (i % 50 == 0 or i == total):
            progreso(i, total)
        if estado != "copiado" and not os.path.exists(ruta_larga(origen)):
            perdidos += 1
            continue
        en_disco[cat] = en_disco.get(cat, 0) + 1

        if estado != "copiado" or not destino \
                or not os.path.exists(ruta_larga(destino)):
            # Si el ORIGINAL ya no esta en la computadora, no hay nada
            # que copiar ni nada roto: el usuario lo borro despues del
            # respaldo. Contarlo como faltante dejaba la pantalla
            # diciendo "faltan 9 archivos" para siempre, sin ninguna
            # opcion capaz de arreglarlo.
            if not os.path.exists(ruta_larga(origen)):
                perdidos += 1
                continue
            faltan += 1
            bytes_faltantes += tamano or 0
            # Los que YA se intentaron y fallaron con un motivo van
            # marcados aparte: reintentarlos sin cambiar nada vuelve a
            # fallar, y ofrecerlo como "la opcion recomendada" es una
            # trampa. La pantalla muestra el motivo.
            if len(problemas) < TOPE_PROBLEMAS:
                if estado == "error":
                    problemas.append(("ERROR: " + (err or "?"), origen, fid))
                else:
                    problemas.append(("FALTA", origen, fid))
            if estado == "error":
                con_error += 1
            continue

        try:
            if profundo:
                if huella:
                    igual = _huella_de(destino) == huella
                else:
                    # Copia vieja, sin huella guardada: no queda otra
                    # que leer tambien el original.
                    sin_huella += 1
                    igual = _huella_de(destino) == _huella_de(origen)
            else:
                igual = os.path.getsize(ruta_larga(destino)) == tamano
        except Exception:
            igual = False

        if igual:
            ok += 1
            en_copia[cat] = en_copia.get(cat, 0) + 1
        else:
            distintos += 1
            bytes_faltantes += tamano or 0
            if len(problemas) < TOPE_PROBLEMAS:
                problemas.append(("DIFERENTE", origen, fid))

    con.close()
    por_categoria = sorted((c, n, en_copia.get(c, 0))
                           for c, n in en_disco.items())
    return ResultadoRevision(por_categoria, ok, faltan, distintos, problemas,
                             bytes_faltantes, profundo, sin_huella,
                             omitidos, ilegibles, perdidos, con_error)


def recuperar_faltantes(carpeta_destino: str,
                        problemas: Sequence[Tuple[str, str, int]]) -> int:
    """Devuelve a la cola los archivos que faltan o quedaron distintos,
    para que la proxima copia los haga de nuevo.

    Al archivo daniado NO se le toca ni un pelo: se queda donde esta,
    con su nombre, y la copia nueva se guarda al lado como nombre_2.
    Quedan los dos.

    Es a proposito, y es la misma regla que rige todo el programa:
    preferimos que sobre una copia repetida a que falte algo. Si el
    original despues se pierde o se borra, hasta un archivo a medias
    puede servir para recuperar parte del contenido. Cual de los dos
    esta sano queda anotado en el REPORTE.
    """
    ids = [(p[2],) for p in problemas]
    if not ids:
        return 0

    con = abrir_indice(carpeta_destino)

    # Antes de soltar el destino, anotamos que copia quedo bajo
    # sospecha: es el unico momento en que todavia sabemos cual era.
    sospechosas = []
    for tipo, origen, fid in problemas:
        if tipo != "DIFERENTE":
            continue
        fila = con.execute("SELECT destino FROM archivos WHERE id=?",
                           (fid,)).fetchone()
        if fila and fila[0]:
            sospechosas.append((fila[0], origen))
    if sospechosas:
        con.executemany(
            "INSERT INTO daniados (copia, origen) VALUES (?,?)", sospechosas)

    con.executemany(
        "UPDATE archivos SET estado='pendiente', destino=NULL, "
        "huella=NULL, error=NULL WHERE id=?", ids)
    con.commit()
    con.close()
    return len(ids)


def origenes_guardados(carpeta_destino: str) -> List[str]:
    """De que discos o carpetas salio esta copia."""
    con = abrir_indice(carpeta_destino)
    crudo = leer_info(con, "origenes")
    con.close()
    if not crudo:
        return []
    try:
        return list(json.loads(crudo))
    except ValueError:
        return []


def revisar_desde_cero(carpeta_destino: str,
                       profundo: bool = False,
                       progreso_escaneo: Optional[Callable] = None,
                       progreso_revision: Optional[Callable] = None) -> dict:
    """Vuelve a recorrer el disco entero y lo compara con la copia.

    Es la pasada de control final. Encuentra tres cosas que la revision
    normal no puede ver:

      1. Archivos que la primera vez no se pudieron leer (por permisos)
         y que ahora si, por ejemplo al abrir el programa como
         administrador o despues de darle Acceso total al disco en Mac.
      2. Archivos que aparecieron en el disco despues de la copia.
      3. Copias que se borraron.

    Con profundo=True agrega el cuarto caso: copias que siguen ahi y
    pesan lo mismo, pero cuyo contenido se dano. Tarda mucho mas,
    porque hay que leer todos los archivos de la copia.

    No vuelve a copiar nada que ya este bien: solo deja en la cola lo
    que falta.
    """
    origenes = origenes_guardados(carpeta_destino)
    if not origenes:
        raise SinOrigenesGuardados(
            "esta copia no anoto de que discos salio")

    con = abrir_indice(carpeta_destino)
    antes = con.execute("SELECT COUNT(*) FROM archivos").fetchone()[0]
    crudo = leer_info(con, "excluir")
    con.close()
    try:
        excluir = list(json.loads(crudo)) if crudo else []
    except ValueError:
        excluir = []

    escaneo = escanear(origenes, carpeta_destino,
                       progreso=progreso_escaneo, excluir=excluir)

    con = abrir_indice(carpeta_destino)
    despues = con.execute("SELECT COUNT(*) FROM archivos").fetchone()[0]
    con.close()

    revision = revisar(carpeta_destino, profundo=profundo,
                       progreso=progreso_revision)
    devueltos = recuperar_faltantes(carpeta_destino, revision.problemas)

    # Los aparecidos y los cambiados ya vienen contados adentro de
    # "devueltos", porque revisar() los ve como pendientes y los marca
    # FALTA. Si no se restan, la pantalla muestra dos o tres problemas
    # donde hay uno solo, y los numeros de un programa de respaldo
    # tienen que ser exactos.
    aparecieron = despues - antes
    faltaban = max(0, devueltos - aparecieron - escaneo.actualizados)

    con = abrir_indice(carpeta_destino)
    pendientes, bytes_pend = con.execute(
        "SELECT COUNT(*), SUM(tamano) FROM archivos "
        "WHERE estado='pendiente'").fetchone()
    con.close()

    return {
        "ya_bien": revision.ok,
        "aparecieron": aparecieron,
        "cambiaron": escaneo.actualizados,
        "faltaban": faltaban,
        "para_copiar": pendientes,
        "bytes": bytes_pend or 0,
        "escaneo": escaneo,
        "revision": revision,
    }


# ------------------------------------------------------------------
#  Reporte final
# ------------------------------------------------------------------

def escribir_reporte(carpeta_destino: str,
                     resultado: dict,
                     verificacion=None,
                     escaneo: Optional[ResultadoEscaneo] = None) -> str:
    """Deja un REPORTE.txt con todo lo que paso, incluidos los avisos."""
    ruta = os.path.join(carpeta_destino, "REPORTE.txt")
    con = abrir_indice(carpeta_destino)
    por_cat = con.execute(
        "SELECT categoria, COUNT(*), SUM(tamano) FROM archivos "
        "WHERE estado = 'copiado' GROUP BY categoria").fetchall()
    errores = con.execute(
        "SELECT ruta, error FROM archivos WHERE estado='error' LIMIT 200").fetchall()
    total_errores = con.execute(
        "SELECT COUNT(*) FROM archivos WHERE estado='error'").fetchone()[0]
    omitidos = con.execute(
        "SELECT COUNT(*) FROM archivos WHERE estado='omitido'").fetchone()[0]
    ilegibles = con.execute(
        "SELECT ruta, motivo FROM omisiones ORDER BY id").fetchall()
    daniados = con.execute(
        "SELECT copia, origen FROM daniados ORDER BY id").fetchall()
    copiados_total, bytes_total = con.execute(
        "SELECT COUNT(*), SUM(tamano) FROM archivos "
        "WHERE estado='copiado'").fetchone()
    con.close()

    with open(ruta_larga(ruta), "w", encoding="utf-8") as f:
        f.write("REPORTE DE COPIA - SEGURIDAD DOCUMENTOS\n")
        f.write("=" * 55 + "\n")
        f.write("Fecha: %s\n" % datetime.now().strftime("%d/%m/%Y %H:%M"))
        f.write("Version del programa: %s\n" % VERSION)
        f.write("Carpeta de la copia: %s\n\n" % os.path.abspath(carpeta_destino))

        f.write("CONTENIDO COPIADO\n" + "-" * 55 + "\n")
        for cat, n, b in por_cat:
            f.write("  %-20s %7d archivos   %10s\n" % (cat, n, humano(b)))

        f.write("\nTOTAL ACUMULADO EN ESTA COPIA\n" + "-" * 55 + "\n")
        f.write("  Archivos copiados : %d\n" % copiados_total)
        f.write("  Peso total        : %s\n" % humano(bytes_total))

        f.write("\nRESULTADO DE LA ULTIMA PASADA\n" + "-" * 55 + "\n")
        f.write("  Copiados   : %d\n" % resultado["copiados"])
        f.write("  Renombrados por nombre repetido : %d\n"
                % resultado.get("renombrados", 0))
        f.write("  Con error  : %d\n" % resultado["errores"])
        if omitidos:
            f.write("  Omitidos a pedido tuyo : %d\n" % omitidos)
        f.write("  Total peso : %s\n" % humano(resultado["bytes"]))
        f.write("  Duracion   : %.1f minutos\n" % (resultado["segundos"] / 60))

        if resultado.get("sin_espacio"):
            f.write("\n" + "!" * 55 + "\n")
            f.write("  LA COPIA QUEDO INCOMPLETA: EL DISCO SE LLENO.\n")
            f.write("  Libera espacio o elegi otro destino, y volve a\n")
            f.write("  abrir el programa para continuar desde donde quedo.\n")
            f.write("!" * 55 + "\n")
        elif resultado.get("cancelado"):
            f.write("\n  NOTA: la copia se corto a pedido tuyo. Al volver a\n")
            f.write("  abrir el programa continua desde donde quedo.\n")

        if ilegibles:
            f.write("\n" + "!" * 55 + "\n")
            f.write("  ATENCION: %d CARPETAS NO SE PUDIERON LEER\n" % len(ilegibles))
            f.write("  Lo que hubiera adentro NO esta en esta copia.\n")
            if os.name == "posix":
                f.write("\n  En Mac esto suele arreglarse dandole permiso a la\n")
                f.write("  Terminal en Ajustes del Sistema > Privacidad y\n")
                f.write("  seguridad > Acceso total al disco.\n")
            else:
                f.write("\n  Suele arreglarse abriendo el programa como\n")
                f.write("  administrador.\n")
            f.write("!" * 55 + "\n")
            for r, motivo in ilegibles[:100]:
                f.write("  %s\n     motivo: %s\n" % (r, motivo))
            if len(ilegibles) > 100:
                f.write("  ... y %d carpetas mas.\n" % (len(ilegibles) - 100))

        if escaneo is not None and escaneo.salteados_por_tamano:
            f.write("\nARCHIVOS QUE NO SE COPIARON POR SER MUY CHICOS\n"
                    + "-" * 55 + "\n")
            f.write("  Quedaron afuera %d archivos.\n"
                    % escaneo.salteados_por_tamano)
            f.write("  De fotos y videos se saltean los de menos de %s,\n"
                    % humano(TAM_MINIMO_POR_CATEGORIA["Fotos"]))
            f.write("  porque son iconos y miniaturas. Del resto solo se\n")
            f.write("  saltean los archivos vacios.\n")

        if verificacion:
            ok, faltan, dist, _ = verificacion
            f.write("\nVERIFICACION\n" + "-" * 55 + "\n")
            f.write("  Correctos : %d\n  Faltantes : %d\n  Distintos : %d\n"
                    % (ok, faltan, dist))

        if errores:
            f.write("\nARCHIVOS QUE NO SE PUDIERON COPIAR\n" + "-" * 55 + "\n")
            for r, e in errores:
                f.write("  %s\n     motivo: %s\n" % (r, e))
            if total_errores > len(errores):
                f.write("  ... y %d archivos mas.\n"
                        % (total_errores - len(errores)))

        if daniados:
            f.write("\nCOPIAS QUE APARECIERON DANIADAS\n" + "-" * 55 + "\n")
            f.write("  Estos archivos de la copia no coincidian con el\n")
            f.write("  original, asi que se volvieron a copiar al lado, con\n")
            f.write("  el mismo nombre y un _2 al final. NO se borro ninguno:\n")
            f.write("  quedan los dos. El de abajo es el sospechoso; el _2 es\n")
            f.write("  el bueno.\n\n")
            for copia, origen in daniados[:100]:
                f.write("  sospechoso: %s\n" % copia)
                f.write("     original: %s\n" % origen)
            if len(daniados) > 100:
                f.write("  ... y %d mas.\n" % (len(daniados) - 100))

        f.write("\nDe cada archivo copiado se guardo una huella digital.\n")
        f.write("Por eso el programa puede comprobar despues que la copia no\n")
        f.write("se haya daniado sin volver a leer el disco original.\n")

        f.write("\nNOTA: los archivos originales NO fueron modificados,\n")
        f.write("movidos ni borrados. Esto fue una copia.\n")
        f.write("\nNingun archivo fue descartado por estar repetido.\n")
        f.write("Cuando dos archivos tenian el mismo nombre se guardaron\n")
        f.write("los dos (al segundo se le agrego _2, al tercero _3, etc).\n")
    return ruta
