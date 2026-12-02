# SPDX-License-Identifier: GPL-3.0-or-later
"""Pruebas sin interfaz: hashes de Certificación Digital Hash y copia bit a bit del auxiliar."""
import os
import sys
import zlib
import hashlib
import tempfile
import unittest
import subprocess

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

import certificacion_core as core  # noqa: E402

HELPER = os.path.join(RAIZ, "adquisicion_helper.py")


def leer(ruta, n=None):
    with open(ruta, "rb") as f:
        return f.read() if n is None else f.read(n)


def correr_helper(args):
    """Ejecuta el auxiliar manteniendo abierta su entrada estándar (cerrarla equivale a cancelar)."""
    p = subprocess.Popen([sys.executable, HELPER] + args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    salida = {}
    for linea in p.stdout:
        partes = linea.split()
        if partes and partes[0] in ("HASH", "VHASH", "SRC2"):
            salida.setdefault(partes[0], {})[partes[1]] = partes[2]
        elif partes and partes[0] in ("DONE", "CANCELLED", "ERROR"):
            salida["estado"] = partes[0]
    p.stdin.close()
    p.wait()
    return salida


class PruebasHash(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.archivo = os.path.join(self.dir.name, "muestra.bin")
        with open(self.archivo, "wb") as f:
            f.write(os.urandom(3 * 1024 * 1024 + 17))
        self.datos = leer(self.archivo)

    def tearDown(self):
        self.dir.cleanup()

    def test_hashes_coinciden_con_hashlib(self):
        opts = core.Options()
        for k in ("md5", "sha1", "crc32", "sha256", "sha384", "sha512"):
            opts.hash_types[k] = True
        rec = core.FileRecord(self.archivo)
        core.compute(rec, opts)
        for k in ("md5", "sha1", "sha256", "sha384", "sha512"):
            self.assertEqual(rec.hashes[k], hashlib.new(k, self.datos).hexdigest(), k)
        self.assertEqual(rec.hashes["crc32"], zlib.crc32(self.datos) & 0xFFFFFFFF)

    def test_identicos(self):
        copia = os.path.join(self.dir.name, "copia.bin")
        with open(copia, "wb") as f:
            f.write(self.datos)
        opts = core.Options()
        recs = [core.FileRecord(self.archivo), core.FileRecord(copia)]
        for r in recs:
            core.compute(r, opts)
        core.mark_identicals(recs, opts)
        self.assertTrue(recs[0].group and recs[0].group == recs[1].group)

    def test_exportacion_csv(self):
        opts = core.Options()
        rec = core.FileRecord(self.archivo)
        core.compute(rec, opts)
        texto = core.export_records([rec], ["filename", "md5"], "csv", opts)
        self.assertIn(hashlib.md5(self.datos).hexdigest(), texto)


@unittest.skipIf(sys.platform.startswith("win"), "La copia forense bit a bit es solo para Linux por ahora")
class PruebasCopiaForense(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.origen = os.path.join(self.dir.name, "dispositivo.raw")
        with open(self.origen, "wb") as f:
            f.write(os.urandom(5 * 1024 * 1024 + 123))
        self.sha = hashlib.sha256(leer(self.origen)).hexdigest()

    def tearDown(self):
        self.dir.cleanup()

    def test_imagen_dividida_y_verificada(self):
        base = os.path.join(self.dir.name, "imagen.dd")
        r = correr_helper(["image", "--src", self.origen, "--dst", base, "--split", "2000000",
                           "--algos", "md5,sha256", "--verify"])
        self.assertEqual(r.get("estado"), "DONE")
        self.assertEqual(r["HASH"]["sha256"], self.sha)
        self.assertEqual(r["VHASH"], r["HASH"])
        self.assertEqual(r["SRC2"], r["HASH"])
        partes = sorted(p for p in os.listdir(self.dir.name) if p.startswith("imagen.dd."))
        self.assertEqual(len(partes), 3)
        unido = b"".join(leer(os.path.join(self.dir.name, p)) for p in partes)
        self.assertEqual(hashlib.sha256(unido).hexdigest(), self.sha)

    def test_clonado(self):
        destino = os.path.join(self.dir.name, "destino.raw")
        with open(destino, "wb") as f:
            f.write(b"\0" * (6 * 1024 * 1024))
        r = correr_helper(["clone", "--src", self.origen, "--dst", destino, "--algos", "sha256"])
        self.assertEqual(r.get("estado"), "DONE")
        self.assertEqual(r["VHASH"]["sha256"], self.sha)
        self.assertEqual(hashlib.sha256(leer(destino, os.path.getsize(self.origen))).hexdigest(), self.sha)

    def test_origen_no_se_modifica(self):
        antes = os.stat(self.origen).st_mtime_ns
        correr_helper(["image", "--src", self.origen, "--dst", os.path.join(self.dir.name, "i.dd"), "--algos", "md5"])
        self.assertEqual(os.stat(self.origen).st_mtime_ns, antes)
        self.assertEqual(hashlib.sha256(leer(self.origen)).hexdigest(), self.sha)


if __name__ == "__main__":
    unittest.main()
