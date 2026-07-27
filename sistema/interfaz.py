# -*- coding: utf-8 -*-
"""
interfaz.py  -  SEGURIDAD DOCUMENTOS
============================================================
Las pantallas y el recorrido del programa. La logica de copia vive
en motor.py y el dibujo en consola.py.

Autor: poncho_ajmv
Copyright (C) 2026  poncho_ajmv
Publicado bajo GNU General Public License v2.0 (ver LICENSE).
"""

import os
import shutil
import sys
import tempfile
import traceback
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import consola as ui           # noqa: E402
import textos                  # noqa: E402
import motor                   # noqa: E402
from consola import C          # noqa: E402
from textos import t           # noqa: E402

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # Copia_USB
RAIZ = os.path.dirname(BASE)                                         # raiz de la USB
CARPETA_PRINCIPAL = "SEGURIDAD"
ES_MAC = sys.platform == "darwin"

# ------------------------------------------------------------------
#  El contrato de las pantallas de revision
# ------------------------------------------------------------------
#
# Todas las pantallas de la revision devuelven SIEMPRE lo mismo: un par
#
#     (SEGUIR, revision)  ->  mostra esta revision
#     (SEGUIR, None)      ->  volve a calcularla vos
#     (SALIR,  None)      ->  el usuario se quiere ir
#
# Antes cada una devolvia tres cosas distintas segun el caso: un objeto,
# None, o la palabra "salir". Andaba, pero quien la llamaba terminaba
# comparando un objeto contra un texto, y agregar una rama nueva ahi
# tenia todas las papeletas de salir mal sin que ninguna prueba se
# entere. Lo cubre pruebas/test_interfaz.py.
SEGUIR = "seguir"
SALIR = "salir"


def perfil_usuario() -> str:
    """
    Cuando el programa corre como administrador, el usuario 'real' es
    otro, y hay que encontrarlo: si no, "guardar en el Escritorio"
    guarda en el escritorio del administrador y la persona no encuentra
    nunca su respaldo.

    En Windows el lanzador .bat deja anotado cual era antes de elevar.
    En Mac y Linux, sudo deja el nombre en SUDO_USER.
    """
    # Linux y Mac con sudo: sin esto, expanduser("~") devuelve /root
    # y el respaldo termina en una carpeta que el usuario ni ve.
    sudo = os.environ.get("SUDO_USER")
    if sudo and sudo != "root":
        casa = os.path.expanduser("~" + sudo)
        if casa and not casa.startswith("~") and os.path.isdir(casa):
            return casa

    marca = os.path.join(BASE, "sistema", "_perfil.txt")
    try:
        if os.path.exists(marca):
            with open(marca, "r", encoding="utf-8", errors="ignore") as f:
                p = f.read().strip().strip('"')
            # Se borra apenas se lee: vive en la USB, y si quedara ahi
            # la proxima computadora leeria el perfil de la anterior.
            try:
                os.remove(marca)
            except OSError:
                pass
            if p and os.path.isdir(p):
                return p
    except OSError:
        pass
    return os.path.expanduser("~")


PERFIL = perfil_usuario()


def carpeta_escritorio() -> str:
    return motor.carpeta_conocida(PERFIL, "Escritorio") or PERFIL


def carpeta_descargas() -> str:
    return motor.carpeta_conocida(PERFIL, "Descargas") or PERFIL


def nombre_respaldo() -> str:
    return "Respaldo_" + datetime.now().strftime("%d-%m-%Y_%Hh%M")


def _libres(ruta: str) -> str:
    libre = motor.espacio_libre(ruta)
    return (C.GRIS + t("   (%s libres)") % motor.humano(libre) + C.R) if libre else ""


# ------------------------------------------------------------------
#  Menu
# ------------------------------------------------------------------

def menu_principal():
    ui.banner()
    print("  " + C.B + t("¿Qué querés hacer?") + C.R + "\n")
    print("    " + C.VERDE + C.B + "[1]" + C.R + "  " + C.B + t("COPIAR TODO") + C.R
          + "   " + C.VERDE
          + t("%s lo normal, empezá por acá") % ui.flecha() + C.R)
    ui.gris(t("       Busca en TODO el disco: nada se queda afuera."))
    print()
    print("    " + C.VERDE + "[2]" + C.R + t("  Copia rápida ")
          + C.GRIS + t("(solo las carpetas personales)") + C.R)
    ui.gris(t("       Escritorio, Documentos, Descargas, Imágenes, Videos,"))
    ui.gris(t("       Música, Escaneos, OneDrive, Dropbox y Google Drive."))
    print("    " + C.VERDE + "[3]" + C.R + t("  Elegir yo la carpeta a copiar"))
    print("    " + C.VERDE + "[4]" + C.R + t("  Solo revisar qué hay ")
          + C.GRIS + t("(no copia nada)") + C.R)
    print("    " + C.VERDE + "[5]" + C.R + t("  Continuar una copia que quedó a medias"))
    print("    " + C.VERDE + "[6]" + C.R + "  " + C.B
          + t("Revisar que no falte nada") + C.R + " "
          + C.GRIS + t("(controla una copia ya hecha)") + C.R)
    print("    " + C.VERDE + "[7]" + C.R + t("  Ayuda"))
    print("    " + C.VERDE + "[8]" + C.R + t("  Configuración") + " "
          + C.GRIS + t("(idioma)") + C.R)
    print("    " + C.ROJO + "[0]" + C.R + t("  Salir"))
    return ui.preguntar(t("Escribí el número y presioná ENTER ")
                        + C.GRIS + t("(ENTER = 1)") + C.R + ":",
                        ["0", "1", "2", "3", "4", "5", "6", "7", "8"], "1")


# ------------------------------------------------------------------
#  Elegir de donde copiar
# ------------------------------------------------------------------

def todos_los_discos():
    """Todos los discos de la maquina, menos la USB del programa."""
    discos = [d for d in motor.discos_disponibles()
              if os.path.abspath(d) != os.path.abspath(RAIZ)]
    ui.banner()
    ui.titulo(t("Se va a revisar todo esto"))
    for d in discos:
        print("    " + C.VERDE + "·" + C.R + " " + d + _libres(d))
    print()
    ui.gris(t("Se saltean las carpetas de Windows, los programas y"))
    ui.gris(t("los temporales. Esto puede tardar bastante en una"))
    ui.gris(t("computadora lenta: conviene dejarlo de noche."))
    if not ui.si_no(t("¿Arrancamos?")):
        return None
    return discos


def elegir_origen_disco():
    ui.banner()
    ui.titulo(t("¿De qué disco querés sacar los archivos?"))
    discos = motor.discos_disponibles()
    for i, d in enumerate(discos, 1):
        print("    " + C.VERDE + "[%d]" % i + C.R + "  " + d + _libres(d))
    print("    " + C.ROJO + "[0]" + C.R + t("  Volver"))
    r = ui.preguntar(t("Número del disco:"),
                     [str(i) for i in range(len(discos) + 1)])
    if r in (None, "0"):
        return None
    return [discos[int(r) - 1]]


def elegir_origen_manual():
    ui.banner()
    ui.titulo(t("Escribí la ruta de la carpeta que querés copiar"))
    ui.gris(t("  Ejemplo Windows:  C:\\Users\\Juan\\Documentos"))
    ui.gris(t("  Ejemplo Mac:      /Users/juan/Documents"))
    ui.gris(t("  Tip: podés arrastrar la carpeta hasta esta ventana."))
    ruta = ui.pedir_ruta(t("Ruta:"))
    return [ruta] if ruta else None


def elegir_origen_rapido():
    ui.banner()
    ui.titulo(t("Estas son las carpetas importantes que encontré"))
    encontradas = motor.carpetas_personales()
    if not encontradas:
        ui.error(t("No se encontraron carpetas personales."))
        ui.gris(t("Probá con la opción [1], que revisa el disco entero."))
        ui.pausa()
        return None

    usuario_actual = None
    for ruta, etiqueta, usuario in encontradas:
        if usuario != usuario_actual:
            usuario_actual = usuario
            print()
            print("  " + C.B + C.AZUL + t("Usuario: ") + usuario + C.R)
        print("    " + C.VERDE + "·" + C.R + " %-14s" % etiqueta
              + C.GRIS + ruta + C.R)

    print()
    ui.gris(t("Son %d carpetas de %d usuario(s).")
            % (len(encontradas), len(set(u for _, _, u in encontradas))))
    ui.gris(t("Se reconocen los nombres en español, inglés y otros"))
    ui.gris(t("idiomas (Escritorio/Desktop, Imágenes/Pictures...)."))
    print()
    ui.aviso(t("Ojo: lo que esté guardado FUERA de estas carpetas no"))
    ui.aviso(t("se va a copiar. Para no perder nada usá la opción [1]."))

    if not ui.si_no(t("¿Seguimos con estas?")):
        return None
    return [r for r, _e, _u in encontradas]


# ------------------------------------------------------------------
#  Elegir donde guardar
# ------------------------------------------------------------------

def elegir_destino():
    """Dos preguntas simples: ¿USB o computadora? y después dónde."""
    while True:
        ui.banner()
        ui.titulo(t("¿Dónde querés guardar la copia?"))
        print()
        print("    " + C.VERDE + "[1]" + C.R + "  " + C.B + t("En esta USB") + C.R
              + _libres(RAIZ))
        ui.gris(t("       Te la llevás puesta. Ideal si la PC anda mal."))
        print()
        print("    " + C.VERDE + "[2]" + C.R + "  " + C.B + t("En esta computadora") + C.R)
        ui.gris(t("       Más rápido, pero queda en la misma máquina."))
        print()
        print("    " + C.ROJO + "[0]" + C.R + t("  Cancelar"))

        r = ui.preguntar(t("Número:"), ["0", "1", "2"])
        if r in (None, "0"):
            return None

        if r == "1":
            base = RAIZ
        else:
            base = elegir_carpeta_computadora()
            if not base:
                continue

        destino = os.path.join(base, CARPETA_PRINCIPAL, nombre_respaldo())
        print()
        print(t("  Se va a guardar en:"))
        print("    " + C.CYAN + destino + C.R)
        if ui.si_no(t("¿Está bien?")):
            return destino


def elegir_carpeta_computadora():
    ui.banner()
    ui.titulo(t("¿En qué parte de la computadora?"))
    opciones = []

    esc = carpeta_escritorio()
    opciones.append((t("Escritorio"), esc, t("lo vas a ver apenas prendas la PC")))

    des = carpeta_descargas()
    if os.path.abspath(des) != os.path.abspath(esc):
        opciones.append((t("Descargas"), des, t("no llena el Escritorio de carpetas")))

    unidad_escritorio = os.path.splitdrive(esc)[0] + os.sep
    for d in motor.discos_disponibles():
        if os.path.abspath(d) == os.path.abspath(RAIZ):
            continue
        if os.path.abspath(d) == os.path.abspath(unidad_escritorio):
            continue
        opciones.append((t("Disco ") + d, d, t("otro disco de la máquina")))

    print()
    for i, (etiqueta, ruta, nota) in enumerate(opciones, 1):
        print("    " + C.VERDE + "[%d]" % i + C.R + "  " + C.B + etiqueta + C.R
              + _libres(ruta))
        print("         " + C.GRIS + nota + C.R)
        print("         " + C.GRIS + ruta + C.R)
        print()
    print("    " + C.VERDE + "[%d]" % (len(opciones) + 1) + C.R
          + t("  Escribir yo la ruta"))
    print("    " + C.ROJO + "[0]" + C.R + t("  Volver"))

    r = ui.preguntar(t("Número ") + C.GRIS + t("(ENTER = 1)") + C.R + ":",
                     [str(i) for i in range(len(opciones) + 2)], "1")
    if r in (None, "0"):
        return None
    if r == str(len(opciones) + 1):
        return ui.pedir_ruta(t("Escribí la ruta completa:"))
    return opciones[int(r) - 1][1]


# ------------------------------------------------------------------
#  Progreso
# ------------------------------------------------------------------

def mostrar_escaneo(vistos, nuevos, total_bytes, carpeta):
    corta = carpeta if len(carpeta) <= 38 else "..." + carpeta[-35:]
    sys.stdout.write("\r" + t("  Revisados: %-9s  Encontrados: %-7s  %-9s  %-40s")
                     % (vistos, nuevos, motor.humano(total_bytes), corta))
    sys.stdout.flush()


def mostrar_copia(hechos, total, bytes_ok, nombre):
    corta = nombre if len(nombre) <= 28 else nombre[:25] + "..."
    sys.stdout.write("\r  " + ui.barra(hechos, total)
                     + "  %s/%s  %-30s" % (hechos, total, corta))
    sys.stdout.flush()


# ------------------------------------------------------------------
#  Avisos del sistema operativo
# ------------------------------------------------------------------

def aviso_permisos_mac() -> None:
    """En Mac, sin Acceso Total al Disco el Escritorio y Documentos se
    leen vacios y la copia sale incompleta sin que nadie se entere.
    Mas vale avisarlo antes que descubrirlo despues."""
    if not ES_MAC:
        return
    print()
    ui.aviso(t("ANTES DE EMPEZAR, algo importante de Mac:"))
    print()
    ui.gris(t("macOS protege el Escritorio, Documentos y Descargas. Si no le"))
    ui.gris(t("das permiso a la Terminal, esas carpetas se van a ver VACÍAS"))
    ui.gris(t("y la copia va a salir incompleta."))
    print()
    ui.gris(t("Para darle permiso:"))
    ui.gris(t("   1. Abrí  Ajustes del Sistema"))
    ui.gris(t("   2. Entrá en  Privacidad y seguridad"))
    ui.gris(t("   3. Abajo de todo:  Acceso total al disco"))
    ui.gris(t("   4. Activá  Terminal  (y si te lo pide, reiniciá la Terminal)"))
    print()
    ui.gris(t("Igual, al terminar el programa te avisa exactamente qué"))
    ui.gris(t("carpetas no pudo leer. No te vas a quedar con la duda."))


def mostrar_carpetas_ilegibles(escaneo) -> None:
    """Le avisa al usuario que hubo carpetas que no se pudieron leer."""
    if not escaneo.carpetas_ilegibles:
        return
    n = len(escaneo.carpetas_ilegibles)
    print()
    ui.error(t("¡ATENCIÓN! Hubo %d carpeta(s) que no se pudieron leer.") % n)
    ui.aviso(t("Lo que haya adentro NO va a estar en esta copia."))
    print()
    for ruta, motivo in escaneo.carpetas_ilegibles[:8]:
        ui.gris("  %s" % ruta[:60])
        ui.gris("     %s" % t(motivo))
    if n > 8:
        ui.gris(t("  ... y %d carpeta(s) más. La lista completa queda en el REPORTE.") % (n - 8))
    print()
    if ES_MAC:
        ui.gris(t("Suele arreglarse dándole permiso a la Terminal en Ajustes del"))
        ui.gris(t("Sistema > Privacidad y seguridad > Acceso total al disco."))
    else:
        ui.gris(t("Suele arreglarse abriendo el programa como administrador."))


# ------------------------------------------------------------------
#  Flujo completo
# ------------------------------------------------------------------

def flujo(origenes, solo_revisar=False, automatico=False):
    if not origenes:
        return

    temporal = None
    if solo_revisar:
        # La base de la revision va a los temporales del sistema, NO a la
        # USB: asi funciona igual con un pendrive protegido contra
        # escritura y no deja restos .db-wal dando vueltas.
        temporal = tempfile.mkdtemp(prefix="seguridad_revision_")
        destino = temporal
    else:
        destino = elegir_destino()
        if not destino:
            return

    try:
        # _flujo_interno devuelve el destino FINAL, que puede no ser el
        # que entro: si la copia no entraba, la persona pudo haberse
        # mudado a otro disco. Sin eso, la limpieza de abajo apuntaba a
        # la carpeta vieja (ya borrada) y encima la recreaba para
        # volver a borrarla, dejando la nueva tirada.
        destino = _flujo_interno(origenes, destino, solo_revisar, automatico)
        # Si se cancelo antes de copiar nada, no dejamos una carpeta
        # SEGURIDAD vacia dando vueltas en el Escritorio de la persona.
        if destino and not solo_revisar:
            motor.descartar_destino_vacio(destino)
    except motor.DestinoNoEscribible as e:
        print()
        ui.error(t("No se puede guardar la copia ahí."))
        print("  %s" % t(str(e)))
        print()
        ui.gris(t("Si es un pendrive, fijate que no tenga la pestañita de"))
        ui.gris(t("proteccion contra escritura puesta. Si no, probá con otra"))
        ui.gris(t("carpeta o con otro disco."))
        ui.pausa()
    finally:
        if temporal:
            shutil.rmtree(temporal, ignore_errors=True)


def _flujo_interno(origenes, destino, solo_revisar, automatico):
    """Devuelve el destino FINAL, o None si se canceló.

    Devuelve el destino y no un resultado porque la persona puede
    haberse mudado a otro disco en el medio: quien llama necesita saber
    dónde terminó la copia para poder limpiar lo que sobre.
    """
    # --- Escaneo ---
    ui.banner()
    ui.titulo(t("PASO 1 de 3: revisando el disco"))
    ui.gris(t("Solo se está leyendo. No se copia ni se toca nada todavía."))
    ui.gris(t("En una computadora lenta esto puede tardar varios minutos."))
    aviso_permisos_mac()
    print()

    try:
        # excluir=[BASE]: el programa no se copia a si mismo. Sin esto,
        # en Mac y Linux el recorrido de "/" entra a la USB y mete los
        # respaldos anteriores dentro del respaldo nuevo.
        escaneo = motor.escanear(origenes, destino,
                                 progreso=mostrar_escaneo, excluir=[BASE])
    except KeyboardInterrupt:
        print()
        ui.aviso(t("Cancelado por vos."))
        ui.pausa()
        return destino

    print("\n")
    if escaneo.total_archivos == 0:
        ui.aviso(t("No se encontraron archivos para copiar."))
        mostrar_carpetas_ilegibles(escaneo)
        ui.pausa()
        return destino

    ui.titulo(t("Esto es lo que se encontró"))
    print("    %-20s %10s %12s" % (t("TIPO"), t("ARCHIVOS"), t("PESO")))
    print(C.GRIS + "    " + "-" * 44 + C.R)
    for cat, n, b in escaneo.resumen:
        print("    %-20s %10s %12s" % (cat, n, motor.humano(b or 0)))
    print(C.GRIS + "    " + "-" * 44 + C.R)
    print(C.B + "    %-20s %10s %12s"
          % (t("TOTAL"), escaneo.total_archivos,
             motor.humano(escaneo.total_bytes)) + C.R)

    mostrar_carpetas_ilegibles(escaneo)

    if solo_revisar:
        print()
        ui.gris(t("(Modo revisión: no se copió nada.)"))
        if escaneo.salteados_por_tamano:
            ui.gris(t("Quedaron afuera %d archivos por ser muy chicos "
                      "(iconos y miniaturas).")
                    % escaneo.salteados_por_tamano)
        ui.pausa()
        return destino

    # --- Control de espacio ---
    destino, ya_filtro = resolver_espacio(destino, escaneo)
    if not destino:
        return None

    # --- Como acomodar ---
    if automatico:
        plano = True
        print()
        ui.exito(t("Se va a copiar TODO, agrupado por tipo,"))
        ui.exito(t("respetando las carpetas con muchas fotos."))
        ui.exito(t("Si dos archivos se llaman igual se guardan los dos."))
        if not ui.si_no(t("¿Empezamos?")):
            return destino
        _hacer_copia(destino, plano, escaneo)
        return destino

    # Si ya eligió los tipos en la pantalla de "no hay espacio", no se
    # le vuelve a preguntar: preguntar dos veces dejaba cero archivos
    # pendientes, porque el segundo filtro omitía lo que quedaba sin
    # devolver a la cola lo que se había omitido en el primero.
    if not ya_filtro and ui.si_no(
            t("¿Querés elegir qué tipos copiar? (si no, se copia todo)"), "n"):
        elegir_categorias(destino, escaneo.resumen)

    ui.titulo(t("¿Cómo querés que queden los archivos?"))
    print("    " + C.VERDE + "[1]" + C.R
          + t("  Todos juntos por tipo, respetando álbumes   ")
          + C.GRIS + t("%s recomendado") % ui.flecha() + C.R)
    ui.gris(t("       Las fotos sueltas van juntas en SEGURIDAD/Fotos/"))
    ui.gris(t("       Las carpetas con %d fotos o más se copian enteras,")
            % motor.UMBRAL_ALBUM)
    ui.gris(t("       con su nombre:  Fotos/Vacaciones Cancun/"))
    print("    " + C.VERDE + "[2]" + C.R
          + t("  Conservando las carpetas originales de la PC"))
    ui.gris(t("       SEGURIDAD/Fotos/Disco_C/Users/.../foto.jpg"))
    r = ui.preguntar(t("Número ") + C.GRIS + t("(ENTER = 1)") + C.R + ":",
                     ["1", "2"], "1")
    plano = (r != "2")

    print()
    ui.exito(t("Recordá: esto COPIA. Los originales quedan intactos."))
    ui.exito(t("Si dos archivos se llaman igual se guardan los dos."))
    if not ui.si_no(t("¿Empezamos la copia?")):
        return destino
    _hacer_copia(destino, plano, escaneo)
    return destino


MARGEN_ESPACIO = 1.05     # un 5% de aire para el indice y el reporte


def resolver_espacio(destino, escaneo):
    """Comprueba que la copia entre en el destino, y si no, ofrece salidas.

    Devuelve (destino_final, ya_filtro). destino_final es None si el
    usuario cancela, y puede ser DISTINTO del que entró: cambiar de
    lugar de guardado es la primera opción, porque es la única que no
    obliga a resignar archivos.

    Antes esto solo mostraba una advertencia y arrancaba igual, con lo
    cual el disco se llenaba y se generaba un error por cada archivo
    que faltaba copiar.
    """
    ya_filtro = False
    faltantes = escaneo.total_bytes

    while True:
        libre = motor.espacio_libre(destino)
        print()
        print(t("  Destino : ") + C.CYAN + destino + C.R)
        if libre is None:
            return destino, ya_filtro

        print(t("  Espacio libre en el destino: ") + motor.humano(libre))
        if libre >= faltantes * MARGEN_ESPACIO:
            return destino, ya_filtro

        print()
        ui.error(t("NO HAY ESPACIO SUFICIENTE."))
        ui.aviso(t("Hacen falta %s más de los que hay libres.")
                 % motor.humano(faltantes * MARGEN_ESPACIO - libre))
        print()
        print("    " + C.VERDE + "[1]" + C.R + "  " + C.B
              + t("Guardar en otro lugar") + C.R + "   "
              + C.VERDE + t("%s recomendado") % ui.flecha() + C.R)
        ui.gris(t("       Otro disco, otro pendrive, o una carpeta de la PC."))
        ui.gris(t("       No hay que volver a revisar el disco: lo encontrado"))
        ui.gris(t("       se lleva al lugar nuevo y la copia sigue igual."))
        print()
        print("    " + C.VERDE + "[2]" + C.R + t("  Elegir qué tipos copiar ")
              + C.GRIS + t("(ej: solo las fotos)") + C.R)
        print("    " + C.VERDE + "[3]" + C.R + t("  Copiar igual hasta donde entre"))
        ui.gris(t("       Se corta solo al llenarse, sin romper nada, y podés"))
        ui.gris(t("       continuar después en otro disco con la opción [5]."))
        print("    " + C.ROJO + "[0]" + C.R + t("  Cancelar"))

        r = ui.preguntar(t("Número ") + C.GRIS + t("(ENTER = 1)") + C.R + ":",
                         ["0", "1", "2", "3"], "1")
        if r in (None, "0"):
            return None, False

        if r == "1":
            nuevo = mudar_destino(destino)
            if nuevo:
                destino = nuevo
            continue

        if r == "2":
            # Se vuelven a poner en la cola los omitidos de la vuelta
            # anterior: si no, elegir dos veces iba restando hasta
            # dejar cero archivos y cancelar todo el escaneo.
            motor.devolver_omitidos(destino)
            elegir_categorias(destino, escaneo.resumen)
            pend, faltantes = motor.totales_pendientes(destino)
            ya_filtro = True
            print()
            if pend == 0:
                ui.error(t("Con esa elección no queda ningún archivo para copiar."))
                ui.pausa()
                return None, False
            print(t("  Ahora se van a copiar %d archivos (%s).")
                  % (pend, motor.humano(faltantes)))
            continue

        return destino, ya_filtro      # copiar hasta donde entre


def mudar_destino(destino_viejo):
    """Elige un lugar nuevo y se lleva ahí lo ya encontrado.

    Devuelve la carpeta nueva, o None si el usuario se arrepiente.
    """
    nuevo = elegir_destino()
    if not nuevo or os.path.abspath(nuevo) == os.path.abspath(destino_viejo):
        return None

    print()
    ui.gris(t("Llevando lo encontrado al lugar nuevo..."))
    try:
        motor.clonar_indice(destino_viejo, nuevo)
    except motor.DestinoNoEscribible as e:
        print()
        ui.error(t("Ahí tampoco se puede escribir."))
        print("  %s" % t(str(e)))
        ui.pausa()
        return None

    motor.descartar_destino_vacio(destino_viejo)
    ui.exito(t("Listo: no hizo falta volver a revisar el disco."))
    return nuevo


def elegir_categorias(destino, resumen):
    print()
    ui.titulo(t("Elegí qué tipos copiar"))
    cats = [c for c, _, _ in resumen]
    for i, (cat, n, b) in enumerate(resumen, 1):
        print(t("    [%d] %-20s %6s archivos  %10s")
              % (i, cat, n, motor.humano(b or 0)))
    r = ui.preguntar(t("Escribí los números separados por coma (ej: 1,3):"))
    if not r:
        return
    elegidas = set()
    for parte in r.replace(" ", "").split(","):
        if parte.isdigit() and 1 <= int(parte) <= len(cats):
            elegidas.add(cats[int(parte) - 1])
    if not elegidas:
        return

    motor.omitir_categorias(destino, elegidas)
    ui.exito(t("Listo: se copiarán solo %s.") % ", ".join(sorted(elegidas)))


def _hacer_copia(destino, plano, escaneo=None):
    # --- Copia ---
    ui.banner()
    ui.titulo(t("PASO 2 de 3: copiando"))
    ui.gris(t("Podés cortar con Ctrl+C cuando quieras: el avance se guarda"))
    ui.gris(t("y la próxima vez continúa desde donde quedó."))
    print()

    resultado = copiar_mostrando(destino, plano=plano, pausar=False)
    if resultado is None:
        return

    ui.titulo(t("PASO 3 de 3: verificando"))
    revision = motor.revisar(destino, progreso=mostrar_progreso_revision)
    verif = (revision.ok, revision.faltan, revision.distintos, [])
    print("\n")

    reporte = guardar_reporte(destino, resultado, verif, escaneo)

    # --- Resultado ---
    ui.banner()
    if resultado.get("sin_espacio"):
        ui.centrar(t("COPIA INCOMPLETA: EL DISCO SE LLENÓ"), C.ROJO + C.B)
    elif resultado.get("cancelado"):
        ui.centrar(t("COPIA PAUSADA POR VOS"), C.AMAR + C.B)
    else:
        ui.centrar(t("COPIA TERMINADA"), C.VERDE + C.B)
    print()
    print(t("    Archivos copiados : ") + C.B + str(resultado["copiados"]) + C.R)
    print(t("    Renombrados       : %d %s")
          % (resultado.get("renombrados", 0),
             C.GRIS + t("(nombre repetido, se guardaron los dos)") + C.R))
    print(t("    Con problemas     : %s%d%s")
          % (C.ROJO if resultado["errores"] else "", resultado["errores"], C.R))
    print(t("    Peso total        : %s") % motor.humano(resultado["bytes"]))
    print(t("    Duración          : %.1f minutos") % (resultado["segundos"] / 60))
    ok, faltan, dist, _ = verif
    print()
    print(t("    Verificación      : %d correctos, %d faltantes, %d distintos")
          % (ok, faltan, dist))

    if escaneo is not None and escaneo.carpetas_ilegibles:
        print()
        ui.error(t("    Ojo: %d carpeta(s) no se pudieron leer y quedaron")
                 % len(escaneo.carpetas_ilegibles))
        ui.error(t("    afuera. Están listadas en el REPORTE."))

    print()
    print(t("    Copia guardada en:"))
    print("    " + C.CYAN + destino + C.R)
    print(t("    Detalle completo: ") + C.GRIS + os.path.basename(reporte) + C.R)
    print()
    ui.exito(t("   Tus archivos originales no fueron modificados."))
    ui.pausa(t("Presiona ENTER para hacer la revisión final..."))

    revisar_copia(destino, revision)


# ------------------------------------------------------------------
#  Revision final: comprobar que no falte nada
# ------------------------------------------------------------------

def mostrar_progreso_revision(i, total):
    sys.stdout.write("\r  " + ui.barra(i, total)
                     + "  %s/%s  " % (i, total) + t("revisando") + "          ")
    sys.stdout.flush()


def tabla_revision(revision) -> None:
    """La tabla que compara lo que hay en el disco con lo que hay
    en la copia, categoría por categoría."""
    ui.titulo(t("REVISIÓN FINAL: uno por uno"))
    if revision.profundo:
        ui.gris(t("Se comparó la huella digital de cada archivo: si un byte"))
        ui.gris(t("hubiera cambiado, aparecería como DIFERENTE."))
    else:
        ui.gris(t("Se comprobó que cada archivo esté en la copia y que pese"))
        ui.gris(t("exactamente lo mismo que el original."))
    print()
    print("    %-20s %12s %13s   %s"
          % (t("TIPO"), t("ENCONTRADOS"), t("EN LA COPIA"), t("ESTADO")))
    print(C.GRIS + "    " + "-" * 58 + C.R)
    for cat, en_disco, en_copia in revision.por_categoria:
        if en_copia == en_disco:
            estado = C.VERDE + t("completo") + C.R
        else:
            estado = C.ROJO + (t("faltan %d") % (en_disco - en_copia)) + C.R
        print("    %-20s %12d %13d   %s" % (cat, en_disco, en_copia, estado))
    print(C.GRIS + "    " + "-" * 58 + C.R)
    print(C.B + "    %-20s %12d %13d" % (t("TOTAL"), revision.total_disco,
                                         revision.total_copia) + C.R)


def pantalla_todo_completo(destino, revision):
    """Solo se llega acá cuando de verdad no falta nada.

    Devuelve (acción, revisión). Ver el contrato más arriba.
    """
    ui.banner()
    ui.centrar(t("REVISIÓN COMPLETA"), C.VERDE + C.B)
    print()
    print(t("    Archivos en el disco     : %d") % revision.total_disco)
    print(t("    Archivos en la copia     : ") + C.B + str(revision.total_copia) + C.R)
    print(t("    Faltantes                : ") + C.VERDE + "0" + C.R)
    print(t("    Diferentes               : ") + C.VERDE + "0" + C.R)
    print()
    print(C.VERDE + "    " + "=" * 50 + C.R)
    ui.exito(t("     TODO LO QUE HAY EN ESTA COMPUTADORA ESTA EN LA"))
    ui.exito(t("     COPIA. NO FALTA NADA."))
    print(C.VERDE + "    " + "=" * 50 + C.R)
    print()
    print(t("    Copia guardada en:"))
    print("    " + C.CYAN + destino + C.R)
    print()

    if revision.profundo:
        ui.gris(t("   Se comparó el contenido completo de cada archivo, no"))
        ui.gris(t("   solo el tamaño. La copia está sana."))
        ui.pausa(t("Presiona ENTER para volver al menú..."))
        return SALIR, None

    ui.gris(t("   Se comprobó que cada archivo esté y pese lo mismo."))
    ui.gris(t("   Se puede además comparar el contenido de cada uno, para"))
    ui.gris(t("   descartar que alguno se haya dañado. Es más lento porque"))
    ui.gris(t("   hay que leer la copia entera."))
    print()
    print("    " + C.VERDE + "[1]" + C.R + t("  Comparar también el contenido"))
    print("    " + C.VERDE + "[2]" + C.R + t("  Volver a revisar desde cero ")
          + C.GRIS + t("(recorre el disco de nuevo)") + C.R)
    print("    " + C.ROJO + "[0]" + C.R + t("  Listo, volver al menú"))
    r = ui.preguntar(t("Número ") + C.GRIS + t("(ENTER = 0)") + C.R + ":",
                     ["0", "1", "2"], "0")
    if r == "1":
        return revision_profunda(destino)
    if r == "2":
        return pantalla_revision_desde_cero(destino)
    return SALIR, None


def revision_profunda(destino):
    ui.banner()
    ui.titulo(t("Comparando el contenido de cada archivo"))
    ui.gris(t("Se lee cada archivo de la copia y se compara su huella"))
    ui.gris(t("digital con la que se calculó al copiarlo. Esto detecta"))
    ui.gris(t("archivos dañados, no solo faltantes."))
    ui.gris(t("Puede tardar bastante: dejalo corriendo."))
    print()
    try:
        r = motor.revisar(destino, profundo=True,
                          progreso=mostrar_progreso_revision)
        print("\n")
        return SEGUIR, r
    except KeyboardInterrupt:
        print()
        ui.aviso(t("Cancelado."))
        ui.pausa()
        return SALIR, None


def revisar_copia(destino, revision=None) -> None:
    """Muestra el estado de la copia y ofrece qué hacer con lo que falta.

    Se llega acá al terminar una copia y también desde la opción [6]
    del menú, para controlar un respaldo hecho hace tiempo.
    """
    while True:
        if revision is None:
            ui.banner()
            ui.titulo(t("Revisando la copia"))
            print()
            try:
                revision = motor.revisar(
                    destino, progreso=mostrar_progreso_revision)
            except KeyboardInterrupt:
                print()
                ui.aviso(t("Revisión cancelada."))
                return
            print("\n")

        ui.banner()
        tabla_revision(revision)

        if revision.completa:
            accion, revision = pantalla_todo_completo(destino, revision)
        else:
            mostrar_por_que_falta(revision)
            accion, revision = menu_que_hacer(destino, revision)

        if accion == SALIR:
            return


def mostrar_por_que_falta(revision) -> None:
    """Dice con todas las letras por qué no se puede afirmar que esté
    todo. No siempre es que falló algo: puede ser que el usuario haya
    excluido tipos, o que haya carpetas que el sistema no dejó leer."""
    print()
    if not revision.sin_fallas:
        ui.error(t("Faltan %d archivos (%s).")
                 % (revision.faltan + revision.distintos,
                    motor.humano(revision.bytes_faltantes)))
        print()
        for tipo, ruta, _fid in revision.problemas[:6]:
            if tipo.startswith("ERROR"):
                print("    " + C.ROJO + "%-11s" % "[ERROR]" + C.R + " "
                      + C.GRIS + ui.ruta_corta(ruta, 54) + C.R)
                ui.gris("                %s" % t(tipo.split(": ", 1)[-1]))
            else:
                color = C.ROJO if tipo == "FALTA" else C.AMAR
                print("    " + color + "%-11s" % ("[%s]" % tipo) + C.R + " "
                      + C.GRIS + ui.ruta_corta(ruta, 54) + C.R)
        if len(revision.problemas) > 6:
            ui.gris(t("  ... y %d más. La lista completa está en el REPORTE.")
                    % (len(revision.problemas) - 6))
    else:
        ui.aviso(t("Todo lo que se intentó copiar está bien copiado."))

    if revision.total_disco == 0:
        print()
        ui.error(t("Esta copia no tiene ningún archivo anotado."))

    if revision.ilegibles:
        print()
        ui.error(t("Pero hay %d carpeta(s) que el sistema no dejó leer, así")
                 % len(revision.ilegibles))
        ui.error(t("que no se puede afirmar que esté todo:"))
        for ruta, motivo in revision.ilegibles[:5]:
            ui.gris("    %s  (%s)" % (ui.ruta_corta(ruta, 46), t(motivo)))
        if len(revision.ilegibles) > 5:
            ui.gris(t("    ... y %d más.") % (len(revision.ilegibles) - 5))
        print()
        if ES_MAC:
            ui.gris(t("  Dale permiso a la Terminal en Ajustes del Sistema >"))
            ui.gris(t("  Privacidad y seguridad > Acceso total al disco, y"))
            ui.gris(t("  después elegí acá 'Revisar todo desde cero'."))
        else:
            ui.gris(t("  Cerrá el programa, volvé a abrirlo como administrador"))
            ui.gris(t("  y elegí acá 'Revisar todo desde cero'."))

    if revision.omitidos:
        print()
        ui.aviso(t("Además vos elegiste no copiar %d archivos.")
                 % revision.omitidos)

    if revision.perdidos:
        print()
        ui.gris(t("%d archivos ya no están en la computadora")
                % revision.perdidos)
        ui.gris(t("(los borraste después del respaldo, no falta nada)"))


def menu_que_hacer(destino, revision):
    """Devuelve (acción, revisión). Ver el contrato más arriba."""
    print()
    ui.titulo(t("¿Qué querés hacer?"))
    print()

    opciones = []

    if revision.problemas:
        # Si TODOS los que faltan ya fallaron con un motivo, reintentar
        # sin cambiar nada vuelve a fallar. Se ofrece igual, pero deja
        # de ser la recomendada y se dice por que.
        todos_con_error = revision.con_error >= len(revision.problemas)
        notas = [t("Rápido: no vuelve a revisar el disco, "
                   "ya sabe cuáles son.")]
        if todos_con_error:
            notas = [t("Ojo: estos ya fallaron una vez. Si no cambió"),
                     t("nada, va a volver a pasar lo mismo.")]
            if not ES_MAC:
                notas.append(t("Probá cerrar y abrir como administrador."))
            else:
                notas.append(t("Probá darle Acceso total al disco a la "
                               "Terminal."))
        opciones.append(("faltantes",
                         t("Copiar de nuevo solo los %d que faltan")
                         % len(revision.problemas),
                         notas,
                         not todos_con_error))
    opciones.append(("cero", t("Revisar todo desde cero"), [
        t("Vuelve a recorrer el disco entero y compara con lo que"),
        t("hay copiado. Encuentra también los archivos que la primera"),
        t("vez no se pudieron leer, y los que cambiaron o aparecieron"),
        t("después. Tarda lo mismo que el escaneo original."),
    ], not revision.problemas))
    if not revision.profundo:
        opciones.append(("profunda", t("Comparar el contenido de cada archivo"),
                         [t("Detecta archivos dañados aunque pesen lo mismo.")],
                         False))
    opciones.append(("otra_vez", t("Volver a revisar y comparar de nuevo"),
                     [t("Vuelve a mirar la copia y muestra el resultado"),
                      t("actualizado. No revisa el disco: son segundos.")],
                     False))
    opciones.append(("reporte", t("Ver dónde está el REPORTE.txt"), [], False))

    for i, (_clave, titulo, notas, recomendada) in enumerate(opciones, 1):
        marca = ("   " + C.VERDE + t("%s recomendado") % ui.flecha()
                 + C.R) if recomendada else ""
        print("    " + C.VERDE + "[%d]" % i + C.R + "  " + C.B + titulo
              + C.R + marca)
        for n in notas:
            ui.gris("       " + n)
        print()
    print("    " + C.ROJO + "[0]" + C.R + t("  Volver al menú"))

    r = ui.preguntar(t("Número:"),
                     [str(i) for i in range(len(opciones) + 1)])
    if r in (None, "0"):
        return SALIR, None
    clave = opciones[int(r) - 1][0]

    if clave == "faltantes":
        n = motor.recuperar_faltantes(destino, revision.problemas)
        print()
        ui.exito(t("%d archivos vuelven a la cola.") % n)
        print()
        if copiar_mostrando(destino) is None:
            return SALIR, None
        return SEGUIR, None          # que la vuelva a calcular

    if clave == "cero":
        return pantalla_revision_desde_cero(destino)

    if clave == "profunda":
        return revision_profunda(destino)

    if clave == "otra_vez":
        return SEGUIR, None          # que la vuelva a calcular

    if clave == "reporte":
        print()
        print("    " + C.CYAN + os.path.join(destino, "REPORTE.txt") + C.R)
        ui.gris(t("Abrilo con el Bloc de notas."))
        ui.pausa()
        return SEGUIR, revision

    return SALIR, None


def continuar_despues() -> str:
    """El mismo consejo en los cuatro lugares donde hace falta."""
    return t("Volvé a entrar y elegí la opción [5] para continuar.")


def guardar_reporte(destino, resultado, verificacion=None, escaneo=None):
    """Escribe el REPORTE.txt sin poder tumbar el programa.

    Se llama justo despues de que el disco se llenó, que es el peor
    momento posible para abrir un archivo nuevo. Si falla, la persona
    igual tiene que ver la pantalla de resultados de una copia que
    puede haber tardado horas.
    """
    try:
        return motor.escribir_reporte(destino, resultado, verificacion, escaneo)
    except OSError as e:
        print()
        ui.aviso(t("No se pudo escribir el REPORTE.txt (%s).") % e.strerror)
        ui.gris(t("La copia está igual: esto era solo el resumen escrito."))
        return None


def copiar_mostrando(destino, plano=None, pausar=True):
    """Copia lo que esté pendiente mostrando el progreso.

    Devuelve el resultado, o None si el usuario cortó. Está en un solo
    lugar porque este bloque estaba repetido cinco veces y las cinco
    copias se habían ido separando entre sí.
    """
    try:
        resultado = motor.copiar(destino, lote=200, progreso=mostrar_copia,
                                 plano=plano)
    except KeyboardInterrupt:
        print()
        ui.aviso(t("Pausado. El avance quedó guardado."))
        ui.gris(continuar_despues())
        ui.pausa()
        return None
    print("\n")

    if resultado["cancelado"]:
        ui.aviso(t("Copia pausada. Los %d archivos que alcanzó a copiar")
                 % resultado["copiados"])
        ui.aviso(t("quedaron guardados: no se van a copiar dos veces."))
        ui.gris(continuar_despues())
        guardar_reporte(destino, resultado)
        ui.pausa()
        return None

    if resultado["sin_espacio"]:
        ui.error(t("EL DISCO SE LLENÓ. La copia quedó por la mitad."))
        ui.gris(t("No se rompió nada: liberá espacio o usá otro disco."))
        ui.gris(continuar_despues())
    elif pausar:
        ui.exito(t("Copiados ahora: %d  (%s)")
                 % (resultado["copiados"], motor.humano(resultado["bytes"])))
    if resultado["errores"]:
        ui.error(t("%d no se pudieron copiar. Mirá el REPORTE.")
                 % resultado["errores"])
    if pausar:
        guardar_reporte(destino, resultado)
        ui.pausa()
    return resultado


def pantalla_revision_desde_cero(destino):
    """Vuelve a recorrer el disco entero y compara con la copia.

    Devuelve (acción, revisión). Ver el contrato más arriba.
    """
    ui.banner()
    ui.titulo(t("REVISANDO TODO DESDE CERO"))
    ui.gris(t("Recorriendo el disco de nuevo y comparando con la copia."))
    ui.gris(t("Los archivos que ya están bien no se vuelven a copiar."))
    print()
    ui.gris(t("Se puede además comparar el contenido de cada archivo, para"))
    ui.gris(t("detectar los que estén dañados aunque pesen lo mismo. Es"))
    ui.gris(t("mucho más lento porque hay que leer la copia entera."))
    profundo = ui.si_no(t("¿Comparar también el contenido?"), "n")
    aviso_permisos_mac()
    print()

    try:
        r = motor.revisar_desde_cero(
            destino, profundo=profundo,
            progreso_escaneo=mostrar_escaneo,
            progreso_revision=mostrar_progreso_revision)
    except motor.SinOrigenesGuardados as e:
        print()
        ui.aviso(t(str(e)))
        ui.pausa()
        return SALIR, None
    except KeyboardInterrupt:
        print()
        ui.aviso(t("Cancelado. No se perdió nada."))
        ui.pausa()
        return SALIR, None

    print("\n")
    ui.titulo(t("Resultado de la revisión"))
    print(t("    Ya estaban bien copiados     : ") + C.VERDE
          + str(r["ya_bien"]) + C.R)
    print(t("    Faltaban de la vez anterior  : ") + C.AMAR
          + str(r["faltaban"]) + C.R)
    if r.get("cambiaron"):
        print(t("    Cambiaron desde el respaldo  : ") + C.AMAR
              + str(r["cambiaron"]) + C.R + "  "
              + C.GRIS + t("(se guardan las dos versiones)") + C.R)
    print(t("    Aparecieron ahora            : ") + C.AMAR
          + str(r["aparecieron"]) + C.R + "  "
          + C.GRIS + t("(archivos nuevos o que antes no se pudieron leer)") + C.R)
    print(C.GRIS + "    " + "-" * 36 + C.R)
    print(C.B + t("    Para copiar                  : %d   (%s)")
          % (r["para_copiar"], motor.humano(r["bytes"])) + C.R)

    mostrar_carpetas_ilegibles(r["escaneo"])

    if r["para_copiar"] == 0:
        print()
        ui.exito(t("No falta nada. La copia está completa."))
        ui.pausa()
        return SEGUIR, r["revision"]

    print()
    ui.exito(t("Los %d que ya estaban no se tocan: solo se agregan los %d.")
             % (r["ya_bien"], r["para_copiar"]))
    if not ui.si_no(t("¿Los copiamos ahora?")):
        return SALIR, None

    print()
    if copiar_mostrando(destino) is None:
        return SALIR, None
    return SEGUIR, None


# ------------------------------------------------------------------
#  Continuar / verificar una copia anterior
# ------------------------------------------------------------------

def elegir_copia_anterior(titulo=None):
    """Busca respaldos hechos por este programa y deja elegir uno."""
    ui.banner()
    ui.titulo(titulo or t("Copias anteriores encontradas"))
    candidatos = []
    lugares = [os.path.join(carpeta_escritorio(), CARPETA_PRINCIPAL),
               os.path.join(RAIZ, CARPETA_PRINCIPAL),
               os.path.join(RAIZ, "RESPALDOS")]
    for d in motor.discos_disponibles():
        lugares.append(os.path.join(d, CARPETA_PRINCIPAL))
    for base in lugares:
        for c in motor.copias_anteriores(base):
            if c not in candidatos:
                candidatos.append(c)

    if not candidatos:
        ui.aviso(t("No se encontraron copias anteriores automáticamente."))
        ruta = ui.preguntar(
            t("Escribí la ruta de la copia (o ENTER para volver):"), None, "")
        if not ruta:
            return None
        candidatos = [ruta.strip().strip('"').strip("'")]
    else:
        for i, c in enumerate(candidatos, 1):
            print("    " + C.VERDE + "[%d]" % i + C.R + " %s" % c)
            d, _b, legible = motor.estado_copia(c)
            if legible:
                ui.gris(t("       copiados: %d   pendientes: %d   errores: %d")
                        % (d["copiado"], d["pendiente"], d["error"]))
            else:
                ui.aviso(t("       (no se pudo leer el estado de esta copia)"))
        print("    " + C.ROJO + "[0]" + C.R + t("  Volver"))
        r = ui.preguntar(t("Número:"),
                         [str(i) for i in range(len(candidatos) + 1)])
        if r in (None, "0"):
            return None
        candidatos = [candidatos[int(r) - 1]]

    destino = candidatos[0]
    if not os.path.exists(os.path.join(destino, motor.NOMBRE_INDICE)):
        ui.error(t("Ahí no hay una copia de este programa."))
        ui.pausa()
        return None
    return destino


def continuar_anterior():
    destino = elegir_copia_anterior()
    if not destino:
        return
    try:
        _menu_copia_anterior(destino)
    except motor.DestinoNoEscribible as e:
        print()
        ui.error(t("No se puede escribir en esa copia."))
        print("  %s" % t(str(e)))
        ui.pausa()


def revisar_que_no_falte_nada():
    """Opción [6]: control final de una copia ya hecha."""
    destino = elegir_copia_anterior(t("¿Qué copia querés revisar?"))
    if not destino:
        return
    try:
        revisar_copia(destino)
    except motor.DestinoNoEscribible as e:
        print()
        ui.error(t("No se puede escribir en esa copia."))
        print("  %s" % t(str(e)))
        ui.pausa()


def _menu_copia_anterior(destino):
    d, bytes_pend, _ok = motor.estado_copia(destino)
    print()
    print(t("    Pendientes: %d  (%s)") % (d["pendiente"], motor.humano(bytes_pend)))
    print(t("    Errores   : %d") % d["error"])
    if d.get("omitido"):
        print(t("    Omitidos  : %d") % d["omitido"])
    print()
    print("    " + C.VERDE + "[1]" + C.R + t("  Continuar la copia"))
    print("    " + C.VERDE + "[2]" + C.R + t("  Revisar que no falte nada"))
    print("    " + C.VERDE + "[3]" + C.R + t("  Reintentar los que fallaron"))
    print("    " + C.ROJO + "[0]" + C.R + t("  Volver"))
    r = ui.preguntar(t("Número:"), ["0", "1", "2", "3"])

    if r == "1":
        print()
        copiar_mostrando(destino)

    elif r == "2":
        revisar_copia(destino)

    elif r == "3":
        n = motor.reintentar_errores(destino)
        print()
        ui.exito(t("%d archivos vuelven a la cola. Elegí 'Continuar la copia'.") % n)
        ui.pausa()


# ------------------------------------------------------------------
#  Ayuda
# ------------------------------------------------------------------

def ayuda():
    ui.banner()
    ui.titulo(t("Cómo funciona"))
    texto = [
        t("Este programa busca en la computadora todas las FOTOS, VIDEOS,"),
        t("DOCUMENTOS (Word, PDF), PRESENTACIONES, HOJAS DE CÁLCULO y AUDIO,"),
        t("y hace una COPIA en la carpeta que vos elijas."),
        "",
        C.VERDE + t("LO MÁS IMPORTANTE:") + C.R,
        t("  · El programa NUNCA borra, mueve ni cambia tus archivos."),
        t("    Solo los lee y escribe una copia nueva en otro lado."),
        t("  · Si se corta la luz o cerrás la ventana, no pasa nada:"),
        t("    el avance se guarda y podés continuar después (opción 5)."),
        t("  · Si hay carpetas que el sistema no lo deja leer, te avisa"),
        t("    cuáles al terminar. No se saltea nada en silencio."),
        t("  · Al final revisa archivo por archivo que no falte nada y te"),
        t("    deja un REPORTE.txt con todo el detalle."),
        "",
        C.VERDE + t("REVISAR QUE NO FALTE NADA (opción 6):") + C.R,
        t("  Al terminar de copiar, y también cuando quieras después, el"),
        t("  programa compara lo que hay en el disco con lo que hay en la"),
        t("  copia. Si falta algo te deja copiar solo eso, o revisar todo"),
        t("  desde cero para encontrar los archivos que la primera vez no"),
        t("  se pudieron leer. También puede comparar el contenido byte a"),
        t("  byte, para detectar archivos dañados aunque pesen lo mismo."),
        "",
        C.AMAR + t("CONSEJOS:") + C.R,
        t("  · Empezá con la opción [4] para ver cuánto pesa todo."),
        t("  · Fijate que el disco destino tenga espacio suficiente."),
        t("  · En computadoras viejas conviene dejarlo corriendo de noche."),
        t("  · No saques la USB mientras esté copiando."),
        "",
        C.GRIS + t("Se ignoran las carpetas del sistema (Windows, Archivos de") + C.R,
        C.GRIS + t("programa, temporales). Las fotos y videos de menos de") + C.R,
        C.GRIS + t("20 KB se saltean por ser íconos o miniaturas; los") + C.R,
        C.GRIS + t("documentos se copian aunque pesen muy poco.") + C.R,
    ]
    for linea in texto:
        print("  " + linea)
    ui.pausa()


# ------------------------------------------------------------------

def configuracion():
    """Opción [8]. Por ahora solo el idioma, pero es el lugar donde
    van a ir las preferencias que aparezcan más adelante."""
    while True:
        ui.banner()
        ui.titulo(t("Configuración"))
        print()
        # La etiqueta va en los dos idiomas a propósito: alguien que no
        # lee castellano tiene que poder encontrar esta pantalla igual.
        print("    " + C.VERDE + "[1]" + C.R + "  " + C.B
              + "Idioma / Language" + C.R + "   "
              + C.GRIS + textos.nombre_del_idioma(textos.idioma()) + C.R)
        print("    " + C.ROJO + "[0]" + C.R + t("  Volver"))
        r = ui.preguntar(t("Número:"), ["0", "1"])
        if r in (None, "0"):
            return
        elegir_idioma()


def elegir_idioma():
    ui.banner()
    ui.titulo("Idioma / Language")
    print()
    actual = textos.idioma()
    del_sistema = textos.idioma_del_sistema()
    for i, (codigo, _nombre) in enumerate(textos.IDIOMAS, 1):
        marca = C.VERDE + "  " + ui.flecha() + C.R if codigo == actual else ""
        nota = ""
        if codigo == del_sistema:
            nota = "   " + C.GRIS + t("Detectado del sistema") + C.R
        print("    " + C.VERDE + "[%d]" % i + C.R + "  " + C.B
              + textos.nombre_del_idioma(codigo) + C.R + nota + marca)
    print("    " + C.ROJO + "[0]" + C.R + t("  Volver"))
    print()
    ui.gris(t("El idioma se guarda en la USB y se recuerda la próxima vez."))

    r = ui.preguntar(t("Número:"),
                     [str(i) for i in range(len(textos.IDIOMAS) + 1)])
    if r in (None, "0"):
        return

    codigo = textos.IDIOMAS[int(r) - 1][0]
    guardado = textos.poner_idioma(codigo)
    print()
    ui.exito(t("Idioma cambiado a %s.") % textos.nombre_del_idioma(codigo))
    if not guardado:
        ui.aviso(t("No se pudo guardar el idioma (la USB puede estar protegida)."))
        ui.gris(t("Se va a usar en esta sesión igual."))
    ui.pausa()


def guardar_detalle_del_error():
    """Deja el traceback completo en ERROR.txt, al lado del programa.

    Se intenta primero en la carpeta del programa y, si la USB esta
    protegida contra escritura, en los temporales del sistema.
    """
    detalle = "%s\nVersion %s\nPython %s\n%s\n\n%s" % (
        datetime.now().strftime("%d/%m/%Y %H:%M"), motor.VERSION,
        sys.version.split()[0], sys.platform, traceback.format_exc())
    for carpeta in (BASE, tempfile.gettempdir()):
        try:
            ruta = os.path.join(carpeta, "ERROR.txt")
            with open(ruta, "a", encoding="utf-8") as f:
                f.write(detalle + "\n" + "=" * 60 + "\n")
            return ruta
        except OSError:
            continue
    return None


def main():
    while True:
        op = menu_principal()
        if op in (None, "0"):
            ui.banner()
            ui.centrar(t("Hasta luego."), C.CYAN)
            print()
            break
        elif op == "1":
            flujo(todos_los_discos(), automatico=True)
        elif op == "2":
            flujo(elegir_origen_rapido())
        elif op == "3":
            flujo(elegir_origen_manual())
        elif op == "4":
            ui.banner()
            print("  " + C.B + t("¿Qué querés revisar?") + C.R)
            print("\n    " + C.VERDE + "[1]" + C.R + t("  Mis carpetas personales"))
            print("    " + C.VERDE + "[2]" + C.R + t("  Un disco entero"))
            print("    " + C.ROJO + "[0]" + C.R + t("  Volver"))
            r = ui.preguntar(t("Número:"), ["0", "1", "2"])
            if r in (None, "0"):
                continue
            orig = elegir_origen_rapido() if r == "1" else elegir_origen_disco()
            flujo(orig, solo_revisar=True)
        elif op == "5":
            continuar_anterior()
        elif op == "6":
            revisar_que_no_falte_nada()
        elif op == "7":
            ayuda()
        elif op == "8":
            configuracion()


if __name__ == "__main__":
    try:
        # Lo primero de todo: que ningun nombre de archivo raro del
        # disco de la persona pueda tumbar el programa al imprimirlo.
        ui.blindar_salida()
        main()
    except KeyboardInterrupt:
        print(t("\n\n  Saliendo...\n"))
    except Exception as e:                        # noqa: BLE001
        # De acá para abajo no se usa t() ni nada que pueda fallar:
        # un manejador de errores que se cae con el error deja al
        # usuario mirando una ventana que se cierra sola.
        print()
        print("  Ocurrió un error inesperado / Unexpected error:")
        print("  %s: %s" % (type(e).__name__, e))
        print()
        # El detalle completo va a un archivo: sin numero de linea, un
        # reporte de error no sirve para arreglar nada.
        donde = guardar_detalle_del_error()
        if donde:
            print("  El detalle quedó en / Details saved in:")
            print("  " + donde)
        print()
        print("  Si te vuelve a pasar, adjuntá ese archivo en / If it")
        print("  happens again, attach that file at:")
        print("  https://github.com/poncho-ajmv/respaldo-automatico-usb/issues")
        try:
            input("\n  Presiona ENTER para cerrar / Press ENTER to close...")
        except Exception:
            pass
