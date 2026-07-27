# -*- coding: utf-8 -*-
"""
Pruebas de interfaz.py  -  SEGURIDAD DOCUMENTOS
============================================================
Acá vivió casi todo lo que se rompió: el filtro de tipos que dejaba
cero archivos, la carpeta vacía que quedaba en el Escritorio, las
pantallas que se iban a cualquier lado.

Probar pantallas parece difícil pero no lo es: se reemplazan las tres
funciones que hablan con el usuario (preguntar, si_no, pausa) por
otras que devuelven un guion de teclas, y después se mira que el
estado haya quedado como corresponde. Nada de esto abre una ventana.

Copyright (C) 2026  poncho_ajmv
Publicado bajo GNU General Public License v2.0 (ver LICENSE).
"""

import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "sistema"))

import consola    # noqa: E402
import interfaz   # noqa: E402
import motor      # noqa: E402


class Pantalla(unittest.TestCase):
    """Base: silencia la pantalla y responde con un guion de teclas."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="pruebas_interfaz_")
        self.origen = os.path.join(self.tmp, "origen")
        self.destino = os.path.join(self.tmp, "destino")
        os.makedirs(self.origen)

        self.guion = []
        self.preguntado = []
        self._originales = {
            "preguntar": consola.preguntar,
            "si_no": consola.si_no,
            "pausa": consola.pausa,
            "banner": consola.banner,
            "libre": motor.espacio_libre,
            # Varias pruebas la parchean. Sin restaurarla, la siguiente
            # clase hereda un lambda que apunta a un temporal ya
            # borrado, y la suite empieza a depender del orden.
            "elegir_destino": interfaz.elegir_destino,
        }

        def preguntar(msg, opciones=None, defecto=None):
            self.preguntado.append(msg)
            return self.guion.pop(0) if self.guion else "0"

        def si_no(msg, defecto="y"):
            self.preguntado.append(msg)
            r = self.guion.pop(0) if self.guion else "n"
            return r is not None and r[:1].lower() == "y"

        for nombre, fn in (("preguntar", preguntar), ("si_no", si_no),
                           ("pausa", lambda m=None: None),
                           ("banner", lambda: None)):
            setattr(consola, nombre, fn)
            setattr(interfaz.ui, nombre, fn)

        # A propósito en cp850 y no en UTF-8: es la página de códigos de
        # una consola de Windows en castellano, y la salida de las
        # pruebas de Windows va a una tubería, donde Python usa la
        # página de códigos en vez de escribir por la API de consola.
        # Así, cualquier carácter que Windows no pueda escribir revienta
        # acá, en Mac y en Linux, y no tres días después en un pendrive
        # ajeno. (Pasó: la flecha ← tiraba abajo doce pruebas.)
        self._salida = sys.stdout
        sys.stdout = open(os.devnull, "w", encoding="cp850", errors="strict")

    def tearDown(self):
        sys.stdout.close()
        sys.stdout = self._salida
        for nombre in ("preguntar", "si_no", "pausa", "banner"):
            setattr(consola, nombre, self._originales[nombre])
            setattr(interfaz.ui, nombre, self._originales[nombre])
        motor.espacio_libre = self._originales["libre"]
        interfaz.elegir_destino = self._originales["elegir_destino"]
        shutil.rmtree(self.tmp, ignore_errors=True)

    # --- ayudas ---

    def teclas(self, *valores):
        self.guion[:] = list(valores)

    def archivo(self, relativo, tamano=30000):
        ruta = os.path.join(self.origen, relativo)
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        with open(ruta, "wb") as f:
            f.write(b"x" * tamano)
        return ruta

    def escanear(self):
        return motor.escanear([self.origen], self.destino)

    def sin_espacio(self, libres=1000):
        motor.espacio_libre = lambda p: libres


class TestResolverEspacio(Pantalla):
    """La pantalla que aparece cuando la copia no entra."""

    def setUp(self):
        super().setUp()
        self.archivo("a.jpg")
        self.archivo("b.pdf")
        self.escaneo = self.escanear()

    def test_si_entra_no_pregunta_nada(self):
        destino, filtro = interfaz.resolver_espacio(self.destino, self.escaneo)
        self.assertEqual(destino, self.destino)
        self.assertFalse(filtro)
        self.assertEqual(self.preguntado, [], "preguntó sin hacer falta")

    def test_cancelar_devuelve_none(self):
        self.sin_espacio()
        self.teclas("0")
        destino, _ = interfaz.resolver_espacio(self.destino, self.escaneo)
        self.assertIsNone(destino)

    def test_copiar_igual_sigue_con_el_mismo_destino(self):
        self.sin_espacio()
        self.teclas("3")
        destino, filtro = interfaz.resolver_espacio(self.destino, self.escaneo)
        self.assertEqual(destino, self.destino)
        self.assertFalse(filtro)

    def test_filtrar_deja_solo_lo_elegido(self):
        self.sin_espacio()
        # Elegir tipos, quedarse con el primero, y como sigue sin
        # entrar, copiar igual hasta donde entre.
        self.teclas("2", "1", "3")
        destino, filtro = interfaz.resolver_espacio(self.destino, self.escaneo)
        self.assertEqual(destino, self.destino)
        self.assertTrue(filtro)
        conteo, _b, _ok = motor.estado_copia(destino)
        self.assertEqual(conteo["pendiente"], 1)
        self.assertEqual(conteo["omitido"], 1)

    def test_si_despues_de_filtrar_entra_no_vuelve_a_preguntar(self):
        # Con espacio para uno solo: al quedarse con una categoría sale
        # del bucle sin insistir.
        motor.espacio_libre = lambda p: 40000
        self.teclas("2", "1")
        destino, filtro = interfaz.resolver_espacio(self.destino, self.escaneo)
        self.assertEqual(destino, self.destino)
        self.assertTrue(filtro)

    def test_filtrar_dos_veces_no_deja_cero_archivos(self):
        """El bug: cada filtro restaba sobre el anterior hasta dejar
        nada, y el escaneo entero se perdía."""
        self.sin_espacio()
        self.teclas("2", "1",          # primero solo Documentos
                    "2", "2",          # arrepentirse: ahora solo Fotos
                    "3")               # y copiar igual
        destino, _ = interfaz.resolver_espacio(self.destino, self.escaneo)
        self.assertIsNotNone(destino, "canceló todo")
        self.assertEqual(motor.totales_pendientes(destino)[0], 1)

    def test_mudarse_a_otro_lugar_se_lleva_lo_encontrado(self):
        otro = os.path.join(self.tmp, "otro_disco")
        interfaz.elegir_destino = lambda: otro
        self.sin_espacio()
        # el lugar nuevo sí tiene espacio
        motor.espacio_libre = lambda p: 1000 if "destino" in p else 10 ** 12
        self.teclas("1")
        destino, _ = interfaz.resolver_espacio(self.destino, self.escaneo)
        self.assertEqual(destino, otro)
        self.assertEqual(motor.totales_pendientes(otro)[0], 2,
                         "no se llevó lo que ya había encontrado")
        self.assertFalse(os.path.exists(self.destino),
                         "quedó la carpeta vieja vacía")


class TestElegirCategorias(Pantalla):

    def setUp(self):
        super().setUp()
        self.archivo("a.jpg")
        self.archivo("b.pdf")
        self.escaneo = self.escanear()

    def test_entrada_vacia_no_omite_nada(self):
        self.teclas("")
        interfaz.elegir_categorias(self.destino, self.escaneo.resumen)
        self.assertEqual(motor.estado_copia(self.destino)[0]["omitido"], 0)

    def test_numeros_invalidos_no_omiten_nada(self):
        self.teclas("99, abc, -1")
        interfaz.elegir_categorias(self.destino, self.escaneo.resumen)
        self.assertEqual(motor.estado_copia(self.destino)[0]["omitido"], 0)

    def test_acepta_espacios_y_varios_numeros(self):
        self.teclas(" 1 , 2 ")
        interfaz.elegir_categorias(self.destino, self.escaneo.resumen)
        self.assertEqual(motor.estado_copia(self.destino)[0]["omitido"], 0)


class TestRevisarCopia(Pantalla):
    """El bucle de pantallas de la opción [6]."""

    def preparar(self, n=3):
        for i in range(n):
            self.archivo("f%d.jpg" % i)
        self.escanear()
        motor.copiar(self.destino, plano=True)

    def test_si_esta_completa_sale_sin_dar_vueltas(self):
        self.preparar()
        self.teclas("0")               # "listo, volver al menú"
        interfaz.revisar_copia(self.destino)
        self.assertEqual(len(self.preguntado), 1)

    def test_copiar_los_que_faltan_y_salir(self):
        self.preparar()
        os.remove(os.path.join(self.destino, "Fotos", "f0.jpg"))
        self.teclas("1",               # copiar de nuevo los que faltan
                    "0")               # ya completa: volver al menú
        interfaz.revisar_copia(self.destino)
        self.assertTrue(motor.revisar(self.destino).completa)

    def test_volver_a_revisar_no_se_cuelga(self):
        """La opción que recalcula: si el contrato estuviera mal, el
        bucle giraría para siempre o se iría a cualquier lado."""
        self.preparar()
        os.remove(os.path.join(self.destino, "Fotos", "f0.jpg"))
        self.teclas("3", "0")          # volver a revisar, después salir
        interfaz.revisar_copia(self.destino)
        self.assertGreaterEqual(len(self.preguntado), 2)

    def test_ctrl_c_en_el_menu_sale(self):
        self.preparar()
        os.remove(os.path.join(self.destino, "Fotos", "f0.jpg"))
        self.teclas(None)              # None es lo que devuelve un Ctrl+C
        interfaz.revisar_copia(self.destino)

    def test_todas_las_pantallas_devuelven_el_par_del_contrato(self):
        """Si alguna vuelve a devolver un objeto suelto o un texto, el
        bucle deja de entenderla."""
        self.preparar()
        revision = motor.revisar(self.destino)
        self.teclas("0")
        r = interfaz.pantalla_todo_completo(self.destino, revision)
        self.assertIsInstance(r, tuple)
        self.assertEqual(len(r), 2)
        self.assertIn(r[0], (interfaz.SEGUIR, interfaz.SALIR))

        os.remove(os.path.join(self.destino, "Fotos", "f0.jpg"))
        revision = motor.revisar(self.destino)
        self.teclas("0")
        r = interfaz.menu_que_hacer(self.destino, revision)
        self.assertIsInstance(r, tuple)
        self.assertEqual(len(r), 2)
        self.assertIn(r[0], (interfaz.SEGUIR, interfaz.SALIR))


class TestFlujoCompleto(Pantalla):
    """El recorrido de punta a punta, como lo hace una persona."""

    def test_copiar_todo_y_que_no_quede_nada_raro(self):
        for i in range(4):
            self.archivo("f%d.jpg" % i)
        self.archivo("carta.pdf")
        interfaz.elegir_destino = lambda: self.destino
        self.teclas("y",               # ¿empezamos?
                    "0")               # revisión final: volver al menú
        interfaz.flujo([self.origen], automatico=True)

        self.assertTrue(motor.revisar(self.destino).completa)
        for _c, _s, archivos in os.walk(self.destino):
            for n in archivos:
                self.assertFalse(n.endswith(motor.SUFIJO_PARCIAL),
                                 "quedó un resto .enproceso")

    def test_cancelar_no_deja_una_carpeta_vacia_tirada(self):
        """Antes quedaba un SEGURIDAD/Respaldo_.../ con la base adentro
        cada vez que alguien se arrepentía."""
        self.archivo("a.jpg")
        interfaz.elegir_destino = lambda: self.destino
        self.teclas("n")               # ¿empezamos? -> no
        interfaz.flujo([self.origen], automatico=True)
        self.assertFalse(os.path.exists(self.destino),
                         "quedó la carpeta del respaldo cancelado")

    def test_solo_revisar_no_escribe_en_el_destino(self):
        self.archivo("a.jpg")
        interfaz.flujo([self.origen], solo_revisar=True)
        self.assertFalse(os.path.exists(self.destino))


class TestPerfilUsuario(unittest.TestCase):
    """Con sudo o como administrador, el respaldo tiene que ir al
    Escritorio de la persona, no al de root."""

    def setUp(self):
        self.previo = os.environ.pop("SUDO_USER", None)

    def tearDown(self):
        os.environ.pop("SUDO_USER", None)
        if self.previo is not None:
            os.environ["SUDO_USER"] = self.previo

    def test_sin_sudo_devuelve_la_casa_de_siempre(self):
        self.assertEqual(interfaz.perfil_usuario(),
                         os.path.expanduser("~"))

    def test_un_sudo_user_inexistente_no_rompe(self):
        os.environ["SUDO_USER"] = "usuario_que_no_existe_12345"
        self.assertEqual(interfaz.perfil_usuario(),
                         os.path.expanduser("~"))

    def test_sudo_user_root_se_ignora(self):
        os.environ["SUDO_USER"] = "root"
        self.assertEqual(interfaz.perfil_usuario(),
                         os.path.expanduser("~"))


class TestMenuPrincipal(Pantalla):

    def test_acepta_todas_las_opciones_que_muestra(self):
        for opcion in ("0", "1", "2", "3", "4", "5", "6", "7", "8"):
            self.teclas(opcion)
            self.assertEqual(interfaz.menu_principal(), opcion)

    def test_enter_solo_elige_la_recomendada(self):
        self.teclas("1")
        self.assertEqual(interfaz.menu_principal(), "1")


class TestNombresQueWindowsNoSabeEscribir(Pantalla):
    """Una carpeta en japonés no puede cortar un respaldo.

    Los textos del programa los controlamos nosotros; los nombres de
    archivo los pone el disco de la persona. En una consola de Windows
    —cp850— imprimir  写真  revienta con UnicodeEncodeError igual que
    reventaba la flecha, solo que en medio del escaneo y sin que nadie
    haya escrito nada raro: alcanza con tener una carpeta con un nombre
    en otro alfabeto en cualquier rincón del disco.

    Por eso el programa arranca llamando a blindar_salida(). Acá se hace
    lo mismo que hace el arranque, y después se copia de verdad.
    """

    def setUp(self):
        super().setUp()
        consola.blindar_salida()

    def test_copia_entera_con_nombres_de_otro_alfabeto(self):
        raros = ["写真.jpg", "Café ☕.jpg", "Résumé—2024.pdf", "Ελλάδα.png"]
        for nombre in raros:
            self.archivo(nombre)

        escaneo = self.escanear()
        self.assertEqual(escaneo.total_archivos, len(raros))

        # Las mismas funciones que dibujan el progreso en la pantalla
        # real, no unas de mentira.
        motor.copiar(self.destino, progreso=interfaz.mostrar_copia)
        interfaz.mostrar_escaneo(4, 4, 120000, os.path.join(self.origen, "写真"))

        copiados = []
        for raiz, _dirs, archivos in os.walk(self.destino):
            copiados.extend(archivos)
        for nombre in raros:
            self.assertIn(nombre, copiados, "no llegó %r" % nombre)


if __name__ == "__main__":
    unittest.main(verbosity=2)
