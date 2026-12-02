"""Imprime la versión del programa (APP_VERSION) para los scripts de construcción."""
import os
import re

raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(raiz, "HFFileExplorer.py"), encoding="utf-8") as f:
    print(re.search(r'APP_VERSION = "([^"]+)"', f.read()).group(1))
