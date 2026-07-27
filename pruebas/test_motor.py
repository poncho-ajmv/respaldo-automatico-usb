# -*- coding: utf-8 -*-
"""
Pruebas de motor.py  -  SEGURIDAD DOCUMENTOS
============================================================
Solo usa unittest de la libreria estandar: sin instalar nada, igual
que el programa.

    python3 -m unittest discover pruebas -v

Cada prueba cubre un bug real que ya paso o que puede pasar en la
computadora de alguien. Si alguna falla, algo se rompio de verdad.

Copyright (C) 2026  poncho_ajmv
Publicado bajo GNU General Public License v2.0 (ver LICENSE).
"""

import errno
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "sistema"))

import motor      # noqa: E402
import interfaz   # noqa: E402


def escribir(ruta, tamano):
    """Crea un archivo con contenido de relleno del tamano pedido."""
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "wb") as f:
        f.write(b"x" * tamano)
    return ruta


class TestVersionMinima(unittest.TestCase):
    """El README promete Python 3.7. Que sea verdad.

    La CI corre 3.8 y 3.12, porque 3.7 ya no se puede instalar en las
    maquinas de GitHub. Esto no reemplaza correr las pruebas en 3.7:
    solo comprueba la gramatica, no que las funciones de la libreria
    existan en esa version. Pero agarra lo que se cuela sin pensar —una
    f-string con =, un walrus, un match— que es como se rompe siempre la
    compatibilidad hacia atras.
    """

    def test_todo_se_lee_con_la_gramatica_de_37(self):
        import ast
        carpeta = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        for sub in ("sistema", "pruebas"):
            for nombre in sorted(os.listdir(os.path.join(carpeta, sub))):
                if not nombre.endswith(".py"):
                    continue
                ruta = os.path.join(carpeta, sub, nombre)
                with open(ruta, "rb") as f:
                    fuente = f.read()
                try:
                    ast.parse(fuente, filename=ruta, feature_version=(3, 7))
                except SyntaxError as e:
                    self.fail("%s usa sintaxis que 3.7 no entiende: %s"
                              % (nombre, e))


class TestCosasDeWindows(unittest.TestCase):
    """Lo que solo se rompe en Windows, probado desde cualquier lado.

    El autor tiene un Mac. Todo lo que dependa de una máquina Windows
    para descubrirse se descubre tarde, y ya pasó una vez.
    """

    def test_una_copia_en_carpeta_de_red_se_puede_leer(self):
        """Path.as_uri() pone el nombre del servidor donde va la
        autoridad de la URI, y sqlite rechaza cualquier autoridad que no
        sea vacía. Sin esto, TODA copia guardada en una carpeta de red
        de Windows aparecía como "no se pudo leer el estado"."""
        import pathlib
        cruda = pathlib.PureWindowsPath(
            "\\\\NAS\\respaldos\\_indice_copia.db").as_uri()
        self.assertEqual(cruda, "file://NAS/respaldos/_indice_copia.db")

        with self.assertRaises(sqlite3.OperationalError):
            sqlite3.connect(cruda + "?mode=ro", uri=True)

        self.assertEqual(motor._sin_autoridad(cruda),
                         "file:////NAS/respaldos/_indice_copia.db")

        # Y que el mismo ayudante abra de verdad una base local en la
        # plataforma donde corre la prueba. No se puede fingir una UNC
        # contra un archivo temporal: en Windows D:\... necesita una URI
        # file:///D:/..., mientras que en POSIX /tmp/... usa file:///tmp/...
        carpeta = tempfile.mkdtemp(prefix="pruebas_red_")
        self.addCleanup(shutil.rmtree, carpeta, True)
        ruta = os.path.join(carpeta, "a.db")
        creadora = sqlite3.connect(ruta)
        creadora.execute("CREATE TABLE t (x)")
        creadora.commit()
        creadora.close()
        uri_local = motor._uri_de_archivo(ruta)
        con = sqlite3.connect(uri_local + "?mode=ro&immutable=1", uri=True)
        self.addCleanup(con.close)
        self.assertEqual(con.execute("SELECT COUNT(*) FROM t").fetchone()[0], 0)

    def test_el_python_portable_incluye_sus_modulos_nativos(self):
        """*.py[cod] tambien coincide con .pyd. Si el .gitignore no
        hace una excepcion, el Python local funciona pero el ZIP de
        GitHub pierde justo los modulos binarios que necesita."""
        dlls = os.path.join(os.path.dirname(motor.__file__), "python", "DLLs")
        esperados = {
            "_asyncio.pyd", "_bz2.pyd", "_ctypes.pyd", "_decimal.pyd",
            "_elementtree.pyd", "_hashlib.pyd", "_lzma.pyd",
            "_multiprocessing.pyd", "_overlapped.pyd", "_queue.pyd",
            "_socket.pyd", "_sqlite3.pyd", "_ssl.pyd", "_uuid.pyd",
            "_zoneinfo.pyd", "pyexpat.pyd", "select.pyd",
            "unicodedata.pyd", "winsound.pyd",
        }
        faltantes = sorted(n for n in esperados
                           if not os.path.isfile(os.path.join(dlls, n)))
        self.assertEqual(faltantes, [],
                         "el Python portable esta incompleto: %s"
                         % ", ".join(faltantes))

    def test_una_ruta_con_letra_de_unidad_no_se_toca(self):
        import pathlib
        for ruta in ("C:\\Users\\Ana\\_indice_copia.db",):
            uri = pathlib.PureWindowsPath(ruta).as_uri()
            self.assertEqual(motor._sin_autoridad(uri), uri)

    def _error_de_windows(self, codigo, errno_posix=13):
        class ErrorDeWindows(OSError):
            pass
        e = ErrorDeWindows(errno_posix, "mensaje de Windows")
        e.winerror = codigo
        return e

    def test_un_archivo_abierto_en_word_no_es_falta_de_permiso(self):
        """Windows manda ERROR_SHARING_VIOLATION como EACCES. La persona
        leía "sin permiso para leerlo", cerraba, abría como
        administrador, y volvía a fallar igual: el .docx seguía abierto
        en Word."""
        msg = motor._mensaje_error(self._error_de_windows(32))
        self.assertIn("abierto en otro programa", msg)

    def test_una_ruta_larga_no_es_un_archivo_que_desaparecio(self):
        """ERROR_FILENAME_EXCED_RANGE llega como ENOENT."""
        msg = motor._mensaje_error(self._error_de_windows(206, errno.ENOENT))
        self.assertEqual(msg, motor.MUY_LARGO)

    def test_sin_winerror_manda_el_errno_de_siempre(self):
        e = OSError(errno.ENOSPC, "no space left")
        self.assertIn("se lleno", motor._mensaje_error(e))

    def _windows_con(self, atributos):
        """Finge Windows y una carpeta con esos atributos. Anota en la
        lista que devuelve cada vez que alguien pregunta por ismount."""
        llamadas = []

        class Stat:
            st_file_attributes = atributos

        parches = [
            mock.patch.object(os, "name", "nt"),
            mock.patch.object(os, "stat", lambda p, follow_symlinks=True: Stat()),
            mock.patch.object(os.path, "ismount",
                              lambda p: llamadas.append(p) or True),
        ]
        for p in parches:
            p.start()
            self.addCleanup(p.stop)
        return llamadas

    def test_una_carpeta_comun_de_windows_no_paga_el_getvolumepathname(self):
        """ismount() de Windows llama a GetVolumePathName, que sobre una
        unidad de red desconectada espera el timeout. Preguntarlo una vez
        por carpeta al recorrer C: entero son cientos de miles."""
        llamadas = self._windows_con(0)
        self.assertFalse(motor._es_otro_disco("C:\\", "Users"))
        self.assertEqual(llamadas, [], "pregunto por una carpeta comun")

    def test_un_volumen_montado_en_una_carpeta_si_se_detecta(self):
        """Windows deja montar un disco adentro de una carpeta NTFS
        vacia. Si el recorrido cruza ahi, cuenta todo dos veces, y si el
        destino del respaldo queda alcanzable por dos caminos el programa
        se copia adentro de si mismo."""
        llamadas = self._windows_con(motor.FILE_ATTRIBUTE_REPARSE_POINT)
        self.assertTrue(motor._es_otro_disco("C:\\", "Datos"))
        # os.path.join une con el separador de ESTA maquina, no con el de
        # Windows: la prueba corre igual en Mac, en Linux y en Windows.
        self.assertEqual(llamadas, [os.path.join("C:\\", "Datos")])


class BasePrueba(unittest.TestCase):
    """Arma un origen y un destino limpios para cada prueba."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="pruebas_seguridad_")
        self.origen = os.path.join(self.tmp, "origen")
        self.destino = os.path.join(self.tmp, "destino")
        os.makedirs(self.origen)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def archivo(self, relativo, tamano=30000):
        return escribir(os.path.join(self.origen, relativo), tamano)

    def escanear(self):
        return motor.escanear([self.origen], self.destino)

    def copiar(self, **kw):
        kw.setdefault("plano", True)
        return motor.copiar(self.destino, **kw)

    def copiados(self):
        """Rutas relativas de todo lo que quedo en el destino."""
        salida = []
        for carpeta, _sub, archivos in os.walk(self.destino):
            for n in archivos:
                # SQLite puede conservar los auxiliares -wal y -shm
                # despues de cerrar la ultima conexion (por ejemplo,
                # desde SQLite 3.51). Son parte del indice del respaldo,
                # no archivos copiados desde el origen.
                if n.startswith(motor.NOMBRE_INDICE) \
                        or n == "REPORTE.txt":
                    continue
                completa = os.path.join(carpeta, n)
                salida.append(os.path.relpath(completa, self.destino))
        return sorted(s.replace(os.sep, "/") for s in salida)


class TestUmbralPorCategoria(BasePrueba):
    """Un .docx de 12 KB es un documento de verdad; un .png de 12 KB
    casi siempre es un icono. El umbral no puede ser el mismo."""

    def test_documento_chico_se_copia(self):
        self.archivo("carta.docx", 12000)
        self.archivo("datos.csv", 300)
        escaneo = self.escanear()
        self.assertEqual(escaneo.total_archivos, 2)

    def test_foto_chica_se_saltea(self):
        self.archivo("icono.png", 5000)
        escaneo = self.escanear()
        self.assertEqual(escaneo.total_archivos, 0)
        self.assertEqual(escaneo.salteados_por_tamano, 1)

    def test_foto_grande_se_copia(self):
        self.archivo("familia.jpg", 500000)
        self.assertEqual(self.escanear().total_archivos, 1)

    def test_archivo_vacio_se_saltea(self):
        self.archivo("vacio.txt", 0)
        self.assertEqual(self.escanear().total_archivos, 0)


class TestNoTocaElOrigen(BasePrueba):
    """La promesa central del programa."""

    def test_los_originales_quedan_intactos(self):
        rutas = [self.archivo("a.jpg"), self.archivo("sub/b.pdf")]
        antes = {}
        for r in rutas:
            with open(r, "rb") as f:
                antes[r] = (os.path.getsize(r), f.read())
        self.escanear()
        self.copiar()
        for r in rutas:
            self.assertTrue(os.path.exists(r), "se borro un original")
            tamano, contenido = antes[r]
            self.assertEqual(os.path.getsize(r), tamano)
            with open(r, "rb") as f:
                self.assertEqual(f.read(), contenido)

    def test_no_existe_ninguna_funcion_de_borrado_del_origen(self):
        """Audita el código fuente, no el comportamiento.

        OJO: esta lista de nombres prohibidos NO es exhaustiva. Hay
        funciones que borran o modifican por dentro sin nombrarlo
        (shutil.copystat llama a chmod y utime, por ejemplo). Es una
        red de seguridad contra el descuido, no una demostración.
        """
        # Se auditan los DOS archivos que tocan el disco. Antes solo se
        # miraba motor.py, y el único borrado sobre una carpeta elegida
        # por el usuario estaba justamente en interfaz.py.
        cuentas = {}
        for modulo in (motor, interfaz):
            with open(modulo.__file__, encoding="utf-8") as f:
                fuente = f.read()
            for peligrosa in ("shutil.move(", "os.unlink(", "os.removedirs(",
                              "os.truncate(", "shutil.copytree(",
                              "os.chmod(", "os.utime("):
                self.assertNotIn(peligrosa, fuente,
                                 "%s no deberia poder borrar ni modificar"
                                 % os.path.basename(modulo.__file__))
            cuentas[modulo.__name__] = {
                nombre: fuente.count(nombre)
                for nombre in ("os.remove(", "os.rmdir(", "os.replace(",
                               "shutil.rmtree(")}

        # Cada número de acá abajo corresponde a un lugar concreto y
        # revisado. Si sube, hay que mirar el lugar nuevo antes de
        # cambiar el número.
        self.assertEqual(cuentas["motor"], {
            "os.remove(": 3,      # .enproceso, y el indice al descartar
            "os.rmdir(": 2,       # solo carpetas vacias, al mudarse
            "os.replace(": 1,     # el provisorio pasa a definitivo
            "shutil.rmtree(": 0,  # nunca: rmtree no distingue
        }, "cambiaron los borrados de motor.py")
        self.assertEqual(cuentas["interfaz"], {
            "os.remove(": 1,      # _perfil.txt, dentro de la USB
            "os.rmdir(": 0,
            "os.replace(": 0,
            "shutil.rmtree(": 1,  # la carpeta temporal del modo revisar
        }, "cambiaron los borrados de interfaz.py")

    def test_el_unico_rmtree_es_sobre_una_carpeta_temporal(self):
        with open(interfaz.__file__, encoding="utf-8") as f:
            lineas = f.read().split("\n")
        usos = [i for i, l in enumerate(lineas) if "shutil.rmtree(" in l]
        self.assertEqual(len(usos), 1)
        vecindario = "\n".join(lineas[max(0, usos[0] - 12):usos[0] + 1])
        self.assertIn("temporal", vecindario,
                      "el rmtree tiene que ser sobre el tempfile.mkdtemp")


class TestNombresRepetidos(BasePrueba):
    """Nunca se pisa ni se descarta un archivo por llamarse igual."""

    def test_tres_navidad_se_guardan_las_tres(self):
        self.archivo("a/navidad.jpg", 25000)
        self.archivo("b/navidad.jpg", 26000)
        self.archivo("c/navidad.jpg", 27000)
        self.escanear()
        resultado = self.copiar()
        self.assertEqual(resultado["copiados"], 3)
        self.assertEqual(resultado["renombrados"], 2)
        self.assertEqual(self.copiados(),
                         ["Fotos/navidad.jpg",
                          "Fotos/navidad_2.jpg",
                          "Fotos/navidad_3.jpg"])

    def test_los_tres_conservan_su_contenido(self):
        for nombre, tamano in (("a", 25000), ("b", 26000), ("c", 27000)):
            self.archivo("%s/navidad.jpg" % nombre, tamano)
        self.escanear()
        self.copiar()
        tamanos = sorted(
            os.path.getsize(os.path.join(self.destino, "Fotos", n))
            for n in os.listdir(os.path.join(self.destino, "Fotos")))
        self.assertEqual(tamanos, [25000, 26000, 27000])


class TestAlbumes(BasePrueba):
    """Una carpeta con muchas fotos es un album y no se desarma."""

    def test_carpeta_con_muchas_fotos_se_copia_entera(self):
        for i in range(motor.UMBRAL_ALBUM + 2):
            self.archivo("Vacaciones/foto%d.jpg" % i, 30000)
        self.archivo("suelta.jpg", 30000)
        self.escanear()
        self.copiar()
        copiados = self.copiados()
        self.assertIn("Fotos/Vacaciones/foto0.jpg", copiados)
        self.assertIn("Fotos/suelta.jpg", copiados)

    def test_carpeta_con_pocas_fotos_se_desarma(self):
        for i in range(3):
            self.archivo("Pocas/foto%d.jpg" % i, 30000)
        self.escanear()
        self.copiar()
        self.assertEqual(self.copiados(),
                         ["Fotos/foto0.jpg", "Fotos/foto1.jpg",
                          "Fotos/foto2.jpg"])

    def test_dos_albumes_con_el_mismo_nombre_no_se_mezclan(self):
        for padre in ("2019", "2020"):
            for i in range(motor.UMBRAL_ALBUM + 1):
                self.archivo("%s/Verano/foto%d.jpg" % (padre, i), 30000)
        self.escanear()
        self.copiar()
        carpetas = os.listdir(os.path.join(self.destino, "Fotos"))
        self.assertEqual(len(carpetas), 2, "los dos albumes se pisaron")
        total = sum(len(os.listdir(os.path.join(self.destino, "Fotos", c)))
                    for c in carpetas)
        self.assertEqual(total, (motor.UMBRAL_ALBUM + 1) * 2)


class TestReanudacion(BasePrueba):
    """Si se corta la luz, se sigue desde donde quedo."""

    def test_continua_donde_quedo(self):
        for i in range(10):
            self.archivo("f%d.pdf" % i, 30000)
        self.escanear()
        primera = self.copiar(lote=3, detener=_detener_despues_de(1))
        self.assertLess(primera["copiados"], 10)
        self.assertTrue(primera["cancelado"])

        segunda = self.copiar()
        self.assertEqual(primera["copiados"] + segunda["copiados"], 10)
        self.assertEqual(len(self.copiados()), 10)

    def test_los_parciales_no_se_hacen_pasar_por_buenos(self):
        self.archivo("f.pdf", 30000)
        self.escanear()
        os.makedirs(os.path.join(self.destino, "Documentos"), exist_ok=True)
        basura = os.path.join(self.destino, "Documentos",
                              "roto.pdf" + motor.SUFIJO_PARCIAL)
        escribir(basura, 10)
        self.copiar()
        self.assertFalse(os.path.exists(basura), "quedo un resto .enproceso")
        self.assertEqual(self.copiados(), ["Documentos/f.pdf"])

    def test_reescanear_no_duplica(self):
        self.archivo("f.pdf", 30000)
        self.escanear()
        self.escanear()
        self.assertEqual(self.escanear().total_archivos, 1)


class TestMigracionDeBasesViejas(BasePrueba):
    """La opcion [5] reventaba con las copias de la version anterior."""

    def _crear_base_vieja(self):
        os.makedirs(self.destino, exist_ok=True)
        con = sqlite3.connect(os.path.join(self.destino, motor.NOMBRE_INDICE))
        con.execute("""
            CREATE TABLE archivos (
                id INTEGER PRIMARY KEY, ruta TEXT UNIQUE, categoria TEXT,
                tamano INTEGER, modificado REAL,
                estado TEXT DEFAULT 'pendiente', destino TEXT, error TEXT)""")
        con.execute("INSERT INTO archivos (ruta, categoria, tamano, estado) "
                    "VALUES ('/viejo/a.jpg', 'Fotos', 100, 'copiado')")
        con.commit()
        con.close()

    def test_abre_una_base_sin_la_columna_carpeta(self):
        self._crear_base_vieja()
        con = motor.abrir_indice(self.destino)     # antes: OperationalError
        columnas = {f[1] for f in
                    con.execute("PRAGMA table_info(archivos)").fetchall()}
        con.close()
        self.assertIn("carpeta", columnas)

    def test_no_pierde_los_datos_viejos(self):
        self._crear_base_vieja()
        conteo, _b, _ok = motor.estado_copia(self.destino)
        self.assertEqual(conteo["copiado"], 1)


class TestCarpetasIlegibles(BasePrueba):
    """Lo que no se puede leer se avisa. Nunca se saltea en silencio."""

    def setUp(self):
        super().setUp()
        if os.name == "nt" or os.geteuid() == 0:
            self.skipTest("los permisos POSIX no aplican aca")

    def test_una_carpeta_sin_permiso_queda_registrada(self):
        self.archivo("visible/ok.pdf", 50000)
        self.archivo("secreta/importante.pdf", 50000)
        secreta = os.path.join(self.origen, "secreta")
        os.chmod(secreta, 0o000)
        try:
            escaneo = self.escanear()
        finally:
            os.chmod(secreta, 0o755)

        self.assertEqual(escaneo.total_archivos, 1)
        self.assertTrue(escaneo.carpetas_ilegibles,
                        "se salteo una carpeta sin avisar")
        rutas = " ".join(r for r, _m in escaneo.carpetas_ilegibles)
        self.assertIn("secreta", rutas)

    def test_el_reporte_avisa_de_las_carpetas_ilegibles(self):
        self.archivo("secreta/importante.pdf", 50000)
        self.archivo("ok.pdf", 50000)
        secreta = os.path.join(self.origen, "secreta")
        os.chmod(secreta, 0o000)
        try:
            escaneo = self.escanear()
        finally:
            os.chmod(secreta, 0o755)
        resultado = self.copiar()
        ruta = motor.escribir_reporte(self.destino, resultado, None, escaneo)
        with open(ruta, encoding="utf-8") as f:
            texto = f.read()
        self.assertIn("NO SE PUDIERON LEER", texto)


class TestDiscoLleno(BasePrueba):
    """Al llenarse el disco corta enseguida, no falla 8000 veces."""

    def test_corta_apenas_se_llena(self):
        for i in range(50):
            self.archivo("f%d.pdf" % i, 30000)
        self.escanear()

        real = motor._copiar_archivo
        llamadas = {"n": 0}

        def copiar_que_se_llena(src, dst):
            llamadas["n"] += 1
            if llamadas["n"] > 3:
                raise OSError(errno.ENOSPC, "No space left on device")
            return real(src, dst)

        motor._copiar_archivo = copiar_que_se_llena
        try:
            resultado = self.copiar()
        finally:
            motor._copiar_archivo = real

        self.assertTrue(resultado["sin_espacio"])
        self.assertEqual(resultado["copiados"], 3)
        self.assertEqual(resultado["errores"], 1,
                         "deberia cortar al primer ENOSPC, no seguir")

    def test_lo_copiado_sigue_sirviendo(self):
        for i in range(10):
            self.archivo("f%d.pdf" % i, 30000)
        self.escanear()
        real = motor._copiar_archivo
        llamadas = {"n": 0}

        def copiar_que_se_llena(src, dst):
            llamadas["n"] += 1
            if llamadas["n"] > 2:
                raise OSError(errno.ENOSPC, "No space left on device")
            return real(src, dst)

        motor._copiar_archivo = copiar_que_se_llena
        try:
            self.copiar()
        finally:
            motor._copiar_archivo = real

        # Los 2 que alcanzaron a copiarse estan enteros y bien; los otros
        # 8 se informan como faltantes, que es exactamente lo que la
        # revision final le tiene que mostrar al usuario.
        r = motor.revisar(self.destino)
        self.assertEqual((r.ok, r.faltan, r.distintos), (2, 8, 0))
        self.assertFalse(r.completa)
        for nombre in os.listdir(os.path.join(self.destino, "Documentos")):
            self.assertFalse(nombre.endswith(motor.SUFIJO_PARCIAL))


class TestOmitirCategorias(BasePrueba):
    """El filtro de tipos no puede pisar lo que ya se copio."""

    def test_no_toca_los_ya_copiados(self):
        self.archivo("a.jpg", 30000)
        self.archivo("b.pdf", 30000)
        self.escanear()
        self.copiar()

        motor.omitir_categorias(self.destino, ["Fotos"])

        conteo, _b, _ok = motor.estado_copia(self.destino)
        self.assertEqual(conteo["copiado"], 2,
                         "el filtro borro del registro archivos ya copiados")
        self.assertEqual(conteo["omitido"], 0)

    def test_si_omite_los_pendientes(self):
        self.archivo("a.jpg", 30000)
        self.archivo("b.pdf", 30000)
        self.escanear()
        self.assertEqual(motor.omitir_categorias(self.destino, ["Fotos"]), 1)
        resultado = self.copiar()
        self.assertEqual(resultado["copiados"], 1)
        self.assertEqual(self.copiados(), ["Fotos/a.jpg"])


class TestVerificacion(BasePrueba):

    def test_detecta_una_copia_borrada(self):
        self.archivo("a.jpg", 30000)
        self.escanear()
        self.copiar()
        os.remove(os.path.join(self.destino, "Fotos", "a.jpg"))
        r = motor.revisar(self.destino)
        self.assertEqual((r.ok, r.faltan, r.distintos), (0, 1, 0))
        self.assertEqual(r.problemas[0][0], "FALTA")

    def test_verificacion_profunda_detecta_contenido_cambiado(self):
        self.archivo("a.jpg", 30000)
        self.escanear()
        self.copiar()
        copia = os.path.join(self.destino, "Fotos", "a.jpg")
        with open(copia, "r+b") as f:
            f.write(b"ROTO")
        r = motor.revisar(self.destino, profundo=True)
        self.assertEqual((r.ok, r.faltan, r.distintos), (0, 0, 1))
        # El control rapido, que solo mira el peso, no puede verlo:
        self.assertEqual(motor.revisar(self.destino).ok, 1)


class TestHuellaDigital(BasePrueba):
    """La huella se calcula mientras se copia, sin leer nada de mas."""

    def test_se_guarda_al_copiar(self):
        self.archivo("a.jpg", 30000)
        self.escanear()
        self.copiar()
        con = motor.abrir_indice(self.destino)
        huella = con.execute("SELECT huella FROM archivos").fetchone()[0]
        con.close()
        self.assertTrue(huella)
        self.assertEqual(huella, motor._huella_de(
            os.path.join(self.destino, "Fotos", "a.jpg")))

    def test_la_copia_conserva_la_fecha(self):
        origen = self.archivo("a.jpg", 30000)
        os.utime(origen, (1000000000, 1000000000))
        self.escanear()
        self.copiar()
        copia = os.path.join(self.destino, "Fotos", "a.jpg")
        self.assertEqual(int(os.path.getmtime(copia)), 1000000000)

    def test_la_copia_es_identica_byte_a_byte(self):
        origen = self.archivo("a.jpg", 300000)
        self.escanear()
        self.copiar()
        copia = os.path.join(self.destino, "Fotos", "a.jpg")
        with open(origen, "rb") as a, open(copia, "rb") as b:
            self.assertEqual(a.read(), b.read())


class TestRevision(BasePrueba):
    """La pasada de control final."""

    def _copia_de_prueba(self):
        self.archivo("a.jpg", 30000)
        self.archivo("b.jpg", 30000)
        self.archivo("c.pdf", 30000)
        self.escanear()
        self.copiar()

    def test_todo_completo(self):
        self._copia_de_prueba()
        r = motor.revisar(self.destino)
        self.assertTrue(r.completa)
        self.assertEqual(r.total_disco, r.total_copia)
        self.assertEqual(dict((c, (n, b)) for c, n, b in r.por_categoria),
                         {"Fotos": (2, 2), "Documentos": (1, 1)})

    def test_detecta_una_copia_borrada(self):
        self._copia_de_prueba()
        os.remove(os.path.join(self.destino, "Fotos", "a.jpg"))
        r = motor.revisar(self.destino)
        self.assertFalse(r.completa)
        self.assertEqual(r.faltan, 1)
        self.assertEqual(r.problemas[0][0], "FALTA")
        self.assertEqual(dict((c, b) for c, _n, b in r.por_categoria)["Fotos"], 1)

    def test_el_control_profundo_detecta_corrupcion(self):
        self._copia_de_prueba()
        copia = os.path.join(self.destino, "Fotos", "a.jpg")
        with open(copia, "r+b") as f:      # mismo peso, contenido cambiado
            f.seek(500)
            f.write(b"CORRUPTO")
        self.assertTrue(motor.revisar(self.destino).completa,
                        "el control por peso no puede verlo, y esta bien")
        r = motor.revisar(self.destino, profundo=True)
        self.assertFalse(r.completa)
        self.assertEqual(r.distintos, 1)
        self.assertEqual(r.problemas[0][0], "DIFERENTE")

    def test_el_control_profundo_no_lee_el_original(self):
        """Con la huella guardada alcanza con leer la copia."""
        self._copia_de_prueba()
        os.rename(self.origen, self.origen + "_mudado")
        try:
            r = motor.revisar(self.destino, profundo=True)
            self.assertTrue(r.completa,
                            "necesito el original y no deberia")
            self.assertEqual(r.sin_huella, 0)
        finally:
            os.rename(self.origen + "_mudado", self.origen)

    def test_recuperar_faltantes_los_vuelve_a_copiar(self):
        self._copia_de_prueba()
        os.remove(os.path.join(self.destino, "Fotos", "a.jpg"))
        r = motor.revisar(self.destino)
        self.assertEqual(motor.recuperar_faltantes(self.destino, r.problemas), 1)
        self.copiar()
        self.assertTrue(motor.revisar(self.destino).completa)


class TestRevisarDesdeCero(BasePrueba):
    """Vuelve a recorrer el disco y encuentra lo que antes no estaba."""

    def test_encuentra_archivos_nuevos(self):
        self.archivo("a.jpg", 30000)
        self.escanear()
        self.copiar()
        self.archivo("nuevo.jpg", 30000)          # aparecio despues
        r = motor.revisar_desde_cero(self.destino)
        self.assertEqual(r["aparecieron"], 1)
        self.assertEqual(r["para_copiar"], 1)
        self.copiar()
        self.assertTrue(motor.revisar(self.destino).completa)

    def test_recupera_una_copia_borrada(self):
        self.archivo("a.jpg", 30000)
        self.escanear()
        self.copiar()
        os.remove(os.path.join(self.destino, "Fotos", "a.jpg"))
        r = motor.revisar_desde_cero(self.destino)
        self.assertEqual(r["faltaban"], 1)
        self.copiar()
        self.assertTrue(motor.revisar(self.destino).completa)

    def test_no_duplica_lo_que_ya_estaba(self):
        for i in range(5):
            self.archivo("f%d.jpg" % i, 30000)
        self.escanear()
        self.copiar()
        r = motor.revisar_desde_cero(self.destino)
        self.assertEqual(r["ya_bien"], 5)
        self.assertEqual(r["para_copiar"], 0)
        self.assertEqual(len(self.copiados()), 5)

    def test_con_profundo_recupera_los_archivos_danados(self):
        self.archivo("a.jpg", 30000)
        self.archivo("b.jpg", 30000)
        self.escanear()
        self.copiar()
        copia = os.path.join(self.destino, "Fotos", "a.jpg")
        with open(copia, "r+b") as f:      # mismo peso, contenido dañado
            f.seek(100)
            f.write(b"DANIADO")

        sin_profundo = motor.revisar_desde_cero(self.destino)
        self.assertEqual(sin_profundo["para_copiar"], 0,
                         "el control por peso no puede verlo")

        r = motor.revisar_desde_cero(self.destino, profundo=True)
        self.assertEqual(r["faltaban"], 1)
        self.assertEqual(r["para_copiar"], 1)
        self.copiar()
        self.assertTrue(motor.revisar(self.destino, profundo=True).completa)

    def test_una_copia_vieja_sin_origenes_avisa(self):
        self.archivo("a.jpg", 30000)
        self.escanear()
        con = motor.abrir_indice(self.destino)
        con.execute("DELETE FROM info WHERE clave='origenes'")
        con.commit()
        con.close()
        with self.assertRaises(motor.SinOrigenesGuardados):
            motor.revisar_desde_cero(self.destino)


class TestRevisarDesdeCeroConPermisos(BasePrueba):
    """El caso que motiva toda la funcion: una carpeta que la primera
    vez no se pudo leer y despues si."""

    def setUp(self):
        super().setUp()
        if os.name == "nt" or os.geteuid() == 0:
            self.skipTest("los permisos POSIX no aplican aca")

    def test_recupera_lo_que_antes_no_se_pudo_leer(self):
        self.archivo("visible/ok.jpg", 30000)
        self.archivo("secreta/importante.jpg", 30000)
        secreta = os.path.join(self.origen, "secreta")

        os.chmod(secreta, 0o000)
        try:
            escaneo = self.escanear()
            self.copiar()
        finally:
            os.chmod(secreta, 0o755)

        self.assertEqual(escaneo.total_archivos, 1)
        self.assertTrue(escaneo.carpetas_ilegibles)

        # Ahora con permiso: la revision desde cero lo encuentra.
        r = motor.revisar_desde_cero(self.destino)
        self.assertEqual(r["aparecieron"], 1)
        self.assertFalse(r["escaneo"].carpetas_ilegibles,
                         "el aviso viejo tendria que haberse limpiado")
        self.copiar()
        self.assertEqual(self.copiados(),
                         ["Fotos/importante.jpg", "Fotos/ok.jpg"])
        self.assertTrue(motor.revisar(self.destino).completa)


class TestCtrlC(BasePrueba):
    """Ctrl+C tiene que guardar el avance de verdad.

    KeyboardInterrupt no es Exception sino BaseException, asi que se
    escapaba de copiar() antes del commit: los archivos ya estaban
    escritos en el disco pero quedaban anotados como pendientes, y al
    continuar se copiaban de nuevo con nombre _2. La pantalla prometia
    justo lo contrario.
    """

    def _copiar_cortando_en(self, n_archivos):
        real = motor._copiar_archivo
        llamadas = {"n": 0}

        def con_corte(src, dst):
            llamadas["n"] += 1
            if llamadas["n"] > n_archivos:
                raise KeyboardInterrupt
            return real(src, dst)

        motor._copiar_archivo = con_corte
        try:
            return self.copiar(lote=200)
        finally:
            motor._copiar_archivo = real

    def test_no_se_escapa_de_copiar(self):
        for i in range(10):
            self.archivo("f%d.pdf" % i, 30000)
        self.escanear()
        resultado = self._copiar_cortando_en(3)   # antes: KeyboardInterrupt
        self.assertTrue(resultado["cancelado"])
        self.assertEqual(resultado["copiados"], 3)

    def test_el_avance_queda_guardado(self):
        for i in range(10):
            self.archivo("f%d.pdf" % i, 30000)
        self.escanear()
        self._copiar_cortando_en(3)
        conteo, _b, _ok = motor.estado_copia(self.destino)
        self.assertEqual(conteo["copiado"], 3,
                         "se perdio la tanda en curso")
        self.assertEqual(conteo["pendiente"], 7)

    def test_al_continuar_no_duplica(self):
        for i in range(10):
            self.archivo("f%d.pdf" % i, 30000)
        self.escanear()
        self._copiar_cortando_en(3)
        segunda = self.copiar()
        self.assertEqual(segunda["renombrados"], 0,
                         "se copiaron dos veces los de la tanda cortada")
        self.assertEqual(len(self.copiados()), 10)
        self.assertTrue(motor.revisar(self.destino).completa)

    def test_no_deja_el_pedazo_a_medias(self):
        self.archivo("f.pdf", 30000)
        self.escanear()
        real = motor._copiar_archivo

        def cortar_en_el_medio(src, dst):
            with open(dst, "wb") as f:
                f.write(b"a medias")
            raise KeyboardInterrupt

        motor._copiar_archivo = cortar_en_el_medio
        try:
            self.copiar()
        finally:
            motor._copiar_archivo = real
        restos = [n for _c, _s, arch in os.walk(self.destino) for n in arch
                  if n.endswith(motor.SUFIJO_PARCIAL)]
        self.assertEqual(restos, [])


class TestNoSeCopiaASiMismo(BasePrueba):
    """En Mac y Linux la raiz "/" contiene a /Volumes, /media y /mnt,
    asi que el recorrido entraba en la propia USB."""

    def test_no_cruza_a_otro_disco(self):
        if os.name == "nt":
            self.skipTest("en Windows cada disco tiene su letra: no hay "
                          "puntos de montaje que cruzar, y por eso el motor "
                          "ni pregunta")
        self.archivo("a.jpg", 30000)
        otro = os.path.join(self.origen, "montado")
        os.makedirs(otro)
        escribir(os.path.join(otro, "de_otro_disco.jpg"), 30000)

        real = os.path.ismount
        os.path.ismount = lambda p: os.path.abspath(p) == os.path.abspath(otro)
        try:
            escaneo = self.escanear()
        finally:
            os.path.ismount = real

        self.assertEqual(escaneo.total_archivos, 1,
                         "se metio en un disco que se recorre aparte")

    def test_no_copia_la_carpeta_del_programa(self):
        self.archivo("a.jpg", 30000)
        programa = os.path.join(self.origen, "Copia_USB")
        os.makedirs(programa)
        escribir(os.path.join(programa, "manual.pdf"), 30000)
        escaneo = motor.escanear([self.origen], self.destino,
                                 excluir=[programa])
        self.assertEqual(escaneo.total_archivos, 1)

    def test_no_copia_el_destino_dentro_del_origen(self):
        self.archivo("a.jpg", 30000)
        destino_adentro = os.path.join(self.origen, "SEGURIDAD", "Resp")
        motor.escanear([self.origen], destino_adentro)
        motor.copiar(destino_adentro, plano=True)
        # Un segundo pase no tiene que encontrar sus propias copias.
        escaneo = motor.escanear([self.origen], destino_adentro)
        self.assertEqual(escaneo.total_archivos, 1)


class TestNoAfirmarDeMas(BasePrueba):
    """El cartel de "NO FALTA NADA" solo puede salir cuando de verdad
    no falta nada. Mentir ahi es lo peor que puede hacer un programa
    de respaldo."""

    def test_con_categorias_omitidas_no_esta_completa(self):
        self.archivo("a.jpg", 30000)
        self.archivo("b.pdf", 30000)
        self.escanear()
        motor.omitir_categorias(self.destino, ["Fotos"])
        self.copiar()
        r = motor.revisar(self.destino)
        self.assertTrue(r.sin_fallas, "lo que se copio esta bien")
        self.assertFalse(r.completa, "pero falta lo que el usuario excluyo")
        self.assertIn("elegiste no copiar", r.motivo_incompleta)

    def test_con_una_base_vacia_no_esta_completa(self):
        r = motor.revisar(self.destino)
        self.assertFalse(r.completa)
        self.assertIn("ningun archivo anotado", r.motivo_incompleta)

    def test_todo_bien_si_de_verdad_esta_todo(self):
        self.archivo("a.jpg", 30000)
        self.escanear()
        self.copiar()
        r = motor.revisar(self.destino)
        self.assertTrue(r.completa)
        self.assertIsNone(r.motivo_incompleta)


class TestNoAfirmarDeMasConPermisos(BasePrueba):

    def setUp(self):
        super().setUp()
        if os.name == "nt" or os.geteuid() == 0:
            self.skipTest("los permisos POSIX no aplican aca")

    def test_con_carpetas_ilegibles_no_esta_completa(self):
        self.archivo("visible/a.jpg", 30000)
        self.archivo("secreta/b.jpg", 30000)
        secreta = os.path.join(self.origen, "secreta")
        os.chmod(secreta, 0o000)
        try:
            self.escanear()
            self.copiar()
        finally:
            os.chmod(secreta, 0o755)
        r = motor.revisar(self.destino)
        self.assertTrue(r.sin_fallas)
        self.assertFalse(r.completa,
                         "no se puede afirmar que este todo")
        self.assertIn("no dejo leer", r.motivo_incompleta)
        self.assertTrue(r.ilegibles)


class TestArchivoModificado(BasePrueba):
    """Un original editado despues del respaldo tiene que volver a la
    cola. Antes el INSERT OR IGNORE lo daba por copiado para siempre."""

    def test_se_vuelve_a_copiar_y_quedan_las_dos_versiones(self):
        ruta = self.archivo("a.jpg", 30000)
        self.escanear()
        self.copiar()

        escribir(ruta, 45000)                  # el usuario lo edito
        os.utime(ruta, (2000000000, 2000000000))
        escaneo = self.escanear()
        self.assertEqual(escaneo.actualizados, 1)

        self.copiar()
        self.assertEqual(self.copiados(),
                         ["Fotos/a.jpg", "Fotos/a_2.jpg"],
                         "tienen que quedar las dos versiones")
        self.assertTrue(motor.revisar(self.destino).completa)

    def test_si_no_cambio_no_se_vuelve_a_copiar(self):
        self.archivo("a.jpg", 30000)
        self.escanear()
        self.copiar()
        self.assertEqual(self.escanear().actualizados, 0)
        self.assertEqual(self.copiar()["copiados"], 0)


class TestDaniadoQuedaJuntoAlBueno(BasePrueba):
    """Preferimos que sobre una copia repetida a que falte algo: al
    archivo daniado no se le toca ni un pelo."""

    def test_quedan_los_dos_y_el_reporte_lo_anota(self):
        self.archivo("a.jpg", 30000)
        self.escanear()
        self.copiar()
        copia = os.path.join(self.destino, "Fotos", "a.jpg")
        with open(copia, "r+b") as f:
            f.seek(100)
            f.write(b"DANIADO")

        r = motor.revisar(self.destino, profundo=True)
        motor.recuperar_faltantes(self.destino, r.problemas)
        resultado = self.copiar()

        self.assertEqual(self.copiados(),
                         ["Fotos/a.jpg", "Fotos/a_2.jpg"],
                         "no se borra ni se renombra el daniado")
        ruta = motor.escribir_reporte(self.destino, resultado)
        with open(ruta, encoding="utf-8") as f:
            texto = f.read()
        self.assertIn("APARECIERON DANIADAS", texto)
        self.assertIn("a.jpg", texto)
        self.assertTrue(motor.revisar(self.destino, profundo=True).completa)


class TestConservarCarpetasOriginales(BasePrueba):
    """El modo plano=False: la otra mitad del producto.

    Reconstruye el arbol original de la PC dentro de cada categoria,
    para quien prefiere reconocer sus carpetas de siempre.
    """

    def test_reconstruye_el_arbol_original(self):
        self.archivo("Trabajo/2024/informe.pdf", 30000)
        self.escanear()
        self.copiar(plano=False)
        copiados = self.copiados()
        self.assertEqual(len(copiados), 1)
        self.assertTrue(copiados[0].startswith("Documentos/"))
        self.assertTrue(copiados[0].endswith("Trabajo/2024/informe.pdf"),
                        "no conservo las carpetas: %s" % copiados[0])

    def test_dos_archivos_iguales_no_se_pisan_por_estar_en_carpetas_distintas(self):
        self.archivo("a/foto.jpg", 25000)
        self.archivo("b/foto.jpg", 26000)
        self.escanear()
        resultado = self.copiar(plano=False)
        self.assertEqual(resultado["copiados"], 2)
        self.assertEqual(resultado["renombrados"], 0,
                         "en este modo cada uno tiene su propia carpeta")
        self.assertEqual(len(self.copiados()), 2)

    def test_no_agrupa_albumes(self):
        for i in range(motor.UMBRAL_ALBUM + 2):
            self.archivo("Vacaciones/foto%d.jpg" % i, 30000)
        self.escanear()
        self.copiar(plano=False)
        for ruta in self.copiados():
            self.assertIn("Vacaciones", ruta)
            self.assertTrue(ruta.startswith("Fotos/"))

    def test_la_forma_elegida_queda_guardada(self):
        self.archivo("sub/a.jpg", 30000)
        self.archivo("sub/b.jpg", 30000)
        self.escanear()
        self.copiar(lote=1, plano=False, detener=_detener_despues_de(1))
        # Al continuar no se le pasa plano: tiene que recordar cual era,
        # o la copia quedaria mitad de una forma y mitad de la otra.
        self.copiar(plano=None)
        for ruta in self.copiados():
            self.assertIn("sub", ruta)

    def test_subcarpeta_destino_arma_bien_la_ruta(self):
        if os.name == "nt":
            self.assertEqual(motor._subcarpeta_destino("C:\\Users\\Ana"),
                             os.path.join("Disco_C", "Users", "Ana"))
        else:
            self.assertEqual(motor._subcarpeta_destino("/home/ana/fotos"),
                             os.path.join("raiz", "home", "ana", "fotos"))
            self.assertEqual(motor._subcarpeta_destino("/"), "raiz")


class TestCarpetasPersonales(BasePrueba):
    """Sostienen la opcion [2]. Un error en la tabla de idiomas hace
    desaparecer carpetas enteras del respaldo, en silencio."""

    def _perfil(self, *nombres):
        perfil = os.path.join(self.tmp, "perfil")
        for n in nombres:
            os.makedirs(os.path.join(perfil, n), exist_ok=True)
        return perfil

    def test_encuentra_el_escritorio_en_ingles_y_en_espanol(self):
        self.assertTrue(motor.carpeta_conocida(
            self._perfil("Desktop"), "Escritorio"))
        self.assertTrue(motor.carpeta_conocida(
            self._perfil("Escritorio"), "Escritorio"))

    def test_no_le_molestan_los_acentos_ni_las_mayusculas(self):
        perfil = self._perfil("IMÁGENES")
        self.assertTrue(motor.carpeta_conocida(perfil, "Imagenes"))

    def test_encuentra_lo_que_esta_dentro_de_onedrive(self):
        perfil = self._perfil(os.path.join("OneDrive", "Documentos"))
        hallada = motor.carpeta_conocida(perfil, "Documentos")
        self.assertTrue(hallada)
        self.assertIn("OneDrive", hallada)

    def test_devuelve_none_si_no_esta(self):
        self.assertIsNone(motor.carpeta_conocida(
            self._perfil("Recetas"), "Escritorio"))


class TestCambiarDeDestino(BasePrueba):
    """Cuando no entra en un disco, se puede elegir otro sin tener que
    volver a revisar la computadora entera."""

    def test_se_lleva_lo_encontrado_sin_reescanear(self):
        for i in range(6):
            self.archivo("f%d.jpg" % i, 30000)
        self.escanear()
        otro = os.path.join(self.tmp, "otro_disco")

        motor.clonar_indice(self.destino, otro)

        pend, bytes_pend = motor.totales_pendientes(otro)
        self.assertEqual(pend, 6)
        self.assertGreater(bytes_pend, 0)
        self.assertEqual(motor.origenes_guardados(otro),
                         [self.origen], "se perdio de donde salia la copia")

        motor.copiar(otro, plano=True)
        self.assertTrue(motor.revisar(otro).completa)

    def test_lo_ya_copiado_vuelve_a_la_cola(self):
        self.archivo("a.jpg", 30000)
        self.escanear()
        self.copiar()
        otro = os.path.join(self.tmp, "otro_disco")

        motor.clonar_indice(self.destino, otro)

        # En el destino nuevo todavia no hay nada: lo copiado apunta al
        # viejo, asi que tiene que volver a la cola.
        self.assertEqual(motor.totales_pendientes(otro)[0], 1)
        motor.copiar(otro)
        self.assertTrue(motor.revisar(otro).completa)
        # Y el original nunca se toco.
        self.assertTrue(os.path.exists(os.path.join(self.origen, "a.jpg")))

    def test_indice_vacio(self):
        self.archivo("a.jpg", 30000)
        self.escanear()
        self.assertTrue(motor.indice_vacio(self.destino))
        self.copiar()
        self.assertFalse(motor.indice_vacio(self.destino))


class TestPreguntaSiNo(unittest.TestCase):
    """Solo y o n, en cualquier idioma. Nunca s/n."""

    def setUp(self):
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
            os.path.abspath(__file__))), "sistema"))
        import consola
        self.consola = consola
        self.original_preguntar = consola.preguntar
        self.original_error = consola.error
        self.errores = []
        consola.error = lambda txt: self.errores.append(txt)

    def tearDown(self):
        self.consola.preguntar = self.original_preguntar
        self.consola.error = self.original_error

    def _guion(self, *valores):
        """Responde una cosa distinta en cada pregunta."""
        self.mostrado = []
        cola = list(valores)

        def falso(msg, opciones=None, defecto=None):
            self.mostrado.append(msg)
            return cola.pop(0) if cola else "n"
        self.consola.preguntar = falso

    def test_muestra_y_n_y_nunca_s_n(self):
        self._guion("y")
        self.consola.si_no("¿Seguimos?")
        self.assertIn("[y/n]", self.mostrado[0])
        self.assertNotIn("[s/n]", self.mostrado[0])

    def test_acepta_la_y(self):
        for valor in ("y", "Y", " y ", "yes", "YES"):
            self._guion(valor)
            self.assertTrue(self.consola.si_no("¿?"), "rechazo %r" % valor)

    def test_acepta_la_n(self):
        for valor in ("n", "N", "no", "NO"):
            self._guion(valor)
            self.assertFalse(self.consola.si_no("¿?"), "no acepto %r" % valor)

    def test_la_s_no_vale_pero_no_se_toma_como_un_no(self):
        # Lo importante: tomar la "s" como un no en silencio cancelaria
        # una copia que la persona queria hacer. Se vuelve a preguntar.
        self._guion("s", "y")
        self.assertTrue(self.consola.si_no("¿Empezamos?"))
        self.assertEqual(len(self.mostrado), 2, "no volvio a preguntar")
        self.assertTrue(self.errores, "no aviso que la s no vale")

    def test_cualquier_cosa_vuelve_a_preguntar(self):
        self._guion("dale", "obvio", "n")
        self.assertFalse(self.consola.si_no("¿?"))
        self.assertEqual(len(self.mostrado), 3)

    def test_ctrl_c_es_que_no(self):
        self._guion(None)
        self.assertFalse(self.consola.si_no("¿?"))


class TestOriginalesBorrados(BasePrueba):
    """Si el usuario borra un original DESPUÉS del respaldo, no falta
    nada: ya no hay qué copiar."""

    def test_si_ya_estaba_copiado_no_pasa_nada(self):
        """El original desapareció pero la copia está: es exactamente
        para lo que sirve el programa."""
        self.archivo("a.jpg", 30000)
        self.escanear()
        self.copiar()
        os.remove(os.path.join(self.origen, "a.jpg"))
        r = motor.revisar(self.destino)
        self.assertTrue(r.completa)
        self.assertEqual(r.faltan, 0)

    def test_un_pendiente_sin_original_no_es_un_faltante(self):
        """Se escaneó, el usuario borró el archivo antes de que se
        copiara. No hay nada que copiar ni nada roto."""
        self.archivo("a.jpg", 30000)
        self.archivo("b.jpg", 30000)
        self.escanear()
        os.remove(os.path.join(self.origen, "a.jpg"))
        self.copiar()               # a.jpg da error, b.jpg se copia

        r = motor.revisar(self.destino)
        self.assertEqual(r.perdidos, 1)
        self.assertEqual(r.faltan, 0)
        self.assertTrue(r.sin_fallas,
                        "un original borrado no es un fallo de la copia")

    def test_revisar_desde_cero_no_se_queda_en_un_bucle(self):
        """Antes decía 'faltan N' para siempre y ninguna opción del
        menú podía arreglarlo: se volvían a poner en la cola, fallaban
        al copiar, y vuelta a empezar."""
        for i in range(5):
            self.archivo("f%d.jpg" % i, 30000)
        self.escanear()
        self.copiar()
        for i in range(3):
            os.remove(os.path.join(self.origen, "f%d.jpg" % i))

        for vuelta in range(3):
            r = motor.revisar_desde_cero(self.destino)
            self.assertEqual(r["para_copiar"], 0,
                             "vuelta %d: sigue queriendo copiar lo que "
                             "ya no existe" % vuelta)
            self.assertEqual(r["faltaban"], 0)

    def test_la_copia_de_lo_borrado_se_conserva(self):
        """Es justamente para lo que sirve un respaldo."""
        self.archivo("importante.pdf", 30000)
        self.escanear()
        self.copiar()
        os.remove(os.path.join(self.origen, "importante.pdf"))
        motor.revisar_desde_cero(self.destino)
        self.assertIn("Documentos/importante.pdf", self.copiados())


class TestLecturaSinEscritura(BasePrueba):
    """Mirar la lista de respaldos no puede modificarlos."""

    def _indices(self):
        return sorted(n for n in os.listdir(self.destino)
                      if n.startswith(motor.NOMBRE_INDICE))

    def test_leer_el_estado_no_toca_un_solo_byte(self):
        """Ojo: el modo 'ro' de sqlite NO alcanza. Con la base en modo
        WAL igual crea los archivos -wal y -shm al lado."""
        self.archivo("a.jpg")
        self.escanear()
        self.copiar()
        antes = self._indices()
        motor.estado_copia(self.destino)
        self.assertEqual(self._indices(), antes,
                         "leer el estado creó archivos nuevos")

    def test_dice_cuando_no_pudo_leer(self):
        """Informar cero cuando en realidad no se sabe es el mismo
        pecado que el programa evita en todas las demás pantallas."""
        _d, _b, legible = motor.estado_copia(
            os.path.join(self.tmp, "no_existe"))
        self.assertFalse(legible)

        self.archivo("a.jpg")
        self.escanear()
        self.copiar()
        _d, _b, legible = motor.estado_copia(self.destino)
        self.assertTrue(legible)

    def test_una_base_rota_no_rompe_ni_deja_nada_abierto(self):
        os.makedirs(self.destino, exist_ok=True)
        with open(os.path.join(self.destino, motor.NOMBRE_INDICE), "wb") as f:
            f.write(b"esto no es una base de datos")
        _d, _b, legible = motor.estado_copia(self.destino)
        self.assertFalse(legible)
        self.assertIsNone(motor.abrir_indice_lectura(self.destino))


class TestErroresYFaltantes(BasePrueba):
    """Un archivo que ya falló por permisos no es lo mismo que uno que
    simplemente falta: reintentarlo sin cambiar nada vuelve a fallar."""

    def setUp(self):
        super().setUp()
        if os.name == "nt" or os.geteuid() == 0:
            self.skipTest("los permisos POSIX no aplican aca")

    def test_se_cuentan_aparte_y_dicen_el_motivo(self):
        self.archivo("ok.jpg")
        secreto = self.archivo("secreto.jpg")
        self.escanear()
        os.chmod(secreto, 0o000)
        try:
            self.copiar()
        finally:
            os.chmod(secreto, 0o644)

        r = motor.revisar(self.destino)
        self.assertEqual(r.con_error, 1)
        self.assertEqual(r.faltan, 1)
        tipo, _ruta, _fid = r.problemas[0]
        self.assertTrue(tipo.startswith("ERROR"))
        self.assertIn("permiso", tipo)

    def test_si_se_arregla_el_permiso_se_recupera(self):
        secreto = self.archivo("secreto.jpg")
        self.escanear()
        os.chmod(secreto, 0o000)
        try:
            self.copiar()
        finally:
            os.chmod(secreto, 0o644)

        r = motor.revisar(self.destino)
        motor.recuperar_faltantes(self.destino, r.problemas)
        self.copiar()
        self.assertTrue(motor.revisar(self.destino).completa)


class TestUtilidades(unittest.TestCase):

    def test_humano(self):
        self.assertEqual(motor.humano(0), "0.0 B")
        self.assertEqual(motor.humano(1536), "1.5 KB")
        self.assertEqual(motor.humano(None), "0.0 B")
        self.assertTrue(motor.humano(5 * 1024 ** 4).endswith("TB"))

    def test_es_subruta_no_se_confunde_por_el_nombre(self):
        self.assertTrue(motor.es_subruta("/datos/fotos", "/datos"))
        self.assertTrue(motor.es_subruta("/datos", "/datos"))
        self.assertFalse(motor.es_subruta("/datos_viejos", "/datos"))

    def test_cada_extension_pertenece_a_una_sola_categoria(self):
        total = sum(len(v) for v in motor.CATEGORIAS.values())
        self.assertEqual(total, len(motor.MAPA_EXT),
                         "hay una extension repetida en dos categorias")

    def test_limpiar_nombre_saca_caracteres_prohibidos(self):
        self.assertNotIn(":", motor._limpiar_nombre('Viaje: Cancun'))
        self.assertNotIn("/", motor._limpiar_nombre("a/b"))
        self.assertTrue(motor._limpiar_nombre("..."))

    def test_encuentra_montajes_de_linux_dentro_del_usuario(self):
        """Linux monta normalmente en /run/media/ana/USB, dos niveles
        por debajo. Devolver /run/media/ana no sirve: no es un montaje
        y el escaneo evita cruzar al USB que vive adentro."""
        # Aunque se finja os.name="posix", os.path sigue siendo ntpath
        # cuando esta prueba corre en Windows. Construir las rutas con el
        # mismo os.path que usa el motor mantiene coherente la simulacion.
        usuario = os.path.join("/media", "ana")
        memoria = os.path.join(usuario, "MEMORIA")
        directorios = {
            "/Volumes", "/media", usuario, memoria,
            "/mnt", "/run/media",
        }

        def listar(ruta):
            return {
                "/Volumes": [],
                "/media": ["ana"],
                usuario: ["MEMORIA"],
                "/mnt": [],
                "/run/media": [],
            }.get(ruta, [])

        with mock.patch.object(os, "name", "posix"), \
                mock.patch.object(os.path, "isdir",
                                  side_effect=lambda p: p in directorios), \
                mock.patch.object(os, "listdir", side_effect=listar), \
                mock.patch.object(os.path, "ismount",
                                  side_effect=lambda p:
                                  p == memoria):
            discos = motor.discos_disponibles()

        self.assertIn(memoria, discos)
        self.assertNotIn(usuario, discos)


class TestDestinoNoEscribible(BasePrueba):

    def setUp(self):
        super().setUp()
        if os.name == "nt" or os.geteuid() == 0:
            self.skipTest("los permisos POSIX no aplican aca")

    def test_da_un_error_entendible(self):
        os.makedirs(self.destino)
        os.chmod(self.destino, 0o500)
        try:
            with self.assertRaises(motor.DestinoNoEscribible):
                motor.abrir_indice(self.destino)
        finally:
            os.chmod(self.destino, 0o700)


def _detener_despues_de(n_tandas):
    """Callback que pide cortar despues de n consultas."""
    estado = {"n": 0}

    def detener():
        estado["n"] += 1
        return estado["n"] > n_tandas
    return detener


if __name__ == "__main__":
    unittest.main(verbosity=2)
