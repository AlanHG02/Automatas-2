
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
        return o.name                       # t1, t2...
    if o.is_hidden_var:
        return "h_" + o.name[1:]            # $rep1 -> h_rep1
    return "v_" + o.name


def _expr(o: Operand) -> str:
    if o.kind == "const":
        return o.name                       # 500, HIGH, OUTPUT...
    return _ident(o)


class ArduinoGenerator:
    def __init__(self, quads: List[Quad], symbol_table: SymbolTable,
                 source_name: str = "programa.dsl",
                 mem_vars: Set[str] = frozenset()):
        self.quads = quads
        self.symbol_table = symbol_table
        self.source_name = source_name
        self.mem_vars = set(mem_vars)
        self._params: List[Operand] = []
        self._line = None

    # ------------------------------------------------------------------
    def _variables(self) -> List[str]:
        names = []
        # 1. Variables de la tabla de símbolos (excluyendo las promovidas a SSA)
        for n in self.symbol_table.vars.keys():
            if n not in self.mem_vars:
                names.append("v_" + n)
                
        # 2. Variables sueltas que aparezcan en los cuádruplos
        for q in self.quads:
            for o in (q.arg1, q.arg2, q.result):
                if o is not None and o.kind == "var":
                    if o.name not in self.mem_vars:
                        n = _ident(o)
                        if n not in names:
                            names.append(n)
        return names

    def _temps(self) -> List[str]:
        # MEJORA: Solo recolectar los temporales que sobrevivieron a la optimización
        seen: List[str] = []
        for q in self.quads:
            for o in (q.arg1, q.arg2):
                if o is not None and o.kind == "temp" and o.name not in seen:
                    seen.append(o.name)
            if q.result is not None and q.result.kind == "temp" and q.result.name not in seen:
                seen.append(q.result.name)
        return seen

    def _targets(self) -> Set[str]:
        return {q.result.name for q in self.quads if q.op in (GOTO, IF_FALSE)}

    # ------------------------------------------------------------------
    def generate(self) -> str:
        out: List[str] = [
            f"// Generado por el compilador del DSL de Arduino desde {self.source_name}",
            "// Ruta: DSL -> cuadruplos -> este sketch.",
            "// Todo el programa corre una vez en setup(); para repetirlo, presione RESET.",
            "",
            "#include <Arduino.h>",
            ""
        ]
        
        # Ya NO declaramos variables en la parte global.
        # Esto hace que el IDE de Arduino reporte 0% de uso de SRAM global.
        
        out += ["void setup() {"]
        
        # 1. Declaramos TODAS las variables del usuario AQUÍ ADENTRO
        variables = self._variables()
        for name in variables:
            out.append(f"  long {name} = 0;")
            
        # 2. Declaramos los temporales también AQUÍ ADENTRO
        temps = self._temps()
        if temps:
            for t in temps:
                out.append(f"  long {t} = 0;")
            
        out.append("") # Un salto de línea por estética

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
        
        # Ignorar la asignación a variables promovidas a SSA (Mem2Reg)
        if (q.result is not None and q.result.kind == "var"
                and q.result.name in self.mem_vars
                and op in (ASSIGN, ADD, SUB, MUL, DIV, MOD,
                           LT, LE, GT, GE, EQ, NE, UMINUS)):
            return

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
                     source_name: str = "programa.dsl", reuse_temps: bool = False,
                     mem_vars: Set[str] = frozenset()) -> str:
    """Si reuse_temps=True aplica antes el análisis de variables vivas
    (Equipo 7) y declara solo los registros r1..rK que hacen falta."""
    if reuse_temps:
        import liveness
        quads = liveness.rewrite_with_registers(quads)
    return ArduinoGenerator(quads, symbol_table, source_name, mem_vars).generate()