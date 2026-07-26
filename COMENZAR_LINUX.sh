#!/bin/bash
# ============================================================
#  SEGURIDAD DOCUMENTOS  -  poncho_ajmv
#
#  Uso:  ./COMENZAR_LINUX.sh
#  Si dice "Permiso denegado":  chmod +x COMENZAR_LINUX.sh
#
#  Publicado bajo GNU General Public License v2.0 (ver LICENSE).
# ============================================================

cd "$(dirname "$0")" || exit 1
clear

unset PYTHONHOME PYTHONPATH PYTHONSTARTUP
export PYTHONUTF8=1

if ! command -v python3 >/dev/null 2>&1; then
    echo ""
    echo "  Falta Python 3. Instalalo con alguno de estos comandos:"
    echo ""
    echo "    Ubuntu / Debian / Mint :  sudo apt install python3"
    echo "    Fedora                 :  sudo dnf install python3"
    echo "    Arch                   :  sudo pacman -S python"
    echo "    openSUSE               :  sudo zypper install python3"
    echo ""
    read -r -p "  Presiona ENTER para cerrar..."
    exit 1
fi

if ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 7) else 1)' 2>/dev/null; then
    echo ""
    echo "  El Python instalado es muy viejo: $(python3 --version 2>&1)"
    echo "  Hace falta Python 3.7 o mas nuevo."
    echo ""
    read -r -p "  Presiona ENTER para cerrar..."
    exit 1
fi

# Sin sudo solo se ven los archivos del usuario actual. No se fuerza
# nada: el programa avisa al final que carpetas no pudo leer.
if [ "$(id -u)" -ne 0 ]; then
    echo ""
    echo "  Nota: sin sudo se copian solo TUS archivos."
    echo "  Para incluir los de los demas usuarios de esta maquina:"
    echo ""
    echo "      sudo ./COMENZAR_LINUX.sh"
    echo ""
fi

exec python3 "sistema/interfaz.py"
