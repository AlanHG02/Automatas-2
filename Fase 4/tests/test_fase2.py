
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from main import analizar_texto, generar_codigo_intermedio       # noqa: E402
from validar_llvm import find_tool, STUB                          # noqa: E402

EJEMPLOS = os.path.join(ROOT, "ejemplos")


# ----------------------------------------------------------------------
# Utilidades
# ----------------------------------------------------------------------
def compilar(codigo: str):
    """Fase 1 (debe pasar limpia) + Fase 2. Devuelve (cuadruplos, ir)."""
    sintacticos, analyzer, arbol = analizar_texto(codigo)
    assert not sintacticos, sintacticos
    assert not analyzer.errors, analyzer.errors
    return generar_codigo_intermedio(arbol, analyzer, "prueba.dsl")


def cuerpo(quads):
    """Cuádruplos como tuplas de texto, sin FUNC_BEGIN / RETURN / FUNC_END."""
    t = [q.as_tuple() for q in quads]
    assert t[0] == ("FUNC_BEGIN", "main", "_", "_")
    assert t[-2:] == [("RETURN", "0", "_", "_"), ("FUNC_END", "main", "_", "_")]
    return t[1:-2]


def leer(nombre):
    with open(os.path.join(EJEMPLOS, nombre), encoding="utf-8") as f:
        return f.read()


def ejecutar(ir: str):
    """Enlaza el IR con el runtime simulado y lo ejecuta con lli.
    Devuelve las líneas de la traza."""
    with tempfile.TemporaryDirectory() as d:
        ll, linked = os.path.join(d, "p.ll"), os.path.join(d, "l.ll")
        with open(ll, "w", encoding="utf-8") as f:
            f.write(ir)
        subprocess.run([find_tool("llvm-link"), ll, STUB, "-S", "-o", linked],
                       check=True, capture_output=True)
        r = subprocess.run([find_tool("lli"), linked], capture_output=True,
                           text=True, timeout=60)
        assert r.returncode == 0, r.stderr
        return r.stdout.splitlines()


HAY_LLVM = all(find_tool(t) for t in ("llvm-as", "opt", "llvm-link", "lli"))
requiere_llvm = unittest.skipUnless(HAY_LLVM, "herramientas de LLVM no instaladas")


# ----------------------------------------------------------------------
# 1. Cuádruplos
# ----------------------------------------------------------------------
class TestCuadruplos(unittest.TestCase):

    def test_precedencia_aritmetica(self):
        q = cuerpo(compilar("var r = 2 + 3 * 4;")[0])
        self.assertEqual(q, [("*", "3", "4", "t1"),
                             ("+", "2", "t1", "t2"),
                             ("=", "t2", "_", "r")])

    def test_parentesis(self):
        q = cuerpo(compilar("var r = (2 + 3) * 4;")[0])
        self.assertEqual(q, [("+", "2", "3", "t1"),
                             ("*", "t1", "4", "t2"),
                             ("=", "t2", "_", "r")])

    def test_asociatividad_izquierda(self):
        q = cuerpo(compilar("var r = 10 - 3 - 2;")[0])
        self.assertEqual(q, [("-", "10", "3", "t1"),
                             ("-", "t1", "2", "t2"),
                             ("=", "t2", "_", "r")])

    def test_division_modulo_y_negacion(self):
        q = cuerpo(compilar("var a = 7; var r = -a / 2 % 3;")[0])
        self.assertEqual(q, [("=", "7", "_", "a"),
                             ("UMINUS", "a", "_", "t1"),
                             ("/", "t1", "2", "t2"),
                             ("%", "t2", "3", "t3"),
                             ("=", "t3", "_", "r")])

    def test_relacionales(self):
        src = "var a = 1; var r = a < 2; r = a <= 2; r = a > 2; " \
              "r = a >= 2; r = a == 2; r = a != 2;"
        ops = [t[0] for t in cuerpo(compilar(src)[0]) if t[3].startswith("t")]
        self.assertEqual(ops, ["<", "<=", ">", ">=", "==", "!="])

    def test_asignaciones(self):
        q = cuerpo(compilar("var x = 1; x = x + 1;")[0])
        self.assertEqual(q, [("=", "1", "_", "x"),
                             ("+", "x", "1", "t1"),
                             ("=", "t1", "_", "x")])

    def test_declaracion_de_pin(self):
        q = cuerpo(compilar("pin 13 as OUTPUT; pin 2 as INPUT_PULLUP;")[0])
        self.assertEqual(q, [("PARAM", "13", "_", "_"),
                             ("PARAM", "OUTPUT", "_", "_"),
                             ("CALL", "pinMode", "2", "_"),
                             ("PARAM", "2", "_", "_"),
                             ("PARAM", "INPUT_PULLUP", "_", "_"),
                             ("CALL", "pinMode", "2", "_")])

    def test_escritura_lectura_y_retardo(self):
        src = ("pin 13 as OUTPUT; pin 7 as INPUT; var s = 0;"
               "set 13 = HIGH; read 7 into s; read 7; delay s + 1;")
        q = cuerpo(compilar(src)[0])[6:]       # se omiten los pinMode y var
        self.assertEqual(q[1:], [
            ("PARAM", "13", "_", "_"), ("PARAM", "HIGH", "_", "_"),
            ("CALL", "digitalWrite", "2", "_"),
            ("PARAM", "7", "_", "_"), ("CALL", "digitalRead", "1", "t1"),
            ("=", "t1", "_", "s"),
            ("PARAM", "7", "_", "_"), ("CALL", "digitalRead", "1", "t2"),
            ("+", "s", "1", "t3"), ("PARAM", "t3", "_", "_"),
            ("CALL", "delay", "1", "_")])

    def test_if_sin_else(self):
        q = cuerpo(compilar("var x = 1; if x > 0 { delay 5; }")[0])[1:]
        self.assertEqual(q, [
            (">", "x", "0", "t1"),
            ("IF_FALSE", "t1", "_", "if_end_1"),
            ("LABEL", "_", "_", "if_then_1"),
            ("PARAM", "5", "_", "_"), ("CALL", "delay", "1", "_"),
            ("LABEL", "_", "_", "if_end_1")])

    def test_if_con_else(self):
        q = cuerpo(compilar("var x = 1; si x == 1 { delay 5; } sino { delay 6; }")[0])[1:]
        self.assertEqual(q, [
            ("==", "x", "1", "t1"),
            ("IF_FALSE", "t1", "_", "if_else_1"),
            ("LABEL", "_", "_", "if_then_1"),
            ("PARAM", "5", "_", "_"), ("CALL", "delay", "1", "_"),
            ("GOTO", "_", "_", "if_end_1"),
            ("LABEL", "_", "_", "if_else_1"),
            ("PARAM", "6", "_", "_"), ("CALL", "delay", "1", "_"),
            ("LABEL", "_", "_", "if_end_1")])

    def test_while(self):
        q = cuerpo(compilar("var i = 0; mientras i < 3 { i = i + 1; }")[0])[1:]
        self.assertEqual(q, [
            ("LABEL", "_", "_", "while_cond_1"),
            ("<", "i", "3", "t1"),
            ("IF_FALSE", "t1", "_", "while_end_1"),
            ("LABEL", "_", "_", "while_body_1"),
            ("+", "i", "1", "t2"), ("=", "t2", "_", "i"),
            ("GOTO", "_", "_", "while_cond_1"),
            ("LABEL", "_", "_", "while_end_1")])

    def test_repeat(self):
        q = cuerpo(compilar("repeat 3 times { delay 1; }")[0])
        self.assertEqual(q, [
            ("=", "3", "_", "$rep1"),
            ("LABEL", "_", "_", "repeat_cond_1"),
            (">", "$rep1", "0", "t1"),
            ("IF_FALSE", "t1", "_", "repeat_end_1"),
            ("LABEL", "_", "_", "repeat_body_1"),
            ("PARAM", "1", "_", "_"), ("CALL", "delay", "1", "_"),
            ("-", "$rep1", "1", "t2"), ("=", "t2", "_", "$rep1"),
            ("GOTO", "_", "_", "repeat_cond_1"),
            ("LABEL", "_", "_", "repeat_end_1")])

    def test_estructuras_anidadas_usan_etiquetas_distintas(self):
        src = "var i = 0; while i < 2 { if i == 0 { delay 1; } i = i + 1; } if i > 0 { delay 2; }"
        etiquetas = [t[3] for t in cuerpo(compilar(src)[0]) if t[0] == "LABEL"]
        self.assertEqual(len(etiquetas), len(set(etiquetas)))
        self.assertIn("if_then_1", etiquetas)
        self.assertIn("if_then_2", etiquetas)

    def test_todo_salto_apunta_a_una_etiqueta_definida(self):
        quads, _ = compilar(leer("ejemplo_fase2.dsl"))
        definidas = {q.result.name for q in quads if q.op == "LABEL"}
        saltos = {q.result.name for q in quads if q.op in ("GOTO", "IF_FALSE")}
        self.assertTrue(saltos <= definidas)

    def test_cada_temporal_se_define_una_sola_vez(self):
        quads, _ = compilar(leer("ejemplo_fase2.dsl"))
        definidos = [q.result.name for q in quads
                     if q.result is not None and q.result.kind == "temp"]
        self.assertEqual(len(definidos), len(set(definidos)))

    def test_call_consume_tantos_param_como_indica(self):
        quads, _ = compilar(leer("ejemplo_fase2.dsl"))
        pendientes = 0
        for q in quads:
            if q.op == "PARAM":
                pendientes += 1
            elif q.op == "CALL":
                self.assertEqual(pendientes, q.arg2.value)
                pendientes = 0
        self.assertEqual(pendientes, 0)

    def test_reutiliza_la_tabla_de_simbolos_de_la_fase_1(self):
        from quadruples import QuadrupleGenerator
        _, analyzer, arbol = analizar_texto("pin 13 as OUTPUT; var x = 1;")
        gen = QuadrupleGenerator(analyzer.symbol_table)
        self.assertIs(gen.symbol_table, analyzer.symbol_table)
        gen.generate(arbol)


# ----------------------------------------------------------------------
# 2. Estructura del LLVM IR
# ----------------------------------------------------------------------
class TestLLVMIR(unittest.TestCase):

    def setUp(self):
        _, self.ir = compilar(leer("ejemplo_fase2.dsl"))

    def test_declaraciones_de_funciones_externas(self):
        for decl in ("declare void @pinMode(i32, i32)",
                     "declare void @digitalWrite(i32, i32)",
                     "declare i32 @digitalRead(i32)",
                     "declare void @delay(i32)"):
            self.assertIn(decl, self.ir)

    def test_funcion_main_y_memoria(self):
        self.assertIn("define i32 @main() {", self.ir)
        self.assertIn("entry:", self.ir)
        for v in ("base", "espera", "ajuste", "contador", "sensor", "$rep1"):
            self.assertIn(f"%{v}.addr = alloca i32", self.ir)
        self.assertIn("load i32, ptr %espera.addr", self.ir)
        self.assertIn("store i32 %t2, ptr %espera.addr", self.ir)

    def test_llamadas_externas(self):
        self.assertIn("call void @pinMode(i32 13, i32 1)", self.ir)
        self.assertIn("call void @pinMode(i32 2, i32 2)", self.ir)
        self.assertIn("= call i32 @digitalRead(i32 7)", self.ir)
        self.assertIn("call void @digitalWrite(i32 13, i32 1)", self.ir)

    def test_instrucciones_aritmeticas_y_comparaciones(self):
        for frag in ("= mul i32", "= add i32", "= sdiv i32", "= sub i32 0,",
                     "icmp eq i32", "icmp slt i32", "icmp ne i32", "icmp sge i32"):
            self.assertIn(frag, self.ir)

    def test_bloques_basicos_y_saltos(self):
        for bloque in ("if_then_1:", "if_else_1:", "if_end_1:",
                       "while_cond_1:", "while_body_1:", "while_end_1:",
                       "repeat_cond_1:", "repeat_body_1:", "repeat_end_1:"):
            self.assertIn("\n" + bloque, self.ir)
        self.assertIn("br i1 %t7, label %if_then_1, label %if_else_1", self.ir)
        self.assertIn("br label %while_cond_1", self.ir)

    def test_cada_bloque_termina_en_un_terminador(self):
        bloques, actual = [], None
        for linea in self.ir.splitlines():
            if linea.endswith(":") and not linea.startswith(" "):
                actual = []
                bloques.append(actual)
            elif actual is not None and linea.startswith("  ") and not linea.strip().startswith(";"):
                actual.append(linea.strip())
        for b in bloques:
            self.assertTrue(b[-1].startswith(("br ", "ret ")), b[-1])

    def test_comparacion_usada_como_valor_se_extiende_a_i32(self):
        self.assertIn("%t15.i1 = icmp sge i32", self.ir)
        self.assertIn("%t15 = zext i1 %t15.i1 to i32", self.ir)

    def test_comparacion_solo_para_salto_no_genera_zext(self):
        self.assertNotIn("%t8 = zext", self.ir)
        self.assertIn("%t8 = icmp slt i32", self.ir)

    def test_literal_de_32_bits_sin_signo(self):
        _, ir = compilar("delay 4294967295;")
        self.assertIn("call void @delay(i32 -1)", ir)     # complemento a dos


# ----------------------------------------------------------------------
# 3. La generación solo ocurre con programas válidos
# ----------------------------------------------------------------------
class TestValidacionPrevia(unittest.TestCase):

    def _errores(self, codigo):
        sint, analyzer, _ = analizar_texto(codigo)
        return sint, analyzer.errors

    def test_variable_no_declarada_en_expresion(self):
        _, sem = self._errores("var x = y + 1;")
        self.assertTrue(any("'y'" in e for e in sem))

    def test_asignacion_a_variable_no_declarada(self):
        _, sem = self._errores("z = 3;")
        self.assertTrue(any("'z'" in e and "asignación" in e for e in sem))

    def test_variable_en_su_propia_inicializacion(self):
        _, sem = self._errores("var x = x + 1;")
        self.assertTrue(any("'x'" in e for e in sem))

    def test_read_into_variable_no_declarada(self):
        _, sem = self._errores("pin 7 as INPUT; read 7 into q;")
        self.assertTrue(any("'q'" in e for e in sem))

    def test_condicion_con_variable_no_declarada(self):
        _, sem = self._errores("while n < 3 { delay 1; }")
        self.assertTrue(any("'n'" in e and "while" in e for e in sem))

    def test_division_entre_cero_literal(self):
        _, sem = self._errores("var a = 4; var b = a / 0;")
        self.assertTrue(any("división" in e for e in sem))

    def test_literal_fuera_de_32_bits(self):
        _, sem = self._errores("var a = 4294967296;")
        self.assertTrue(any("excede" in e for e in sem))

    def test_error_de_sintaxis(self):
        sint, _ = self._errores("var x = ;")
        self.assertTrue(sint)

    def test_cli_no_genera_archivos_si_hay_errores(self):
        with tempfile.TemporaryDirectory() as d:
            r = subprocess.run(
                [sys.executable, os.path.join(ROOT, "main.py"),
                 os.path.join(EJEMPLOS, "ejemplo_con_errores.dsl"), "--salida", d],
                capture_output=True, text=True)
            self.assertEqual(r.returncode, 1)
            self.assertIn("No se generó código intermedio", r.stdout)
            self.assertEqual(os.listdir(d), [])


# ----------------------------------------------------------------------
# 4. Validación con LLVM y ejecución (trazas esperadas calculadas a mano)
# ----------------------------------------------------------------------
@requiere_llvm
class TestLLVMVerificadoYEjecutado(unittest.TestCase):

    def verificar(self, ir):
        with tempfile.TemporaryDirectory() as d:
            ll = os.path.join(d, "p.ll")
            with open(ll, "w", encoding="utf-8") as f:
                f.write(ir)
            for cmd in ([find_tool("llvm-as"), ll, "-o", os.path.join(d, "p.bc")],
                        [find_tool("opt"), "-passes=verify", "-disable-output", ll],
                        [find_tool("opt"), "-passes=mem2reg,verify", "-disable-output", ll]):
                r = subprocess.run(cmd, capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stderr)

    def correr(self, codigo, esperado):
        _, ir = compilar(codigo)
        self.verificar(ir)
        self.assertEqual(ejecutar(ir), esperado)

    def test_expresiones_aritmeticas_y_relacionales(self):
        self.correr("""
            pin 13 as OUTPUT;
            var a = 7; var b = 3;
            delay a + b * 2;      // 13
            delay (a + b) * 2;    // 20
            delay a / b;          // 2
            delay a % b;          // 1
            delay a - b - 1;      // 3
            delay -a + 10;        // 3
            set 13 = a > b;       // 1
            set 13 = a < b;       // 0
            set 13 = a == 7;      // 1
            set 13 = a != 7;      // 0
            set 13 = a >= 7;      // 1
            set 13 = b <= 2;      // 0
        """, ["pinMode(13, 1)",
              "delay(13)", "delay(20)", "delay(2)", "delay(1)", "delay(3)", "delay(3)",
              "digitalWrite(13, 1)", "digitalWrite(13, 0)",
              "digitalWrite(13, 1)", "digitalWrite(13, 0)",
              "digitalWrite(13, 1)", "digitalWrite(13, 0)"])

    def test_asignaciones(self):
        self.correr("var x = 5; x = x * 2; x = x - 3; delay x;", ["delay(7)"])

    def test_lectura_hacia_variable(self):
        # digitalRead del runtime simulado alterna 0, 1, 0, ...
        self.correr("""
            pin 7 as INPUT; var s = 9;
            read 7 into s; delay s;
            read 7 into s; delay s;
            read 7;
        """, ["pinMode(7, 0)",
              "digitalRead(7) -> 0", "delay(0)",
              "digitalRead(7) -> 1", "delay(1)",
              "digitalRead(7) -> 0"])

    def test_if_else(self):
        self.correr("""
            var x = 5;
            if x > 3 { delay 1; } else { delay 2; }
            if x > 9 { delay 3; } else { delay 4; }
            si x == 5 { delay 5; }
            si x == 6 { delay 6; }
            if x > 0 { if x > 4 { delay 7; } else { delay 8; } } else { delay 9; }
            if 0 { delay 10; } sino { delay 11; }
        """, ["delay(1)", "delay(4)", "delay(5)", "delay(7)", "delay(11)"])

    def test_while(self):
        self.correr("""
            var i = 0;
            while i < 3 { delay i; i = i + 1; }
            mientras i < 0 { delay 99; }
        """, ["delay(0)", "delay(1)", "delay(2)"])

    def test_while_anidado(self):
        self.correr("""
            var i = 0; var j = 0;
            while i < 2 {
                j = 0;
                while j < 2 { delay i * 10 + j; j = j + 1; }
                i = i + 1;
            }
        """, ["delay(0)", "delay(1)", "delay(10)", "delay(11)"])

    def test_while_controlado_por_una_lectura(self):
        # lecturas simuladas: 0 (sigue esperando), 1 (sale)
        self.correr("""
            pin 7 as INPUT; var s = 0;
            while s == LOW { read 7 into s; }
            delay 100;
        """, ["pinMode(7, 0)", "digitalRead(7) -> 0", "digitalRead(7) -> 1", "delay(100)"])

    def test_repeat(self):
        self.correr("""
            repeat 3 times { delay 1; }
            repeat 0 times { delay 2; }
            repeat -3 times { delay 3; }
            repeat 2 times { repeat 2 times { delay 4; } }
        """, ["delay(1)"] * 3 + ["delay(4)"] * 4)

    def test_repeat_evalua_el_conteo_una_sola_vez(self):
        # n vale 2 al entrar: 2 vueltas aunque n cambie dentro del cuerpo
        self.correr("var n = 2; repeat n times { n = n + 5; delay n; }",
                    ["delay(7)", "delay(12)"])

    def test_literal_sin_signo_en_delay(self):
        self.correr("delay 4294967295;", ["delay(4294967295)"])

    def test_programa_vacio(self):
        self.correr("", [])

    def test_ejemplo_valido_de_la_fase_1(self):
        esperado = ["pinMode(13, 1)", "pinMode(7, 0)", "pinMode(2, 2)"]
        esperado += ["digitalWrite(13, 1)", "delay(500)",
                     "digitalWrite(13, 0)", "delay(500)"] * 5
        esperado += ["digitalRead(7) -> 0", "digitalRead(2) -> 1"]
        self.correr(leer("ejemplo_valido.dsl"), esperado)

    def test_ejemplo_completo_de_la_fase_2(self):
        esperado = ["pinMode(13, 1)", "pinMode(7, 0)", "pinMode(2, 2)",
                    "delay(225)",                 # 250 + (-25)
                    "digitalRead(7) -> 0",        # sensor = 0  -> rama SINO
                    "digitalWrite(13, 0)"]
        esperado += ["digitalWrite(13, 1)", "delay(250)",
                     "digitalWrite(13, 0)", "delay(125)"] * 3
        esperado += ["digitalRead(2) -> 1", "delay(10)",
                     "digitalRead(2) -> 0", "delay(20)",
                     "digitalWrite(13, 1)"]       # contador >= 3
        self.correr(leer("ejemplo_fase2.dsl"), esperado)


if __name__ == "__main__":
    unittest.main()
