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
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import consola as ui           # noqa: E402
import motor                   # noqa: E402
from consola import C          # noqa: E402

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # Copia_USB
RAIZ = os.path.dirname(BASE)                                         # raiz de la USB
CARPETA_PRINCIPAL = "SEGURIDAD"
ES_MAC = sys.platform == "darwin"


def perfil_usuario() -> str:
    """
    Cuando el programa corre como administrador, el usuario 'real' puede
    ser otro. El lanzador .bat deja anotado cual era antes de elevar.
    """
    marca = os.path.join(BASE, "sistema", "_perfil.txt")
    try:
        if os.path.exists(marca):
            with open(marca, "r", encoding="utf-8", errors="ignore") as f:
                p = f.read().strip().strip('"')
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
    return (C.GRIS + "   (%s libres)" % motor.humano(libre) + C.R) if libre else ""


# ------------------------------------------------------------------
#  Menu
# ------------------------------------------------------------------

def menu_principal():
    ui.banner()
    print("  " + C.B + "¿Qué querés hacer?" + C.R + "\n")
    print("    " + C.VERDE + C.B + "[1]" + C.R + "  " + C.B + "COPIAR TODO" + C.R
          + "   " + C.VERDE + "← lo normal, empezá por acá" + C.R)
    ui.gris("       Busca en TODO el disco: nada se queda afuera.")
    print()
    print("    " + C.VERDE + "[2]" + C.R + "  Copia rápida "
          + C.GRIS + "(solo Escritorio, Documentos, Fotos, Descargas)" + C.R)
    print("    " + C.VERDE + "[3]" + C.R + "  Elegir yo la carpeta a copiar")
    print("    " + C.VERDE + "[4]" + C.R + "  Solo revisar qué hay "
          + C.GRIS + "(no copia nada)" + C.R)
    print("    " + C.VERDE + "[5]" + C.R + "  Continuar o verificar una copia anterior")
    print("    " + C.VERDE + "[6]" + C.R + "  Ayuda")
    print("    " + C.ROJO + "[0]" + C.R + "  Salir")
    return ui.preguntar("Escribí el número y presioná ENTER "
                        + C.GRIS + "(ENTER = 1)" + C.R + ":",
                        ["0", "1", "2", "3", "4", "5", "6"], "1")


# ------------------------------------------------------------------
#  Elegir de donde copiar
# ------------------------------------------------------------------

def todos_los_discos():
    """Todos los discos de la maquina, menos la USB del programa."""
    discos = [d for d in motor.discos_disponibles()
              if os.path.abspath(d) != os.path.abspath(RAIZ)]
    ui.banner()
    ui.titulo("Se va a revisar todo esto")
    for d in discos:
        libre = motor.espacio_libre(d)
        extra = C.GRIS + ("   (%s libres)" % motor.humano(libre)) + C.R if libre else ""
        print("    " + C.VERDE + "·" + C.R + " %s%s" % (d, extra))
    print()
    ui.gris("Se saltean las carpetas de Windows, los programas y")
    ui.gris("los temporales. Esto puede tardar bastante en una")
    ui.gris("computadora lenta: conviene dejarlo de noche.")
    if not ui.si_no("¿Arrancamos?"):
        return None
    return discos


def elegir_origen_disco():
    ui.banner()
    ui.titulo("¿De qué disco querés sacar los archivos?")
    discos = motor.discos_disponibles()
    for i, d in enumerate(discos, 1):
        libre = motor.espacio_libre(d)
        extra = C.GRIS + ("   (%s libres)" % motor.humano(libre)) + C.R if libre else ""
        print("    " + C.VERDE + "[%d]" % i + C.R + "  %s%s" % (d, extra))
    print("    " + C.ROJO + "[0]" + C.R + "  Volver")
    r = ui.preguntar("Número del disco:",
                     [str(i) for i in range(len(discos) + 1)])
    if r in (None, "0"):
        return None
    return [discos[int(r) - 1]]


def elegir_origen_manual():
    ui.banner()
    ui.titulo("Escribí la ruta de la carpeta que querés copiar")
    ui.gris("  Ejemplo Windows:  C:\\Users\\Juan\\Documentos")
    ui.gris("  Ejemplo Mac:      /Users/juan/Documents")
    ui.gris("  Tip: podés arrastrar la carpeta hasta esta ventana.")
    ruta = ui.pedir_ruta("Ruta:")
    return [ruta] if ruta else None


def elegir_origen_rapido():
    ui.banner()
    ui.titulo("Estas son las carpetas importantes que encontré")
    encontradas = motor.carpetas_personales()
    if not encontradas:
        ui.error("No se encontraron carpetas personales.")
        ui.gris("Probá con la opción [1], que revisa el disco entero.")
        ui.pausa()
        return None

    usuario_actual = None
    for ruta, etiqueta, usuario in encontradas:
        if usuario != usuario_actual:
            usuario_actual = usuario
            print()
            print("  " + C.B + C.AZUL + "Usuario: " + usuario + C.R)
        print("    " + C.VERDE + "·" + C.R + " %-14s" % etiqueta
              + C.GRIS + ruta + C.R)

    print()
    ui.gris("Son %d carpetas de %d usuario(s)."
            % (len(encontradas), len(set(u for _, _, u in encontradas))))
    ui.gris("Se reconocen los nombres en español, inglés y otros")
    ui.gris("idiomas (Escritorio/Desktop, Imágenes/Pictures...).")
    print()
    ui.aviso("Ojo: lo que esté guardado FUERA de estas carpetas no")
    ui.aviso("se va a copiar. Para no perder nada usá la opción [1].")

    if not ui.si_no("¿Seguimos con estas?"):
        return None
    return [r for r, _e, _u in encontradas]


# ------------------------------------------------------------------
#  Elegir donde guardar
# ------------------------------------------------------------------

def elegir_destino():
    """Dos preguntas simples: ¿USB o computadora? y después dónde."""
    while True:
        ui.banner()
        ui.titulo("¿Dónde querés guardar la copia?")
        print()
        print("    " + C.VERDE + "[1]" + C.R + "  " + C.B + "En esta USB" + C.R
              + _libres(RAIZ))
        ui.gris("       Te la llevás puesta. Ideal si la PC anda mal.")
        print()
        print("    " + C.VERDE + "[2]" + C.R + "  " + C.B + "En esta computadora" + C.R)
        ui.gris("       Más rápido, pero queda en la misma máquina.")
        print()
        print("    " + C.ROJO + "[0]" + C.R + "  Cancelar")

        r = ui.preguntar("Número:", ["0", "1", "2"])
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
        print("  Se va a guardar en:")
        print("    " + C.CYAN + destino + C.R)
        if ui.si_no("¿Está bien?"):
            return destino


def elegir_carpeta_computadora():
    ui.banner()
    ui.titulo("¿En qué parte de la computadora?")
    opciones = []

    esc = carpeta_escritorio()
    opciones.append(("Escritorio", esc, "lo vas a ver apenas prendas la PC"))

    des = carpeta_descargas()
    if os.path.abspath(des) != os.path.abspath(esc):
        opciones.append(("Descargas", des, "no llena el Escritorio de carpetas"))

    unidad_escritorio = os.path.splitdrive(esc)[0] + os.sep
    for d in motor.discos_disponibles():
        if os.path.abspath(d) == os.path.abspath(RAIZ):
            continue
        if os.path.abspath(d) == os.path.abspath(unidad_escritorio):
            continue
        opciones.append(("Disco " + d, d, "otro disco de la máquina"))

    print()
    for i, (etiqueta, ruta, nota) in enumerate(opciones, 1):
        print("    " + C.VERDE + "[%d]" % i + C.R + "  " + C.B + etiqueta + C.R
              + _libres(ruta))
        print("         " + C.GRIS + nota + C.R)
        print("         " + C.GRIS + ruta + C.R)
        print()
    print("    " + C.VERDE + "[%d]" % (len(opciones) + 1) + C.R
          + "  Escribir yo la ruta")
    print("    " + C.ROJO + "[0]" + C.R + "  Volver")

    r = ui.preguntar("Número " + C.GRIS + "(ENTER = 1)" + C.R + ":",
                     [str(i) for i in range(len(opciones) + 2)], "1")
    if r in (None, "0"):
        return None
    if r == str(len(opciones) + 1):
        return ui.pedir_ruta("Escribí la ruta completa:")
    return opciones[int(r) - 1][1]


# ------------------------------------------------------------------
#  Progreso
# ------------------------------------------------------------------

def mostrar_escaneo(vistos, nuevos, total_bytes, carpeta):
    corta = carpeta if len(carpeta) <= 38 else "..." + carpeta[-35:]
    sys.stdout.write("\r  Revisados: %-9s  Encontrados: %-7s  %-9s  %-40s"
                     % (vistos, nuevos, motor.humano(total_bytes), corta))
    sys.stdout.flush()


def mostrar_copia(hechos, total, bytes_ok, nombre):
    corta = nombre if len(nombre) <= 28 else nombre[:25] + "..."
    sys.stdout.write("\r  %s  %s/%s  %-30s"
                     % (ui.barra(hechos, total), hechos, total, corta))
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
    ui.aviso("ANTES DE EMPEZAR, algo importante de Mac:")
    print()
    ui.gris("macOS protege el Escritorio, Documentos y Descargas. Si no le")
    ui.gris("das permiso a la Terminal, esas carpetas se van a ver VACÍAS")
    ui.gris("y la copia va a salir incompleta.")
    print()
    ui.gris("Para darle permiso:")
    ui.gris("   1. Abrí  Ajustes del Sistema")
    ui.gris("   2. Entrá en  Privacidad y seguridad")
    ui.gris("   3. Abajo de todo:  Acceso total al disco")
    ui.gris("   4. Activá  Terminal  (y si te lo pide, reiniciá la Terminal)")
    print()
    ui.gris("Igual, al terminar el programa te avisa exactamente qué")
    ui.gris("carpetas no pudo leer. No te vas a quedar con la duda.")


def mostrar_carpetas_ilegibles(escaneo) -> None:
    """Le avisa al usuario que hubo carpetas que no se pudieron leer."""
    if not escaneo.carpetas_ilegibles:
        return
    n = len(escaneo.carpetas_ilegibles)
    print()
    ui.error("¡ATENCIÓN! Hubo %d carpeta(s) que no se pudieron leer." % n)
    ui.aviso("Lo que haya adentro NO va a estar en esta copia.")
    print()
    for ruta, motivo in escaneo.carpetas_ilegibles[:8]:
        ui.gris("  %s" % ruta[:60])
        ui.gris("     %s" % motivo)
    if n > 8:
        ui.gris("  ... y %d carpeta(s) más. La lista completa queda en el REPORTE." % (n - 8))
    print()
    if ES_MAC:
        ui.gris("Suele arreglarse dándole permiso a la Terminal en Ajustes del")
        ui.gris("Sistema > Privacidad y seguridad > Acceso total al disco.")
    else:
        ui.gris("Suele arreglarse abriendo el programa como administrador.")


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
        return _flujo_interno(origenes, destino, solo_revisar, automatico)
    except motor.DestinoNoEscribible as e:
        print()
        ui.error("No se puede guardar la copia ahí.")
        print("  %s" % e)
        print()
        ui.gris("Si es un pendrive, fijate que no tenga la pestañita de")
        ui.gris("proteccion contra escritura puesta. Si no, probá con otra")
        ui.gris("carpeta o con otro disco.")
        ui.pausa()
    finally:
        if temporal:
            shutil.rmtree(temporal, ignore_errors=True)


def _flujo_interno(origenes, destino, solo_revisar, automatico):
    # --- Escaneo ---
    ui.banner()
    ui.titulo("PASO 1 de 3: revisando el disco")
    ui.gris("Solo se está leyendo. No se copia ni se toca nada todavía.")
    ui.gris("En una computadora lenta esto puede tardar varios minutos.")
    aviso_permisos_mac()
    print()

    try:
        escaneo = motor.escanear(origenes, destino, progreso=mostrar_escaneo)
    except KeyboardInterrupt:
        print()
        ui.aviso("Cancelado por vos.")
        ui.pausa()
        return

    print("\n")
    if escaneo.total_archivos == 0:
        ui.aviso("No se encontraron archivos para copiar.")
        mostrar_carpetas_ilegibles(escaneo)
        ui.pausa()
        return

    ui.titulo("Esto es lo que se encontró")
    print("    %-20s %10s %12s" % ("TIPO", "ARCHIVOS", "PESO"))
    print(C.GRIS + "    " + "-" * 44 + C.R)
    for cat, n, b in escaneo.resumen:
        print("    %-20s %10s %12s" % (cat, n, motor.humano(b or 0)))
    print(C.GRIS + "    " + "-" * 44 + C.R)
    print(C.B + "    %-20s %10s %12s"
          % ("TOTAL", escaneo.total_archivos,
             motor.humano(escaneo.total_bytes)) + C.R)

    mostrar_carpetas_ilegibles(escaneo)

    if solo_revisar:
        print()
        ui.gris("(Modo revisión: no se copió nada.)")
        if escaneo.salteados_por_tamano:
            ui.gris("Quedaron afuera %d archivos por ser muy chicos "
                    "(iconos y miniaturas)." % escaneo.salteados_por_tamano)
        ui.pausa()
        return

    # --- Control de espacio ---
    if not _hay_espacio_suficiente(destino, escaneo):
        return

    # --- Como acomodar ---
    if automatico:
        plano = True
        print()
        ui.exito("Se va a copiar TODO, agrupado por tipo,")
        ui.exito("respetando las carpetas con muchas fotos.")
        ui.exito("Si dos archivos se llaman igual se guardan los dos.")
        if not ui.si_no("¿Empezamos?"):
            return
        return _hacer_copia(destino, plano, escaneo)

    if ui.si_no("¿Querés elegir qué tipos copiar? (si no, se copia todo)", "n"):
        elegir_categorias(destino, escaneo.resumen)

    ui.titulo("¿Cómo querés que queden los archivos?")
    print("    " + C.VERDE + "[1]" + C.R
          + "  Todos juntos por tipo, respetando álbumes   "
          + C.GRIS + "← recomendado" + C.R)
    ui.gris("       Las fotos sueltas van juntas en SEGURIDAD/Fotos/")
    ui.gris("       Las carpetas con %d fotos o más se copian enteras,"
            % motor.UMBRAL_ALBUM)
    ui.gris("       con su nombre:  Fotos/Vacaciones Cancun/")
    print("    " + C.VERDE + "[2]" + C.R
          + "  Conservando las carpetas originales de la PC")
    ui.gris("       SEGURIDAD/Fotos/Disco_C/Users/.../foto.jpg")
    r = ui.preguntar("Número " + C.GRIS + "(ENTER = 1)" + C.R + ":",
                     ["1", "2"], "1")
    plano = (r != "2")

    print()
    ui.exito("Recordá: esto COPIA. Los originales quedan intactos.")
    ui.exito("Si dos archivos se llaman igual se guardan los dos.")
    if not ui.si_no("¿Empezamos la copia?"):
        return
    return _hacer_copia(destino, plano, escaneo)


def _hay_espacio_suficiente(destino, escaneo) -> bool:
    """Si no entra, FRENA y ofrece salidas.

    Antes solo mostraba una advertencia y arrancaba igual, con lo cual
    el disco se llenaba y se generaba un error por cada archivo que
    faltaba copiar.
    """
    libre = motor.espacio_libre(destino)
    print()
    print("  Destino : " + C.CYAN + destino + C.R)
    if libre is None:
        return True

    print("  Espacio libre en el destino: " + motor.humano(libre))
    necesario = escaneo.total_bytes * 1.05
    if libre >= necesario:
        return True

    faltan = necesario - libre
    print()
    ui.error("NO HAY ESPACIO SUFICIENTE.")
    ui.aviso("Hacen falta %s más de los que hay libres."
             % motor.humano(faltan))
    print()
    print("    " + C.VERDE + "[1]" + C.R + "  Elegir qué tipos copiar "
          + C.GRIS + "(ej: solo las fotos)" + C.R + "   "
          + C.VERDE + "← recomendado" + C.R)
    print("    " + C.VERDE + "[2]" + C.R + "  Copiar igual hasta donde entre")
    ui.gris("       Se corta solo al llenarse, sin romper nada, y podés")
    ui.gris("       continuar después en otro disco con la opción [5].")
    print("    " + C.ROJO + "[0]" + C.R
          + "  Cancelar y elegir otro destino")

    r = ui.preguntar("Número:", ["0", "1", "2"])
    if r in (None, "0"):
        return False
    if r == "1":
        elegir_categorias(destino, escaneo.resumen)
    return True


def elegir_categorias(destino, resumen):
    print()
    ui.titulo("Elegí qué tipos copiar")
    cats = [c for c, _, _ in resumen]
    for i, (cat, n, b) in enumerate(resumen, 1):
        print("    [%d] %-20s %6s archivos  %10s"
              % (i, cat, n, motor.humano(b or 0)))
    r = ui.preguntar("Escribí los números separados por coma (ej: 1,3):")
    if not r:
        return
    elegidas = set()
    for parte in r.replace(" ", "").split(","):
        if parte.isdigit() and 1 <= int(parte) <= len(cats):
            elegidas.add(cats[int(parte) - 1])
    if not elegidas:
        return

    motor.omitir_categorias(destino, elegidas)
    ui.exito("Listo: se copiarán solo %s." % ", ".join(sorted(elegidas)))


def _hacer_copia(destino, plano, escaneo=None):
    # --- Copia ---
    ui.banner()
    ui.titulo("PASO 2 de 3: copiando")
    ui.gris("Podés cortar con Ctrl+C cuando quieras: el avance se guarda")
    ui.gris("y la próxima vez continúa desde donde quedó.")
    print()

    try:
        resultado = motor.copiar(destino, lote=200, progreso=mostrar_copia,
                                 plano=plano)
    except KeyboardInterrupt:
        print()
        ui.aviso("Copia pausada. El avance quedó guardado.")
        ui.gris("Volvé a entrar y elegí la opción [5] para continuar.")
        ui.pausa()
        return

    print("\n")
    if resultado.get("sin_espacio"):
        ui.error("EL DISCO SE LLENÓ. La copia quedó por la mitad.")
        ui.gris("No se rompió nada: liberá espacio o usá otro disco y")
        ui.gris("continuá con la opción [5].")
        print()

    ui.titulo("PASO 3 de 3: verificando")
    verif = motor.verificar(
        destino, profundo=False,
        progreso=lambda i, t: mostrar_copia(i, t, 0, "verificando"))
    print("\n")

    reporte = motor.escribir_reporte(destino, resultado, verif, escaneo)

    # --- Resultado ---
    ui.banner()
    if resultado.get("sin_espacio"):
        ui.centrar("COPIA INCOMPLETA: EL DISCO SE LLENÓ", C.ROJO + C.B)
    else:
        ui.centrar("COPIA TERMINADA", C.VERDE + C.B)
    print()
    print("    Archivos copiados : " + C.B + str(resultado["copiados"]) + C.R)
    print("    Renombrados       : %d %s"
          % (resultado.get("renombrados", 0),
             C.GRIS + "(nombre repetido, se guardaron los dos)" + C.R))
    print("    Con problemas     : %s%d%s"
          % (C.ROJO if resultado["errores"] else "", resultado["errores"], C.R))
    print("    Peso total        : %s" % motor.humano(resultado["bytes"]))
    print("    Duración          : %.1f minutos" % (resultado["segundos"] / 60))
    ok, faltan, dist, _ = verif
    print()
    print("    Verificación      : %d correctos, %d faltantes, %d distintos"
          % (ok, faltan, dist))

    if escaneo is not None and escaneo.carpetas_ilegibles:
        print()
        ui.error("    Ojo: %d carpeta(s) no se pudieron leer y quedaron"
                 % len(escaneo.carpetas_ilegibles))
        ui.error("    afuera. Están listadas en el REPORTE.")

    print()
    print("    Copia guardada en:")
    print("    " + C.CYAN + destino + C.R)
    print("    Detalle completo: " + C.GRIS + os.path.basename(reporte) + C.R)
    print()
    ui.exito("   Tus archivos originales no fueron modificados.")
    ui.pausa("Presiona ENTER para volver al menú...")


# ------------------------------------------------------------------
#  Continuar / verificar una copia anterior
# ------------------------------------------------------------------

def continuar_anterior():
    ui.banner()
    ui.titulo("Copias anteriores encontradas")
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
        ui.aviso("No se encontraron copias anteriores automáticamente.")
        ruta = ui.preguntar(
            "Escribí la ruta de la copia (o ENTER para volver):", None, "")
        if not ruta:
            return
        candidatos = [ruta.strip().strip('"').strip("'")]
    else:
        for i, c in enumerate(candidatos, 1):
            print("    " + C.VERDE + "[%d]" % i + C.R + " %s" % c)
            try:
                d, _ = motor.estado_copia(c)
                ui.gris("       copiados: %d   pendientes: %d   errores: %d"
                        % (d["copiado"], d["pendiente"], d["error"]))
            except motor.DestinoNoEscribible:
                ui.gris("       (no se puede leer el estado de esta copia)")
        print("    " + C.ROJO + "[0]" + C.R + "  Volver")
        r = ui.preguntar("Número:",
                         [str(i) for i in range(len(candidatos) + 1)])
        if r in (None, "0"):
            return
        candidatos = [candidatos[int(r) - 1]]

    destino = candidatos[0]
    if not os.path.exists(os.path.join(destino, motor.NOMBRE_INDICE)):
        ui.error("Ahí no hay una copia de este programa.")
        ui.pausa()
        return

    try:
        _menu_copia_anterior(destino)
    except motor.DestinoNoEscribible as e:
        print()
        ui.error("No se puede escribir en esa copia.")
        print("  %s" % e)
        ui.pausa()


def _menu_copia_anterior(destino):
    d, bytes_pend = motor.estado_copia(destino)
    print()
    print("    Pendientes: %d  (%s)" % (d["pendiente"], motor.humano(bytes_pend)))
    print("    Errores   : %d" % d["error"])
    if d.get("omitido"):
        print("    Omitidos  : %d" % d["omitido"])
    print()
    print("    " + C.VERDE + "[1]" + C.R + "  Continuar la copia")
    print("    " + C.VERDE + "[2]" + C.R + "  Verificar que todo esté bien (rápido)")
    print("    " + C.VERDE + "[3]" + C.R
          + "  Verificación profunda (compara contenido, lenta)")
    print("    " + C.VERDE + "[4]" + C.R + "  Reintentar los que fallaron")
    print("    " + C.ROJO + "[0]" + C.R + "  Volver")
    r = ui.preguntar("Número:", ["0", "1", "2", "3", "4"])

    if r == "1":
        print()
        try:
            resultado = motor.copiar(destino, lote=200, progreso=mostrar_copia)
        except KeyboardInterrupt:
            print()
            ui.aviso("Pausado. El avance quedó guardado.")
            ui.pausa()
            return
        print("\n")
        if resultado.get("sin_espacio"):
            ui.error("El disco se llenó otra vez. Probá con otro destino.")
        else:
            ui.exito("Copiados ahora: %d  (%s)"
                     % (resultado["copiados"], motor.humano(resultado["bytes"])))
        motor.escribir_reporte(destino, resultado)
        ui.pausa()

    elif r in ("2", "3"):
        print()
        ok, faltan, dist, problemas = motor.verificar(
            destino, profundo=(r == "3"),
            progreso=lambda i, t: mostrar_copia(i, t, 0, "verificando"))
        print("\n")
        print("    Correctos : " + C.VERDE + str(ok) + C.R)
        print("    Faltantes : %s%d%s" % (C.ROJO if faltan else "", faltan, C.R))
        print("    Distintos : %s%d%s" % (C.ROJO if dist else "", dist, C.R))
        if problemas:
            print()
            ui.aviso("  Primeros problemas:")
            for tipo, ruta in problemas[:10]:
                print("      [%s] %s" % (tipo, ruta[:60]))
        ui.pausa()

    elif r == "4":
        n = motor.reintentar_errores(destino)
        print()
        ui.exito("%d archivos vuelven a la cola. Elegí 'Continuar la copia'." % n)
        ui.pausa()


# ------------------------------------------------------------------
#  Ayuda
# ------------------------------------------------------------------

def ayuda():
    ui.banner()
    ui.titulo("Cómo funciona")
    texto = [
        "Este programa busca en la computadora todas las FOTOS, VIDEOS,",
        "DOCUMENTOS (Word, PDF), PRESENTACIONES, HOJAS DE CÁLCULO y AUDIO,",
        "y hace una COPIA en la carpeta que vos elijas.",
        "",
        C.VERDE + "LO MÁS IMPORTANTE:" + C.R,
        "  · El programa NUNCA borra, mueve ni cambia tus archivos.",
        "    Solo los lee y escribe una copia nueva en otro lado.",
        "  · Si se corta la luz o cerrás la ventana, no pasa nada:",
        "    el avance se guarda y podés continuar después (opción 5).",
        "  · Si hay carpetas que el sistema no lo deja leer, te avisa",
        "    cuáles al terminar. No se saltea nada en silencio.",
        "  · Al final revisa que cada copia haya quedado bien y te deja",
        "    un archivo REPORTE.txt con todo el detalle.",
        "",
        C.AMAR + "CONSEJOS:" + C.R,
        "  · Empezá con la opción [4] para ver cuánto pesa todo.",
        "  · Fijate que el disco destino tenga espacio suficiente.",
        "  · En computadoras viejas conviene dejarlo corriendo de noche.",
        "  · No saques la USB mientras esté copiando.",
        "",
        C.GRIS + "Se ignoran las carpetas del sistema (Windows, Archivos de" + C.R,
        C.GRIS + "programa, temporales). Las fotos y videos de menos de" + C.R,
        C.GRIS + "20 KB se saltean por ser íconos o miniaturas; los" + C.R,
        C.GRIS + "documentos se copian aunque pesen muy poco." + C.R,
    ]
    for t in texto:
        print("  " + t)
    ui.pausa()


# ------------------------------------------------------------------

def main():
    while True:
        op = menu_principal()
        if op in (None, "0"):
            ui.banner()
            ui.centrar("Hasta luego.", C.CYAN)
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
            print("  " + C.B + "¿Qué querés revisar?" + C.R)
            print("\n    " + C.VERDE + "[1]" + C.R + "  Mis carpetas personales")
            print("    " + C.VERDE + "[2]" + C.R + "  Un disco entero")
            r = ui.preguntar("Número:", ["1", "2"])
            if r is None:
                continue
            orig = elegir_origen_rapido() if r == "1" else elegir_origen_disco()
            flujo(orig, solo_revisar=True)
        elif op == "5":
            continuar_anterior()
        elif op == "6":
            ayuda()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n  Saliendo...\n")
    except Exception as e:                        # noqa: BLE001
        print()
        ui.error("Ocurrió un error inesperado:")
        print("  %s: %s" % (type(e).__name__, e))
        print()
        ui.gris("Si te vuelve a pasar, anotá este mensaje y reportalo en")
        ui.gris("https://github.com/poncho-ajmv/seguridad-documentos/issues")
        try:
            input("\n  Presiona ENTER para cerrar...")
        except Exception:
            pass
