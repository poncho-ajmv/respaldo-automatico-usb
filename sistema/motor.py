# -*- coding: utf-8 -*-
"""
motor.py  -  Nucleo de SEGURIDAD DOCUMENTOS
============================================================
REGLA DE ORO DE ESTE ARCHIVO:
    Este modulo SOLO SABE COPIAR Y LEER.
    No existe ninguna funcion que borre, mueva o modifique
    los archivos originales. Ni siquiera esta programada.
    Es imposible perder un archivo del disco original.

    La unica excepcion es _limpiar_parciales(), que borra
    restos ".enproceso" DENTRO de la carpeta de destino.
    Esos archivos los crea este mismo programa.
============================================================
Solo libreria estandar de Python 3.7+

Copyright (C) 2026  poncho_ajmv
Publicado bajo GNU General Public License v2.0 (ver LICENSE).
"""

import errno
import hashlib
import os
import shutil
import sqlite3
import time
import unicodedata
from datetime import datetime
from typing import Callable, Dict, List, Optional, Sequence, Tuple

__all__ = [
    "CATEGORIAS", "DestinoNoEscribible", "ResultadoEscaneo",
    "escanear", "copiar", "verificar", "escribir_reporte",
    "omitir_categorias", "reintentar_errores", "carpetas_ilegibles",
    "estado_copia", "copias_anteriores", "carpetas_personales",
    "carpeta_conocida", "discos_disponibles", "espacio_libre", "humano",
]

VERSION = "2.0"

NOMBRE_INDICE = "_indice_copia.db"
SUFIJO_PARCIAL = ".enproceso"     # marca de copia a medias
UMBRAL_ALBUM = 10                 # carpetas con esta cantidad o mas
                                  # de archivos se copian enteras
VERSION_ESQUEMA = 2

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
    """Lo que devuelve escanear(). Se comporta como una tupla para no
    romper el codigo viejo, pero trae ademas los avisos importantes."""

    __slots__ = ("resumen", "total_archivos", "total_bytes",
                 "carpetas_ilegibles", "salteados_por_tamano")

    def __init__(self, resumen, total_archivos, total_bytes,
                 carpetas_ilegibles, salteados_por_tamano):
        self.resumen = resumen
        self.total_archivos = total_archivos
        self.total_bytes = total_bytes
        self.carpetas_ilegibles = carpetas_ilegibles
        self.salteados_por_tamano = salteados_por_tamano

    def __iter__(self):
        return iter((self.resumen, self.total_archivos, self.total_bytes))

    def __getitem__(self, i):
        return (self.resumen, self.total_archivos, self.total_bytes)[i]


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
    """Windows: permite rutas de mas de 260 caracteres."""
    if os.name == "nt":
        p = os.path.abspath(p)
        if not p.startswith("\\\\?\\"):
            return "\\\\?\\" + p
    return p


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
                        if os.path.isdir(p):
                            encontrados.append(p)
                except OSError:
                    pass
    return encontrados


def tam_minimo(categoria: str) -> int:
    return TAM_MINIMO_POR_CATEGORIA.get(categoria, TAM_MINIMO_DEFECTO)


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
            error      TEXT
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


def estado_copia(carpeta_destino: str) -> Tuple[Dict[str, int], int]:
    """(conteo_por_estado, bytes_pendientes)"""
    con = abrir_indice(carpeta_destino)
    d = {"pendiente": 0, "copiado": 0, "error": 0, "omitido": 0}
    bytes_pend = 0
    for estado, n, b in con.execute(
            "SELECT estado, COUNT(*), SUM(tamano) FROM archivos GROUP BY estado"):
        d[estado] = n
        if estado == "pendiente":
            bytes_pend = b or 0
    con.close()
    return d, bytes_pend


def carpetas_ilegibles(carpeta_destino: str) -> List[Tuple[str, str]]:
    """Carpetas que el sistema no dejo leer durante el escaneo."""
    con = abrir_indice(carpeta_destino)
    filas = con.execute(
        "SELECT ruta, motivo FROM omisiones ORDER BY id").fetchall()
    con.close()
    return filas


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
             progreso: Optional[Callable] = None) -> ResultadoEscaneo:
    """Recorre los origenes y anota en la base que hay para copiar.

    No copia ni modifica nada. Las carpetas que el sistema no deja leer
    quedan registradas en la tabla 'omisiones' para poder avisarle al
    usuario: antes se descartaban en silencio y la copia salia
    incompleta sin que nadie se enterara.
    """
    con = abrir_indice(carpeta_destino)
    vistos = nuevos = 0
    total_bytes = 0
    salteados_tamano = 0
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

    for origen in origenes:
        if not os.path.exists(origen):
            continue
        for carpeta, subcarpetas, archivos in os.walk(origen,
                                                      onerror=anotar_ilegible):
            subcarpetas[:] = [
                d for d in subcarpetas
                if d.lower() not in EXCLUIR_CARPETAS and not d.startswith("$")
            ]
            # Nunca escanear la propia carpeta de destino: si no,
            # el programa se copiaria a si mismo, en bucle.
            if es_subruta(carpeta, carpeta_destino):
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
                    _volcar(con, buffer)
                    buffer = []

    if buffer:
        _volcar(con, buffer)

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
                            ilegibles, salteados_tamano)


def _volcar(con: sqlite3.Connection, buffer: List[tuple]) -> None:
    con.executemany(
        "INSERT OR IGNORE INTO archivos "
        "(ruta, carpeta, categoria, tamano, modificado) "
        "VALUES (?,?,?,?,?)", buffer)
    con.commit()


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
    for carpeta, _sub, archivos in os.walk(carpeta_destino,
                                           onerror=lambda e: None):
        for n in archivos:
            if n.endswith(SUFIJO_PARCIAL):
                try:
                    os.remove(ruta_larga(os.path.join(carpeta, n)))
                    borrados += 1
                except OSError:
                    pass
    return borrados


def _mensaje_error(e: Exception) -> str:
    """Traduce los errores del sistema a algo que se entienda."""
    if isinstance(e, OSError):
        if e.errno == errno.ENOSPC:
            return "el disco de destino se lleno"
        if e.errno == errno.EFBIG:
            return ("el archivo es mas grande de lo que admite el formato "
                    "del disco destino (FAT32 no acepta mas de 4 GB)")
        if e.errno in (errno.EACCES, errno.EPERM):
            return "sin permiso para leerlo"
        if e.errno == errno.ENOENT:
            return "el archivo ya no esta (lo borraron o movieron)"
        if e.errno == errno.ENAMETOOLONG:
            return "la ruta es demasiado larga"
    return str(e)[:250]


def copiar(carpeta_destino: str,
           lote: int = 200,
           progreso: Optional[Callable] = None,
           detener: Optional[Callable[[], bool]] = None,
           plano: Optional[bool] = None) -> dict:
    """
    Copia los pendientes en tandas. Graba el avance despues de cada
    tanda, asi que se puede cortar y continuar sin perder nada.
    Usa shutil.copy2: LEE el original y ESCRIBE una copia nueva.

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
                    shutil.copy2(ruta_larga(ruta), ruta_larga(provisorio))
                    os.replace(ruta_larga(provisorio), ruta_larga(archivo_dest))
                except Exception:
                    # El pedazo a medias se borra ya mismo: si el disco
                    # se lleno, cada byte que liberemos ayuda.
                    try:
                        os.remove(ruta_larga(provisorio))
                    except OSError:
                        pass
                    raise

                cambios.append(("copiado", archivo_dest, fid))
                copiados += 1
                bytes_ok += tamano
            except Exception as e:
                cambios.append(("error", None, fid))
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
                "UPDATE archivos SET estado=?, destino=? WHERE id=?", cambios)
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

def _hash(ruta: str) -> str:
    h = hashlib.sha1()
    with open(ruta_larga(ruta), "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def verificar(carpeta_destino: str,
              profundo: bool = False,
              progreso: Optional[Callable] = None
              ) -> Tuple[int, int, int, List[Tuple[str, str]]]:
    """Controla que cada copia este donde dice y con el peso correcto.

    profundo=True compara el contenido byte a byte (lento pero seguro).
    """
    con = abrir_indice(carpeta_destino)
    filas = con.execute(
        "SELECT ruta, destino, tamano FROM archivos "
        "WHERE estado='copiado'").fetchall()
    con.close()

    ok = faltan = distintos = 0
    problemas = []

    for i, (origen, destino, tamano) in enumerate(filas, 1):
        if progreso:
            progreso(i, len(filas))
        if not destino or not os.path.exists(ruta_larga(destino)):
            faltan += 1
            problemas.append(("FALTA", origen))
            continue
        try:
            if profundo:
                igual = _hash(origen) == _hash(destino)
            else:
                igual = os.path.getsize(ruta_larga(destino)) == tamano
        except Exception:
            igual = False
        if igual:
            ok += 1
        else:
            distintos += 1
            problemas.append(("DIFERENTE", origen))

    return ok, faltan, distintos, problemas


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
    con.close()

    with open(ruta, "w", encoding="utf-8") as f:
        f.write("REPORTE DE COPIA - SEGURIDAD DOCUMENTOS\n")
        f.write("=" * 55 + "\n")
        f.write("Fecha: %s\n" % datetime.now().strftime("%d/%m/%Y %H:%M"))
        f.write("Version del programa: %s\n" % VERSION)
        f.write("Carpeta de la copia: %s\n\n" % os.path.abspath(carpeta_destino))

        f.write("CONTENIDO COPIADO\n" + "-" * 55 + "\n")
        for cat, n, b in por_cat:
            f.write("  %-20s %7d archivos   %10s\n" % (cat, n, humano(b)))

        f.write("\nRESULTADO\n" + "-" * 55 + "\n")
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
            f.write("  entrar al programa con la opcion [5] para\n")
            f.write("  continuar desde donde quedo.\n")
            f.write("!" * 55 + "\n")
        elif resultado.get("cancelado"):
            f.write("\n  NOTA: la copia se corto a pedido tuyo. Con la\n")
            f.write("  opcion [5] continua desde donde quedo.\n")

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

        f.write("\nNOTA: los archivos originales NO fueron modificados,\n")
        f.write("movidos ni borrados. Esto fue una copia.\n")
        f.write("\nNingun archivo fue descartado por estar repetido.\n")
        f.write("Cuando dos archivos tenian el mismo nombre se guardaron\n")
        f.write("los dos (al segundo se le agrego _2, al tercero _3, etc).\n")
    return ruta
