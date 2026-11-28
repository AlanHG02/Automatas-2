"""
llvm_optimizer.py
-----------------
Pases de optimización sobre los cuádruplos (IR intermedio del DSL).

Pipeline:
  1. constant_folding   -> evalúa operaciones con operandos constantes
  2. copy_propagation   -> propaga ASSIGN x = y / x = const por el bloque
  3. mem2reg            -> variables con una sola asignación pasan a SSA
  4. dead_code_elim     -> elimina lo que no afecta a pines/delay/control
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

from quadruples import (
    Quad, Operand,
    ADD, SUB, MUL, DIV, MOD, LT, LE, GT, GE, EQ, NE,
    UMINUS, ASSIGN, PARAM, CALL, LABEL, GOTO, IF_FALSE,
    FUNC_BEGIN, FUNC_END, RETURN,
)
from symbol_table import SymbolTable
import liveness


_ARITH = {ADD, SUB, MUL, DIV, MOD}
_REL   = {LT, LE, GT, GE, EQ, NE}
_CTRL  = {LABEL, GOTO, IF_FALSE, FUNC_BEGIN, FUNC_END, RETURN}


# ----------------------------------------------------------------------
# Helpers tolerantes a variantes de Operand
# ----------------------------------------------------------------------
def _ovalue(o: Operand) -> int:
    return int(getattr(o, "value", int(o.name)))

def _mk_const(v: int) -> Operand:
    try:
        return Operand("const", str(v), value=v)
    except TypeError:
        o = Operand("const", str(v))
        try: o.value = v
        except Exception: pass
        return o

def _is_const(o: Optional[Operand]) -> bool:
    return o is not None and o.kind == "const"

def _is_value(o: Optional[Operand]) -> bool:
    return o is not None and o.kind in ("var", "temp")

def _rebuild(q: Quad, **kw) -> Quad:
    return Quad(kw.get("op", q.op),
                kw.get("arg1", q.arg1),
                kw.get("arg2", q.arg2),
                kw.get("result", q.result),
                q.line)


def _s32(x: int) -> int:
    M = 1 << 32
    return ((x + (1 << 31)) % M) - (1 << 31)

def _eval_bin(op, a: int, b: int) -> Optional[int]:
    try:
        if op == ADD: return _s32(a + b)
        if op == SUB: return _s32(a - b)
        if op == MUL: return _s32(a * b)
        if op == DIV:
            if b == 0: return None
            q = abs(a) // abs(b)
            if (a < 0) ^ (b < 0): q = -q
            return _s32(q)
        if op == MOD:
            if b == 0: return None
            q = abs(a) // abs(b)
            if (a < 0) ^ (b < 0): q = -q
            return _s32(a - q * b)
        if op == LT: return int(a < b)
        if op == LE: return int(a <= b)
        if op == GT: return int(a > b)
        if op == GE: return int(a >= b)
        if op == EQ: return int(a == b)
        if op == NE: return int(a != b)
    except Exception:
        return None
    return None


# ----------------------------------------------------------------------
# Fase 1: plegado de constantes
# ----------------------------------------------------------------------
def constant_folding(quads: List[Quad]) -> Tuple[List[Quad], int]:
    out: List[Quad] = []
    folded = 0
    for q in quads:
        op = q.op
        if op in _ARITH or op in _REL:
            if _is_const(q.arg1) and _is_const(q.arg2):
                v = _eval_bin(op, _ovalue(q.arg1), _ovalue(q.arg2))
                if v is not None:
                    out.append(_rebuild(q, op=ASSIGN, arg1=_mk_const(v), arg2=None))
                    folded += 1
                    continue
        elif op == UMINUS and _is_const(q.arg1):
            v = _s32(-_ovalue(q.arg1))
            out.append(_rebuild(q, op=ASSIGN, arg1=_mk_const(v), arg2=None))
            folded += 1
            continue
        elif op == IF_FALSE and _is_const(q.arg1):
            v = _ovalue(q.arg1)
            if v == 0:
                out.append(q)
            else:
                out.append(_rebuild(q, op=GOTO, arg1=None, arg2=None))
            folded += 1
            continue
        out.append(q)
    return out, folded


# ----------------------------------------------------------------------
# Fase 2: copy propagation
# ----------------------------------------------------------------------
def copy_propagation(quads: List[Quad]) -> Tuple[List[Quad], int]:
    out: List[Quad] = []
    known: Dict[str, Operand] = {}
    n_subst = 0

    def sub(o: Optional[Operand]) -> Optional[Operand]:
        if o is not None and o.kind in ("temp", "var") and o.name in known:
            return known[o.name]
        return o

    for q in quads:
        op = q.op
        if op in (LABEL, FUNC_BEGIN, FUNC_END) or op in (GOTO, IF_FALSE):
            known.clear()
            out.append(q)
            continue

        a1, a2 = sub(q.arg1), sub(q.arg2)
        if a1 is not q.arg1 or a2 is not q.arg2:
            n_subst += 1

        if op == ASSIGN:
            out.append(_rebuild(q, arg1=a1))
            if _is_value(q.result):
                if _is_const(a1) or (a1 is not None and a1.kind in ("temp", "var")):
                    known[q.result.name] = a1
                else:
                    known.pop(q.result.name, None)
            continue

        if op == PARAM:
            out.append(_rebuild(q, arg1=a1))
            continue
        if op == CALL:
            out.append(_rebuild(q, arg1=a1, arg2=a2))
            known.clear()
            continue

        out.append(_rebuild(q, arg1=a1, arg2=a2))
        if _is_value(q.result):
            known.pop(q.result.name, None)

    return out, n_subst


# ----------------------------------------------------------------------
# Fase 3: Mem2Reg
# ----------------------------------------------------------------------
def mem2reg(quads: List[Quad]) -> Tuple[List[Quad], Set[str]]:
    stores: Dict[str, List[int]] = {}
    for i, q in enumerate(quads):
        if q.result is not None and q.result.kind == "var" \
                and (q.op == ASSIGN or q.op in _ARITH or q.op in _REL
                     or q.op == UMINUS):
            stores.setdefault(q.result.name, []).append(i)

    promotable = {v for v, idxs in stores.items() if len(idxs) == 1}
    if not promotable:
        return list(quads), set()

    def_idx = {v: idxs[0] for v, idxs in stores.items() if v in promotable}
    def_operand: Dict[str, Operand] = {}
    for v, i in def_idx.items():
        q = quads[i]
        if q.op == ASSIGN:
            def_operand[v] = q.arg1

    promotable = {v for v in promotable if v in def_operand}

    def subst(o: Optional[Operand], at: int) -> Optional[Operand]:
        if o is None or o.kind != "var" or o.name not in promotable:
            return o
        if def_idx[o.name] >= at:
            return o
        return def_operand[o.name]

    new_quads: List[Quad] = []
    for i, q in enumerate(quads):
        a1 = subst(q.arg1, i)
        a2 = subst(q.arg2, i)
        new_quads.append(_rebuild(q, arg1=a1, arg2=a2))

    return new_quads, promotable


# ----------------------------------------------------------------------
# Fase 4: Dead Code Elimination
# ----------------------------------------------------------------------
def _has_side_effect(q: Quad) -> bool:
    return q.op in (CALL, RETURN, GOTO, IF_FALSE, LABEL, FUNC_BEGIN, FUNC_END)


def dead_code_elimination(quads: List[Quad]) -> Tuple[List[Quad], int]:
    removed_total = 0
    while True:
        res = liveness.analyze(quads)
        live_after = res.live_after
        keep = [True] * len(quads)
        removed = 0
        for i, q in enumerate(quads):
            if _has_side_effect(q):
                continue
            if _is_value(q.result) and q.result.name not in live_after[i]:
                keep[i] = False
                removed += 1
        if removed == 0:
            break
        quads = [q for i, q in enumerate(quads) if keep[i]]
        removed_total += removed

    referenced = {q.result.name for q in quads if q.op in (GOTO, IF_FALSE)}
    quads = [q for q in quads
             if not (q.op == LABEL and q.result.name not in referenced)]
    return quads, removed_total


# ----------------------------------------------------------------------
# Pipeline público
# ----------------------------------------------------------------------
@dataclass
class OptimizationResult:
    quads: List[Quad]
    mem_vars: Set[str] = field(default_factory=set)
    stats: Dict[str, int] = field(default_factory=dict)


def optimize(quads: List[Quad], symbol_table: SymbolTable,
             fold: bool = True, copyprop: bool = True,
             m2r: bool = True, dce: bool = True) -> OptimizationResult:
    stats: Dict[str, int] = {}
    mem_vars: Set[str] = set()
    q = list(quads)

    if fold:
        q, n = constant_folding(q);       stats["constant_folding"] = n
    if copyprop:
        q, n = copy_propagation(q);       stats["copy_propagation"] = n
    if m2r:
        q, mem_vars = mem2reg(q);         stats["mem2reg_promoted"] = len(mem_vars)
    if dce:
        q, n = dead_code_elimination(q);  stats["dce_removed"] = n

    return OptimizationResult(q, mem_vars, stats)


def report(orig: List[Quad], res: OptimizationResult) -> str:
    L = ["=== OPTIMIZACIÓN ===",
         f"cuádruplos: {len(orig)} -> {len(res.quads)}"]
    for k, v in res.stats.items():
        L.append(f"  {k}: {v}")
    if res.mem_vars:
        L.append("  promovidas a SSA (sin alloca): "
                 + ", ".join(sorted(res.mem_vars)))
    return "\n".join(L)