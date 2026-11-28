"""Pruebas del análisis de variables vivas (Equipo 7, subtema 7.1).
Idea clave: si la reutilización de temporales es correcta, ejecutar los
cuádruplos originales y los renombrados debe producir la MISMA traza."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from antlr4 import InputStream
from main import analizar, generar_codigo_intermedio
import liveness


def cuadruplos(src):
    err, an, tree = analizar(InputStream(src))
    assert not err and not an.errors, (err, an.errors)
    return generar_codigo_intermedio(tree, an, "t.dsl")[0]


def ejecutar(quads, limite=100000):
    """Mini-intérprete de cuádruplos. Devuelve la traza de llamadas."""
    labels = {q.result.name: i for i, q in enumerate(quads) if q.op == "LABEL"}
    env, trace, params, reads = {}, [], [], 0

    def val(o):
        return o.value if o.kind == "const" else env.get(o.name, 0)

    pc = steps = 0
    while pc < len(quads):
        steps += 1
        assert steps < limite, "posible bucle infinito"
        q = quads[pc]; pc += 1
        o = q.op
        if o == "=": env[q.result.name] = val(q.arg1)
        elif o in ("+", "-", "*", "/", "%"):
            a, b = val(q.arg1), val(q.arg2)
            env[q.result.name] = {"+": a + b, "-": a - b, "*": a * b,
                                  "/": int(a / b), "%": a - int(a / b) * b}[o]
        elif o == "UMINUS": env[q.result.name] = -val(q.arg1)
        elif o in ("<", "<=", ">", ">=", "==", "!="):
            a, b = val(q.arg1), val(q.arg2)
            env[q.result.name] = int({"<": a < b, "<=": a <= b, ">": a > b,
                                      ">=": a >= b, "==": a == b, "!=": a != b}[o])
        elif o == "PARAM": params.append(val(q.arg1))
        elif o == "CALL":
            n = q.arg2.value
            args, params = params[-n:], params[:-n]
            r = None
            if q.arg1.name == "digitalRead":
                r = reads & 1; reads += 1
            trace.append((q.arg1.name, *args, r) if r is not None else (q.arg1.name, *args))
            if q.result is not None: env[q.result.name] = r
        elif o == "IF_FALSE":
            if not val(q.arg1): pc = labels[q.result.name]
        elif o == "GOTO": pc = labels[q.result.name]
    return trace


PROGRAMAS = {
 "expresion_larga": "var a = 7; var b = 5; var z = (a + b) * (a - b); delay z;",
 "while": "var i = 1; var t = 0; mientras i <= 5 { t = t + i; i = i + 1; } delay t;",
 "if_else": "pin 7 as INPUT; var s = 0; read 7 into s; si s == HIGH { delay 1; } sino { delay 2; }",
 "repeat_anidado": "pin 13 as OUTPUT; repeat 2 times { repeat 3 times { set 13 = HIGH; delay 5; } }",
 "comparacion_valor": "pin 13 as OUTPUT; var c = 3; set 13 = c >= 3;",
}


class TestLiveness(unittest.TestCase):
    def test_reutilizacion_conserva_semantica(self):
        for nombre, src in PROGRAMAS.items():
            q = cuadruplos(src)
            self.assertEqual(ejecutar(q), ejecutar(liveness.rewrite_with_registers(q)), nombre)

    def test_dos_temporales_vivos_necesitan_dos_registros(self):
        q = cuadruplos(PROGRAMAS["expresion_larga"])
        alloc = liveness.allocate_temps(liveness.analyze(q))
        self.assertEqual(len(set(alloc.values())), 2)

    def test_temporales_secuenciales_comparten_registro(self):
        q = cuadruplos("var a = 1; var x = a + 1; var y = a + 2;")
        alloc = liveness.allocate_temps(liveness.analyze(q))
        self.assertEqual(len(set(alloc.values())), 1)

    def test_asignacion_muerta(self):
        q = cuadruplos("pin 7 as INPUT; var s = 0; read 7 into s; delay s;")
        self.assertEqual([n for _, n, _ in liveness.dead_stores(liveness.analyze(q))], ["s"])

    def test_variable_viva_en_bucle(self):
        q = cuadruplos(PROGRAMAS["while"])
        res = liveness.analyze(q)
        cabeza = [b for b in res.blocks if "i" in b.use][0]
        self.assertIn("i", cabeza.live_in)
        self.assertIn("t", cabeza.live_in)

    def test_cfg_while_tiene_arista_de_retorno(self):
        res = liveness.analyze(cuadruplos(PROGRAMAS["while"]))
        self.assertTrue(any(s <= b.idx for b in res.blocks for s in b.succ))


if __name__ == "__main__":
    unittest.main(verbosity=2)
