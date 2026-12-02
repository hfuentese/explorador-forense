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


def gancho(tipo, valor, tb):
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
paso("cerrando")
w.quitting = True
w.close()
paso("FIN OK")
os._exit(0)
