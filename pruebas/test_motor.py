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

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "sistema"))

import motor  # noqa: E402


def escribir(ruta, tamano):
    """Crea un archivo con contenido de relleno del tamano pedido."""
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "wb") as f:
        f.write(b"x" * tamano)
    return ruta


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
                if n.endswith(".db") or n == "REPORTE.txt":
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
        with open(motor.__file__, encoding="utf-8") as f:
            fuente = f.read()
        for peligrosa in ("shutil.move(", "shutil.rmtree(", "os.unlink("):
            self.assertNotIn(peligrosa, fuente,
                             "motor.py no deberia poder borrar ni mover")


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
        conteo, _ = motor.estado_copia(self.destino)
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

        real = shutil.copy2
        llamadas = {"n": 0}

        def copy2_que_se_llena(src, dst, **kw):
            llamadas["n"] += 1
            if llamadas["n"] > 3:
                raise OSError(errno.ENOSPC, "No space left on device")
            return real(src, dst, **kw)

        shutil.copy2 = copy2_que_se_llena
        try:
            resultado = self.copiar()
        finally:
            shutil.copy2 = real

        self.assertTrue(resultado["sin_espacio"])
        self.assertEqual(resultado["copiados"], 3)
        self.assertEqual(resultado["errores"], 1,
                         "deberia cortar al primer ENOSPC, no seguir")

    def test_lo_copiado_sigue_sirviendo(self):
        for i in range(10):
            self.archivo("f%d.pdf" % i, 30000)
        self.escanear()
        real = shutil.copy2
        llamadas = {"n": 0}

        def copy2_que_se_llena(src, dst, **kw):
            llamadas["n"] += 1
            if llamadas["n"] > 2:
                raise OSError(errno.ENOSPC, "No space left on device")
            return real(src, dst, **kw)

        shutil.copy2 = copy2_que_se_llena
        try:
            self.copiar()
        finally:
            shutil.copy2 = real

        ok, faltan, distintos, _ = motor.verificar(self.destino)
        self.assertEqual((ok, faltan, distintos), (2, 0, 0))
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

        conteo, _ = motor.estado_copia(self.destino)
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
        ok, faltan, distintos, problemas = motor.verificar(self.destino)
        self.assertEqual((ok, faltan, distintos), (0, 1, 0))
        self.assertEqual(problemas[0][0], "FALTA")

    def test_verificacion_profunda_detecta_contenido_cambiado(self):
        self.archivo("a.jpg", 30000)
        self.escanear()
        self.copiar()
        copia = os.path.join(self.destino, "Fotos", "a.jpg")
        with open(copia, "r+b") as f:
            f.write(b"ROTO")
        ok, faltan, distintos, _ = motor.verificar(self.destino, profundo=True)
        self.assertEqual((ok, faltan, distintos), (0, 0, 1))
        # El control rapido, que solo mira el peso, no puede verlo:
        self.assertEqual(motor.verificar(self.destino)[0], 1)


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
