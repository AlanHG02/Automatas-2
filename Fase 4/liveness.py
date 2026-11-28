
from typing import Dict, List, Set, Tuple

from quadruples import (
    Quad, Operand,
    LABEL, GOTO, IF_FALSE, PARAM, CALL, FUNC_BEGIN, FUNC_END, RETURN,
)


# ----------------------------------------------------------------------
# USE / DEF por cuádruplo
# ----------------------------------------------------------------------
def _is_value(o) -> bool:
    return o is not None and o.kind in ("var", "temp")


def uses_defs(quads: List[Quad]) -> List[Tuple[Set[str], Set[str]]]:
    result: List[Tuple[Set[str], Set[str]]] = []
    pending: List[Operand] = []
    for q in quads:
        use: Set[str] = set()
        dfn: Set[str] = set()
        if q.op == PARAM:
            pending.append(q.arg1)
        elif q.op == CALL:
            n = q.arg2.value
            args, pending = pending[-n:], pending[:-n]
            use |= {a.name for a in args if _is_value(a)}
            if _is_value(q.result):
                dfn.add(q.result.name)
        elif q.op in (LABEL, GOTO, FUNC_BEGIN, FUNC_END):
            pass
        elif q.op in (IF_FALSE, RETURN):
            if _is_value(q.arg1):
                use.add(q.arg1.name)
        else:  # aritméticos, relacionales, UMINUS, ASSIGN
            for a in (q.arg1, q.arg2):
                if _is_value(a):
                    use.add(a.name)
            if _is_value(q.result):
                dfn.add(q.result.name)
        result.append((use, dfn))
    return result


# ----------------------------------------------------------------------
# Bloques básicos y CFG
# ----------------------------------------------------------------------
class Block:
    def __init__(self, idx: int, start: int):
        self.idx = idx
        self.start = start          # primer cuádruplo (índice)
        self.end = start            # último cuádruplo (inclusive)
        self.succ: List[int] = []
        self.use: Set[str] = set()
        self.dfn: Set[str] = set()
        self.live_in: Set[str] = set()
        self.live_out: Set[str] = set()

    @property
    def name(self) -> str:
        return f"B{self.idx}"


def build_cfg(quads: List[Quad]) -> List[Block]:
    n = len(quads)
    leaders = {1 if n > 1 else 0}           
    label_at: Dict[str, int] = {}
    for i, q in enumerate(quads):
        if q.op == LABEL:
            leaders.add(i)
            label_at[q.result.name] = i
        if q.op in (GOTO, IF_FALSE) and i + 1 < n:
            leaders.add(i + 1)
    starts = sorted(l for l in leaders if 1 <= l <= n - 2)   

    blocks: List[Block] = []
    for k, s in enumerate(starts):
        b = Block(k, s)
        b.end = (starts[k + 1] - 1) if k + 1 < len(starts) else n - 2
        blocks.append(b)

    block_of = {}
    for b in blocks:
        for i in range(b.start, b.end + 1):
            block_of[i] = b.idx

    for b in blocks:
        last = quads[b.end]
        nxt = b.idx + 1 if b.idx + 1 < len(blocks) else None
        if last.op == GOTO:
            b.succ = [block_of[label_at[last.result.name]]]
        elif last.op == IF_FALSE:
            b.succ = [block_of[label_at[last.result.name]]]
            if nxt is not None:
                b.succ.append(nxt)
        elif last.op == RETURN:
            b.succ = []
        elif nxt is not None:
            b.succ = [nxt]
    return blocks


# ----------------------------------------------------------------------
# Análisis
# ----------------------------------------------------------------------
class LivenessResult:
    def __init__(self, quads, blocks, ud, live_after, iterations):
        self.quads = quads
        self.blocks = blocks
        self.ud = ud
        self.live_after = live_after      # live_after[i] = vivas tras el quad i
        self.iterations = iterations


def analyze(quads: List[Quad]) -> LivenessResult:
    ud = uses_defs(quads)
    blocks = build_cfg(quads)

    # USE[B] (usadas antes de definirse en B) y DEF[B]
    for b in blocks:
        for i in range(b.start, b.end + 1):
            use, dfn = ud[i]
            b.use |= (use - b.dfn)
            b.dfn |= dfn

    # Punto fijo hacia atrás
    iterations = 0
    changed = True
    while changed:
        changed = False
        iterations += 1
        for b in reversed(blocks):
            out: Set[str] = set()
            for s in b.succ:
                out |= blocks[s].live_in
            new_in = b.use | (out - b.dfn)
            if out != b.live_out or new_in != b.live_in:
                b.live_out, b.live_in = out, new_in
                changed = True

    # Vivas tras cada cuádruplo (recorrido hacia atrás dentro del bloque)
    live_after: List[Set[str]] = [set() for _ in quads]
    for b in blocks:
        live = set(b.live_out)
        for i in range(b.end, b.start - 1, -1):
            live_after[i] = set(live)
            use, dfn = ud[i]
            live = (live - dfn) | use
    return LivenessResult(quads, blocks, ud, live_after, iterations)


# ----------------------------------------------------------------------
# Aplicaciones
# ----------------------------------------------------------------------
def temp_names(quads: List[Quad]) -> List[str]:
    seen: List[str] = []
    for q in quads:
        for o in (q.arg1, q.arg2, q.result):
            if o is not None and o.kind == "temp" and o.name not in seen:
                seen.append(o.name)
    return seen


def interference(res: LivenessResult) -> Dict[str, Set[str]]:
    """Dos temporales interfieren si uno está vivo justo después de definirse
    el otro (no pueden compartir 'registro')."""
    temps = set(temp_names(res.quads))
    graph = {t: set() for t in temps}
    for i, (use, dfn) in enumerate(res.ud):
        for d in dfn & temps:
            for l in res.live_after[i] & temps:
                if l != d:
                    graph[d].add(l)
                    graph[l].add(d)
    return graph


def allocate_temps(res: LivenessResult) -> Dict[str, str]:
    """Coloreado greedy del grafo de interferencia: temporal -> r1, r2, ..."""
    graph = interference(res)
    order = sorted(graph, key=lambda t: int(t[1:]))
    color: Dict[str, int] = {}
    for t in order:
        taken = {color[n] for n in graph[t] if n in color}
        c = 1
        while c in taken:
            c += 1
        color[t] = c
    return {t: f"r{c}" for t, c in color.items()}


def dead_stores(res: LivenessResult) -> List[Tuple[int, str, int]]:
    """Asignaciones a variables del usuario cuyo valor nunca se lee después.
    Devuelve (índice_cuádruplo, variable, línea_DSL)."""
    out = []
    for i, q in enumerate(res.quads):
        if q.op == "=" and q.result is not None and q.result.kind == "var":
            if q.result.name not in res.live_after[i]:
                out.append((i, q.result.name, q.line))
    return out


# ----------------------------------------------------------------------
# Reporte
# ----------------------------------------------------------------------
def _fmt(s: Set[str]) -> str:
    return "{" + ", ".join(sorted(s)) + "}" if s else "{}"


def report(quads: List[Quad]) -> str:
    res = analyze(quads)
    L: List[str] = []
    L.append("=== ANÁLISIS DE VARIABLES VIVAS ===")
    L.append(f"Bloques básicos: {len(res.blocks)} · "
             f"iteraciones hasta el punto fijo: {res.iterations}")
    L.append("")
    for b in res.blocks:
        succ = ", ".join(f"B{s}" for s in b.succ) or "(fin)"
        L.append(f"{b.name}  cuádruplos {b.start}-{b.end}  ->  {succ}")
        L.append(f"     USE={_fmt(b.use)}  DEF={_fmt(b.dfn)}")
        L.append(f"     IN ={_fmt(b.live_in)}")
        L.append(f"     OUT={_fmt(b.live_out)}")

    temps = temp_names(quads)
    alloc = allocate_temps(res)
    used = sorted(set(alloc.values()), key=lambda r: int(r[1:]))
    L.append("")
    L.append("=== REUTILIZACIÓN DE TEMPORALES ===")
    L.append(f"Temporales originales: {len(temps)}  ->  necesarios: {len(used)}")
    if temps:
        L.append("Mapa: " + ", ".join(f"{t}->{alloc[t]}" for t in temps))

    ds = dead_stores(res)
    L.append("")
    L.append("=== ASIGNACIONES MUERTAS (el valor nunca se lee) ===")
    if not ds:
        L.append("(ninguna)")
    for i, name, line in ds:
        L.append(f"  cuádruplo {i}: '{name}' (línea {line}) se sobrescribe o no se usa después")
    return "\n".join(L)


def rewrite_with_registers(quads: List[Quad]) -> List[Quad]:
    """Copia de los cuádruplos con los temporales renombrados (t1.. -> r1..)."""
    res = analyze(quads)
    alloc = allocate_temps(res)

    def ren(o):
        if o is not None and o.kind == "temp":
            return Operand("temp", alloc[o.name])
        return o

    return [Quad(q.op, ren(q.arg1), ren(q.arg2), ren(q.result), q.line)
            for q in quads]
