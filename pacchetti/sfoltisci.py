"""Toglie da PySide6 (o, con --python, da Python) quello che PalVideo non usa."""
import re
import shutil
import sys
from pathlib import Path


def via(p):
    shutil.rmtree(p) if p.is_dir() and not p.is_symlink() else p.unlink()


if sys.argv[1] == "--python":
    r = Path(sys.argv[2])
    for schema in ("include", "share", "libs", "tcl", "Scripts", "lib/pkgconfig", "lib/tcl*", "lib/tk*", "lib/itcl*",
                   "lib/thread*", "lib/libtcl*", "lib/libtk*", "DLLs/tcl*", "DLLs/tk*", "DLLs/_tkinter*", "**/lib-dynload/_tkinter*",
                   *(f"{base}/{m}" for base in ("lib/python3*", "Lib") for m in (
                       "test", "idlelib", "tkinter", "turtledemo", "ensurepip", "lib2to3", "pydoc_data", "site-packages/*", "config-*"))):
        for p in list(r.glob(schema)):
            if p.exists() or p.is_symlink():
                via(p)
    sys.exit()

r = Path(sys.argv[1])
MODULI = {"QtCore", "QtGui", "QtWidgets", "QtNetwork", "QtSvg"}
LIBRERIE = {"Core", "Gui", "Widgets", "Network", "Svg", "DBus", "XcbQpa", "OpenGL"}
PLUGIN = re.compile(r"(platforms/(libqxcb|qwindows)|xcbglintegrations/.*egl|imageformats/.*q(jpeg|svg)|iconengines/|tls/(?!qschannel)|"
                    r"platforminputcontexts/(?!.*virtualkeyboard)|styles/)")
ps = r / "PySide6"
qt = ps / "Qt" if (ps / "Qt").exists() else ps
for p in list(ps.iterdir()):
    n = p.name
    modulo = re.match(r"(Qt\w+?)(\.abi3)?\.(so|pyd|pyi)$", n)
    dll = re.match(r"Qt6(\w+)\.dll$", n)
    if p == qt or n in ("plugins", "translations", "__init__.py", "_config.py", "_git_pyside_version.py", "support"):
        continue
    if modulo and modulo[1] in MODULI and modulo[3] != "pyi":
        continue
    if dll and dll[1] in LIBRERIE or re.match(r"(libpyside6\.|pyside6\.|msvcp|vcruntime|concrt)", n):
        continue
    via(p)
if qt != ps:
    for p in list(qt.iterdir()):
        if p.name not in ("lib", "plugins", "translations"):
            via(p)
    for p in list((qt / "lib").iterdir()):
        m = re.match(r"libQt6(\w+)\.so", p.name)
        if not (m and m[1] in LIBRERIE or p.name.startswith("libicu")):
            via(p)
for p in list((qt / "plugins").rglob("*")):
    if p.is_file() and not PLUGIN.match(p.relative_to(qt / "plugins").as_posix()):
        p.unlink()
for p in list((qt / "translations").iterdir()):
    if p.name != "qtbase_it.qm":
        via(p)
for p in list(r.glob("bin")) + list(r.glob("share")) + list(r.glob("Scripts")):
    via(p)
