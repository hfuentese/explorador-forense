#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 M.C. Héctor Fuentes Estolano <perito@hectorfe.com>
"""
Certificación Digital Hash - núcleo (sin interfaz gráfica).
Integrado en HF File Explorer. Autor: M.C. Héctor Fuentes Estolano.

Reimplementación independiente para Ubuntu/Linux de la funcionalidad de
HashMyFiles (NirSoft). No está afiliada a NirSoft.

Este módulo contiene: cálculo de hashes, lectura de metadatos (incluida la
fecha de creación real vía statx), extracción de versión de ejecutables PE,
detección de archivos idénticos y exportación (texto, tabulado, CSV, HTML, XML).
"""

import os

from i18n import _
import sys
import stat
import time
import zlib
import ctypes
import ctypes.util
import fnmatch
import hashlib
import datetime
import html
import struct
import socket

APP_NAME = _("Certificación Digital Hash")
APP_VERSION = "1.1"
APP_ID = "certificaciondigital"

# --------------------------------------------------------------------------
# Definición de columnas (mismo orden y nombres que el original)
# key, título, visible por defecto, ancho por defecto
# --------------------------------------------------------------------------
COLUMNS = [
    ("filename",     "Filename",            True,  200),
    ("md5",          "MD5",                 True,  250),
    ("sha1",         "SHA1",                True,  300),
    ("crc32",        "CRC32",               True,  80),
    ("sha256",       "SHA-256",             True,  450),
    ("sha512",       "SHA-512",             True,  600),
    ("sha384",       "SHA-384",             True,  500),
    ("fullpath",     "Full Path",           True,  350),
    ("mtime",        "Modified Time",       True,  150),
    ("btime",        "Created Time",        True,  150),
    ("size",         "File Size",           True,  100),
    ("version",      "File Version",        True,  110),
    ("prodversion",  "Product Version",     True,  110),
    ("identical",    "Identical",           True,  70),
    ("ext",          "Extension",           True,  70),
    ("attrs",        "File Attributes",     True,  100),
    ("ctime",        "Entry Modified Time", False, 150),
    ("hstart",       "Hash Start Time",     False, 150),
    ("hend",         "Hash End Time",       False, 150),
    ("hdur",         "Hashing Duration",    False, 110),
    ("pid",          "Process ID",          False, 80),
    ("pname",        "Process Name",        False, 120),
    ("ppath",        "Process Path",        False, 250),
]
COL_KEYS = [c[0] for c in COLUMNS]
COL_TITLE = {c[0]: c[1] for c in COLUMNS}
COL_DEFAULT_VISIBLE = {c[0]: c[2] for c in COLUMNS}
COL_DEFAULT_WIDTH = {c[0]: c[3] for c in COLUMNS}

HASH_KEYS = ["md5", "sha1", "crc32", "sha256", "sha512", "sha384"]
HASH_TITLE = {"md5": "MD5", "sha1": "SHA1", "crc32": "CRC32",
              "sha256": "SHA-256", "sha512": "SHA-512", "sha384": "SHA-384"}
# Orden de preferencia para decidir "Identical"
IDENTICAL_PRIORITY = ["sha256", "sha512", "sha384", "sha1", "md5", "crc32"]

XML_TAG = {k: COL_TITLE[k].lower().replace(" ", "_").replace("-", "") for k in COL_KEYS}

# Títulos en español (las etiquetas XML se conservan como en el original, por compatibilidad)
COL_TITLE.update({
    "filename": _("Nombre"), "md5": "MD5", "sha1": "SHA1", "crc32": "CRC32", "sha256": "SHA-256",
    "sha512": "SHA-512", "sha384": "SHA-384", "fullpath": _("Ruta completa"),
    "mtime": _("Modificado"), "btime": _("Creado"), "size": _("Tamaño"), "version": _("Versión de archivo"),
    "prodversion": _("Versión de producto"), "identical": _("Idéntico"), "ext": _("Extensión"),
    "attrs": _("Atributos"), "ctime": _("Cambio de entrada (ctime)"), "hstart": _("Inicio del hash"),
    "hend": _("Fin del hash"), "hdur": _("Duración del hash"), "pid": _("ID de proceso"),
    "pname": _("Nombre de proceso"), "ppath": _("Ruta de proceso")})

CHUNK = 1024 * 1024


# --------------------------------------------------------------------------
# Opciones
# --------------------------------------------------------------------------
class Options:
    def __init__(self):
        self.hash_types = {"md5": True, "sha1": True, "crc32": True,
                           "sha256": True, "sha512": False, "sha384": False}
        self.uppercase = False
        self.crc32_decimal = False
        self.time_in_gmt = False
        self.extract_version = True
        self.add_header_line = True
        self.mark_identicals = True
        self.mark_hash_in_clipboard = True
        self.live_hashes = True
        self.dragdrop_subfolders = True
        self.show_grid_lines = False
        self.show_info_tip = True
        self.mark_odd_even = False
        self.always_on_top = False
        self.main_font = ""
        self.add_subfolders = True          # diálogo Add Folder
        self.wildcard = ""
        self.wildcard_depth = 0             # 0 = no subcarpetas, -1 = infinito


# --------------------------------------------------------------------------
# statx() para obtener la fecha de creación real (btime) en Linux
# --------------------------------------------------------------------------
_libc = None
_statx = None
STATX_BTIME = 0x800
STATX_BASIC = 0x7FF
AT_FDCWD = -100

try:
    _libc = ctypes.CDLL(ctypes.util.find_library("c") or "libc.so.6", use_errno=True)
    _statx = getattr(_libc, "statx", None)
    if _statx is not None:
        _statx.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int,
                           ctypes.c_uint, ctypes.c_void_p]
        _statx.restype = ctypes.c_int
except Exception:
    _statx = None


def get_btime(path):
    """Devuelve la fecha de creación (epoch float) o None si el FS no la soporta."""
    if hasattr(os.stat_result, "st_birthtime"):
        try:
            return os.stat(path).st_birthtime
        except Exception:
            pass
    if _statx is None:
        return None
    buf = ctypes.create_string_buffer(256)
    try:
        r = _statx(AT_FDCWD, os.fsencode(path), 0, STATX_BASIC | STATX_BTIME, buf)
    except Exception:
        return None
    if r != 0:
        return None
    mask = struct.unpack_from("<I", buf.raw, 0)[0]
    if not mask & STATX_BTIME:
        return None
    sec, nsec = struct.unpack_from("<qI", buf.raw, 80)
    if sec == 0 and nsec == 0:
        return None
    return sec + nsec / 1e9


# --------------------------------------------------------------------------
# Versión de archivos PE (exe/dll/sys) - VS_VERSION_INFO
# --------------------------------------------------------------------------
def _utf16(s):
    return s.encode("utf-16-le")


def _read_utf16_value(data, key):
    k = _utf16(key) + b"\x00\x00"
    idx = data.find(k)
    if idx < 0:
        return None
    pos = idx + len(k)
    # alinear a 4 bytes relativo al inicio de la estructura (2 bytes antes del key = wType)
    while pos < len(data) - 1 and data[pos:pos + 2] == b"\x00\x00":
        pos += 2
        if pos - idx > 8:
            break
    out = bytearray()
    while pos < len(data) - 1:
        ch = data[pos:pos + 2]
        if ch == b"\x00\x00":
            break
        out += ch
        pos += 2
        if len(out) > 256:
            break
    try:
        s = out.decode("utf-16-le").strip()
    except Exception:
        return None
    return s or None


def pe_version_info(path, max_size=512 * 1024 * 1024):
    """Devuelve (file_version, product_version) para ejecutables PE, o ('', '')."""
    try:
        size = os.path.getsize(path)
        if size < 64 or size > max_size:
            return "", ""
        with open(path, "rb") as f:
            if f.read(2) != b"MZ":
                return "", ""
            f.seek(0)
            data = f.read()
    except Exception:
        return "", ""
    vi = data.rfind(_utf16("VS_VERSION_INFO"))
    if vi < 0:
        return "", ""
    block = data[vi:vi + 65536]
    fv = _read_utf16_value(block, "FileVersion")
    pv = _read_utf16_value(block, "ProductVersion")
    if not fv or not pv:
        fx = block.find(b"\xbd\x04\xef\xfe")
        if fx >= 0 and fx + 24 <= len(block):
            _sig, _sv, fms, fls, pms, pls = struct.unpack_from("<6I", block, fx)
            if not fv:
                fv = "%d.%d.%d.%d" % (fms >> 16, fms & 0xFFFF, fls >> 16, fls & 0xFFFF)
            if not pv:
                pv = "%d.%d.%d.%d" % (pms >> 16, pms & 0xFFFF, pls >> 16, pls & 0xFFFF)
    return fv or "", pv or ""


# --------------------------------------------------------------------------
# Registro de archivo
# --------------------------------------------------------------------------
class FileRecord:
    _next_id = 1

    def __init__(self, path, pid=None, pname="", ppath=""):
        self.rid = FileRecord._next_id
        FileRecord._next_id += 1
        self.path = os.path.abspath(path)
        self.name = os.path.basename(self.path)
        ext = os.path.splitext(self.name)[1]
        self.ext = ext[1:] if ext.startswith(".") else ext
        self.size = None
        self.mtime = None
        self.btime = None
        self.ctime = None
        self.attrs = ""
        self.version = ""
        self.prodversion = ""
        self.hashes = {}            # key -> str (crc32 -> int)
        self.hstart = None
        self.hend = None
        self.error = ""
        self.status = "pending"     # pending | hashing | done | error
        self.progress = 0
        self.group = 0              # grupo de idénticos (0 = ninguno)
        self.group_count = 0
        self.pid = pid
        self.pname = pname
        self.ppath = ppath

    def read_metadata(self):
        try:
            st = os.stat(self.path)
            self.size = st.st_size
            self.mtime = st.st_mtime
            self.ctime = None if sys.platform.startswith("win") else st.st_ctime   # en Windows es la creación
            self.attrs = stat.filemode(st.st_mode)
            if self.name.startswith("."):
                self.attrs += " H"
            if not os.access(self.path, os.W_OK):
                self.attrs += " R"
        except Exception as e:
            self.error = str(e)
        self.btime = get_btime(self.path)


def _open_noatime(path):
    """Lectura sin alterar la fecha de último acceso (O_NOATIME) cuando el sistema lo permite."""
    base = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    try:
        fd = os.open(path, base | getattr(os, "O_NOATIME", 0))
    except PermissionError:
        fd = os.open(path, base)
    return os.fdopen(fd, "rb", buffering=0)


def compute(rec, opts, stop_flag=None, progress_cb=None):
    """Calcula hashes y metadatos de un FileRecord. Bloqueante."""
    rec.status = "hashing"
    rec.error = ""
    rec.hashes = {}
    rec.read_metadata()
    rec.hstart = time.time()
    algos = {}
    for k in ("md5", "sha1", "sha256", "sha512", "sha384"):
        if opts.hash_types.get(k):
            algos[k] = hashlib.new(k)
    do_crc = opts.hash_types.get("crc32")
    crc = 0
    try:
        total = rec.size or 0
        done = 0
        last = 0
        with _open_noatime(rec.path) as f:
            while True:
                if stop_flag is not None and stop_flag():
                    rec.status = "pending"
                    rec.hstart = None
                    return False
                b = f.read(CHUNK)
                if not b:
                    break
                for h in algos.values():
                    h.update(b)
                if do_crc:
                    crc = zlib.crc32(b, crc)
                done += len(b)
                if progress_cb and total:
                    now = time.time()
                    if now - last > 0.25:
                        last = now
                        rec.progress = int(done * 100 / total)
                        progress_cb(rec)
        for k, h in algos.items():
            rec.hashes[k] = h.hexdigest()
        if do_crc:
            rec.hashes["crc32"] = crc & 0xFFFFFFFF
        rec.hend = time.time()
        rec.status = "done"
        rec.progress = 100
    except Exception as e:
        rec.error = e.strerror if getattr(e, "strerror", None) else str(e)
        rec.status = "error"
        rec.hend = time.time()
    if opts.extract_version and rec.status == "done":
        rec.version, rec.prodversion = pe_version_info(rec.path)
    else:
        rec.version = rec.prodversion = ""
    return True


def mark_identicals(records, opts):
    """Asigna rec.group a los archivos con mismo tamaño y mismo hash."""
    key = None
    for k in IDENTICAL_PRIORITY:
        if opts.hash_types.get(k):
            key = k
            break
    for r in records:
        r.group = 0
        r.group_count = 0
    if key is None:
        return
    buckets = {}
    for r in records:
        if r.status != "done" or key not in r.hashes:
            continue
        buckets.setdefault((r.size, r.hashes[key]), []).append(r)
    gid = 0
    for lst in buckets.values():
        if len(lst) > 1:
            gid += 1
            for r in lst:
                r.group = gid
                r.group_count = len(lst)


# --------------------------------------------------------------------------
# Formato de valores
# --------------------------------------------------------------------------
def fmt_time(t, opts):
    if t is None:
        return ""
    if opts.time_in_gmt:
        d = datetime.datetime.fromtimestamp(t, datetime.timezone.utc)
        return d.strftime("%d/%m/%Y %H:%M:%S") + " GMT"
    d = datetime.datetime.fromtimestamp(t)
    return d.strftime("%d/%m/%Y %H:%M:%S")


def fmt_duration(sec):
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return "%.2d:%.2d:%.2d.%.3d" % (h, m, s, ms)


def fmt_value(rec, key, opts):
    if key == "filename":
        return rec.name
    if key == "fullpath":
        return rec.path
    if key in HASH_KEYS:
        if rec.status == "error":
            return _("Error: ") + rec.error if key == first_enabled_hash(opts) else ""
        if rec.status == "hashing" and opts.live_hashes and key == first_enabled_hash(opts):
            return _("Loading %d%%...") % rec.progress
        v = rec.hashes.get(key)
        if v is None:
            return ""
        if key == "crc32":
            return str(v) if opts.crc32_decimal else ("%08X" if opts.uppercase else "%08x") % v
        return v.upper() if opts.uppercase else v
    if key == "mtime":
        return fmt_time(rec.mtime, opts)
    if key == "btime":
        return fmt_time(rec.btime, opts)
    if key == "ctime":
        return fmt_time(rec.ctime, opts)
    if key == "size":
        return "" if rec.size is None else "{:,}".format(rec.size)
    if key == "version":
        return rec.version
    if key == "prodversion":
        return rec.prodversion
    if key == "identical":
        return ("Sí (%d)" % rec.group) if rec.group else ""
    if key == "ext":
        return rec.ext
    if key == "attrs":
        return rec.attrs
    if key == "hstart":
        return fmt_time(rec.hstart, opts)
    if key == "hend":
        return fmt_time(rec.hend, opts) if rec.status in ("done", "error") else ""
    if key == "hdur":
        if rec.hstart and rec.hend and rec.status in ("done", "error"):
            return fmt_duration(rec.hend - rec.hstart)
        return ""
    if key == "pid":
        return "" if rec.pid is None else str(rec.pid)
    if key == "pname":
        return rec.pname
    if key == "ppath":
        return rec.ppath
    return ""


def first_enabled_hash(opts):
    for k in ("md5", "sha1", "crc32", "sha256", "sha512", "sha384"):
        if opts.hash_types.get(k):
            return k
    return None


def sort_value(rec, key, opts):
    if key in ("size",):
        return rec.size if rec.size is not None else -1
    if key in ("mtime", "btime", "ctime", "hstart", "hend"):
        v = getattr(rec, key)
        return v if v is not None else 0
    if key == "hdur":
        return (rec.hend - rec.hstart) if (rec.hstart and rec.hend) else 0
    if key == "pid":
        return rec.pid if rec.pid is not None else -1
    if key == "crc32":
        return rec.hashes.get("crc32", -1)
    if key == "identical":
        return rec.group
    return fmt_value(rec, key, opts).lower()


# --------------------------------------------------------------------------
# Recolección de archivos
# --------------------------------------------------------------------------
def iter_folder(folder, subfolders=True, depth=-1, pattern=None):
    """Genera archivos regulares de una carpeta. depth: 0=solo base, -1=infinito."""
    folder = os.path.abspath(os.path.expanduser(folder))
    base_depth = folder.rstrip(os.sep).count(os.sep)
    for root, dirs, files in os.walk(folder, onerror=lambda e: None):
        cur = root.rstrip(os.sep).count(os.sep) - base_depth
        if not subfolders:
            dirs[:] = []
        elif depth >= 0 and cur >= depth:
            dirs[:] = []
        dirs.sort()
        for fn in sorted(files):
            if pattern and not fnmatch.fnmatch(fn, pattern):
                continue
            p = os.path.join(root, fn)
            try:
                if os.path.isfile(p):
                    yield p
            except OSError:
                pass


def iter_wildcard(wildcard, depth=0):
    wildcard = os.path.expanduser(wildcard)
    folder, pattern = os.path.split(wildcard)
    if not folder:
        folder = "."
    if not pattern:
        pattern = "*"
    yield from iter_folder(folder, subfolders=(depth != 0), depth=depth, pattern=pattern)


def list_processes():
    out = []
    if not os.path.isdir("/proc"):      # Windows: no disponible
        return out
    for d in os.listdir("/proc"):
        if not d.isdigit():
            continue
        pid = int(d)
        try:
            with open("/proc/%d/comm" % pid) as f:
                name = f.read().strip()
        except Exception:
            continue
        try:
            exe = os.readlink("/proc/%d/exe" % pid)
        except Exception:
            exe = ""
        out.append((pid, name, exe))
    out.sort(key=lambda x: x[0])
    return out


def process_files(pid):
    """Ejecutable + archivos mapeados (librerías .so) de un proceso."""
    files = []
    try:
        exe = os.readlink("/proc/%d/exe" % pid)
        if exe.endswith(" (deleted)"):
            exe = exe[:-10]
        files.append(exe)
    except Exception:
        exe = ""
    try:
        with open("/proc/%d/maps" % pid) as f:
            for line in f:
                parts = line.split(None, 5)
                if len(parts) == 6:
                    p = parts[5].strip()
                    if p.startswith("/") and not p.endswith("(deleted)") and p not in files:
                        files.append(p)
    except Exception:
        pass
    return exe, [p for p in files if os.path.isfile(p)]


# --------------------------------------------------------------------------
# Exportación
# --------------------------------------------------------------------------
SAVE_FORMATS = [
    # (id, descripción, extensión, switch CLI)
    ("text",     _("Text File"),                 "txt",  "stext"),
    ("tab",      _("Tab delimited text file"),   "txt",  "stab"),
    ("tabular",  _("Tabular Text File"),         "txt",  "stabular"),
    ("html",     _("HTML File - Horizontal"),    "html", "shtml"),
    ("verhtml",  _("HTML File - Vertical"),      "html", "sverhtml"),
    ("xml",      _("XML File"),                  "xml",  "sxml"),
    ("csv",      _("Comma Delimited File"),      "csv",  "scomma"),
]


def _csv_field(s):
    if any(c in s for c in ',"\n\r'):
        return '"' + s.replace('"', '""') + '"'
    return s


def export_records(records, keys, fmt, opts, title=_("Lista de hashes de archivos")):
    rows = [[fmt_value(r, k, opts) for k in keys] for r in records]
    titles = [COL_TITLE[k] for k in keys]
    nl = "\n"
    if fmt == "text":
        out = []
        for row in rows:
            out.append("=" * 50)
            for t, v in zip(titles, row):
                out.append("%-18s: %s" % (t, v))
            out.append("=" * 50)
            out.append("")
        return nl.join(out)
    if fmt == "tab":
        out = []
        if opts.add_header_line:
            out.append("\t".join(titles))
        out += ["\t".join(r) for r in rows]
        return nl.join(out) + nl
    if fmt == "csv":
        out = []
        if opts.add_header_line:
            out.append(",".join(_csv_field(t) for t in titles))
        out += [",".join(_csv_field(v) for v in r) for r in rows]
        return nl.join(out) + nl
    if fmt == "tabular":
        widths = [len(t) for t in titles]
        for r in rows:
            for i, v in enumerate(r):
                widths[i] = max(widths[i], len(v))
        line = lambda r: " ".join(v.ljust(widths[i]) for i, v in enumerate(r)).rstrip()
        out = [line(titles), "-" * (sum(widths) + len(widths) - 1)]
        out += [line(r) for r in rows]
        return nl.join(out) + nl
    if fmt == "xml":
        out = ['<?xml version="1.0" encoding="UTF-8" ?>', "<hashes_list>"]
        for r in rows:
            out.append("<item>")
            for k, v in zip(keys, r):
                out.append("<%s>%s</%s>" % (XML_TAG[k], html.escape(v, quote=False), XML_TAG[k]))
            out.append("</item>")
        out.append("</hashes_list>")
        return nl.join(out) + nl
    if fmt in ("html", "verhtml"):
        e = lambda s: html.escape(s) if s else "&nbsp;"
        head = ("<!DOCTYPE html>\n<html><head><meta http-equiv='content-type' "
                "content='text/html;charset=UTF-8'><title>%s</title>"
                "<style>body{font-family:Arial,sans-serif;font-size:13px}"
                "th{background:#E0E0E0;text-align:left}td,th{padding:4px 6px}"
                "td.k{background:#E0E0E0;font-weight:bold}</style></head><body>\n"
                "<h3>%s</h3>\n<p>Generado: %s &mdash; Equipo: %s &mdash; %d archivo(s)</p>\n"
                % (e(title), e(title), datetime.datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
                   e(socket.gethostname()), len(rows)))
        body = []
        if fmt == "html":
            body.append('<table border="1" cellpadding="5" style="border-collapse:collapse">')
            body.append("<tr>" + "".join("<th nowrap>%s</th>" % e(t) for t in titles) + "</tr>")
            for rec, r in zip(records, rows):
                bg = (' bgcolor="%s"' % GROUP_COLORS[(rec.group - 1) % len(GROUP_COLORS)]
                      if opts.mark_identicals and rec.group else "")
                body.append("<tr%s>" % bg + "".join("<td nowrap>%s</td>" % e(v) for v in r) + "</tr>")
            body.append("</table>")
        else:
            for rec, r in zip(records, rows):
                body.append('<table border="1" cellpadding="5" style="border-collapse:collapse">')
                for t, v in zip(titles, r):
                    body.append('<tr><td class="k" nowrap>%s</td><td>%s</td></tr>' % (e(t), e(v)))
                body.append("</table><p>")
        foot = (_("<br><h4>Creado con %s %s</h4></body></html>\n") % (e(APP_NAME), APP_VERSION))
        return head + nl.join(body) + foot
    raise ValueError(_("Formato desconocido: %s") % fmt)


# Colores para grupos de archivos idénticos (pastel, legibles con texto negro)
GROUP_COLORS = ["#FFC8C8", "#C8FFC8", "#C8C8FF", "#FFFFA0", "#FFC8FF", "#A0FFFF",
                "#FFD8A0", "#D8A0FF", "#A0D8FF", "#E0FFA0", "#FFA0D0", "#C0E0C0"]


# --------------------------------------------------------------------------
# Configuración (INI) - mismos nombres de clave que el original
# --------------------------------------------------------------------------
import configparser

CONFIG_DIR = os.path.join(os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config")), APP_ID)
CONFIG_FILE = os.path.join(CONFIG_DIR, "CertificacionDigital.cfg")

_OPT_MAP = [
    ("ShowHashesInUpperCase", "uppercase"),
    ("ShowTimeInGMT", "time_in_gmt"),
    ("ExtractFileVersion", "extract_version"),
    ("AddExportHeaderLine", "add_header_line"),
    ("MarkIdenticals", "mark_identicals"),
    ("MarkHashInClipboard", "mark_hash_in_clipboard"),
    ("LiveHashes", "live_hashes"),
    ("DragDropFolderMode", "dragdrop_subfolders"),
    ("ShowGridLines", "show_grid_lines"),
    ("ShowInfoTip", "show_info_tip"),
    ("MarkOddEvenRows", "mark_odd_even"),
    ("AlwaysOnTop", "always_on_top"),
    ("AddSubFolders", "add_subfolders"),
]


def load_config(opts, path=None):
    cp = configparser.ConfigParser()
    cp.optionxform = str
    try:
        cp.read(path or CONFIG_FILE, encoding="utf-8")
    except Exception:
        return cp
    if not cp.has_section("General"):
        return cp
    g = cp["General"]
    for name, attr in _OPT_MAP:
        if name in g:
            setattr(opts, attr, g.get(name) == "1")
    if "CRC32DisplayMode" in g:
        opts.crc32_decimal = g.get("CRC32DisplayMode") == "1"
    if "HashTypes" in g:
        try:
            v = int(g.get("HashTypes"))
            for i, k in enumerate(("md5", "sha1", "crc32", "sha256", "sha512", "sha384")):
                opts.hash_types[k] = bool(v & (1 << i))
        except ValueError:
            pass
    opts.main_font = g.get("MainFont", "")
    opts.wildcard = g.get("AddWildCard.Wildcard", "")
    try:
        opts.wildcard_depth = int(g.get("AddWildCard.SubfolderDepth", "0"))
    except ValueError:
        pass
    return cp


def save_config(opts, extra=None):
    cp = configparser.ConfigParser()
    cp.optionxform = str
    g = {}
    for name, attr in _OPT_MAP:
        g[name] = "1" if getattr(opts, attr) else "0"
    g["CRC32DisplayMode"] = "1" if opts.crc32_decimal else "0"
    v = 0
    for i, k in enumerate(("md5", "sha1", "crc32", "sha256", "sha512", "sha384")):
        if opts.hash_types.get(k):
            v |= 1 << i
    g["HashTypes"] = str(v)
    g["MainFont"] = opts.main_font
    g["AddWildCard.Wildcard"] = opts.wildcard
    g["AddWildCard.SubfolderDepth"] = str(opts.wildcard_depth)
    cp["General"] = g
    if extra:
        for sec, vals in extra.items():
            cp[sec] = vals
    os.makedirs(CONFIG_DIR, exist_ok=True)
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        cp.write(f)


# --------------------------------------------------------------------------
# Línea de comandos (compatible con los switches del original, con / o -)
# --------------------------------------------------------------------------
CLI_HELP = """%s %s
Uso: hashmyfiles [opciones] [archivos/carpetas...]

Agregar archivos:
  /file <archivo> [archivo...]        Uno o varios archivos
  /folder <carpeta>                   Carpeta (respeta AddSubFolders; use /subfolders 0|1)
  /files <comodín>                    Ej.: /files "/home/u/*.exe"
  /wildcard <comodín> <profundidad>   Profundidad: 0 = sin subcarpetas, -1 = infinito
  /process <pid>                      Ejecutable y librerías de un proceso

Tipos de hash:  /MD5 0|1  /SHA1 0|1  /CRC32 0|1  /SHA256 0|1  /SHA512 0|1  /SHA384 0|1

Guardar sin abrir ventana:
  /stext <arch>     texto           /stab <arch>      tabulado
  /stabular <arch>  tabla de texto  /scomma <arch>    CSV
  /shtml <arch>     HTML horizontal /sverhtml <arch>  HTML vertical
  /sxml <arch>      XML

Otros:
  /virustotal <archivo>   Calcula SHA-256 y abre VirusTotal
  /cfg <archivo.cfg>      Usar otro archivo de configuración
  /sort <columna>         Ordenar la salida por columna (ej. "/sort Filename", "/sort ~File Size" descendente)
  /nosort                 No ordenar
  /help                   Esta ayuda
""" % (APP_NAME, APP_VERSION)

_SWITCHES_1 = {"folder", "files", "virustotal", "cfg", "process", "sort", "subfolders",
               "md5", "sha1", "crc32", "sha256", "sha512", "sha384",
               "stext", "stab", "stabular", "scomma", "shtml", "sverhtml", "sxml"}
_SWITCHES_0 = {"nosort", "help", "h", "?", "nosaveload"}


def _switch_name(tok):
    if len(tok) > 1 and tok[0] in "/-":
        name = tok.lstrip("-/").lower()
        if name in _SWITCHES_1 or name in _SWITCHES_0 or name in ("file", "wildcard"):
            return name
    return None


def parse_cli(argv):
    """Devuelve dict con las acciones de la línea de comandos."""
    res = {"items": [], "save": None, "virustotal": None, "cfg": None,
           "hash": {}, "sort": [], "nosort": False, "help": False, "subfolders": None}
    i = 0
    n = len(argv)
    while i < n:
        tok = argv[i]
        name = _switch_name(tok)
        if name is None:
            res["items"].append(("auto", tok))
            i += 1
            continue
        i += 1
        if name in ("help", "h", "?"):
            res["help"] = True
        elif name == "nosort":
            res["nosort"] = True
        elif name == "nosaveload":
            res["cfg"] = ""
        elif name == "file":
            while i < n and _switch_name(argv[i]) is None:
                res["items"].append(("file", argv[i]))
                i += 1
        elif name == "wildcard":
            wc = argv[i] if i < n else ""
            depth = 0
            i += 1
            if i < n and _switch_name(argv[i]) is None:
                try:
                    depth = int(argv[i])
                    i += 1
                except ValueError:
                    pass
            res["items"].append(("wildcard", (wc, depth)))
        else:
            val = argv[i] if i < n else ""
            i += 1
            if name == "folder":
                res["items"].append(("folder", val))
            elif name == "files":
                res["items"].append(("wildcard", (val, 0)))
            elif name == "process":
                res["items"].append(("process", val))
            elif name in HASH_KEYS:
                res["hash"][name] = val.strip() not in ("0", "")
            elif name == "virustotal":
                res["virustotal"] = val
            elif name == "cfg":
                res["cfg"] = val
            elif name == "sort":
                res["sort"].append(val)
            elif name == "subfolders":
                res["subfolders"] = val.strip() != "0"
            else:
                for fid, _d, _e, sw in SAVE_FORMATS:
                    if sw == name:
                        res["save"] = (fid, val)
    return res


def expand_items(items, opts, subfolders=None):
    """Convierte la lista de items CLI en FileRecords."""
    recs = []
    seen = set()

    def add(p, **kw):
        p = os.path.abspath(p)
        if p not in seen:
            seen.add(p)
            recs.append(FileRecord(p, **kw))

    sub = opts.add_subfolders if subfolders is None else subfolders
    for kind, val in items:
        if kind == "auto":
            kind = "folder" if os.path.isdir(val) else ("wildcard" if any(c in val for c in "*?[") else "file")
            if kind == "wildcard":
                val = (val, 0)
        if kind == "file":
            if os.path.isdir(val):
                for p in iter_folder(val, sub):
                    add(p)
            else:
                add(val)
        elif kind == "folder":
            for p in iter_folder(val, sub):
                add(p)
        elif kind == "wildcard":
            for p in iter_wildcard(val[0], val[1]):
                add(p)
        elif kind == "process":
            try:
                pid = int(val)
            except ValueError:
                continue
            exe, files = process_files(pid)
            try:
                pname = open("/proc/%d/comm" % pid).read().strip()
            except Exception:
                pname = ""
            for p in files:
                add(p, pid=pid, pname=pname, ppath=exe)
    return recs


def apply_sort(records, sort_specs, opts):
    for spec in reversed(sort_specs):
        desc = spec.startswith("~")
        title = spec.lstrip("~").strip().lower()
        key = None
        for k in COL_KEYS:
            if COL_TITLE[k].lower() == title or k == title:
                key = k
        if key:
            records.sort(key=lambda r: sort_value(r, key, opts), reverse=desc)


def run_cli_save(args, opts):
    recs = expand_items(args["items"], opts, args["subfolders"])
    for r in recs:
        compute(r, opts)
    mark_identicals(recs, opts)
    if not args["nosort"]:
        if args["sort"]:
            apply_sort(recs, args["sort"], opts)
        else:
            recs.sort(key=lambda r: r.path.lower())
    keys = [k for k in COL_KEYS if COL_DEFAULT_VISIBLE[k]
            and (k not in HASH_KEYS or opts.hash_types.get(k))]
    fid, out = args["save"]
    txt = export_records(recs, keys, fid, opts)
    if out in ("", "-"):
        sys.stdout.write(txt)
    else:
        with open(out, "w", encoding="utf-8", newline="") as f:
            f.write(txt)
    return 0


def virustotal_url(sha256):
    return "https://www.virustotal.com/gui/file/%s/detection" % sha256.lower()


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(CHUNK), b""):
            h.update(b)
    return h.hexdigest()
