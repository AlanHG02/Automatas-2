"""
arduino_gen.py  (siguiente paso: llegar a la placa)
---------------------------------------------------
Tercer generador, hermano de llvm_ir.py: lee la MISMA lista de cuádruplos y
escribe un sketch de Arduino (.ino) listo para abrir en el IDE o en Wokwi.

Estrategia: traducción casi uno a uno. Como los cuádruplos ya contienen
etiquetas y saltos, no se reconstruyen los while/if: se usan `goto`.

    (+, a, b, t1)               ->  t1 = (long)a + b;
    (=, t1, _, x)               ->  v_x = t1;
    PARAM.. + CALL f, n         ->  f(arg1, ..., argn);
    (IF_FALSE, t, _, L)         ->  if (!t) goto L;
    (LABEL, _, _, L)            ->  L:;
    (GOTO, _, _, L)             ->  goto L;

Decisiones importantes:
  * Todo el programa va en setup() (corre una vez); loop() queda vacío.
  * En el Arduino Uno `int` mide 16 bits y el DSL asume 32: variables y
    temporales son `long`, y el primer operando de cada operación se
    convierte con (long) para que 300 * 300 no desborde antes de asignarse.
  * Las variables del usuario llevan el prefijo v_ (así no chocan con
    palabras de C++ ni del núcleo de Arduino, p. ej. una variable `delay`).
  * Todas las variables se declaran arriba de setup() inicializadas a 0,
    igual que hace llvm_ir.py con sus `alloca`: así ningún `goto` salta
    por encima de una inicialización (error de C++).
  * Solo se emiten las etiquetas que son destino de algún salto.
"""

from typing import List, Set

from quadruples import (
    Quad, Operand,
    ADD, SUB, MUL, DIV, MOD, LT, LE, GT, GE, EQ, NE,
    UMINUS, ASSIGN, PARAM, CALL, LABEL, GOTO, IF_FALSE,
    FUNC_BEGIN, FUNC_END, RETURN,
)
from symbol_table import SymbolTable

_ARITH = {ADD, SUB, MUL, DIV, MOD}
_REL = {LT, LE, GT, GE, EQ, NE}


def _ident(o: Operand) -> str:
    """Nombre C++ de una variable o temporal."""
    if o.kind == "temp":
        return o.name                       # t1, t2... (o r1... si se reutilizaron)
    if o.is_hidden_var:
        return "h_" + o.name[1:]            # $rep1 -> h_rep1
    return "v_" + o.name


def _expr(o: Operand) -> str:
    if o.kind == "const":
        return o.name                       # 500, HIGH, OUTPUT, INPUT_PULLUP...
    return _ident(o)


class ArduinoGenerator:
    def __init__(self, quads: List[Quad], symbol_table: SymbolTable,
                 source_name: str = "programa.dsl"):
        self.quads = quads
        self.symbol_table = symbol_table
        self.source_name = source_name
        self._params: List[Operand] = []
        self._line = None

    # ------------------------------------------------------------------
    def _variables(self) -> List[str]:
        names = [("v_" + n) for n in self.symbol_table.vars.keys()]
        for q in self.quads:
            for o in (q.arg1, q.arg2, q.result):
                if o is not None and o.kind == "var":
                    n = _ident(o)
                    if n not in names:
                        names.append(n)
        return names

    def _temps(self) -> List[str]:
        seen: List[str] = []
        for q in self.quads:
            for o in (q.arg1, q.arg2, q.result):
                if o is not None and o.kind == "temp" and o.name not in seen:
                    seen.append(o.name)
        return seen

    def _targets(self) -> Set[str]:
        return {q.result.name for q in self.quads if q.op in (GOTO, IF_FALSE)}

    # ------------------------------------------------------------------
    def generate(self) -> str:
        out: List[str] = [
            f"// Generado por el compilador del DSL de Arduino desde {self.source_name}",
            "// Ruta: DSL -> cuadruplos -> este sketch (el IR de LLVM sale de los mismos cuadruplos).",
            "// Todo el programa corre una vez en setup(); para repetirlo, presione RESET.",
            "",
            "#include <Arduino.h>",
            "",
        ]
        variables = self._variables()
        for name in variables:
            out.append(f"long {name} = 0;")
        temps = self._temps()
        if temps:
            out.append("long " + ", ".join(temps) + ";")
        out += ["", "void setup() {"]

        targets = self._targets()
        for q in self.quads:
            self._translate(q, out, targets)

        out += ["}", "", "void loop() {", "  // vacio: el programa ya se ejecuto en setup()", "}", ""]
        return "\n".join(out)

    # ------------------------------------------------------------------
    def _note_line(self, q: Quad, out: List[str]):
        if q.line and q.line != self._line:
            out.append(f"  // --- linea {q.line} del programa DSL ---")
            self._line = q.line

    def _translate(self, q: Quad, out: List[str], targets: Set[str]):
        op = q.op
        if op in (FUNC_BEGIN, FUNC_END, RETURN):
            return
        self._note_line(q, out)

        if op == ASSIGN:
            out.append(f"  {_ident(q.result)} = {_expr(q.arg1)};")
        elif op in _ARITH:
            out.append(f"  {_ident(q.result)} = (long){_expr(q.arg1)} {op} {_expr(q.arg2)};")
        elif op == UMINUS:
            out.append(f"  {_ident(q.result)} = -(long){_expr(q.arg1)};")
        elif op in _REL:
            out.append(f"  {_ident(q.result)} = {_expr(q.arg1)} {op} {_expr(q.arg2)};")
        elif op == PARAM:
            self._params.append(q.arg1)
        elif op == CALL:
            n = q.arg2.value
            args, self._params = self._params[-n:], self._params[:-n]
            call = f"{q.arg1.name}({', '.join(_expr(a) for a in args)})"
            if q.result is not None:
                out.append(f"  {_ident(q.result)} = {call};")
            else:
                out.append(f"  {call};")
        elif op == IF_FALSE:
            out.append(f"  if (!{_expr(q.arg1)}) goto {q.result.name};")
        elif op == GOTO:
            out.append(f"  goto {q.result.name};")
        elif op == LABEL:
            if q.result.name in targets:
                out.append(f"{q.result.name}:;")
        else:
            raise ValueError(f"cuadruplo no soportado: {q}")


def generate_arduino(quads: List[Quad], symbol_table: SymbolTable,
                     source_name: str = "programa.dsl", reuse_temps: bool = False) -> str:
    """Si reuse_temps=True aplica antes el análisis de variables vivas
    (Equipo 7) y declara solo los registros r1..rK que hacen falta."""
    if reuse_temps:
        import liveness
        quads = liveness.rewrite_with_registers(quads)
    return ArduinoGenerator(quads, symbol_table, source_name).generate()
