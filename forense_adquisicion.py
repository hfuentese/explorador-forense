# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 M.C. Héctor Fuentes Estolano <perito@hectorfe.com>
"""
Adquisición forense para Explorador Forense.

- Copia forense bit a bit (imagen .dd, opcionalmente dividida, o clonado a otro dispositivo)
- Extracción forense lógica (archivos con metadatos, hash por archivo y manifiesto)
- Bitácora (log) de actividad con hash SHA-256 al cerrarla
- Acta de adquisición en HTML y TXT

Autor: M.C. Héctor Fuentes Estolano.
"""
import os
import sys
import csv
import json
import html
import stat
import time
import shutil
import socket
import getpass
import hashlib
import platform
import datetime
import subprocess

from PyQt5.QtCore import Qt, QThread, pyqtSignal, QUrl
from PyQt5.QtGui import QDesktopServices, QFontDatabase
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QLineEdit, QPushButton,
    QRadioButton, QButtonGroup, QCheckBox, QComboBox, QGroupBox, QPlainTextEdit, QProgressBar,
    QFileDialog, QMessageBox, QStackedWidget, QWidget, QDialogButtonBox, QScrollArea, QFrame)

HELPER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "adquisicion_helper.py")
CHUNK = 1024 * 1024
ALGO_TITLE = {"md5": "MD5", "sha1": "SHA-1", "sha256": "SHA-256"}


# ======================================================================================
# Utilidades
# ======================================================================================
def now_str(ts=None):
    d = datetime.datetime.fromtimestamp(ts) if ts else datetime.datetime.now()
    return d.astimezone().strftime("%Y-%m-%d %H:%M:%S %z")


def stamp():
    return datetime.datetime.now().strftime("%Y%m%d_%H%M%S")


def hsize(n):
    if n is None:
        return ""
    f = float(n)
    for u in ("B", "KB", "MB", "GB", "TB"):
        if f < 1024 or u == "TB":
            return f"{int(f)} {u}" if u == "B" else f"{f:.2f} {u}"
        f /= 1024


def safe_name(s):
    s = "".join(c if c.isalnum() or c in "-_." else "_" for c in (s or "").strip())
    return s.strip("_") or "SIN_DATO"


def default_log_dir():
    home = os.path.expanduser("~")
    for d in ("Documentos", "Documents"):
        if os.path.isdir(os.path.join(home, d)):
            return os.path.join(home, d, "Bitacoras_Forenses")
    return os.path.join(home, "Bitacoras_Forenses")


def system_info():
    pretty = ""
    try:
        with open("/etc/os-release") as f:
            for line in f:
                if line.startswith("PRETTY_NAME="):
                    pretty = line.split("=", 1)[1].strip().strip('"')
    except OSError:
        pass
    return {"equipo": socket.gethostname(), "usuario": getpass.getuser(),
            "sistema": pretty or platform.system(), "kernel": platform.release()}


def device_details(disk):
    """Datos del dispositivo completo y sus particiones (lsblk + udevadm)."""
    info = {"ruta": disk}
    try:
        r = subprocess.run(["lsblk", "-J", "-b", "-o",
                            "NAME,PATH,TYPE,SIZE,VENDOR,MODEL,SERIAL,TRAN,PTTYPE,PTUUID,FSTYPE,LABEL,UUID,"
                            "MOUNTPOINT,LOG-SEC,PHY-SEC,RM,RO", disk], capture_output=True, text=True, timeout=10)
        data = json.loads(r.stdout or "{}").get("blockdevices", [])
        if data:
            d = data[0]
            info.update({"tipo_bloque": d.get("type"), "tamano": int(d.get("size") or 0),
                         "fabricante": (d.get("vendor") or "").strip(), "modelo": (d.get("model") or "").strip(),
                         "serie": (d.get("serial") or "").strip(), "transporte": d.get("tran") or "",
                         "tabla_particiones": d.get("pttype") or "", "id_tabla": d.get("ptuuid") or "",
                         "sector_logico": d.get("log-sec"), "sector_fisico": d.get("phy-sec"),
                         "fs": d.get("fstype") or "", "etiqueta": d.get("label") or "",
                         "montaje": d.get("mountpoint") or ""})
            parts = []
            for c in d.get("children") or []:
                parts.append({"ruta": c.get("path"), "tamano": int(c.get("size") or 0), "fs": c.get("fstype") or "",
                              "etiqueta": c.get("label") or "", "uuid": c.get("uuid") or "",
                              "montaje": c.get("mountpoint") or ""})
            info["particiones"] = parts
    except Exception as e:  # noqa
        info["error_lsblk"] = str(e)
    try:
        r = subprocess.run(["udevadm", "info", "--query=property", "--name", disk],
                           capture_output=True, text=True, timeout=10)
        props = dict(line.split("=", 1) for line in r.stdout.splitlines() if "=" in line)
        for k, name in (("ID_VENDOR_ID", "usb_id_fabricante"), ("ID_MODEL_ID", "usb_id_producto"),
                        ("ID_SERIAL_SHORT", "serie_usb"), ("ID_BUS", "bus"), ("ID_USB_DRIVER", "controlador")):
            if props.get(k):
                info[name] = props[k]
        if not info.get("serie") and props.get("ID_SERIAL_SHORT"):
            info["serie"] = props["ID_SERIAL_SHORT"]
    except Exception:
        pass
    return info


def device_text(info):
    lines = [f"Dispositivo: {info.get('ruta', '')}"]
    for k, t in (("fabricante", "Fabricante"), ("modelo", "Modelo"), ("serie", "Número de serie"),
                 ("transporte", "Conexión"), ("usb_id_fabricante", "USB ID fabricante"),
                 ("usb_id_producto", "USB ID producto"), ("tabla_particiones", "Tabla de particiones"),
                 ("id_tabla", "ID de la tabla"), ("sector_logico", "Sector lógico (bytes)"),
                 ("sector_fisico", "Sector físico (bytes)")):
        if info.get(k):
            lines.append(f"{t}: {info[k]}")
    if info.get("tamano"):
        lines.append(f"Tamaño: {info['tamano']:,} bytes ({hsize(info['tamano'])})".replace(",", " "))
    for p in info.get("particiones", []):
        lines.append(f"  Partición {p['ruta']}: {p['fs'] or 'sin sistema de archivos'} «{p['etiqueta']}» "
                     f"{hsize(p['tamano'])} UUID {p['uuid'] or '-'}" + (f" montada en {p['montaje']}" if p['montaje'] else ""))
    if not info.get("particiones") and info.get("fs"):
        lines.append(f"  Sistema de archivos: {info['fs']} «{info.get('etiqueta', '')}»"
                     + (f" montado en {info['montaje']}" if info.get("montaje") else ""))
    return "\n".join(lines)


def mounted_ro(mp):
    try:
        with open("/proc/mounts") as f:
            for line in f:
                p = line.split()
                if len(p) >= 4 and p[1].replace("\\040", " ") == mp:
                    return "ro" in p[3].split(",")
    except OSError:
        pass
    return False


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(CHUNK), b""):
            h.update(b)
    return h.hexdigest()


def optical_drives():
    try:
        r = subprocess.run(["lsblk", "-J", "-o", "PATH,TYPE,MODEL"], capture_output=True, text=True, timeout=5)
        return [(d["path"], (d.get("model") or "").strip()) for d in json.loads(r.stdout).get("blockdevices", [])
                if d.get("type") == "rom"]
    except Exception:
        return []


# ======================================================================================
# Bitácora
# ======================================================================================
class AuditLog:
    """Bitácora en texto plano: una línea por evento, con fecha, hora y zona horaria.
    Al cerrarla se calcula su SHA-256 y se guarda junto a ella."""

    def __init__(self, folder, titulo, encabezado=None, nombre=None):
        os.makedirs(folder, exist_ok=True)
        self.folder = folder
        self.path = os.path.join(folder, nombre or f"bitacora_{stamp()}.log")
        self.closed = False
        si = system_info()
        with open(self.path, "a", encoding="utf-8") as f:
            f.write("=" * 78 + "\n")
            f.write(f"BITÁCORA: {titulo}\n")
            f.write(f"Inicio: {now_str()}\n")
            f.write(f"Equipo: {si['equipo']} · Usuario: {si['usuario']} · {si['sistema']} · kernel {si['kernel']}\n")
            for line in (encabezado or []):
                f.write(line + "\n")
            f.write("=" * 78 + "\n")

    def log(self, msg):
        if self.closed:
            return
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(f"[{now_str()}] {msg}\n")

    def close(self, msg="Fin de la bitácora"):
        if self.closed:
            return None
        self.log(msg)
        self.closed = True
        h = sha256_of(self.path)
        with open(self.path + ".sha256", "w", encoding="utf-8") as f:
            f.write(f"{h}  {os.path.basename(self.path)}\n")
        return h


# ======================================================================================
# Acta de adquisición
# ======================================================================================
def write_acta(folder, d):
    """d: dict con caso, operación, dispositivo, hashes, etc. Escribe acta HTML y TXT."""
    e = html.escape
    rows = []

    def sec(title):
        rows.append(("__SEC__", title))

    def row(k, v):
        if v not in (None, ""):
            rows.append((k, str(v)))

    sec("Datos del caso")
    for k, t in (("expediente", "Expediente / carpeta / causa"), ("indicio", "Indicio / evidencia"),
                 ("descripcion", "Descripción del indicio"), ("perito", "Perito"), ("notas", "Observaciones")):
        row(t, d["caso"].get(k))
    sec("Operación")
    row("Tipo de operación", d["operacion"])
    row("Método", d.get("metodo"))
    row("Inicio", d.get("inicio"))
    row("Fin", d.get("fin"))
    row("Duración", d.get("duracion"))
    row("Herramienta", d.get("herramienta"))
    si = system_info()
    row("Equipo de adquisición", f"{si['equipo']} · {si['sistema']} · kernel {si['kernel']}")
    row("Usuario del sistema", si["usuario"])
    sec("Origen")
    for line in device_text(d.get("dispositivo", {})).splitlines():
        if ":" in line and not line.startswith("  "):
            k, v = line.split(":", 1)
            row(k.strip(), v.strip())
        else:
            row("·", line.strip())
    row("Ruta de origen", d.get("origen"))
    row("Estado del montaje del origen", d.get("estado_origen"))
    if d.get("bytes_copiados"):
        row("Bytes leídos del origen", f"{d['bytes_copiados']:,}".replace(",", " ") + f" ({hsize(d['bytes_copiados'])})")
    sec("Destino")
    row("Destino", d.get("destino"))
    for i, s in enumerate(d.get("segmentos", []), 1):
        row(f"Segmento {i}", s)
    if d.get("archivos") is not None:
        row("Archivos copiados", d["archivos"])
        row("Carpetas", d.get("carpetas"))
        row("Bytes copiados", f"{d.get('bytes', 0):,}".replace(",", " "))
    sec("Hashes")
    for a in ("md5", "sha1", "sha256"):
        if d.get("hash_origen", {}).get(a):
            row(f"{ALGO_TITLE[a]} del origen", d["hash_origen"][a])
        if d.get("hash_copia", {}).get(a):
            row(f"{ALGO_TITLE[a]} de la copia", d["hash_copia"][a])
        if d.get("hash_origen2", {}).get(a):
            row(f"{ALGO_TITLE[a]} segunda lectura del origen", d["hash_origen2"][a])
    if d.get("hash_manifiesto"):
        row("SHA-256 del manifiesto", d["hash_manifiesto"])
    sec("Resultado")
    row("Verificación", d.get("verificacion"))
    row("Bloques ilegibles", d.get("bloques_malos"))
    row("Errores", d.get("errores_txt"))
    row("Bitácora", d.get("bitacora"))

    txt = ["ACTA DE ADQUISICIÓN FORENSE", "=" * 60]
    body = []
    for k, v in rows:
        if k == "__SEC__":
            txt += ["", v.upper(), "-" * 60]
            body.append(f"<tr><th colspan='2' class='s'>{e(v)}</th></tr>")
        else:
            txt.append(f"{k}: {v}")
            mono = " class='h'" if any(a in k for a in ("MD5", "SHA")) else ""
            body.append(f"<tr><td class='k'>{e(k)}</td><td{mono}>{e(v)}</td></tr>")
    doc = f"""<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>Acta de adquisición forense</title>
<style>body{{font-family:Arial,sans-serif;font-size:12px;margin:24px}}h1{{font-size:18px}}
table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #999;padding:4px 6px;vertical-align:top;text-align:left}}
th.s{{background:#1f3b57;color:#fff}}td.k{{background:#eee;width:30%;font-weight:bold}}
td.h{{font-family:monospace;word-break:break-all}}</style></head><body>
<h1>Acta de adquisición forense</h1><table>{''.join(body)}</table>
<p style="margin-top:28px">_______________________________<br>{e(d['caso'].get('perito', ''))}<br>Perito</p>
</body></html>"""
    hp = os.path.join(folder, "acta_adquisicion.html")
    tp = os.path.join(folder, "acta_adquisicion.txt")
    with open(hp, "w", encoding="utf-8") as f:
        f.write(doc)
    with open(tp, "w", encoding="utf-8") as f:
        f.write("\n".join(txt) + "\n")
    return hp, tp


def seal_documents(folder, files):
    """Archivo con el SHA-256 de los documentos generados (acta, manifiesto, bitácora)."""
    p = os.path.join(folder, "hashes_documentos.sha256")
    with open(p, "w", encoding="utf-8") as f:
        for x in files:
            if x and os.path.isfile(x):
                f.write(f"{sha256_of(x)}  {os.path.relpath(x, folder)}\n")
    return p


# ======================================================================================
# Hilos de trabajo
# ======================================================================================
class HelperWorker(QThread):
    """Ejecuta adquisicion_helper.py (con pkexec si hace falta) y traduce su salida."""
    progress = pyqtSignal(str, int, int)     # fase, bytes, total
    event = pyqtSignal(str)
    finished_ok = pyqtSignal(dict)

    def __init__(self, args, use_pkexec):
        super().__init__()
        self.args, self.use_pkexec = args, use_pkexec
        self.proc = None
        self.res = {"hash": {}, "vhash": {}, "src2": {}, "segs": [], "bad": [], "status": "", "error": "", "total": 0}

    def cancel(self):
        try:
            if self.proc and self.proc.stdin:
                self.proc.stdin.write("CANCEL\n")
                self.proc.stdin.flush()
        except Exception:
            pass

    def run(self):
        py = "/usr/bin/python3" if os.path.exists("/usr/bin/python3") else sys.executable
        cmd = ([("pkexec")] if self.use_pkexec else []) + [py, HELPER] + self.args
        try:
            self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                         stderr=subprocess.PIPE, text=True, bufsize=1)
        except FileNotFoundError as e:
            self.res.update(status="ERROR", error=str(e))
            self.finished_ok.emit(self.res)
            return
        r = self.res
        vpass, last_v = 1, -1
        for line in self.proc.stdout:
            p = line.strip().split()
            if not p:
                continue
            tag = p[0]
            if tag == "INFO":
                kv = dict(x.split("=", 1) for x in p[1:] if "=" in x)
                r["total"] = int(kv.get("total", 0))
                self.event.emit(f"Tamaño del origen: {r['total']:,} bytes".replace(",", " "))
            elif tag == "PROG":
                self.progress.emit("Copiando", int(p[1]), r["total"])
            elif tag == "VPROG":
                v = int(p[1])
                if v < last_v:
                    vpass += 1
                last_v = v
                self.progress.emit("Verificando" if vpass == 1 else "Segunda lectura del origen", v, r["total"])
            elif tag == "SEG":
                r["segs"].append(" ".join(p[1:]))
                self.event.emit(f"Segmento creado: {' '.join(p[1:])}")
            elif tag == "BAD":
                r["bad"].append((int(p[1]), int(p[2])))
                self.event.emit(f"⚠ Bloque ilegible en el desplazamiento {p[1]} ({p[2]} bytes); se rellenó con ceros")
            elif tag == "HASH":
                r["hash"][p[1]] = p[2]
                self.event.emit(f"{ALGO_TITLE.get(p[1], p[1])} del origen: {p[2]}")
            elif tag == "VHASH":
                r["vhash"][p[1]] = p[2]
                self.event.emit(f"{ALGO_TITLE.get(p[1], p[1])} de la copia: {p[2]}")
            elif tag == "SRC2":
                r["src2"][p[1]] = p[2]
                self.event.emit(f"{ALGO_TITLE.get(p[1], p[1])} segunda lectura del origen: {p[2]}")
            elif tag in ("DONE", "CANCELLED"):
                r["status"] = tag
            elif tag == "ERROR":
                r["status"] = "ERROR"
                r["error"] = " ".join(p[1:])
        self.proc.wait()
        err = self.proc.stderr.read().strip()
        if not r["status"]:
            r["status"] = "ERROR"
            r["error"] = err or ("Autenticación cancelada o denegada" if self.proc.returncode in (126, 127)
                                 else f"El proceso terminó con código {self.proc.returncode}")
        self.finished_ok.emit(r)


class ExtractWorker(QThread):
    progress = pyqtSignal(int, int, str)
    event = pyqtSignal(str)
    finished_ok = pyqtSignal(dict)

    def __init__(self, src, dst, algos, hidden, verify):
        super().__init__()
        self.src, self.dst, self.algos, self.hidden, self.verify = src, dst, algos, hidden, verify
        self._cancel = False

    def cancel(self):
        self._cancel = True

    def _open_src(self, p):
        flags = os.O_RDONLY | getattr(os, "O_NOATIME", 0)
        try:
            fd = os.open(p, flags)
        except PermissionError:
            fd = os.open(p, os.O_RDONLY)
        return os.fdopen(fd, "rb")

    def run(self):
        rows, errors = [], []
        files, dirs, total = [], [], 0
        for root, ds, fs in os.walk(self.src, followlinks=False, onerror=lambda e: errors.append(str(e))):
            if not self.hidden:
                ds[:] = [d for d in ds if not d.startswith(".")]
                fs = [f for f in fs if not f.startswith(".")]
            ds.sort()
            for d in ds:
                dirs.append(os.path.join(root, d))
            for f in sorted(fs):
                p = os.path.join(root, f)
                try:
                    st = os.lstat(p)
                except OSError as ex:
                    errors.append(f"{p}: {ex.strerror}")
                    continue
                files.append((p, st))
                if stat.S_ISREG(st.st_mode):
                    total += st.st_size
        self.event.emit(f"Inventario: {len(files)} archivos, {len(dirs)} carpetas, {total:,} bytes".replace(",", " "))
        os.makedirs(self.dst, exist_ok=True)
        for d in dirs:
            os.makedirs(os.path.join(self.dst, os.path.relpath(d, self.src)), exist_ok=True)
        done = 0
        last = 0.0
        for p, st in files:
            if self._cancel:
                break
            rel = os.path.relpath(p, self.src)
            out = os.path.join(self.dst, rel)
            row = {"ruta": rel, "tamano": st.st_size, "modificado": now_str(st.st_mtime),
                   "acceso": now_str(st.st_atime), "cambio": now_str(st.st_ctime),
                   "permisos": stat.filemode(st.st_mode), "tipo": "", "verificacion": "", "error": ""}
            try:
                if stat.S_ISLNK(st.st_mode):
                    row["tipo"] = "Enlace simbólico → " + os.readlink(p)
                    os.symlink(os.readlink(p), out)
                elif not stat.S_ISREG(st.st_mode):
                    row["tipo"] = "Especial (omitido)"
                else:
                    row["tipo"] = "Archivo"
                    hs = {a: hashlib.new(a) for a in self.algos}
                    with self._open_src(p) as fi, open(out, "wb") as fo:
                        while True:
                            if self._cancel:
                                break
                            b = fi.read(CHUNK)
                            if not b:
                                break
                            fo.write(b)
                            for h in hs.values():
                                h.update(b)
                            done += len(b)
                            if time.time() - last > 0.25:
                                last = time.time()
                                self.progress.emit(done, total, rel)
                    if self._cancel:
                        os.remove(out)
                        break
                    shutil.copystat(p, out, follow_symlinks=False)
                    for a, h in hs.items():
                        row[a] = h.hexdigest()
                    if self.verify:
                        vh = {a: hashlib.new(a) for a in self.algos}
                        with open(out, "rb") as f:
                            for b in iter(lambda: f.read(CHUNK), b""):
                                for h in vh.values():
                                    h.update(b)
                        ok = all(vh[a].hexdigest() == row[a] for a in self.algos)
                        row["verificacion"] = "Coincide" if ok else "NO COINCIDE"
                        if not ok:
                            errors.append(f"Hash distinto tras copiar: {rel}")
            except OSError as ex:
                row["error"] = ex.strerror or str(ex)
                errors.append(f"{rel}: {row['error']}")
            rows.append(row)
        for d in reversed(dirs):
            try:
                shutil.copystat(d, os.path.join(self.dst, os.path.relpath(d, self.src)))
            except OSError:
                pass
        self.progress.emit(done, total, "")
        self.finished_ok.emit({"rows": rows, "errors": errors, "files": len(files), "dirs": len(dirs),
                               "bytes": done, "total": total, "cancelled": self._cancel})


class BurnWorker(QThread):
    """Graba una carpeta en CD/DVD con xorriso y verifica con las sumas MD5 grabadas en el disco."""
    event = pyqtSignal(str)
    finished_ok = pyqtSignal(bool, str)

    def __init__(self, folder, device, label):
        super().__init__()
        self.folder, self.device, self.label = folder, device, label[:32]

    def run(self):
        steps = [
            (["xorriso", "-outdev", self.device, "-blank", "as_needed", "-volid", self.label, "-md5", "on",
              "-map", self.folder, "/", "-commit"], "Grabando el disco…"),
            (["xorriso", "-indev", self.device, "-md5", "on", "-check_md5", "FAILURE", "--", "/"],
             "Verificando el disco grabado (MD5 de cada archivo)…"),
            (["xorriso", "-indev", self.device, "-eject", "all"], "Expulsando…")]
        for cmd, msg in steps:
            self.event.emit(msg)
            try:
                r = subprocess.run(cmd, capture_output=True, text=True)
            except FileNotFoundError:
                self.finished_ok.emit(False, "No está instalado xorriso (sudo apt install xorriso).")
                return
            tail = (r.stderr or r.stdout).strip().splitlines()[-3:]
            if r.returncode != 0:
                self.finished_ok.emit(False, "\n".join(tail) or f"xorriso terminó con código {r.returncode}")
                return
        self.finished_ok.emit(True, "Disco grabado y verificado.")


# ======================================================================================
# Diálogo al conectar una unidad
# ======================================================================================
class DeviceActionDialog(QDialog):
    """Pregunta qué hacer con la unidad recién conectada."""

    def __init__(self, parent, d, log_dir):
        super().__init__(parent)
        self.setWindowTitle("Unidad conectada")
        self.setMinimumWidth(700)
        lay = QVBoxLayout(self)
        name = d.get("label") or d.get("model") or os.path.basename(d["path"])
        title = QLabel(f"{d.get('kind', 'Unidad externa')}: {name}")
        tf = title.font()
        tf.setPointSizeF(tf.pointSizeF() * 1.3)
        tf.setBold(True)
        title.setFont(tf)
        lay.addWidget(title)
        sub = QLabel(" · ".join(x for x in (d.get("model") or "", d.get("disk") or d["path"], d.get("fstype") or "",
                                            hsize(d.get("size"))) if x))
        lay.addWidget(sub)
        q = QLabel("¿Qué desea hacer con esta unidad?")
        q.setContentsMargins(0, 8, 0, 4)
        lay.addWidget(q)
        self.group = QButtonGroup(self)
        opts = [("lectura", "Solo lectura — explorar la unidad protegida",
                 "La unidad se abre en una pestaña con 🔒. No se puede escribir, borrar ni modificar nada en ella."),
                ("extraccion", "Extracción forense — copiar los archivos con hash",
                 "Adquisición lógica: copia los archivos y carpetas visibles con sus fechas, calcula el hash de "
                 "cada archivo, verifica la copia y genera manifiesto, acta y bitácora."),
                ("copia", "Copia forense — imagen bit a bit del dispositivo completo",
                 "Adquisición física: copia sector por sector todo el dispositivo (incluye espacio libre y "
                 "archivos borrados) a una imagen .dd o a otro dispositivo, con hash del origen y de la copia, "
                 "acta y bitácora.")]
        for i, (key, title, desc) in enumerate(opts):
            rb = QRadioButton(title)
            rb.setProperty("key", key)
            if i == 0:
                rb.setChecked(True)
            self.group.addButton(rb, i)
            lay.addWidget(rb)
            dl = QLabel(f"<small>{html.escape(desc)}</small>")
            dl.setWordWrap(True)
            dl.setContentsMargins(24, 0, 0, 6)
            dl.setMinimumHeight(dl.heightForWidth(640) + 4)
            lay.addWidget(dl)
        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        lay.addWidget(sep)
        self.log_cb = QCheckBox("Registrar bitácora (log) de esta operación")
        lay.addWidget(self.log_cb)
        row = QHBoxLayout()
        row.addWidget(QLabel("Carpeta de bitácoras:"))
        self.log_dir = QLineEdit(log_dir)
        b = QPushButton("…")
        b.clicked.connect(self._browse)
        row.addWidget(self.log_dir)
        row.addWidget(b)
        lay.addLayout(row)
        self.never = QCheckBox("No volver a preguntar (abrir siempre en solo lectura)")
        lay.addWidget(self.never)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText("Continuar")
        bb.button(QDialogButtonBox.Cancel).setText("Ignorar la unidad")
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def _browse(self):
        d = QFileDialog.getExistingDirectory(self, "Carpeta de bitácoras", self.log_dir.text())
        if d:
            self.log_dir.setText(d)

    def choice(self):
        return self.group.checkedButton().property("key")


# ======================================================================================
# Datos del caso (comunes)
# ======================================================================================
class CaseBox(QGroupBox):
    def __init__(self, perito, settings=None):
        super().__init__("Datos del caso (aparecen en el acta y en la bitácora)")
        self.settings = settings
        f = QFormLayout(self)
        self.expediente = QLineEdit(settings.value("acq_expediente", "") if settings else "")
        self.indicio = QLineEdit()
        self.descripcion = QLineEdit()
        self.perito = QLineEdit(perito)
        self.notas = QLineEdit()
        self.expediente.setPlaceholderText("Ej. 917/2026")
        self.indicio.setPlaceholderText("Ej. INDICIO 1")
        self.descripcion.setPlaceholderText("Ej. Memoria USB Kingston negra, 16 GB")
        f.addRow("Expediente / causa:", self.expediente)
        f.addRow("Indicio / evidencia:", self.indicio)
        f.addRow("Descripción:", self.descripcion)
        f.addRow("Perito:", self.perito)
        f.addRow("Observaciones:", self.notas)

    def data(self):
        if self.settings:
            self.settings.setValue("acq_expediente", self.expediente.text())
        return {"expediente": self.expediente.text().strip(), "indicio": self.indicio.text().strip(),
                "descripcion": self.descripcion.text().strip(), "perito": self.perito.text().strip(),
                "notas": self.notas.text().strip()}

    def folder_name(self, prefix):
        d = self.data()
        parts = [prefix, safe_name(d["expediente"]) if d["expediente"] else "", safe_name(d["indicio"]) if d["indicio"] else "",
                 stamp()]
        return "_".join(p for p in parts if p)


class ProgressPage(QWidget):
    def __init__(self):
        super().__init__()
        lay = QVBoxLayout(self)
        self.phase = QLabel("Preparando…")
        f = self.phase.font()
        f.setBold(True)
        self.phase.setFont(f)
        lay.addWidget(self.phase)
        self.bar = QProgressBar()
        self.bar.setRange(0, 1000)
        lay.addWidget(self.bar)
        self.detail = QLabel("")
        lay.addWidget(self.detail)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setFont(QFontDatabase.systemFont(QFontDatabase.FixedFont))
        lay.addWidget(self.log, 1)
        self.result = QLabel("")
        self.result.setWordWrap(True)
        self.result.setTextInteractionFlags(Qt.TextSelectableByMouse)
        lay.addWidget(self.result)
        self._t0 = None
        self._phase = None

    def add(self, msg):
        self.log.appendPlainText(f"[{datetime.datetime.now().strftime('%H:%M:%S')}] {msg}")

    def update(self, phase, done, total):
        if phase != self._phase:
            self._phase = phase
            self._t0 = time.time()
        self.phase.setText(phase)
        if total:
            self.bar.setValue(int(done * 1000 / total))
        el = max(0.001, time.time() - self._t0)
        speed = done / el
        eta = (total - done) / speed if speed > 0 and total else 0
        self.detail.setText(f"{hsize(done)} de {hsize(total)} · {hsize(speed)}/s · "
                            f"restante ≈ {int(eta // 3600):02d}:{int(eta % 3600 // 60):02d}:{int(eta % 60):02d}")


# ======================================================================================
# Copia forense bit a bit
# ======================================================================================
class ImagingDialog(QDialog):
    TITLE = "Copia forense bit a bit (adquisición física)"

    def __init__(self, main, devices, preselect=None):
        super().__init__(main)
        self.main = main
        self.setWindowTitle(self.TITLE)
        self.resize(820, 760)
        self.devices = devices      # lista de dicts de read_usb_devices()
        self.worker = None
        self.burn = None
        self.audit = None
        outer = QVBoxLayout(self)
        self.stack = QStackedWidget()
        outer.addWidget(self.stack, 1)

        # ---- página de configuración
        cfg = QWidget()
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        sc.setWidget(cfg)
        lay = QVBoxLayout(cfg)
        g1 = QGroupBox("Origen (no se escribe en él)")
        f1 = QFormLayout(g1)
        self.src = QComboBox()
        self.src.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.src.setMinimumContentsLength(30)
        disks = {}
        for d in devices:
            disks.setdefault(d.get("disk") or d["path"], d)
        for disk, d in disks.items():
            self.src.addItem(f"{d.get('kind', 'Unidad')}: {d.get('model') or d.get('label') or ''} — {disk} "
                             f"(dispositivo completo)", disk)
        for d in devices:
            if d["path"] != (d.get("disk") or d["path"]):
                self.src.addItem(f"   Solo la partición {d['path']} «{d.get('label', '')}» {d.get('fstype', '')}", d["path"])
        if preselect:
            i = self.src.findData(preselect)
            if i >= 0:
                self.src.setCurrentIndex(i)
        f1.addRow("Dispositivo:", self.src)
        self.src_info = QLabel()
        self.src_info.setWordWrap(True)
        self.src_info.setFont(QFontDatabase.systemFont(QFontDatabase.FixedFont))
        f1.addRow(self.src_info)
        self.unmount = QCheckBox("Desmontar el dispositivo antes de copiar (recomendado)")
        self.unmount.setToolTip("Así ningún programa puede modificarlo mientras se copia")
        self.unmount.setChecked(True)
        f1.addRow(self.unmount)
        lay.addWidget(g1)

        g2 = QGroupBox("Destino")
        v2 = QVBoxLayout(g2)
        self.dest_group = QButtonGroup(self)
        self.rb_file = QRadioButton("Archivo de imagen (.dd) en una carpeta (por ejemplo, en otro USB o disco)")
        self.rb_file.setChecked(True)
        self.rb_clone = QRadioButton("Clonar a otro dispositivo (¡se BORRA todo el destino!)")
        self.rb_cd = QRadioButton("Grabar la imagen en CD/DVD")
        for i, rb in enumerate((self.rb_file, self.rb_clone, self.rb_cd)):
            self.dest_group.addButton(rb, i)
            v2.addWidget(rb)
        fr = QFormLayout()
        row = QHBoxLayout()
        self.dest_dir = QLineEdit(main.other_pane().path if main else os.path.expanduser("~"))
        bd = QPushButton("Examinar…")
        bd.clicked.connect(self._browse_dest)
        row.addWidget(self.dest_dir)
        row.addWidget(bd)
        fr.addRow("Carpeta:", row)
        self.split = QComboBox()
        for label, val in (("Sin dividir (un solo archivo)", 0), ("650 MB (CD)", 650 * 1024 ** 2),
                           ("2 GB", 2 * 1024 ** 3), ("4 GB − 1 (máximo en FAT32)", 4 * 1024 ** 3 - 1),
                           ("4.3 GB (DVD)", 4480 * 1024 ** 2)):
            self.split.addItem(label, val)
        fr.addRow("Dividir la imagen en partes de:", self.split)
        self.clone_dst = QComboBox()
        self.clone_dst.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.clone_dst.setMinimumContentsLength(25)
        fr.addRow("Dispositivo de destino:", self.clone_dst)
        self.cd_dev = QComboBox()
        for p, m in optical_drives():
            self.cd_dev.addItem(f"{p} {m}", p)
        fr.addRow("Grabadora:", self.cd_dev)
        v2.addLayout(fr)
        self.dest_note = QLabel()
        self.dest_note.setWordWrap(True)
        v2.addWidget(self.dest_note)
        lay.addWidget(g2)

        g3 = QGroupBox("Hash y verificación")
        h3 = QHBoxLayout(g3)
        self.algos = {}
        for a in ("md5", "sha1", "sha256"):
            cb = QCheckBox(ALGO_TITLE[a])
            cb.setChecked(True)
            self.algos[a] = cb
            h3.addWidget(cb)
        self.verify2 = QCheckBox("Segunda lectura del origen")
        self.verify2.setToolTip("Vuelve a leer el origen al final para confirmar que su hash no cambió")
        h3.addWidget(self.verify2)
        h3.addStretch()
        lay.addWidget(g3)

        self.case = CaseBox(getattr(main, "perito", ""), getattr(main, "settings", None))
        lay.addWidget(self.case)
        self.log_cb = QCheckBox("Registrar bitácora (log) de la operación")
        self.log_cb.setChecked(True)
        lay.addWidget(self.log_cb)
        lay.addStretch()
        self.stack.addWidget(sc)

        self.prog = ProgressPage()
        self.stack.addWidget(self.prog)

        bb = QHBoxLayout()
        self.open_btn = QPushButton("Abrir carpeta del resultado")
        self.open_btn.hide()
        self.open_btn.clicked.connect(self._open_result)
        self.acta_btn = QPushButton("Ver acta")
        self.acta_btn.hide()
        self.acta_btn.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(self.acta)))
        bb.addWidget(self.open_btn)
        bb.addWidget(self.acta_btn)
        bb.addStretch()
        self.start_btn = QPushButton("Iniciar copia forense")
        self.start_btn.setDefault(True)
        self.start_btn.clicked.connect(self.start)
        self.cancel_btn = QPushButton("Cerrar")
        self.cancel_btn.clicked.connect(self._cancel_or_close)
        bb.addWidget(self.start_btn)
        bb.addWidget(self.cancel_btn)
        outer.addLayout(bb)

        self.src.currentIndexChanged.connect(self._refresh)
        self.dest_group.buttonClicked.connect(lambda *_: self._refresh())
        self._refresh()

    # ---- interfaz
    def _browse_dest(self):
        d = QFileDialog.getExistingDirectory(self, "Carpeta de destino", self.dest_dir.text())
        if d:
            self.dest_dir.setText(d)

    def _src(self):
        return self.src.currentData()

    def _refresh(self):
        src = self._src()
        disk = next((d.get("disk") for d in self.devices if d["path"] == src or d.get("disk") == src), src)
        self.info = device_details(disk) if src else {}
        self.src_info.setText(device_text(self.info) if src else "No hay unidades externas conectadas.")
        self.clone_dst.clear()
        seen = set()
        for d in self.devices:
            dk = d.get("disk") or d["path"]
            if dk != disk and dk not in seen and d.get("kind") != "CD/DVD":
                seen.add(dk)
                self.clone_dst.addItem(f"{d.get('kind', '')}: {d.get('model') or d.get('label')} — {dk}", dk)
        mode = self.dest_group.checkedId()
        self.dest_dir.setEnabled(mode == 0)
        self.split.setEnabled(mode in (0, 2))
        self.clone_dst.setEnabled(mode == 1)
        self.cd_dev.setEnabled(mode == 2)
        self.rb_cd.setEnabled(bool(optical_drives()) and bool(shutil.which("xorriso")))
        if not self.rb_cd.isEnabled():
            self.rb_cd.setToolTip("Requiere una grabadora de CD/DVD y el programa xorriso (sudo apt install xorriso)")
        notes = {0: "Se crea una carpeta con la imagen, sus hashes (.md5/.sha1/.sha256), el acta y la bitácora.",
                 1: "Clonado: el dispositivo de destino debe ser igual o más grande que el origen. Todo su contenido "
                    "se perderá. El hash del clon se calcula sobre los mismos bytes del origen.",
                 2: "La imagen y sus documentos se preparan en una carpeta temporal y luego se graban en el disco; "
                    "al terminar se verifica el disco grabado."}
        self.dest_note.setText(f"<small>{notes[mode]}</small>")

    def _open_result(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(self.out_dir))

    def _cancel_or_close(self):
        if self.worker and self.worker.isRunning():
            if QMessageBox.question(self, self.TITLE, "¿Cancelar la copia forense en curso?") == QMessageBox.Yes:
                self.worker.cancel()
            return
        if self.burn and self.burn.isRunning():
            return
        self.reject()

    def closeEvent(self, e):
        if (self.worker and self.worker.isRunning()) or (self.burn and self.burn.isRunning()):
            e.ignore()
            self._cancel_or_close()
            return
        super().closeEvent(e)

    def reject(self):
        if (self.worker and self.worker.isRunning()) or (self.burn and self.burn.isRunning()):
            self._cancel_or_close()
            return
        super().reject()

    # ---- ejecución
    def _mountpoints_of(self, disk):
        return [p["montaje"] for p in self.info.get("particiones", []) if p.get("montaje")] + \
            ([self.info["montaje"]] if self.info.get("montaje") else [])

    def start(self):
        src = self._src()
        if not src:
            return
        algos = [a for a, cb in self.algos.items() if cb.isChecked()]
        if not algos:
            QMessageBox.warning(self, self.TITLE, "Elija al menos un algoritmo de hash.")
            return
        mode = self.dest_group.checkedId()
        size = self.info.get("tamano", 0) if src == self.info.get("ruta") else next(
            (p["tamano"] for p in self.info.get("particiones", []) if p["ruta"] == src), 0)
        src_mps = self._mountpoints_of(src)
        case = self.case.data()
        name = self.case.folder_name("COPIA_FORENSE")
        if mode == 0:
            base = self.dest_dir.text().strip()
            if not os.path.isdir(base) or not os.access(base, os.W_OK):
                QMessageBox.warning(self, self.TITLE, "La carpeta de destino no existe o no tiene permiso de escritura.")
                return
            for mp in src_mps:
                if os.path.realpath(base).startswith(os.path.realpath(mp)):
                    QMessageBox.warning(self, self.TITLE, "El destino no puede estar dentro del dispositivo de origen.")
                    return
            free = shutil.disk_usage(base).free
            if size and free < size + 10 * 1024 ** 2:
                QMessageBox.warning(self, self.TITLE, f"Espacio insuficiente en el destino: se necesitan "
                                                      f"{hsize(size)} y hay {hsize(free)} libres.")
                return
            if self.main and self.main.protected(base):
                if QMessageBox.question(self, self.TITLE, "La carpeta de destino está en una unidad o carpeta "
                                        "PROTEGIDA (solo lectura).\n\n¿Usarla de todos modos como destino de la copia?"
                                        ) != QMessageBox.Yes:
                    return
            fs = ""
            try:
                fs = subprocess.run(["findmnt", "-no", "FSTYPE", "-T", base], capture_output=True, text=True).stdout.strip()
            except Exception:
                pass
            split = self.split.currentData()
            if fs in ("vfat", "msdos") and size >= 4 * 1024 ** 3 and (not split or split > 4 * 1024 ** 3 - 1):
                QMessageBox.warning(self, self.TITLE, "El destino es FAT32, que no admite archivos de 4 GB o más.\n"
                                                      "Elija «Dividir la imagen» en 2 GB o en 4 GB − 1.")
                return
            self.out_dir = os.path.join(base, name)
            stage = self.out_dir
        elif mode == 1:
            dst = self.clone_dst.currentData()
            if not dst:
                QMessageBox.warning(self, self.TITLE, "No hay otro dispositivo externo conectado para clonar.")
                return
            from PyQt5.QtWidgets import QInputDialog
            t, ok = QInputDialog.getText(self, "Confirmar clonado",
                                         f"Se BORRARÁ TODO el contenido de {dst} y se reemplazará con una copia "
                                         f"bit a bit de {src}.\n\nEscriba BORRAR para confirmar:")
            if not ok or t.strip().upper() != "BORRAR":
                return
            base = QFileDialog.getExistingDirectory(self, "Carpeta donde guardar el acta y la bitácora del clonado",
                                                    os.path.expanduser("~"))
            if not base:
                return
            self.out_dir = os.path.join(base, name)
            stage = self.out_dir
        else:
            stage = os.path.join(os.path.expanduser("~/.cache/explorador-forense/grabacion"), name)
            self.out_dir = stage
            free = shutil.disk_usage(os.path.expanduser("~")).free
            if size and free < size + 50 * 1024 ** 2:
                QMessageBox.warning(self, self.TITLE, "No hay espacio en su carpeta personal para preparar la grabación.")
                return
        os.makedirs(stage, exist_ok=True)
        self.case_data, self.mode, self.src_path, self.algos_sel, self.size = case, mode, src, algos, size
        self.t0 = time.time()
        self.inicio = now_str()
        self.estado_origen = "No montado"
        if src_mps:
            self.estado_origen = "Montado " + ("en solo lectura" if all(mounted_ro(m) for m in src_mps)
                                               else "en lectura/escritura") + " en " + ", ".join(src_mps)
        self.audit = None
        if self.log_cb.isChecked():
            self.audit = AuditLog(stage, "Copia forense bit a bit", [
                f"Expediente: {case['expediente']}", f"Indicio: {case['indicio']}", f"Descripción: {case['descripcion']}",
                f"Perito: {case['perito']}"], nombre="bitacora.log")
            self.audit.log("Datos del origen:\n" + device_text(self.info))
            self.audit.log(f"Estado del origen al iniciar: {self.estado_origen}")
        self.stack.setCurrentIndex(1)
        self.start_btn.setEnabled(False)
        self.cancel_btn.setText("Cancelar")
        self.prog.add(f"Origen: {src}  ({hsize(size)})")
        # desmontar antes
        if src_mps and self.unmount.isChecked():
            parts = [p["ruta"] for p in self.info.get("particiones", []) if p.get("montaje")] or [src]
            if src != self.info.get("ruta"):
                parts = [src]
            for pth in parts:
                r = subprocess.run(["udisksctl", "unmount", "-b", pth], capture_output=True, text=True)
                msg = f"Desmontar {pth}: " + ("correcto" if r.returncode == 0 else (r.stderr.strip() or "error"))
                self.prog.add(msg)
                if self.audit:
                    self.audit.log(msg)
            if hasattr(self.main, "imaging_disks"):
                self.main.imaging_disks.add(self.info.get("ruta"))
        if mode == 1:
            args = ["clone", "--src", src, "--dst", self.clone_dst.currentData(), "--algos", ",".join(algos)]
            need_root = not (os.access(src, os.R_OK) and os.access(self.clone_dst.currentData(), os.W_OK))
            dst_desc = f"Clon en el dispositivo {self.clone_dst.currentData()}"
        else:
            img = os.path.join(stage, "imagen.dd")
            args = ["image", "--src", src, "--dst", img, "--algos", ",".join(algos),
                    "--split", str(self.split.currentData() or 0)]
            need_root = not os.access(src, os.R_OK)
            dst_desc = f"Imagen RAW (.dd) en {stage}"
        if self.verify2.isChecked():
            args.append("--verify")
        self.dst_desc = dst_desc
        if self.audit:
            self.audit.log(f"Inicio de la copia bit a bit. Destino: {dst_desc}. Algoritmos: {', '.join(algos)}. "
                           f"Privilegios de administrador: {'sí (pkexec)' if need_root else 'no'}")
        if need_root:
            self.prog.add("Se pedirá su contraseña de administrador para leer el dispositivo.")
        self.worker = HelperWorker(args, need_root)
        self.worker.progress.connect(self.prog.update)
        self.worker.event.connect(self._event)
        self.worker.finished_ok.connect(self._done)
        self.worker.start()

    def _event(self, msg):
        self.prog.add(msg)
        if self.audit:
            self.audit.log(msg)

    def _done(self, r):
        dur = time.time() - self.t0
        ok_copy = r["status"] == "DONE" and r["hash"] and all(r["hash"].get(a) == r["vhash"].get(a) for a in r["hash"])
        ok_src2 = (not r["src2"]) or all(r["hash"].get(a) == r["src2"].get(a) for a in r["hash"])
        if r["status"] == "CANCELLED":
            verif = "CANCELADA por el usuario"
        elif r["status"] != "DONE":
            verif = f"ERROR: {r['error']}"
        elif ok_copy and ok_src2:
            verif = "CORRECTA: el hash de la copia coincide con el del origen" + \
                    (" y con la segunda lectura del origen" if r["src2"] else "")
        else:
            verif = "FALLIDA: los hashes NO coinciden"
        segs = []
        for s in r["segs"]:
            try:
                segs.append(f"{os.path.basename(s)} — {os.path.getsize(s):,} bytes".replace(",", " "))
            except OSError:
                segs.append(s)
        if r["status"] == "DONE" and self.mode != 1:
            stage = self.out_dir
            for a in self.algos_sel:
                with open(os.path.join(stage, f"imagen.dd.{a}"), "w", encoding="utf-8") as f:
                    if len(r["segs"]) == 1:
                        f.write(f"{r['hash'][a]}  {os.path.basename(r['segs'][0])}\n")
                    else:
                        f.write(f"# {ALGO_TITLE[a]} del flujo completo (concatenación de los segmentos en orden):\n"
                                f"# cat imagen.dd.0* | {a}sum\n{r['hash'][a]}  imagen.dd (segmentos .001 a "
                                f".{len(r['segs']):03d})\n")
        if self.audit:
            self.audit.log(f"Resultado: {verif}. Duración: {datetime.timedelta(seconds=int(dur))}. "
                           f"Bloques ilegibles: {len(r['bad'])}")
        acta = {"caso": self.case_data, "operacion": "Copia forense bit a bit (adquisición física)",
                "metodo": ("Clonado sector por sector a otro dispositivo" if self.mode == 1 else
                           "Imagen RAW (.dd) sector por sector" + (", dividida en segmentos" if len(segs) > 1 else "")),
                "inicio": self.inicio, "fin": now_str(), "duracion": str(datetime.timedelta(seconds=int(dur))),
                "herramienta": getattr(self.main, "tool_name", "Explorador Forense"),
                "dispositivo": self.info, "origen": self.src_path, "estado_origen": self.estado_origen,
                "destino": self.dst_desc, "segmentos": segs, "hash_origen": r["hash"], "hash_copia": r["vhash"],
                "bytes_copiados": r.get("total"),
                "hash_origen2": r["src2"], "verificacion": verif,
                "bloques_malos": (f"{len(r['bad'])}: " + ", ".join(f"{o} ({n} B)" for o, n in r["bad"][:50])
                                  if r["bad"] else "Ninguno"),
                "bitacora": "bitacora.log (con su SHA-256 en bitacora.log.sha256)" if self.audit else "No se registró"}
        if self.audit:
            self.audit.close("Fin de la copia forense")
        hp, tp = write_acta(self.out_dir, acta)
        self.acta = hp
        seal_documents(self.out_dir, [hp, tp] + ([self.audit.path] if self.audit else []) +
                       [os.path.join(self.out_dir, f"imagen.dd.{a}") for a in self.algos_sel])
        color = "#1e8e3e" if verif.startswith("CORRECTA") else "#c0392b"
        lines = [f"<b style='color:{color}'>{html.escape(verif)}</b>"]
        for a in self.algos_sel:
            if r["hash"].get(a):
                lines.append(f"{ALGO_TITLE[a]}: <tt>{r['hash'][a]}</tt>")
        if r["bad"]:
            lines.append(f"<span style='color:#d35400'>⚠ {len(r['bad'])} bloque(s) ilegible(s), rellenados con ceros "
                         f"(detalle en el acta).</span>")
        lines.append(f"Resultado en: {html.escape(self.out_dir)}")
        self.prog.result.setText("<br>".join(lines))
        self.prog.phase.setText("Terminado" if r["status"] == "DONE" else "Detenido")
        self.cancel_btn.setText("Cerrar")
        self.open_btn.show()
        self.acta_btn.show()
        if self.main and hasattr(self.main, "audit"):
            self.main.audit(f"Copia forense de {self.src_path}: {verif}. Resultado en {self.out_dir}")
        if hasattr(self.main, "imaging_disks"):
            self.main.imaging_disks.discard(self.info.get("ruta"))
        if r["status"] == "DONE" and self.mode == 2:
            self.burn = BurnWorker(self.out_dir, self.cd_dev.currentData(), safe_name(self.case_data["indicio"] or "EVIDENCIA"))
            self.burn.event.connect(self.prog.add)
            self.burn.finished_ok.connect(self._burn_done)
            self.prog.phase.setText("Grabando en CD/DVD…")
            self.cancel_btn.setEnabled(False)
            self.burn.start()

    def _burn_done(self, ok, msg):
        self.cancel_btn.setEnabled(True)
        self.prog.add(msg)
        self.prog.phase.setText("Grabación terminada" if ok else "Error al grabar")
        self.prog.result.setText(self.prog.result.text() + f"<br><b>{'✔' if ok else '✘'} {html.escape(msg)}</b>")


# ======================================================================================
# Extracción forense lógica
# ======================================================================================
class ExtractionDialog(QDialog):
    TITLE = "Extracción forense (adquisición lógica de archivos)"

    def __init__(self, main, source, device=None):
        super().__init__(main)
        self.main = main
        self.device = device
        self.setWindowTitle(self.TITLE)
        self.resize(820, 720)
        self.worker = None
        self.burn = None
        self.audit = None
        outer = QVBoxLayout(self)
        self.stack = QStackedWidget()
        outer.addWidget(self.stack, 1)
        cfg = QWidget()
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        sc.setWidget(cfg)
        lay = QVBoxLayout(cfg)
        g1 = QGroupBox("Origen")
        f1 = QFormLayout(g1)
        row = QHBoxLayout()
        self.src = QLineEdit(source)
        b = QPushButton("Examinar…")
        b.clicked.connect(lambda: self._browse(self.src))
        row.addWidget(self.src)
        row.addWidget(b)
        f1.addRow("Carpeta o unidad:", row)
        self.hidden = QCheckBox("Incluir archivos y carpetas ocultos")
        self.hidden.setChecked(True)
        f1.addRow(self.hidden)
        self.src_note = QLabel()
        self.src_note.setWordWrap(True)
        f1.addRow(self.src_note)
        lay.addWidget(g1)
        g2 = QGroupBox("Destino")
        v2 = QVBoxLayout(g2)
        self.rb_dir = QRadioButton("Carpeta (por ejemplo, en otro USB o disco externo)")
        self.rb_dir.setChecked(True)
        self.rb_cd = QRadioButton("Grabar en CD/DVD")
        self.dgroup = QButtonGroup(self)
        self.dgroup.addButton(self.rb_dir, 0)
        self.dgroup.addButton(self.rb_cd, 1)
        v2.addWidget(self.rb_dir)
        row = QHBoxLayout()
        self.dst = QLineEdit(main.other_pane().path if main else os.path.expanduser("~"))
        b2 = QPushButton("Examinar…")
        b2.clicked.connect(lambda: self._browse(self.dst))
        row.addWidget(self.dst)
        row.addWidget(b2)
        v2.addLayout(row)
        v2.addWidget(self.rb_cd)
        self.cd_dev = QComboBox()
        for p, m in optical_drives():
            self.cd_dev.addItem(f"{p} {m}", p)
        v2.addWidget(self.cd_dev)
        ok_cd = bool(optical_drives()) and bool(shutil.which("xorriso"))
        self.rb_cd.setEnabled(ok_cd)
        self.cd_dev.setEnabled(ok_cd)
        if not ok_cd:
            self.rb_cd.setToolTip("Requiere una grabadora de CD/DVD y el programa xorriso (sudo apt install xorriso)")
        lay.addWidget(g2)
        g3 = QGroupBox("Hash y verificación")
        h3 = QHBoxLayout(g3)
        self.algos = {}
        for a, on in (("md5", True), ("sha1", False), ("sha256", True)):
            cb = QCheckBox(ALGO_TITLE[a])
            cb.setChecked(on)
            self.algos[a] = cb
            h3.addWidget(cb)
        self.verify = QCheckBox("Verificar cada archivo copiado")
        self.verify.setToolTip("Relee cada copia y compara su hash con el del original")
        self.verify.setChecked(True)
        h3.addWidget(self.verify)
        h3.addStretch()
        lay.addWidget(g3)
        self.case = CaseBox(getattr(main, "perito", ""), getattr(main, "settings", None))
        lay.addWidget(self.case)
        self.log_cb = QCheckBox("Registrar bitácora (log) de la operación")
        self.log_cb.setChecked(True)
        lay.addWidget(self.log_cb)
        lay.addStretch()
        self.stack.addWidget(sc)
        self.prog = ProgressPage()
        self.stack.addWidget(self.prog)
        bb = QHBoxLayout()
        self.open_btn = QPushButton("Abrir carpeta del resultado")
        self.open_btn.hide()
        self.open_btn.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(self.out_dir)))
        self.acta_btn = QPushButton("Ver acta")
        self.acta_btn.hide()
        self.acta_btn.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(self.acta)))
        bb.addWidget(self.open_btn)
        bb.addWidget(self.acta_btn)
        bb.addStretch()
        self.start_btn = QPushButton("Iniciar extracción forense")
        self.start_btn.setDefault(True)
        self.start_btn.clicked.connect(self.start)
        self.cancel_btn = QPushButton("Cerrar")
        self.cancel_btn.clicked.connect(self._cancel_or_close)
        bb.addWidget(self.start_btn)
        bb.addWidget(self.cancel_btn)
        outer.addLayout(bb)
        self.src.textChanged.connect(self._note)
        self._note()

    def _browse(self, edit):
        d = QFileDialog.getExistingDirectory(self, "Seleccione una carpeta", edit.text())
        if d:
            edit.setText(d)

    def _note(self):
        s = self.src.text().strip()
        if os.path.isdir(s):
            ro = mounted_ro(s)
            prot = self.main.protected(s) if self.main else False
            self.src_note.setText("<small>" + ("Montada en solo lectura a nivel sistema. " if ro else "") +
                                  ("Protegida en la aplicación (🔒). " if prot else "") +
                                  "La lectura usa O_NOATIME cuando el sistema lo permite.</small>")

    def _cancel_or_close(self):
        if self.worker and self.worker.isRunning():
            if QMessageBox.question(self, self.TITLE, "¿Cancelar la extracción en curso?") == QMessageBox.Yes:
                self.worker.cancel()
            return
        if self.burn and self.burn.isRunning():
            return
        self.reject()

    def closeEvent(self, e):
        if (self.worker and self.worker.isRunning()) or (self.burn and self.burn.isRunning()):
            e.ignore()
            self._cancel_or_close()
            return
        super().closeEvent(e)

    def reject(self):
        if (self.worker and self.worker.isRunning()) or (self.burn and self.burn.isRunning()):
            self._cancel_or_close()
            return
        super().reject()

    def start(self):
        src = self.src.text().strip()
        if not os.path.isdir(src):
            QMessageBox.warning(self, self.TITLE, "La carpeta de origen no existe.")
            return
        algos = [a for a, cb in self.algos.items() if cb.isChecked()]
        if not algos:
            QMessageBox.warning(self, self.TITLE, "Elija al menos un algoritmo de hash.")
            return
        case = self.case.data()
        name = self.case.folder_name("EXTRACCION_FORENSE")
        self.burn_mode = self.dgroup.checkedId() == 1
        if self.burn_mode:
            base = os.path.expanduser("~/.cache/explorador-forense/grabacion")
            os.makedirs(base, exist_ok=True)
        else:
            base = self.dst.text().strip()
            if not os.path.isdir(base) or not os.access(base, os.W_OK):
                QMessageBox.warning(self, self.TITLE, "La carpeta de destino no existe o no tiene permiso de escritura.")
                return
            if os.path.realpath(base).startswith(os.path.realpath(src).rstrip("/") + "/") or \
                    os.path.realpath(base) == os.path.realpath(src):
                QMessageBox.warning(self, self.TITLE, "El destino no puede estar dentro del origen.")
                return
            if self.main and self.main.protected(base):
                if QMessageBox.question(self, self.TITLE, "La carpeta de destino está PROTEGIDA (solo lectura).\n\n"
                                                          "¿Usarla de todos modos como destino?") != QMessageBox.Yes:
                    return
        self.out_dir = os.path.join(base, name)
        os.makedirs(self.out_dir, exist_ok=True)
        self.case_data, self.src_path, self.algos_sel = case, src, algos
        self.t0, self.inicio = time.time(), now_str()
        self.estado_origen = ("Montado en solo lectura" if mounted_ro(src) else "Carpeta en lectura/escritura") + \
            (" · protegido en la aplicación" if (self.main and self.main.protected(src)) else "")
        if self.log_cb.isChecked():
            self.audit = AuditLog(self.out_dir, "Extracción forense lógica", [
                f"Expediente: {case['expediente']}", f"Indicio: {case['indicio']}",
                f"Descripción: {case['descripcion']}", f"Perito: {case['perito']}"], nombre="bitacora.log")
            if self.device:
                self.audit.log("Datos del dispositivo:\n" + device_text(self.device))
            self.audit.log(f"Origen: {src} ({self.estado_origen}). Destino: {self.out_dir}. Algoritmos: {', '.join(algos)}")
        self.stack.setCurrentIndex(1)
        self.start_btn.setEnabled(False)
        self.cancel_btn.setText("Cancelar")
        self.worker = ExtractWorker(src, os.path.join(self.out_dir, "contenido"), algos, self.hidden.isChecked(),
                                    self.verify.isChecked())
        self.worker.progress.connect(lambda d, t, cur: (self.prog.update("Copiando y calculando hashes", d, t),
                                                        self.prog.detail.setText(self.prog.detail.text() + (f"\n{cur}" if cur else ""))))
        self.worker.event.connect(self._event)
        self.worker.finished_ok.connect(self._done)
        self.worker.start()

    def _event(self, msg):
        self.prog.add(msg)
        if self.audit:
            self.audit.log(msg)

    def _done(self, r):
        dur = time.time() - self.t0
        rows, errors = r["rows"], r["errors"]
        man = os.path.join(self.out_dir, "manifiesto_hashes.csv")
        cols = ["ruta", "tipo", "tamano", "modificado", "acceso", "cambio", "permisos"] + self.algos_sel + \
               ["verificacion", "error"]
        with open(man, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["Ruta relativa", "Tipo", "Tamaño (bytes)", "Modificado", "Último acceso", "Cambio (ctime)",
                        "Permisos"] + [ALGO_TITLE[a] for a in self.algos_sel] + ["Verificación", "Error"])
            for row in rows:
                w.writerow([row.get(c, "") for c in cols])
        sums = []
        for a in self.algos_sel:
            p = os.path.join(self.out_dir, f"hashes.{a}")
            with open(p, "w", encoding="utf-8") as f:
                for row in rows:
                    if row.get(a):
                        f.write(f"{row[a]}  {row['ruta']}\n")
            sums.append(p)
        man_hash = sha256_of(man)
        bad = [row for row in rows if row.get("verificacion") == "NO COINCIDE"]
        if r["cancelled"]:
            verif = "CANCELADA por el usuario (la copia está incompleta)"
        elif bad or errors:
            verif = f"CON OBSERVACIONES: {len(bad)} archivo(s) con hash distinto, {len(errors)} error(es)"
        else:
            verif = ("CORRECTA: todos los archivos copiados coinciden con su hash de origen" if self.verify.isChecked()
                     else "Copia terminada (sin verificación de la copia)")
        if self.audit:
            self.audit.log(f"Resultado: {verif}. Archivos: {r['files']}. Bytes: {r['bytes']}. "
                           f"SHA-256 del manifiesto: {man_hash}")
            for e in errors[:200]:
                self.audit.log(f"Error: {e}")
            self.audit.close("Fin de la extracción forense")
        acta = {"caso": self.case_data, "operacion": "Extracción forense (adquisición lógica)",
                "metodo": "Copia de archivos con conservación de fechas y permisos; hash de cada archivo durante la lectura" +
                          ("; verificación releyendo cada copia" if self.verify.isChecked() else ""),
                "inicio": self.inicio, "fin": now_str(), "duracion": str(datetime.timedelta(seconds=int(dur))),
                "herramienta": getattr(self.main, "tool_name", "Explorador Forense"),
                "dispositivo": self.device or {"ruta": self.src_path}, "origen": self.src_path,
                "estado_origen": self.estado_origen,
                "destino": ("CD/DVD " + str(self.cd_dev.currentData())) if self.burn_mode else os.path.join(self.out_dir, "contenido"),
                "archivos": r["files"], "carpetas": r["dirs"], "bytes": r["bytes"], "hash_manifiesto": man_hash,
                "verificacion": verif, "errores_txt": "; ".join(errors[:30]) + (" …" if len(errors) > 30 else ""),
                "bitacora": "bitacora.log (con su SHA-256 en bitacora.log.sha256)" if self.audit else "No se registró"}
        hp, tp = write_acta(self.out_dir, acta)
        self.acta = hp
        seal_documents(self.out_dir, [hp, tp, man] + sums + ([self.audit.path] if self.audit else []))
        color = "#1e8e3e" if verif.startswith("CORRECTA") else "#c0392b"
        self.prog.result.setText(
            f"<b style='color:{color}'>{html.escape(verif)}</b><br>{r['files']} archivos · {hsize(r['bytes'])} · "
            f"duración {datetime.timedelta(seconds=int(dur))}<br>Manifiesto: manifiesto_hashes.csv · "
            f"verificable con <tt>cd contenido && sha256sum -c ../hashes.sha256</tt><br>"
            f"Resultado en: {html.escape(self.out_dir)}")
        self.prog.phase.setText("Terminado")
        self.cancel_btn.setText("Cerrar")
        self.open_btn.show()
        self.acta_btn.show()
        if self.main and hasattr(self.main, "audit"):
            self.main.audit(f"Extracción forense de {self.src_path}: {verif}. Resultado en {self.out_dir}")
        if self.burn_mode and not r["cancelled"]:
            self.burn = BurnWorker(self.out_dir, self.cd_dev.currentData(), safe_name(self.case_data["indicio"] or "EXTRACCION"))
            self.burn.event.connect(self.prog.add)
            self.burn.finished_ok.connect(self._burn_done)
            self.prog.phase.setText("Grabando en CD/DVD…")
            self.cancel_btn.setEnabled(False)
            self.burn.start()

    def _burn_done(self, ok, msg):
        self.cancel_btn.setEnabled(True)
        self.prog.add(msg)
        self.prog.phase.setText("Grabación terminada" if ok else "Error al grabar")
        self.prog.result.setText(self.prog.result.text() + f"<br><b>{'✔' if ok else '✘'} {html.escape(msg)}</b>")
