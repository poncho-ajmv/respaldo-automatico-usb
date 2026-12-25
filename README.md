# SEGURIDAD DOCUMENTOS

*[Leer en español](README.es.md)*

**Automatic USB backup of photos, videos and important documents.**
For people who don't know about computers.

![License](https://img.shields.io/badge/license-GPL--2.0-blue)
![Python](https://img.shields.io/badge/python-3.7%2B-green)
![Platforms](https://img.shields.io/badge/Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)
![No dependencies](https://img.shields.io/badge/dependencies-none-brightgreen)

> **The interface is available in Spanish and English.** It picks up the system
> language and can be switched from the Settings menu. The launchers, the other
> documents and the code itself are in Spanish.

---

## What it does

It searches the computer for **75 file types** and makes a **copy** in the
folder you choose: on the same USB drive, on the Desktop or on another disk.

| Category | Examples |
|---|---|
| Photos | jpg · png · heic · raw · psd · svg |
| Videos | mp4 · mov · mkv · avi · webm |
| Documents | doc · docx · pdf · txt · rtf · odt |
| Presentations | ppt · pptx · odp · key |
| Spreadsheets | xls · xlsx · csv · ods · numbers |
| Audio | mp3 · wav · m4a · flac |
| Archives | zip · rar · 7z |

### The promise

> **It NEVER deletes, moves or modifies the original files.**

This is not just an intention: `motor.py` contains no call that deletes or moves
source files, and an automated test checks the source code and fails if anyone
ever adds one.

---

## How to use it

1. Copy this whole folder to a flash drive.
2. Plug the drive into the computer you want to back up.
3. Double-click:

| System | File |
|---|---|
| Windows | `COMENZAR_WINDOWS.bat` |
| macOS | `COMENZAR_MAC.command` *(if it doesn't open: right-click › Open › Open)* |
| Linux | `./COMENZAR_LINUX.sh` |

4. Choose option **[1]** (copy everything) and follow the questions.

**On Windows there is nothing to install**: the `sistema/python` folder includes
a Python 3.11 that runs from the USB drive itself. Mac and Linux already come
with Python.

### The menu

| | |
|---|---|
| **[1]** | **Copy everything** — checks every disk. Nothing is left out. |
| **[2]** | Quick copy — personal folders only: Desktop, Documents, Downloads, Pictures, Videos, Music, Scans, OneDrive, Dropbox and Google Drive. It recognizes the names in several languages. |
| **[3]** | Choose a folder by hand |
| **[4]** | Check only — counts and measures everything without copying |
| **[5]** | Continue a copy that was left halfway |
| **[6]** | **Check that nothing is missing** — the final control over a finished copy |
| **[7]** | Help |
| **[8]** | **Settings** — interface language |
| **[0]** | Exit |

### How the copy is organized

```
SEGURIDAD/Respaldo_26-07-2026_14h30/
├── Fotos/
│   ├── Vacaciones Cancun 2019/     ← folders with 10 or more
│   ├── Boda de Marta/                 files are copied whole
│   ├── navidad.jpg                 ← loose files go together
│   ├── navidad_2.jpg               ← repeated name: both are kept
│   └── navidad_3.jpg
├── Videos/
├── Documentos/
├── Presentaciones/
├── Hojas_de_calculo/
├── Audio/
├── Comprimidos/
└── REPORTE.txt                     ← details of everything that happened
```

You can also choose to keep the computer's original folders.

---

## How it is designed

**It never discards anything for being repeated.** If five files called
`navidad.jpg` show up, all five are kept: `navidad.jpg`, `navidad_2.jpg`,
`navidad_3.jpg`… We would rather have one copy too many than one family photo
missing.

**You can stop and continue.** Progress is saved in a SQLite database inside the
copy. If the power goes out or you close the window, option [5] picks up where
it left off.

**It leaves no broken files disguised as good ones.** Each file is copied with
the `.enproceso` extension and renamed only when it is finished. If the
interruption happens right in the middle, that piece is deleted on the next run
and the file is copied whole.

**It skips nothing silently.** If the system won't let it read a folder —typical
on macOS without Full Disk Access—, the program records it and tells you exactly
which ones it could not read, on screen and in `REPORTE.txt`. An incomplete copy
that is believed complete is worse than no copy at all.

**If the disk fills up, it stops.** It warns you before starting if everything
won't fit and offers to **save somewhere else**, which is the recommended way
out: you choose another disk and the copy goes on without scanning the computer
again, because the index of what was already found moves to the new destination
by itself. If it still fills up halfway, it stops immediately instead of
producing one error per missing file.

**It verifies at the end and closes the loop.** When it finishes it goes through
every file and shows a table comparing what is on the disk with what is in the
copy, category by category. If something is missing it offers three options: copy
only what is missing (instant), check everything from scratch, or compare the
content byte by byte.

Checking from scratch scans the disk again and finds what the others cannot see:
**the files that could not be read the first time**. The typical case is closing
the program, opening it again as administrator —or giving it Full Disk Access on
macOS— and recovering those folders. Whatever is already copied correctly is not
touched.

**It speaks two languages.** It starts in the computer's language and you can
change it from `[8]` Settings. Adding a third one means translating a dictionary
in `sistema/textos.py` and adding one line: no screen has to be touched. One
deliberate exception: yes-or-no questions **always show `[y/n]`**, in any
language.

**The fingerprint comes for free.** While copying, the program computes each
file's hash from the bytes it is already reading anyway. Stored in the index, it
lets you check later that the copy was not corrupted by **reading only the
copy**, without reading the original disk again: half the work, and it detects
real damage, not just missing files.

### What is left out

- System folders: Windows, Program Files, temporary files, caches.
- **Photos and videos under 20 KB** — they are icons and thumbnails.
- Empty files.

Documents are copied even if they are tiny: a newly created `.docx` takes 12 KB
and a `.csv` with important data can take 300 bytes.

---

## Structure

```
.
├── COMENZAR_WINDOWS.bat     launchers
├── COMENZAR_MAC.command
├── COMENZAR_LINUX.sh
├── LEEME_PRIMERO.txt        instructions for whoever receives the USB drive
├── README.md                this page
├── README.es.md             this page in Spanish
├── LICENSE                  GPL-2.0
├── .gitignore               ignores the backups and the index
├── .gitattributes           forces CRLF in the .bat
├── .github/workflows/       the tests on Windows, Mac and Linux
├── CONTRIBUTING.md          how to contribute, and the golden rule
├── CHANGELOG.md
├── sistema/
│   ├── motor.py             scan, copy, check, report
│   ├── consola.py           colors, questions, progress bars
│   ├── interfaz.py          the screens and the flow
│   ├── textos.py            the languages
│   └── python/              embedded Python 3.11 for Windows
└── pruebas/
    ├── test_motor.py
    ├── test_interfaz.py
    └── test_textos.py
```

`motor.py` imports nothing from the interface: it can be used as a library.

---

## Development

No dependencies, no virtual environment, nothing to install:

```bash
python3 -m unittest discover pruebas -v
```

The 139 tests cover, among other things, that the originals stay intact, that
repeated names don't overwrite each other, that an interrupted copy continues
where it left off, that databases from earlier versions are migrated, that
unreadable folders are recorded, that a full disk stops the copy immediately,
that the deep check detects a damaged file of the same size, that checking from
scratch recovers what the first pass could not read, that Ctrl+C saves the
progress without duplicating anything, and that the program never claims nothing
is missing when it cannot actually know.

There is a separate group for what **only breaks on Windows**, which is the
machine the author does not have: that a backup with files called `写真.jpg` is
copied whole with the console in `cp850`, that a copy saved in a network folder
can be read, that a file open in Word is not reported as a permission problem,
and that a path longer than 260 characters is not reported as a file that
disappeared.

`test_interfaz.py` tests the screens without opening any: it replaces the three
functions that talk to the user with a script of keystrokes and then checks that
the state ended up as it should. It writes in `cp850` —the code page of a Windows
console in Spanish—, so a character that Windows cannot write also fails on Mac
and Linux.

---

## License

Published under the **GNU General Public License v2.0**, the same one as the
Linux kernel. See [`LICENSE`](LICENSE).

You can use it, copy it and modify it freely. If you distribute it, modified or
not, you must do so under this same license and provide the source code. Nobody
can take this work, close it and sell it as proprietary software.

### About the bundled Python

The `sistema/python` folder contains **CPython 3.11 for Windows x64**, a work of
the Python Software Foundation, under the **PSF License**; its text is in
`sistema/python/LICENSE.txt`. It is not code from this project and its license is
independent of the GPL that covers the rest.

`pip`, `setuptools` and the modules the program does not use (`tkinter`,
`idlelib`, `venv`, `test`, `distutils`, `lib2to3`) were removed: the program runs
**on the standard library alone**, so the package carries no third-party licenses
and none of the `pip` executables that set off some antivirus programs. That
leaves 547 files and 30 MB.

It is included on purpose: the whole point of the program is to work on anyone's
computer, with nothing to install and no internet connection.

---

Made by **poncho_ajmv**.
