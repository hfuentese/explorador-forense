"""Diagnóstico de arranque en Windows: imprime cada paso para ubicar un fallo."""
import faulthandler
import os
import sys
import tempfile
import time

faulthandler.enable()
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def paso(t):
    print(f"[{time.strftime('%H:%M:%S')}] {t}", flush=True)


paso("importando PyQt5")
from PyQt5.QtWidgets import QApplication  # noqa: E402
from PyQt5.QtCore import QEventLoop, QTimer  # noqa: E402
import traceback  # noqa: E402
from PyQt5.QtCore import qInstallMessageHandler  # noqa: E402


ERRORES = []


def gancho(tipo, valor, tb):
    ERRORES.append(valor)
    print("EXCEPCIÓN NO CONTROLADA:\n" + "".join(traceback.format_exception(tipo, valor, tb)), flush=True)


sys.excepthook = gancho
qInstallMessageHandler(lambda modo, ctx, msg: print(f"Qt[{int(modo)}]: {msg}", flush=True))
import threading  # noqa: E402
threading.excepthook = lambda a: gancho(a.exc_type, a.exc_value, a.exc_traceback)
paso("creando QApplication")
app = QApplication([])
paso("importando HFFileExplorer")
import HFFileExplorer as E  # noqa: E402
paso("icono: " + str(not E.app_icon().isNull()))
paso("tema oscuro del sistema: " + str(E.system_prefers_dark()))
home = tempfile.mkdtemp()
paso("creando MainWindow")
w = E.MainWindow()
paso("mostrando ventana")
w.show()
for i in range(30):
    paso(f"eventos {i}")
    app.processEvents()
    time.sleep(0.05)
paso("acerca de (temprano)")
QTimer.singleShot(400, lambda: [x.close() for x in app.topLevelWidgets() if x is not w and x.isVisible()])
w.about()
paso("acerca de cerrado")
paso("navegando a " + home)
w.left.tab().navigate(home)
lazo = QEventLoop()
QTimer.singleShot(800, lazo.quit)
lazo.exec_()
paso("ruta del panel: " + w.left.path)
for t in ("Sistema", "Claro", "Oscuro"):
    paso("tema " + t)
    w.apply_theme(t)
paso("menú Unidades")
w._fill_drives()
paso("acciones: " + ", ".join(a.text() for a in w.drives_menu.actions()))
datos = os.path.join(home, "datos")
os.makedirs(datos)
archivos = []
for i in range(3):
    f = os.path.join(datos, f"archivo{i}.txt")
    with open(f, "wb") as fo:
        fo.write(b"linea\r\n" * (i + 1) * 100)
    archivos.append(f)
w.left.tab().navigate(datos)
from PyQt5.QtWidgets import QMessageBox  # noqa: E402
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.No)
QMessageBox.information = staticmethod(lambda *a, **k: QMessageBox.Ok)
QMessageBox.warning = staticmethod(lambda *a, **k: QMessageBox.Ok)
import certificacion_hash as C  # noqa: E402
dialogos = [
    ("hash", lambda: E.HashDialog(w, archivos)),
    ("propiedades", lambda: E.PropertiesDialog(w, archivos)),
    ("renombrado", lambda: E.BatchRenameDialog(w, archivos)),
    ("buscar", lambda: E.SearchDialog(w, datos)),
    ("favoritos", lambda: E.FavoritesDialog(w)),
    ("preferencias", lambda: E.PreferencesDialog(w)),
    ("certificacion", lambda: C.CertificacionHashWindow(w)),
]
for nombre, crear in dialogos:
    paso("diálogo " + nombre)
    dlg = crear()
    dlg.show()
    for _i in range(10):
        app.processEvents()
        time.sleep(0.03)
    dlg.close()
for nombre, fn in (("acerca de", w.about), ("atajos", w.show_shortcuts), ("permisos (desactivado)", w.edit_permissions),
                   ("copia forense (desactivada)", w.open_imaging)):
    paso(nombre)
    QTimer.singleShot(400, lambda: [x.close() for x in app.topLevelWidgets() if x is not w and x.isVisible()])
    fn()
paso("hash de un archivo con saltos de línea de Windows")
import hashlib  # noqa: E402
esperado = hashlib.sha256(open(archivos[0], "rb").read()).hexdigest()
obtenido = E.hash_file(archivos[0], ["sha256"])["sha256"]
paso(f"sha256 esperado {esperado[:16]}… obtenido {obtenido[:16]}…")
if esperado != obtenido:
    ERRORES.append("hash distinto")
paso("bitácora general")
w.set_general_log(True)
w.audit("prueba de bitácora en Windows", datos)
w.set_general_log(False)
paso("papelera")
w.left.tab().refresh()
paso("cerrando")
w.quitting = True
w.close()
if ERRORES:
    paso(f"FIN CON {len(ERRORES)} ERROR(ES)")
    os._exit(1)
paso("FIN OK")
os._exit(0)
