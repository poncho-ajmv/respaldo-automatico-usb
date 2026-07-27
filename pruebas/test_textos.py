# -*- coding: utf-8 -*-
"""
Pruebas de los idiomas  -  SEGURIDAD DOCUMENTOS
============================================================
Lo que se comprueba acá no es la calidad de la traducción, que eso
lo tiene que mirar una persona. Se comprueba lo que sí puede fallar
solo: que no falte ninguna frase, que los %s y %d coincidan, y que
la regla del [y/n] no se rompa nunca.

Copyright (C) 2026  poncho_ajmv
Publicado bajo GNU General Public License v2.0 (ver LICENSE).
"""

import ast
import os
import re
import unittest

SISTEMA = os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "sistema")
import sys  # noqa: E402
sys.path.insert(0, SISTEMA)

import textos  # noqa: E402

MARCADORES = re.compile(r"%[-+ #0]*[\d.]*[a-zA-Z]")


def literales_de_motor():
    """Textos que nacen en motor.py y se traducen al mostrarlos.

    Son los mensajes de las excepciones y los motivos de error: viajan
    como dato hasta la interfaz, que los pasa por t(str(e)). Como no
    aparecen escritos dentro de un t("..."), hay que buscarlos aparte
    para que no figuren como traducciones sin usar.
    """
    with open(os.path.join(SISTEMA, "motor.py"), encoding="utf-8") as f:
        arbol = ast.parse(f.read())
    return {n.value for n in ast.walk(arbol)
            if isinstance(n, ast.Constant) and isinstance(n.value, str)}


def textos_envueltos():
    """Todas las frases que el programa pasa por t()."""
    encontrados = []
    for nombre in ("interfaz.py", "consola.py"):
        with open(os.path.join(SISTEMA, nombre), encoding="utf-8") as f:
            arbol = ast.parse(f.read())
        for n in ast.walk(arbol):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) \
                    and n.func.id == "t" and n.args:
                a = n.args[0]
                if isinstance(a, ast.Constant) and isinstance(a.value, str):
                    encontrados.append((nombre, a.lineno, a.value))
    return encontrados


class TestTraducciones(unittest.TestCase):

    def setUp(self):
        self.envueltos = textos_envueltos()

    def test_hay_textos_envueltos(self):
        self.assertGreater(len(self.envueltos), 200,
                           "se perdieron las llamadas a t()")

    def test_no_falta_ninguna_traduccion(self):
        faltan = sorted({v for _a, _l, v in self.envueltos
                         if v not in textos.INGLES})
        self.assertEqual(faltan, [], "sin traducir al ingles:\n  " +
                         "\n  ".join(repr(f) for f in faltan[:20]))

    def test_los_marcadores_de_formato_coinciden(self):
        """Si el %d de un lado no está del otro, el programa revienta
        justo cuando muestra ese mensaje."""
        malos = []
        for es, en in textos.INGLES.items():
            if MARCADORES.findall(es) != MARCADORES.findall(en):
                malos.append("%r -> %r" % (es, en))
        self.assertEqual(malos, [], "marcadores distintos:\n  " +
                         "\n  ".join(malos))

    def test_ninguna_traduccion_quedo_vacia(self):
        vacias = [k for k, v in textos.INGLES.items() if not v.strip()]
        self.assertEqual(vacias, [])

    def test_no_sobran_entradas_sin_usar(self):
        """Una entrada que ya no usa nadie es una que quedó vieja y
        confunde al que traduce el próximo idioma."""
        usados = {v for _a, _l, v in self.envueltos} | literales_de_motor()
        # Los textos de motor.py que se muestran tal cual y los nombres
        # de estado no pasan por t(); se listan aparte.
        # La unica excepcion: la etiqueta bilingue del menu, que tiene
        # que poder encontrar alguien que no lee castellano.
        # NADA MAS entra en esta lista. Cuando tenia cuatro entradas
        # mas, tapaba cuatro llamadas a t() que faltaban de verdad.
        permitidos = {"Idioma / Language"}
        sobran = sorted(set(textos.INGLES) - usados - permitidos)
        self.assertEqual(sobran, [], "traducciones que no usa nadie:\n  " +
                         "\n  ".join(repr(s) for s in sobran[:20]))


class TestReglaDelYN(unittest.TestCase):
    """El [y/n] es igual en todos los idiomas. No se negocia."""

    def test_no_existe_s_n_en_ningun_lado(self):
        for nombre in ("interfaz.py", "consola.py", "textos.py"):
            with open(os.path.join(SISTEMA, nombre), encoding="utf-8") as f:
                fuente = f.read()
            # el comentario que explica la regla puede nombrarlo
            fuente = "\n".join(l for l in fuente.split("\n")
                               if not l.strip().startswith("#"))
            self.assertNotIn("[s/n]", fuente,
                             "%s trae un [s/n]: tiene que ser [y/n]" % nombre)

    def test_el_marcador_no_se_traduce(self):
        for tabla in textos.TRADUCCIONES.values():
            for es, en in tabla.items():
                self.assertNotIn("[s/n]", en)
                if "[y/n]" in es:
                    self.assertIn("[y/n]", en)


class TestConsolaDeWindows(unittest.TestCase):
    """Ningún texto puede traer un carácter que Windows no sepa escribir.

    La consola de Windows en castellano trabaja en cp850. Cuando la
    salida no va a una ventana sino a una tubería o a un archivo —que es
    como corren las pruebas automáticas— Python usa esa página de
    códigos, y un carácter que no esté en la tabla no se ve raro: tumba
    el programa entero con UnicodeEncodeError, a mitad de un menú.

    Pasó con la flecha  ←  (U+2190), que no existe ni en cp850 ni en
    cp1252. Por eso la flecha ya no vive en el diccionario: la pone
    consola.flecha(), que la cambia por "<--" cuando no entra.
    """

    def test_ninguna_frase_se_sale_de_cp850(self):
        for idioma, tabla in textos.TRADUCCIONES.items():
            for es, en in tabla.items():
                for frase in (es, en):
                    try:
                        frase.encode("cp850")
                    except UnicodeEncodeError as e:
                        self.fail(
                            "en %s, %r no se puede escribir en una consola "
                            "de Windows: %r" % (idioma, frase,
                                                frase[e.start:e.end]))

    def test_la_flecha_se_degrada_sola(self):
        import io

        import consola
        original = sys.stdout
        abiertos = []
        try:
            for codificacion, esperada in (("utf-8", "←"), ("cp850", "<--")):
                sys.stdout = io.TextIOWrapper(io.BytesIO(),
                                              encoding=codificacion)
                abiertos.append(sys.stdout)
                self.assertEqual(consola.flecha(), esperada)
            sys.stdout = None            # pytest y compañía a veces lo dejan así
            self.assertEqual(consola.flecha(), "←")
        finally:
            sys.stdout = original
            for f in abiertos:
                f.close()


class TestIdioma(unittest.TestCase):

    def setUp(self):
        self.original = textos._idioma

    def tearDown(self):
        textos._idioma = self.original

    def test_en_castellano_devuelve_el_texto_tal_cual(self):
        textos._idioma = "es"
        self.assertEqual(textos.t("¿Arrancamos?"), "¿Arrancamos?")

    def test_en_ingles_traduce(self):
        textos._idioma = "en"
        self.assertEqual(textos.t("¿Arrancamos?"), "Shall we start?")

    def test_lo_que_falta_cae_en_castellano_y_no_rompe(self):
        textos._idioma = "en"
        suelto = "Una frase que nadie tradujo todavía"
        self.assertEqual(textos.t(suelto), suelto)

    def test_texto_vacio(self):
        textos._idioma = "en"
        self.assertEqual(textos.t(""), "")

    def test_detecta_el_idioma_del_sistema(self):
        for valor, esperado in (("es_AR.UTF-8", "es"), ("es", "es"),
                                ("en_US.UTF-8", "en"), ("fr_FR", "en")):
            previos = {}
            for v in ("LC_ALL", "LC_MESSAGES", "LANG", "LANGUAGE"):
                previos[v] = os.environ.pop(v, None)
            os.environ["LANG"] = valor
            try:
                if os.name != "nt":
                    self.assertEqual(textos.idioma_del_sistema(), esperado,
                                     "con LANG=%s" % valor)
            finally:
                os.environ.pop("LANG", None)
                for v, p in previos.items():
                    if p is not None:
                        os.environ[v] = p

    def test_cada_idioma_se_nombra_en_su_idioma(self):
        """Asi es como se agrega un tercero sin tocar nada mas."""
        nombres = dict(textos.IDIOMAS)
        self.assertEqual(nombres["es"], "Español")
        self.assertEqual(nombres["en"], "English")
        for idioma_actual in ("es", "en"):
            textos._idioma = idioma_actual
            for codigo, nombre in textos.IDIOMAS:
                self.assertEqual(textos.nombre_del_idioma(codigo), nombre)

    def test_todos_los_idiomas_tienen_su_diccionario(self):
        for codigo, _nombre in textos.IDIOMAS:
            if codigo != textos.CASTELLANO:
                self.assertIn(codigo, textos.TRADUCCIONES,
                              "el idioma %s no tiene traducciones" % codigo)

    def test_el_idioma_guardado_se_lee_al_arrancar(self):
        """El hueco por el que se colo el peor bug del proyecto.

        Al cambiar la forma de IDIOMAS, _leer_guardado() quedo
        desempaquetando tres valores de una tupla de dos. Como el
        archivo solo existe DESPUES de que alguien cambia el idioma,
        ninguna prueba lo tocaba: elegir ingles y volver a abrir el
        programa lo dejaba muerto para siempre, y encima el manejador
        de errores se caia con el mismo error.
        """
        ruta = os.path.join(SISTEMA, textos.ARCHIVO_IDIOMA)
        previo = None
        if os.path.exists(ruta):
            with open(ruta, encoding="utf-8") as f:
                previo = f.read()
        try:
            for codigo, _nombre in textos.IDIOMAS:
                with open(ruta, "w", encoding="utf-8") as f:
                    f.write(codigo)
                textos._idioma = None
                self.assertEqual(textos.idioma(), codigo)
        finally:
            os.remove(ruta)
            if previo is not None:
                with open(ruta, "w", encoding="utf-8") as f:
                    f.write(previo)
            textos._idioma = None

    def test_un_archivo_de_idioma_roto_no_rompe_el_programa(self):
        ruta = os.path.join(SISTEMA, textos.ARCHIVO_IDIOMA)
        try:
            for basura in ("", "klingon", "\x00\x01binario", "es\nen"):
                with open(ruta, "w", encoding="utf-8") as f:
                    f.write(basura)
                textos._idioma = None
                self.assertIn(textos.idioma(), textos.codigos(),
                              "con %r no eligio un idioma valido" % basura)
                self.assertTrue(textos.t("¿Arrancamos?"))
        finally:
            if os.path.exists(ruta):
                os.remove(ruta)
            textos._idioma = None

    def test_ni_t_ni_idioma_pueden_lanzar_una_excepcion(self):
        """Las usa el manejador de errores del programa: si fallan, el
        usuario ve la ventana cerrarse sola."""
        original = textos.TRADUCCIONES
        try:
            textos.TRADUCCIONES = None      # lo peor que puede pasar
            textos._idioma = "en"
            self.assertEqual(textos.t("¿Arrancamos?"), "¿Arrancamos?")
        finally:
            textos.TRADUCCIONES = original
            textos._idioma = None

    def test_no_hay_claves_repetidas_en_el_diccionario(self):
        """Python se queda con la ultima y no avisa: el dia que las dos
        traducciones difieran, el error es invisible."""
        import ast as _ast
        with open(os.path.join(SISTEMA, "textos.py"), encoding="utf-8") as f:
            arbol = _ast.parse(f.read())
        for n in _ast.walk(arbol):
            if not isinstance(n, _ast.Dict):
                continue
            claves = [c.value for c in n.keys
                      if isinstance(c, _ast.Constant) and isinstance(c.value, str)]
            repetidas = sorted({c for c in claves if claves.count(c) > 1})
            self.assertEqual(repetidas, [], "claves repetidas:\n  " +
                             "\n  ".join(repr(r) for r in repetidas))


if __name__ == "__main__":
    unittest.main(verbosity=2)
