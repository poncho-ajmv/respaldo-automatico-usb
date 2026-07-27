# -*- coding: utf-8 -*-
"""
textos.py  -  Idiomas de SEGURIDAD DOCUMENTOS
============================================================
El programa arranca en el idioma de la computadora y se puede
cambiar desde el menu de Configuracion.

COMO FUNCIONA
    La clave de cada texto es el texto en castellano. Asi el codigo
    sigue leyendose como una frase y no como t("menu.opcion.3"), y lo
    que todavia no este traducido sale en castellano en vez de romper
    el programa o mostrar una clave vacia.

    Para agregar un idioma hay que hacer exactamente tres cosas:
      1. Copiar el diccionario INGLES y traducir la parte derecha.
      2. Sumarlo a TRADUCCIONES con su codigo.
      3. Sumar (codigo, "Nombre en ese idioma") a IDIOMAS.
    Nada mas: ni el menu ni las pantallas se tocan.

UNA REGLA QUE NO SE TOCA
    Las preguntas de si o no muestran SIEMPRE [y/n], en cualquier
    idioma. Es a proposito: es la forma que la gente ya vio mil veces
    en cualquier programa, y no cambia al cambiar el idioma.

Copyright (C) 2026  poncho_ajmv
Publicado bajo GNU General Public License v2.0 (ver LICENSE).
"""

import os
from typing import Dict, Optional

__all__ = ["t", "idioma", "poner_idioma", "IDIOMAS", "codigos",
           "nombre_del_idioma", "idioma_del_sistema"]

CASTELLANO = "es"
INGLES_COD = "en"

# Cada idioma se nombra en su propio idioma, como hace todo el mundo.
# Asi agregar un tercero es sumar una linea aca y un diccionario abajo,
# sin tener que traducir los nombres de los idiomas entre si.
IDIOMAS = [
    (CASTELLANO, "Español"),
    (INGLES_COD, "English"),
]

ARCHIVO_IDIOMA = "_idioma.txt"

_idioma = None            # se resuelve la primera vez que se pide
_carpeta = os.path.dirname(os.path.abspath(__file__))


# ------------------------------------------------------------------
#  Diccionario ingles
# ------------------------------------------------------------------
#
# Izquierda: el texto tal cual esta en el codigo, en castellano.
# Derecha:   como se dice en ingles.
#
# Los %s, %d y demas marcadores tienen que aparecer en los dos lados y
# en el mismo orden: hay una prueba que lo comprueba.

INGLES = {
    # --- Menu principal ---
    "¿Qué querés hacer?": "What would you like to do?",
    "COPIAR TODO": "COPY EVERYTHING",
    "%s lo normal, empezá por acá": "%s the usual one, start here",
    "       Busca en TODO el disco: nada se queda afuera.":
        "       Searches the WHOLE disk: nothing is left out.",
    "  Copia rápida ": "  Quick copy ",
    "(solo las carpetas personales)": "(personal folders only)",
    "       Escritorio, Documentos, Descargas, Imágenes, Videos,":
        "       Desktop, Documents, Downloads, Pictures, Videos,",
    "       Música, Escaneos, OneDrive, Dropbox y Google Drive.":
        "       Music, Scans, OneDrive, Dropbox and Google Drive.",
    "  Elegir yo la carpeta a copiar": "  Let me pick the folder to copy",
    "  Solo revisar qué hay ": "  Just check what's there ",
    "(no copia nada)": "(copies nothing)",
    "  Continuar una copia que quedó a medias":
        "  Resume a copy that was left unfinished",
    "  Revisar que no falte nada": "  Check that nothing is missing",
    "(controla una copia ya hecha)": "(checks a copy already made)",
    "  Ayuda": "  Help",
    "  Configuración": "  Settings",
    "(idioma)": "(language)",
    "  Salir": "  Quit",
    "Escribí el número y presioná ENTER ": "Type the number and press ENTER ",
    "(ENTER = 1)": "(ENTER = 1)",
    "(ENTER = 0)": "(ENTER = 0)",
    "Hasta luego.": "See you.",

    # --- Elegir de donde copiar ---
    "Se va a revisar todo esto": "All of this will be searched",
    "Se saltean las carpetas de Windows, los programas y":
        "Windows folders, program files and temporary files are",
    "los temporales. Esto puede tardar bastante en una":
        "skipped. This can take a long while on a slow",
    "computadora lenta: conviene dejarlo de noche.":
        "computer: better to leave it running overnight.",
    "¿Arrancamos?": "Shall we start?",
    "¿De qué disco querés sacar los archivos?":
        "Which disk should the files come from?",
    "Número del disco:": "Disk number:",
    "Escribí la ruta de la carpeta que querés copiar":
        "Type the path of the folder you want to copy",
    "  Ejemplo Windows:  C:\\Users\\Juan\\Documentos":
        "  Windows example:  C:\\Users\\John\\Documents",
    "  Ejemplo Mac:      /Users/juan/Documents":
        "  Mac example:      /Users/john/Documents",
    "  Tip: podés arrastrar la carpeta hasta esta ventana.":
        "  Tip: you can drag the folder onto this window.",
    "Ruta:": "Path:",
    "Estas son las carpetas importantes que encontré":
        "These are the important folders I found",
    "No se encontraron carpetas personales.": "No personal folders found.",
    "Probá con la opción [1], que revisa el disco entero.":
        "Try option [1], which searches the whole disk.",
    "Usuario: ": "User: ",
    "Son %d carpetas de %d usuario(s).": "%d folders from %d user(s).",
    "Se reconocen los nombres en español, inglés y otros":
        "Folder names are recognised in Spanish, English and other",
    "idiomas (Escritorio/Desktop, Imágenes/Pictures...).":
        "languages (Escritorio/Desktop, Imágenes/Pictures...).",
    "Ojo: lo que esté guardado FUERA de estas carpetas no":
        "Careful: anything saved OUTSIDE these folders will not",
    "se va a copiar. Para no perder nada usá la opción [1].":
        "be copied. To leave nothing out, use option [1].",
    "¿Seguimos con estas?": "Go ahead with these?",
    "¿Qué querés revisar?": "What do you want to check?",
    "  Mis carpetas personales": "  My personal folders",
    "  Un disco entero": "  A whole disk",
    "  Volver": "  Back",
    "  Cancelar": "  Cancel",
    "  Volver al menú": "  Back to the menu",
    "Número:": "Number:",
    "Número ": "Number ",

    # --- Elegir donde guardar ---
    "¿Dónde querés guardar la copia?": "Where should the copy be saved?",
    "En esta USB": "On this USB drive",
    "       Te la llevás puesta. Ideal si la PC anda mal.":
        "       You take it with you. Best if the PC is failing.",
    "En esta computadora": "On this computer",
    "       Más rápido, pero queda en la misma máquina.":
        "       Faster, but it stays on the same machine.",
    "  Se va a guardar en:": "  It will be saved in:",
    "¿Está bien?": "Is that right?",
    "¿En qué parte de la computadora?": "Where on the computer?",
    "lo vas a ver apenas prendas la PC":
        "you'll see it as soon as you turn the PC on",
    "no llena el Escritorio de carpetas":
        "keeps the Desktop free of folders",
    "otro disco de la máquina": "another disk on this machine",
    "Escritorio": "Desktop",
    "Descargas": "Downloads",
    "Disco ": "Disk ",
    "  Escribir yo la ruta": "  Let me type the path",
    "Escribí la ruta completa:": "Type the full path:",
    "Esa carpeta no existe o no se puede abrir.":
        "That folder does not exist or cannot be opened.",

    # --- Escaneo ---
    "PASO 1 de 3: revisando el disco": "STEP 1 of 3: searching the disk",
    "Solo se está leyendo. No se copia ni se toca nada todavía.":
        "Only reading. Nothing is copied or touched yet.",
    "En una computadora lenta esto puede tardar varios minutos.":
        "On a slow computer this can take several minutes.",
    "Cancelado por vos.": "Cancelled by you.",
    "No se encontraron archivos para copiar.": "No files found to copy.",
    "Esto es lo que se encontró": "This is what was found",
    "TIPO": "TYPE",
    "ARCHIVOS": "FILES",
    "PESO": "SIZE",
    "TOTAL": "TOTAL",
    "(Modo revisión: no se copió nada.)":
        "(Check mode: nothing was copied.)",
    "Quedaron afuera %d archivos por ser muy chicos (iconos y miniaturas).":
        "%d files were left out for being too small (icons and thumbnails).",

    # --- Aviso de macOS ---
    "ANTES DE EMPEZAR, algo importante de Mac:":
        "BEFORE WE START, something important about Mac:",
    "macOS protege el Escritorio, Documentos y Descargas. Si no le":
        "macOS protects Desktop, Documents and Downloads. Unless you",
    "das permiso a la Terminal, esas carpetas se van a ver VACÍAS":
        "grant Terminal permission, those folders will look EMPTY",
    "y la copia va a salir incompleta.": "and the copy will be incomplete.",
    "Para darle permiso:": "To grant permission:",
    "   1. Abrí  Ajustes del Sistema": "   1. Open  System Settings",
    "   2. Entrá en  Privacidad y seguridad":
        "   2. Go to  Privacy & Security",
    "   3. Abajo de todo:  Acceso total al disco":
        "   3. At the bottom:  Full Disk Access",
    "   4. Activá  Terminal  (y si te lo pide, reiniciá la Terminal)":
        "   4. Turn on  Terminal  (restart Terminal if asked)",
    "Igual, al terminar el programa te avisa exactamente qué":
        "Either way, when it finishes the program tells you exactly",
    "carpetas no pudo leer. No te vas a quedar con la duda.":
        "which folders it could not read. You won't be left guessing.",

    # --- Carpetas ilegibles ---
    "¡ATENCIÓN! Hubo %d carpeta(s) que no se pudieron leer.":
        "WARNING! %d folder(s) could not be read.",
    "Lo que haya adentro NO va a estar en esta copia.":
        "Whatever is inside will NOT be in this copy.",
    "  ... y %d carpeta(s) más. La lista completa queda en el REPORTE.":
        "  ... and %d more folder(s). The full list is in the REPORT.",
    "Suele arreglarse dándole permiso a la Terminal en Ajustes del":
        "Usually fixed by granting Terminal permission in System",
    "Sistema > Privacidad y seguridad > Acceso total al disco.":
        "Settings > Privacy & Security > Full Disk Access.",
    "Suele arreglarse abriendo el programa como administrador.":
        "Usually fixed by opening the program as administrator.",

    # --- Espacio ---
    "  Destino : ": "  Saving to: ",
    "  Espacio libre en el destino: ": "  Free space there: ",
    "NO HAY ESPACIO SUFICIENTE.": "NOT ENOUGH SPACE.",
    "Hacen falta %s más de los que hay libres.":
        "%s more than the free space is needed.",
    "Guardar en otro lugar": "Save somewhere else",
    "       Otro disco, otro pendrive, o una carpeta de la PC.":
        "       Another disk, another USB drive, or a PC folder.",
    "       No hay que volver a revisar el disco: lo encontrado":
        "       No need to search the disk again: what was found",
    "       se lleva al lugar nuevo y la copia sigue igual.":
        "       moves to the new place and the copy carries on.",
    "  Elegir qué tipos copiar ": "  Choose which types to copy ",
    "(ej: solo las fotos)": "(e.g. photos only)",
    "  Copiar igual hasta donde entre": "  Copy anyway until it fills up",
    "       Se corta solo al llenarse, sin romper nada, y podés":
        "       It stops by itself when full, breaking nothing, and you",
    "       continuar después en otro disco con la opción [5].":
        "       can continue later on another disk with option [5].",
    "Llevando lo encontrado al lugar nuevo...":
        "Moving what was found to the new place...",
    "Ahí tampoco se puede escribir.": "That place is not writable either.",
    "Listo: no hizo falta volver a revisar el disco.":
        "Done: no need to search the disk again.",
    "  Ahora se van a copiar %d archivos (%s).":
        "  %d files will now be copied (%s).",
    "Con esa elección no queda ningún archivo para copiar.":
        "With that choice there are no files left to copy.",
    "Elegí qué tipos copiar": "Choose which types to copy",
    "Escribí los números separados por coma (ej: 1,3):":
        "Type the numbers separated by commas (e.g. 1,3):",
    "Listo: se copiarán solo %s.": "Done: only %s will be copied.",

    # --- Como acomodar ---
    "¿Cómo querés que queden los archivos?":
        "How should the files be arranged?",
    "  Todos juntos por tipo, respetando álbumes   ":
        "  All together by type, keeping albums   ",
    "%s recomendado": "%s recommended",
    "       Las fotos sueltas van juntas en SEGURIDAD/Fotos/":
        "       Loose photos go together in SEGURIDAD/Fotos/",
    "       Las carpetas con %d fotos o más se copian enteras,":
        "       Folders with %d photos or more are copied whole,",
    "       con su nombre:  Fotos/Vacaciones Cancun/":
        "       with their name:  Fotos/Vacaciones Cancun/",
    "  Conservando las carpetas originales de la PC":
        "  Keeping the original folders from the PC",
    "       SEGURIDAD/Fotos/Disco_C/Users/.../foto.jpg":
        "       SEGURIDAD/Fotos/Disco_C/Users/.../photo.jpg",
    "¿Querés elegir qué tipos copiar? (si no, se copia todo)":
        "Want to choose which types to copy? (if not, everything is copied)",
    "Se va a copiar TODO, agrupado por tipo,":
        "EVERYTHING will be copied, grouped by type,",
    "respetando las carpetas con muchas fotos.":
        "keeping folders that hold many photos together.",
    "Si dos archivos se llaman igual se guardan los dos.":
        "If two files share a name, both are kept.",
    "¿Empezamos?": "Shall we begin?",
    "Recordá: esto COPIA. Los originales quedan intactos.":
        "Remember: this COPIES. The originals stay untouched.",
    "¿Empezamos la copia?": "Start the copy?",

    # --- Copia ---
    "PASO 2 de 3: copiando": "STEP 2 of 3: copying",
    "Podés cortar con Ctrl+C cuando quieras: el avance se guarda":
        "You can stop with Ctrl+C whenever you like: progress is saved",
    "y la próxima vez continúa desde donde quedó.":
        "and next time it resumes where it left off.",
    "Pausado. El avance quedó guardado.": "Paused. Progress was saved.",
    "Volvé a entrar y elegí la opción [5] para continuar.":
        "Open it again and choose option [5] to continue.",
    "Copia pausada. Los %d archivos que alcanzó a copiar":
        "Copy paused. The %d files it managed to copy",
    "quedaron guardados: no se van a copiar dos veces.":
        "were saved: they will not be copied twice.",
    "EL DISCO SE LLENÓ. La copia quedó por la mitad.":
        "THE DISK IS FULL. The copy stopped halfway.",
    "No se rompió nada: liberá espacio o usá otro disco.":
        "Nothing broke: free up space or use another disk.",
    "Copiados ahora: %d  (%s)": "Copied now: %d  (%s)",
    "%d no se pudieron copiar. Mirá el REPORTE.":
        "%d could not be copied. Check the REPORT.",

    # --- Resultado ---
    "PASO 3 de 3: verificando": "STEP 3 of 3: verifying",
    "COPIA TERMINADA": "COPY FINISHED",
    "COPIA INCOMPLETA: EL DISCO SE LLENÓ": "COPY INCOMPLETE: THE DISK FILLED UP",
    "COPIA PAUSADA POR VOS": "COPY PAUSED BY YOU",
    "    Archivos copiados : ": "    Files copied     : ",
    "    Renombrados       : %d %s": "    Renamed          : %d %s",
    "(nombre repetido, se guardaron los dos)":
        "(duplicate name, both were kept)",
    "    Con problemas     : %s%d%s": "    With problems    : %s%d%s",
    "    Peso total        : %s": "    Total size       : %s",
    "    Duración          : %.1f minutos": "    Duration         : %.1f minutes",
    "    Verificación      : %d correctos, %d faltantes, %d distintos":
        "    Verification     : %d correct, %d missing, %d different",
    "    Copia guardada en:": "    Copy saved in:",
    "    Detalle completo: ": "    Full detail: ",
    "   Tus archivos originales no fueron modificados.":
        "   Your original files were not modified.",
    "    Ojo: %d carpeta(s) no se pudieron leer y quedaron":
        "    Careful: %d folder(s) could not be read and were",
    "    afuera. Están listadas en el REPORTE.":
        "    left out. They are listed in the REPORT.",
    "Presiona ENTER para hacer la revisión final...":
        "Press ENTER for the final check...",
    "Presiona ENTER para volver al menú...":
        "Press ENTER to go back to the menu...",
    "Presiona ENTER para continuar...": "Press ENTER to continue...",
    "No se pudo escribir el REPORTE.txt (%s).":
        "REPORTE.txt could not be written (%s).",
    "La copia está igual: esto era solo el resumen escrito.":
        "The copy is fine: this was only the written summary.",

    # --- Revision ---
    "Revisando la copia": "Checking the copy",
    "Revisión cancelada.": "Check cancelled.",
    "REVISIÓN FINAL: uno por uno": "FINAL CHECK: one by one",
    "Se comparó la huella digital de cada archivo: si un byte":
        "Each file's fingerprint was compared: if a single byte",
    "hubiera cambiado, aparecería como DIFERENTE.":
        "had changed, it would show up as DIFFERENT.",
    "Se comprobó que cada archivo esté en la copia y que pese":
        "Every file was checked to be in the copy and to weigh",
    "exactamente lo mismo que el original.":
        "exactly the same as the original.",
    "ENCONTRADOS": "FOUND",
    "EN LA COPIA": "IN THE COPY",
    "ESTADO": "STATUS",
    "completo": "complete",
    "faltan %d": "%d missing",
    "REVISIÓN COMPLETA": "CHECK COMPLETE",
    "    Archivos en el disco     : %d": "    Files on the disk    : %d",
    "    Archivos en la copia     : ": "    Files in the copy    : ",
    "    Faltantes                : ": "    Missing              : ",
    "    Diferentes               : ": "    Different            : ",
    "     TODO LO QUE HAY EN ESTA COMPUTADORA ESTA EN LA":
        "     EVERYTHING ON THIS COMPUTER IS IN THE COPY.",
    "     COPIA. NO FALTA NADA.": "     NOTHING IS MISSING.",
    "   Se comparó el contenido completo de cada archivo, no":
        "   The full contents of every file were compared, not",
    "   solo el tamaño. La copia está sana.":
        "   just the size. The copy is healthy.",
    "   Se comprobó que cada archivo esté y pese lo mismo.":
        "   Every file was checked to be there and weigh the same.",
    "   Se puede además comparar el contenido de cada uno, para":
        "   The contents of each one can also be compared, to",
    "   descartar que alguno se haya dañado. Es más lento porque":
        "   rule out damage. It is slower because the whole copy",
    "   hay que leer la copia entera.": "   has to be read.",
    "  Comparar también el contenido": "  Compare the contents too",
    "  Volver a revisar desde cero ": "  Check everything from scratch ",
    "(recorre el disco de nuevo)": "(searches the disk again)",
    "  Listo, volver al menú": "  Done, back to the menu",
    "Faltan %d archivos (%s).": "%d files are missing (%s).",
    "  ... y %d más. La lista completa está en el REPORTE.":
        "  ... and %d more. The full list is in the REPORT.",
    "Todo lo que se intentó copiar está bien copiado.":
        "Everything that was meant to be copied is copied correctly.",
    "Esta copia no tiene ningún archivo anotado.":
        "This copy has no files recorded in it.",
    "Pero hay %d carpeta(s) que el sistema no dejó leer, así":
        "But %d folder(s) could not be read, so it cannot be",
    "que no se puede afirmar que esté todo:": "claimed that everything is here:",
    "  Dale permiso a la Terminal en Ajustes del Sistema >":
        "  Grant Terminal permission in System Settings >",
    "  Privacidad y seguridad > Acceso total al disco, y":
        "  Privacy & Security > Full Disk Access, and then choose",
    "  después elegí acá 'Revisar todo desde cero'.":
        "  'Check everything from scratch' here.",
    "  Cerrá el programa, volvé a abrirlo como administrador":
        "  Close the program, open it again as administrator",
    "  y elegí acá 'Revisar todo desde cero'.":
        "  and choose 'Check everything from scratch' here.",
    "Además vos elegiste no copiar %d archivos.":
        "You also chose not to copy %d files.",

    # --- Que hacer con lo que falta ---
    "Copiar de nuevo solo los %d que faltan":
        "Copy again just the %d that are missing",
    "Rápido: no vuelve a revisar el disco, ya sabe cuáles son.":
        "Fast: it does not search the disk again, it knows which ones.",
    "Revisar todo desde cero": "Check everything from scratch",
    "Vuelve a recorrer el disco entero y compara con lo que":
        "Searches the whole disk again and compares it with what",
    "hay copiado. Encuentra también los archivos que la primera":
        "is copied. It also finds files that could not be read the",
    "vez no se pudieron leer, y los que cambiaron o aparecieron":
        "first time, and those that changed or appeared",
    "después. Tarda lo mismo que el escaneo original.":
        "afterwards. It takes as long as the original search.",
    "Comparar el contenido de cada archivo": "Compare the contents of every file",
    "Detecta archivos dañados aunque pesen lo mismo.":
        "Detects damaged files even when the size matches.",
    "Volver a revisar y comparar de nuevo": "Check and compare again",
    "Vuelve a mirar la copia y muestra el resultado":
        "Looks at the copy again and shows the updated",
    "actualizado. No revisa el disco: son segundos.":
        "result. It does not search the disk: it takes seconds.",
    "Ver dónde está el REPORTE.txt": "Show where REPORTE.txt is",
    "Abrilo con el Bloc de notas.": "Open it with Notepad.",
    "%d archivos vuelven a la cola.": "%d files go back into the queue.",
    "Comparando el contenido de cada archivo":
        "Comparing the contents of every file",
    "Se lee cada archivo de la copia y se compara su huella":
        "Every file in the copy is read and its fingerprint compared",
    "digital con la que se calculó al copiarlo. Esto detecta":
        "with the one taken while copying. This detects",
    "archivos dañados, no solo faltantes.":
        "damaged files, not just missing ones.",
    "Puede tardar bastante: dejalo corriendo.":
        "It can take a while: let it run.",
    "Cancelado.": "Cancelled.",

    # --- Revisar desde cero ---
    "REVISANDO TODO DESDE CERO": "CHECKING EVERYTHING FROM SCRATCH",
    "Recorriendo el disco de nuevo y comparando con la copia.":
        "Searching the disk again and comparing it with the copy.",
    "Los archivos que ya están bien no se vuelven a copiar.":
        "Files that are already fine are not copied again.",
    "Se puede además comparar el contenido de cada archivo, para":
        "The contents of every file can also be compared, to",
    "detectar los que estén dañados aunque pesen lo mismo. Es":
        "spot damaged ones even when the size matches. It is",
    "mucho más lento porque hay que leer la copia entera.":
        "much slower because the whole copy has to be read.",
    "¿Comparar también el contenido?": "Compare the contents too?",
    "Cancelado. No se perdió nada.": "Cancelled. Nothing was lost.",
    "Resultado de la revisión": "Result of the check",
    "    Ya estaban bien copiados     : ": "    Already copied fine  : ",
    "    Faltaban de la vez anterior  : ": "    Missing from before  : ",
    "    Cambiaron desde el respaldo  : ": "    Changed since backup : ",
    "(se guardan las dos versiones)": "(both versions are kept)",
    "    Aparecieron ahora            : ": "    Appeared now         : ",
    "(archivos nuevos o que antes no se pudieron leer)":
        "(new files, or ones that could not be read before)",
    "    Para copiar                  : %d   (%s)":
        "    To copy              : %d   (%s)",
    "No falta nada. La copia está completa.":
        "Nothing is missing. The copy is complete.",
    "Los %d que ya estaban no se tocan: solo se agregan los %d.":
        "The %d already there are untouched: only %d are added.",
    "¿Los copiamos ahora?": "Copy them now?",

    # --- Copia anterior ---
    "Copias anteriores encontradas": "Previous copies found",
    "¿Qué copia querés revisar?": "Which copy do you want to check?",
    "No se encontraron copias anteriores automáticamente.":
        "No previous copies were found automatically.",
    "Escribí la ruta de la copia (o ENTER para volver):":
        "Type the path of the copy (or ENTER to go back):",
    "       (no se pudo leer el estado de esta copia)":
        "       (the status of this copy could not be read)",
    "       copiados: %d   pendientes: %d   errores: %d":
        "       copied: %d   pending: %d   errors: %d",
    "Ahí no hay una copia de este programa.":
        "There is no copy made by this program there.",
    "    Pendientes: %d  (%s)": "    Pending: %d  (%s)",
    "    Errores   : %d": "    Errors : %d",
    "    Omitidos  : %d": "    Skipped: %d",
    "  Continuar la copia": "  Resume the copy",
    "  Reintentar los que fallaron": "  Retry the ones that failed",
    "%d archivos vuelven a la cola. Elegí 'Continuar la copia'.":
        "%d files go back into the queue. Choose 'Resume the copy'.",
    "No se puede escribir en esa copia.": "That copy cannot be written to.",
    "No se puede guardar la copia ahí.": "The copy cannot be saved there.",
    "Si es un pendrive, fijate que no tenga la pestañita de":
        "If it is a USB drive, check that the write-protection",
    "proteccion contra escritura puesta. Si no, probá con otra":
        "switch is off. Otherwise try another folder or",
    "carpeta o con otro disco.": "another disk.",

    # --- Ayuda ---
    "Cómo funciona": "How it works",
    "Este programa busca en la computadora todas las FOTOS, VIDEOS,":
        "This program searches the computer for every PHOTO, VIDEO,",
    "DOCUMENTOS (Word, PDF), PRESENTACIONES, HOJAS DE CÁLCULO y AUDIO,":
        "DOCUMENT (Word, PDF), PRESENTATION, SPREADSHEET and AUDIO file,",
    "y hace una COPIA en la carpeta que vos elijas.":
        "and makes a COPY in the folder you choose.",
    "LO MÁS IMPORTANTE:": "THE MOST IMPORTANT PART:",
    "  · El programa NUNCA borra, mueve ni cambia tus archivos.":
        "  · The program NEVER deletes, moves or changes your files.",
    "    Solo los lee y escribe una copia nueva en otro lado.":
        "    It only reads them and writes a new copy elsewhere.",
    "  · Si se corta la luz o cerrás la ventana, no pasa nada:":
        "  · If the power goes out or you close the window, no harm:",
    "    el avance se guarda y podés continuar después (opción 5).":
        "    progress is saved and you can continue later (option 5).",
    "  · Si hay carpetas que el sistema no lo deja leer, te avisa":
        "  · If there are folders it is not allowed to read, it tells",
    "    cuáles al terminar. No se saltea nada en silencio.":
        "    you which at the end. Nothing is skipped in silence.",
    "  · Al final revisa archivo por archivo que no falte nada y te":
        "  · At the end it checks file by file that nothing is missing",
    "    deja un REPORTE.txt con todo el detalle.":
        "    and leaves a REPORTE.txt with the full detail.",
    "REVISAR QUE NO FALTE NADA (opción 6):":
        "CHECK THAT NOTHING IS MISSING (option 6):",
    "  Al terminar de copiar, y también cuando quieras después, el":
        "  When the copy finishes, and whenever you like afterwards,",
    "  programa compara lo que hay en el disco con lo que hay en la":
        "  the program compares what is on the disk with what is in",
    "  copia. Si falta algo te deja copiar solo eso, o revisar todo":
        "  the copy. If something is missing you can copy just that,",
    "  desde cero para encontrar los archivos que la primera vez no":
        "  or check everything from scratch to find the files that",
    "  se pudieron leer. También puede comparar el contenido byte a":
        "  could not be read the first time. It can also compare the",
    "  byte, para detectar archivos dañados aunque pesen lo mismo.":
        "  contents byte by byte, to spot damaged files.",
    "CONSEJOS:": "TIPS:",
    "  · Empezá con la opción [4] para ver cuánto pesa todo.":
        "  · Start with option [4] to see how much everything weighs.",
    "  · Fijate que el disco destino tenga espacio suficiente.":
        "  · Make sure the destination disk has enough room.",
    "  · En computadoras viejas conviene dejarlo corriendo de noche.":
        "  · On old computers, leave it running overnight.",
    "  · No saques la USB mientras esté copiando.":
        "  · Do not unplug the USB drive while it is copying.",
    "Se ignoran las carpetas del sistema (Windows, Archivos de":
        "System folders are ignored (Windows, Program Files,",
    "programa, temporales). Las fotos y videos de menos de":
        "temporary files). Photos and videos under 20 KB are",
    "20 KB se saltean por ser íconos o miniaturas; los":
        "skipped for being icons or thumbnails; documents are",
    "documentos se copian aunque pesen muy poco.":
        "copied no matter how small they are.",

    # --- Configuracion ---
    "Configuración": "Settings",
    "Idioma / Language": "Idioma / Language",
    "El idioma se guarda en la USB y se recuerda la próxima vez.":
        "The language is saved on the USB drive and remembered next time.",
    "Idioma cambiado a %s.": "Language changed to %s.",
    "No se pudo guardar el idioma (la USB puede estar protegida).":
        "The language could not be saved (the USB drive may be protected).",
    "Se va a usar en esta sesión igual.": "It will be used for this session anyway.",
    "Detectado del sistema": "Detected from the system",

    # --- Errores ---
    "Escribi  y  para si,  o  n  para no.":
        "Type  y  for yes,  or  n  for no.",
    "Opcion no valida. Escribe una de: %s":
        "Not a valid option. Type one of: %s",
    "revisando": "checking",
    "Ojo: estos ya fallaron una vez. Si no cambió":
        "Careful: these already failed once. If nothing has",
    "nada, va a volver a pasar lo mismo.": "changed, it will happen again.",
    "Probá cerrar y abrir como administrador.":
        "Try closing it and opening it as administrator.",
    "Probá darle Acceso total al disco a la Terminal.":
        "Try granting Full Disk Access to Terminal.",
    "Copia de seguridad portatil": "Portable backup",
    "por": "by",
    # mensajes que nacen en motor.py y se muestran tal cual
    "esta copia no anoto de que discos salio":
        "this copy did not record which disks it came from",
    "ahi ya hay una copia con archivos y no se puede pisar":
        "there is already a copy with files there and it cannot be overwritten",
    "el disco de destino se lleno": "the destination disk filled up",
    "sin permiso para leerlo": "no permission to read it",
    "sin permiso para leerla": "no permission to read it",
    "el archivo ya no esta (lo borraron o movieron)":
        "the file is gone (deleted or moved)",
    "la ruta es demasiado larga": "the path is too long",
    "%d archivos ya no están en la computadora":
        "%d files are no longer on the computer",
    "(los borraste después del respaldo, no falta nada)":
        "(you deleted them after the backup, nothing is missing)",
    "   (%s libres)": "   (%s free)",
    "\n\n  Saliendo...\n": "\n\n  Quitting...\n",
    "    ... y %d más.": "    ... and %d more.",
    "    [%d] %-20s %6s archivos  %10s": "    [%d] %-20s %6s files      %10s",
    "Revisar que no falte nada": "Check that nothing is missing",
    "MODO SOLO COPIA: nunca borra ni mueve tus archivos":
        "COPY-ONLY MODE: it never deletes or moves your files",
    "  Revisados: %-9s  Encontrados: %-7s  %-9s  %-40s":
        "  Checked:   %-9s  Found:       %-7s  %-9s  %-40s",
}

TRADUCCIONES: Dict[str, Dict[str, str]] = {INGLES_COD: INGLES}


# ------------------------------------------------------------------
#  Idioma actual
# ------------------------------------------------------------------

def codigos() -> list:
    """Los codigos de idioma disponibles."""
    return [codigo for codigo, _nombre in IDIOMAS]


def _leer_guardado() -> Optional[str]:
    """El idioma que el usuario eligio la vez pasada, si lo eligio.

    Todo esto va dentro de un except amplio a proposito. Este archivo
    vive en la USB y lo lee el programa ANTES de dibujar la primera
    pantalla: si acá saltara una excepcion, el programa no arrancaria
    nunca mas y la persona se quedaria con un pendrive muerto sin
    ninguna pista de por que. Pase lo que pase, se sigue en castellano.
    """
    try:
        ruta = os.path.join(_carpeta, ARCHIVO_IDIOMA)
        if os.path.exists(ruta):
            with open(ruta, "r", encoding="utf-8", errors="ignore") as f:
                cod = f.read().strip().lower()
            if cod in codigos():
                return cod
    except Exception:
        pass
    return None


def idioma_del_sistema() -> str:
    """En que idioma esta la computadora.

    En Windows se pregunta directo al sistema, que es lo unico
    confiable ahi: las variables de entorno de idioma casi nunca estan
    puestas.
    """
    try:
        if os.name == "nt":
            import ctypes
            lid = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            # 0x0A es el identificador del castellano en Windows,
            # comun a Espana, Mexico, Argentina y el resto.
            return CASTELLANO if (lid & 0x3FF) == 0x0A else INGLES_COD
    except Exception:
        pass

    for variable in ("LC_ALL", "LC_MESSAGES", "LANG", "LANGUAGE"):
        valor = os.environ.get(variable)
        if valor:
            return CASTELLANO if valor.lower().startswith("es") else INGLES_COD

    try:
        import locale
        codigo = locale.getdefaultlocale()[0] or ""
        if codigo:
            return CASTELLANO if codigo.lower().startswith("es") else INGLES_COD
    except Exception:
        pass

    # Sin pistas: castellano, que es el idioma original del programa.
    return CASTELLANO


def idioma() -> str:
    """El idioma en uso. La primera vez lo resuelve y lo recuerda.

    No puede fallar nunca: la llama hasta el manejador de errores del
    programa, y un manejador de errores que se cae con el error no
    sirve para nada.
    """
    global _idioma
    if _idioma is None:
        try:
            _idioma = _leer_guardado() or idioma_del_sistema()
        except Exception:
            _idioma = CASTELLANO
    return _idioma


def poner_idioma(codigo: str) -> bool:
    """Cambia el idioma. Devuelve False si no se pudo dejar guardado.

    Aunque no se pueda guardar (pendrive protegido contra escritura),
    el cambio vale para esta sesion: mas vale que ande a medias que
    que no ande.
    """
    global _idioma
    _idioma = codigo
    try:
        with open(os.path.join(_carpeta, ARCHIVO_IDIOMA), "w",
                  encoding="utf-8") as f:
            f.write(codigo)
        return True
    except OSError:
        return False


def nombre_del_idioma(codigo: str) -> str:
    """El nombre de un idioma, escrito en ese mismo idioma."""
    for cod, nombre in IDIOMAS:
        if cod == codigo:
            return nombre
    return codigo


def t(texto: str) -> str:
    """Traduce un texto al idioma en uso.

    Si el idioma es castellano, si falta la traduccion, o si pasa
    cualquier otra cosa, devuelve el texto tal cual. Esta funcion no
    puede fallar: la usa cada linea que el programa imprime, incluido
    el mensaje de error final.
    """
    if not texto:
        return texto
    try:
        tabla = TRADUCCIONES.get(idioma())
        return tabla.get(texto, texto) if tabla else texto
    except Exception:
        return texto
