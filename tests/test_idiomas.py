# SPDX-License-Identifier: GPL-3.0-or-later
"""Pruebas de los idiomas: cada traducción se puede cargar y formatear igual que el original."""
import json
import os
import string
import sys
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
import i18n  # noqa: E402


def campos(texto):
    try:
        return {f[1].split("!")[0].split(".")[0].split("[")[0] for f in string.Formatter().parse(texto) if f[1]}
    except ValueError:
        return None


class PruebasIdiomas(unittest.TestCase):
    def test_todos_los_idiomas_cargan(self):
        for codigo in i18n.LANGUAGES:
            with self.subTest(codigo=codigo):
                self.assertEqual(i18n.set_language(codigo), codigo)
                if codigo not in (i18n.SOURCE, "es_419"):
                    self.assertTrue(i18n._catalog, f"{codigo} no tiene traducciones")
        i18n.set_language(i18n.SOURCE)

    def test_las_traducciones_se_pueden_formatear(self):
        carpeta = os.path.join(RAIZ, "idiomas")
        for archivo in sorted(os.listdir(carpeta)):
            if not archivo.endswith(".json"):
                continue
            with open(os.path.join(carpeta, archivo), encoding="utf-8") as fh:
                datos = json.load(fh)
            for original, traduccion in datos.items():
                if original.startswith("@"):
                    continue
                nombres = campos(original)
                if not nombres:
                    continue
                with self.subTest(idioma=archivo, texto=original[:40]):
                    self.assertEqual(campos(traduccion), nombres)
                    valores = {n: 1 for n in nombres}
                    original.format(**valores)
                    traduccion.format(**valores)

    def test_idioma_cercano(self):
        self.assertEqual(i18n.closest("es_AR.UTF-8"), "es_419")
        self.assertEqual(i18n.closest("es_ES.UTF-8"), "es_ES")
        self.assertEqual(i18n.closest("es"), "es_MX")
        self.assertEqual(i18n.closest("en_AU"), "en_GB")
        self.assertEqual(i18n.closest("pt_PT"), "pt_BR")
        self.assertEqual(i18n.closest("zh_TW"), "zh_CN")
        self.assertEqual(i18n.closest("ja_JP"), "en_US")

    def test_traduccion_en_uso(self):
        i18n.set_language("en_US")
        self.assertEqual(i18n._("Preferencias"), "Preferences")
        i18n.set_language("de_DE")
        self.assertEqual(i18n._("Preferencias"), "Einstellungen")
        i18n.set_language("en_GB")
        self.assertEqual(i18n._("Favoritos"), "Favourites")
        self.assertEqual(i18n._("Preferencias"), "Preferences")   # heredado de en_US
        i18n.set_language(i18n.SOURCE)
        self.assertEqual(i18n._("Preferencias"), "Preferencias")


if __name__ == "__main__":
    unittest.main()
