#!/bin/bash
# ============================================================
#  SEGURIDAD DOCUMENTOS  -  poncho_ajmv
#  Doble clic para abrir en Mac.
#  Si no abre: clic derecho > Abrir > Abrir.
#
#  Publicado bajo GNU General Public License v2.0 (ver LICENSE).
# ============================================================

cd "$(dirname "$0")" || exit 1
clear

# El Python del sistema no tiene por que heredar configuracion rara.
unset PYTHONHOME PYTHONPATH PYTHONSTARTUP
export PYTHONUTF8=1

separador() {
    echo "  ============================================================"
}

# En un Mac recien sacado de la caja existe /usr/bin/python3, pero es
# un señuelo: al ejecutarlo abre el instalador de las herramientas de
# Xcode y falla. Por eso no alcanza con "command -v python3": hay que
# ejecutarlo de verdad y ver si responde.
if ! python3 -c 'import sys' >/dev/null 2>&1; then
    echo ""
    separador
    echo "                   FALTA INSTALAR PYTHON 3"
    separador
    echo ""
    echo "   En la ventana que va a aparecer, presiona 'Instalar'."
    echo "   La descarga tarda unos minutos."
    echo "   Cuando termine, vuelve a abrir este archivo."
    echo ""
    echo "   Si no aparece ninguna ventana, descargalo a mano de:"
    echo "   https://www.python.org/downloads/"
    echo ""
    separador
    echo ""
    xcode-select --install 2>/dev/null
    read -r -p "  Presiona ENTER para cerrar..."
    exit 1
fi

if ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 7) else 1)' 2>/dev/null; then
    VERSION=$(python3 --version 2>&1)
    echo ""
    separador
    echo "                  EL PYTHON ES MUY VIEJO"
    separador
    echo ""
    echo "   Esta instalado: $VERSION"
    echo "   Hace falta Python 3.7 o mas nuevo."
    echo ""
    echo "   Descargalo de:  https://www.python.org/downloads/"
    echo ""
    separador
    echo ""
    read -r -p "  Presiona ENTER para cerrar..."
    exit 1
fi

# Aviso de permisos: sin Acceso total al disco, macOS le muestra al
# programa un Escritorio y un Documentos VACIOS, sin dar ningun error.
# La copia sale incompleta y nadie se entera. El programa lo repite
# adentro y ademas avisa al final que carpetas no pudo leer.
# Ojo con el test: con Acceso total al disco denegado la carpeta sigue
# figurando como legible. El bloqueo aparece recien al intentar LISTARLA,
# asi que hay que probar un ls de verdad.
if [ -d "$HOME/Desktop" ] && ! ls "$HOME/Desktop" >/dev/null 2>&1; then
    echo ""
    separador
    echo "               FALTA DARLE PERMISO A LA TERMINAL"
    separador
    echo ""
    echo "   macOS no esta dejando leer tus carpetas personales."
    echo ""
    echo "   1. Abri  Ajustes del Sistema"
    echo "   2. Entra en  Privacidad y seguridad"
    echo "   3. Abajo de todo:  Acceso total al disco"
    echo "   4. Activa  Terminal"
    echo "   5. Cerra la Terminal y volve a abrir este archivo"
    echo ""
    separador
    echo ""
    read -r -p "  Presiona ENTER para seguir igual (o cerra la ventana)..."
fi

exec python3 "sistema/interfaz.py"
