@echo off
setlocal
title SEGURIDAD DOCUMENTOS  -  poncho_ajmv
chcp 65001 >nul 2>&1
color 0B
cd /d "%~dp0"

REM =====================================================
REM   El Python que viaja en la USB tiene que ignorar la
REM   configuracion de la computadora ajena. Si la maquina
REM   tiene un PYTHONHOME o PYTHONPATH apuntando a otro
REM   lado, el Python portable arranca roto.
REM =====================================================
set "PYTHONHOME="
set "PYTHONPATH="
set "PYTHONSTARTUP="
set "PYTHONUTF8=1"

set "CODIGO=0"

REM =====================================================
REM   1) PERMISOS DE ADMINISTRADOR (opcional)
REM =====================================================
if /i "%~1"=="ELEVADO" goto :buscar_python

net session >nul 2>&1
if %errorlevel% equ 0 goto :buscar_python

cls
echo.
echo   ============================================================
echo                    SEGURIDAD DOCUMENTOS
echo   ============================================================
echo.
echo     Esta computadora puede tener varios usuarios.
echo.
echo     Para copiar tambien los archivos de LOS DEMAS usuarios,
echo     Windows pide permiso de administrador. Va a aparecer una
echo     ventana preguntando si permitis los cambios.
echo.
echo     Si no tenes la clave de administrador, o solo te interesan
echo     TUS archivos, elegi la opcion 2 y segui igual.
echo.
echo   ------------------------------------------------------------
echo.
echo       [1]  Copiar los archivos de TODOS los usuarios
echo            (Windows te va a pedir permiso)
echo.
echo       [2]  Copiar solo MIS archivos
echo            (no pide nada)
echo.
echo   ------------------------------------------------------------
echo.
set "OPCION="
set /p "OPCION=  Escribi 1 o 2 y presiona ENTER (ENTER = 1): "
if not defined OPCION set "OPCION=1"
if "%OPCION%"=="2" goto :buscar_python

REM Guardamos el usuario real antes de elevar: ya elevado,
REM %USERPROFILE% pasa a ser el del administrador.
REM
REM La redireccion va ADELANTE a proposito. Escrito al reves,
REM   echo %USERPROFILE%> archivo
REM cmd.exe lee el ultimo digito de la ruta pegado al > como un
REM numero de descriptor. Con usuarios comunes como "ana2" o "pc1"
REM interpretaba "2>" como redirigir errores y el archivo quedaba
REM vacio: el programa perdia de vista al usuario real y guardaba
REM el respaldo en el Escritorio del administrador.
> "%~dp0sistema\_perfil.txt" echo %USERPROFILE%

powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -ArgumentList 'ELEVADO' -Verb RunAs" 2>nul
if %errorlevel% equ 0 goto :salir

cls
echo.
echo   ------------------------------------------------------------
echo     No se pudieron obtener permisos de administrador.
echo.
echo     El programa va a abrir igual, pero solo va a poder copiar
echo     los archivos de TU usuario, no los de los demas.
echo   ------------------------------------------------------------
echo.
pause

REM =====================================================
REM   2) BUSCAR PYTHON
REM =====================================================
:buscar_python
cd /d "%~dp0"

if exist "%~dp0sistema\python\python.exe" goto :usar_portable

py -3 --version >nul 2>&1
if %errorlevel% equ 0 goto :usar_py

python --version >nul 2>&1
if %errorlevel% equ 0 goto :usar_python

goto :falta_python

:usar_portable
"%~dp0sistema\python\python.exe" "%~dp0sistema\interfaz.py"
set "CODIGO=%errorlevel%"
goto :fin

:usar_py
py -3 "%~dp0sistema\interfaz.py"
set "CODIGO=%errorlevel%"
goto :fin

:usar_python
python "%~dp0sistema\interfaz.py"
set "CODIGO=%errorlevel%"
goto :fin

:falta_python
cls
echo.
echo   ============================================================
echo                    FALTA PYTHON
echo   ============================================================
echo.
echo     La carpeta  sistema\python  no esta o esta incompleta.
echo.
echo     SOLUCION A: volve a copiar la carpeta entera al pendrive
echo                 (probablemente se copio a medias).
echo.
echo     SOLUCION B: instala Python en la computadora
echo                 1) Entra a https://www.python.org/downloads/
echo                 2) Descarga el boton amarillo grande
echo                 3) MARCA la casilla "Add Python to PATH"
echo                 4) Instalar y volver a abrir este archivo
echo.
echo   ============================================================
echo.
pause
goto :salir

:fin
if not "%CODIGO%"=="0" (
    echo.
    echo   ------------------------------------------------------------
    echo     El programa termino con un problema. Codigo: %CODIGO%
    echo     Anota el mensaje que aparece mas arriba.
    echo   ------------------------------------------------------------
    echo.
    pause
)

:salir
endlocal
exit /b
