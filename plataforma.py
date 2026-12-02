# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 M.C. Héctor Fuentes Estolano
"""Diferencias entre sistemas operativos (Linux y Windows).

Todo lo que depende del sistema vive aquí, para que el resto del programa sea
igual en ambos: dueño de un archivo, fecha de creación, lectura sin alterar la
fecha de último acceso, papelera, terminal y nombres de archivo válidos.
"""

import functools
import os
import shutil
import subprocess
import sys

IS_WINDOWS = sys.platform.startswith("win")
IS_LINUX = sys.platform.startswith("linux")

try:                      # solo existen en Linux/Unix
    import pwd
    import grp
except ImportError:       # Windows
    pwd = grp = None

# Lectura binaria (Windows convierte saltos de línea si falta O_BINARY) y, en Linux,
# sin actualizar la fecha de último acceso cuando el sistema lo permite.
READ_FLAGS = os.O_RDONLY | getattr(os, "O_BINARY", 0)
NOATIME_FLAGS = READ_FLAGS | getattr(os, "O_NOATIME", 0)

# Caracteres que no se permiten en nombres de archivo
INVALID_NAME_CHARS = '\\/:*?"<>|' if IS_WINDOWS else "/"
WINDOWS_RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)),
                    *(f"LPT{i}" for i in range(1, 10))}


def open_noatime(path):
    """Abre un archivo en solo lectura binaria sin alterar el último acceso (cuando se puede)."""
    try:
        fd = os.open(path, NOATIME_FLAGS)
    except PermissionError:
        fd = os.open(path, READ_FLAGS)
    return os.fdopen(fd, "rb")


def access(path, mode):
    """os.access sin seguir enlaces simbólicos cuando el sistema lo permite (Windows no)."""
    if os.access in os.supports_follow_symlinks:
        return os.access(path, mode, follow_symlinks=False)
    return os.access(path, mode)


def name_is_valid(name):
    if not name or name in (".", "..") or "\0" in name:
        return False
    if any(c in name for c in INVALID_NAME_CHARS):
        return False
    if IS_WINDOWS:
        if name.rstrip(" .") != name or name.split(".")[0].upper() in WINDOWS_RESERVED:
            return False
    return True


# ---------------------------------------------------------------- dueño del archivo
@functools.lru_cache(maxsize=8192)
def _windows_owner(path):
    """Dueño del archivo en Windows (DOMINIO\\usuario) con la API de seguridad."""
    try:
        import ctypes
        from ctypes import wintypes
        advapi = ctypes.WinDLL("advapi32", use_last_error=True)
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        OWNER_SECURITY_INFORMATION = 1
        SE_FILE_OBJECT = 1
        sid = ctypes.c_void_p()
        sd = ctypes.c_void_p()
        r = advapi.GetNamedSecurityInfoW(ctypes.c_wchar_p(path), SE_FILE_OBJECT, OWNER_SECURITY_INFORMATION,
                                         ctypes.byref(sid), None, None, None, ctypes.byref(sd))
        if r != 0:
            return ""
        try:
            name = ctypes.create_unicode_buffer(256)
            dom = ctypes.create_unicode_buffer(256)
            nl, dl = wintypes.DWORD(256), wintypes.DWORD(256)
            use = wintypes.DWORD()
            if advapi.LookupAccountSidW(None, sid, name, ctypes.byref(nl), dom, ctypes.byref(dl), ctypes.byref(use)):
                return f"{dom.value}\\{name.value}" if dom.value else name.value
            return ""
        finally:
            kernel.LocalFree(sd)
    except Exception:
        return ""


def owner_of(st, path=None):
    """«usuario:grupo» en Linux; «DOMINIO\\usuario» en Windows."""
    if IS_WINDOWS:
        return _windows_owner(path) if path else ""
    try:
        u = pwd.getpwuid(st.st_uid).pw_name
    except (KeyError, AttributeError):
        u = str(st.st_uid)
    try:
        g = grp.getgrgid(st.st_gid).gr_name
    except (KeyError, AttributeError):
        g = str(st.st_gid)
    return f"{u}:{g}"


# ---------------------------------------------------------------- fechas
def birth_time(path, st=None):
    """Fecha de creación del archivo, o None si el sistema no la registra."""
    try:
        st = st or os.stat(path)
        bt = getattr(st, "st_birthtime", None)
        if bt:
            return bt
    except OSError:
        return None
    if IS_WINDOWS:
        return st.st_ctime            # en Windows, st_ctime es la fecha de creación
    try:
        r = subprocess.run(["stat", "-c", "%W", "--", path], capture_output=True, text=True, timeout=5)
        v = r.stdout.strip()
        if r.returncode == 0 and v not in ("", "0", "-", "?"):
            return float(v)
    except Exception:
        pass
    return None


def change_time(st):
    """Fecha de cambio de metadatos (ctime). Windows no la expone: devuelve None."""
    return None if IS_WINDOWS else st.st_ctime


# ---------------------------------------------------------------- papelera y terminal
def move_to_trash(path):
    """Envía a la papelera. Devuelve '' si salió bien o el mensaje de error."""
    if IS_WINDOWS:
        from PyQt5.QtCore import QFile
        res = QFile.moveToTrash(path)
        ok = res[0] if isinstance(res, tuple) else bool(res)
        return "" if ok else path
    try:
        r = subprocess.run(["gio", "trash", "--", path], capture_output=True, text=True)
        return "" if r.returncode == 0 else f"{path}: {r.stderr.strip()}"
    except FileNotFoundError:
        return None                  # no hay 'gio'


def open_terminal(path):
    if IS_WINDOWS:
        flags = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
        if shutil.which("wt"):
            subprocess.Popen(["wt", "-d", path])
        elif shutil.which("powershell"):
            subprocess.Popen(["powershell", "-NoExit"], cwd=path, creationflags=flags)
        else:
            subprocess.Popen(["cmd", "/K"], cwd=path, creationflags=flags)
        return True
    cands = [["gnome-terminal", f"--working-directory={path}"],
             ["konsole", "--workdir", path],
             ["xfce4-terminal", f"--working-directory={path}"],
             ["x-terminal-emulator"], ["xterm"]]
    for c in cands:
        if shutil.which(c[0]):
            subprocess.Popen(c, cwd=path)
            return True
    return False


def resource_dirs(module_file):
    """Carpetas donde buscar recursos (idiomas, icono): junto al código y, si es un
    ejecutable de PyInstaller, en su carpeta interna."""
    dirs = [os.path.dirname(os.path.abspath(module_file))]
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        dirs.insert(0, meipass)
    return dirs
