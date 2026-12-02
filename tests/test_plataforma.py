# SPDX-License-Identifier: GPL-3.0-or-later
"""Pruebas de las funciones que cambian entre Linux y Windows."""
import hashlib
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import plataforma as plat  # noqa: E402


class PruebasPlataforma(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        # Contenido con saltos de línea de Windows y de Linux y bytes 0x1A:
        # una lectura en modo texto en Windows lo alteraría y daría un hash distinto.
        self.data = b"linea1\r\nlinea2\nfin\x1a\x00\xff" * 1000
        self.f = os.path.join(self.dir.name, "prueba.bin")
        with open(self.f, "wb") as fo:
            fo.write(self.data)

    def tearDown(self):
        self.dir.cleanup()

    def test_lectura_binaria_exacta(self):
        with plat.open_noatime(self.f) as fi:
            leido = fi.read()
        self.assertEqual(leido, self.data)
        self.assertEqual(hashlib.sha256(leido).hexdigest(), hashlib.sha256(self.data).hexdigest())

    def test_nombres_validos(self):
        self.assertTrue(plat.name_is_valid("dictamen final.pdf"))
        self.assertFalse(plat.name_is_valid(""))
        self.assertFalse(plat.name_is_valid(".."))
        self.assertFalse(plat.name_is_valid("a/b"))
        if plat.IS_WINDOWS:
            for malo in ("a:b", "a*b", "a?b", 'a"b', "a<b", "a>b", "a|b", "CON", "nul.txt", "fin."):
                self.assertFalse(plat.name_is_valid(malo), malo)

    def test_fechas_y_dueno(self):
        st = os.stat(self.f)
        self.assertIsInstance(plat.owner_of(st, self.f), str)
        if plat.IS_WINDOWS:
            self.assertIsNone(plat.change_time(st))
            self.assertIsNotNone(plat.birth_time(self.f, st))
        else:
            self.assertEqual(plat.change_time(st), st.st_ctime)

    def test_papelera(self):
        if plat.IS_WINDOWS:
            otro = os.path.join(self.dir.name, "a_la_papelera.txt")
            with open(otro, "w") as fo:
                fo.write("x")
            self.assertEqual(plat.move_to_trash(otro), "")
            self.assertFalse(os.path.exists(otro))


if __name__ == "__main__":
    unittest.main()
