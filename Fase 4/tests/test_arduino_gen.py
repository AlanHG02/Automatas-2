"""Pruebas del generador de sketches de Arduino.
Compila el .ino generado con g++ y un Arduino.h simulado, lo ejecuta y compara
su salida con (a) las trazas reales de `lli` guardadas en salida/ y (b) el
intérprete de cuádruplos. Se omite si no hay g++."""
import os, shutil, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, ROOT); sys.path.insert(0, HERE)

from antlr4 import FileStream, InputStream
from main import analizar, generar_codigo_intermedio
from arduino_gen import generate_arduino
from test_liveness import ejecutar

CXX = shutil.which("g++") or shutil.which("clang++")


def compilar_y_correr(ino: str) -> str:
    with tempfile.TemporaryDirectory() as d:
        cpp = os.path.join(d, "sketch.cpp")
        with open(cpp, "w", encoding="utf-8") as f:
            f.write(ino)
        exe = os.path.join(d, "sketch")
        r = subprocess.run([CXX, "-Wall", "-Wno-unused-label", "-I", os.path.join(HERE, "arduino_mock"),
                            cpp, os.path.join(HERE, "arduino_mock", "driver.cpp"), "-o", exe],
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        return subprocess.run([exe], capture_output=True, text=True, timeout=10).stdout


def desde_archivo(ruta, reuse):
    e, a, t = analizar(FileStream(ruta, encoding="utf-8"))
    assert not e and not a.errors
    q, _ = generar_codigo_intermedio(t, a, ruta)
    return q, generate_arduino(q, a.symbol_table, os.path.basename(ruta), reuse_temps=reuse)


def fmt(trace):
    out = []
    for t in trace:
        out.append(f"digitalRead({t[1]}) -> {t[2]}" if t[0] == "digitalRead"
                   else f"{t[0]}({', '.join(str(x) for x in t[1:])})")
    return "\n".join(out)


@unittest.skipUnless(CXX, "no hay g++/clang++")
class TestArduinoGen(unittest.TestCase):
    def test_coincide_con_trazas_de_lli(self):
        for nombre in ("ejemplo_fase2", "ejemplo_valido", "ejemsuma"):
            ref_path = os.path.join(ROOT, "salida", nombre + ".trace.txt")
            if not os.path.exists(ref_path):
                continue
            with open(ref_path, encoding="utf-8") as fh:
                esperado = fh.read().replace("\r", "").strip()
            for reuse in (False, True):
                _, ino = desde_archivo(os.path.join(ROOT, "ejemplos", nombre + ".dsl"), reuse)
                self.assertEqual(compilar_y_correr(ino).strip(), esperado, f"{nombre} reuse={reuse}")

    def test_coincide_con_interprete_de_cuadruplos(self):
        for nombre in ("sos", "ejemplo_fase2"):
            q, ino = desde_archivo(os.path.join(ROOT, "ejemplos", nombre + ".dsl"), True)
            self.assertEqual(compilar_y_correr(ino).strip(), fmt(ejecutar(q)).strip(), nombre)

    def test_aritmetica_no_desborda_16_bits(self):
        src = "var a = 300; var b = 300; var c = a * b; delay c;"
        e, a, t = analizar(InputStream(src))
        q, _ = generar_codigo_intermedio(t, a, "t")
        self.assertEqual(compilar_y_correr(generate_arduino(q, a.symbol_table)).strip(), "delay(90000)")

    def test_variable_con_nombre_reservado_de_cpp(self):
        src = "var long = 2; var setup = 5; var class = 3; var x = setup * long + class; delay x;"
        e, a, t = analizar(InputStream(src))
        self.assertFalse(e or a.errors)
        q, _ = generar_codigo_intermedio(t, a, "t")
        self.assertEqual(compilar_y_correr(generate_arduino(q, a.symbol_table)).strip(), "delay(13)")


if __name__ == "__main__":
    unittest.main(verbosity=2)
