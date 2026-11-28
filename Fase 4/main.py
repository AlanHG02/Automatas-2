"""
main.py
-------
Pipeline completo del compilador del DSL:
  fuente.dsl -> tokens/parser -> tabla de símbolos -> cuádruplos
             -> llvm_optimizer (folding, copyprop, mem2reg, dce)
             -> sketch/programa_opt.ino
             -> (opcional) arduino-cli compile / upload
"""

from __future__ import annotations
import argparse
import json
import shutil
import subprocess
import sys
import os
from pathlib import Path

from antlr4 import InputStream, CommonTokenStream
from ArduinoDSLLexer import ArduinoDSLLexer
from ArduinoDSLParser import ArduinoDSLParser

from semantic_analyzer import SemanticAnalyzer
from quadruples import QuadrupleGenerator

from llvm_ir import generate_llvm
from arduino_gen import generate_arduino
from llvm_optimizer import optimize, report

FQBN = "arduino:avr:uno"
SKETCH_DIR = Path("programa_opt")
SKETCH_NAME = "programa_opt"

def compile_dsl(path: str):
    src = Path(path).read_text(encoding="utf-8")
    lexer = ArduinoDSLLexer(InputStream(src))
    token_stream = CommonTokenStream(lexer)
    parser = ArduinoDSLParser(token_stream)
    tree = parser.program()
    
    analyzer = SemanticAnalyzer()
    analyzer.visit(tree)
    
    if analyzer.errors:
        print(f"❌ Errores semánticos en {path}:")
        for err in analyzer.errors:
            print(f"  - {err}")
        sys.exit(1)
        
    if analyzer.warnings:
        print(f"⚠️ Advertencias:")
        for warn in analyzer.warnings:
            print(f"  - {warn}")

    generator = QuadrupleGenerator(analyzer.symbol_table)
    quads = generator.generate(tree)
    
    return quads, analyzer.symbol_table

def write_sketch(ino_code: str, dirpath: Path = SKETCH_DIR):
    dirpath.mkdir(parents=True, exist_ok=True)
    (dirpath / f"{SKETCH_NAME}.ino").write_text(ino_code, encoding="utf-8")
    (dirpath / "diagram.json").write_text(json.dumps({
        "version": 1, "editor": "wokwi",
        "parts": [{"type": "wokwi-arduino-uno", "id": "uno", "top": 0, "left": 0}],
        "connections": [],
    }, indent=2), encoding="utf-8")

# ----------------------------------------------------------------------
# NUEVA FUNCIÓN: Busca el ejecutable de arduino-cli
# ----------------------------------------------------------------------
def get_arduino_cli():
    cli_path = shutil.which("arduino-cli")
    
    if not cli_path:
        # Rutas donde suele estar el Arduino IDE 2.x
        rutas_posibles = [
            r"C:\Program Files\Arduino IDE\resources\app\lib\backend\resources\arduino-cli.exe",
            r"C:\Program Files (x86)\Arduino IDE\resources\app\lib\backend\resources\arduino-cli.exe",
            os.path.expanduser(r"~\AppData\Local\Programs\Arduino IDE\resources\app\lib\backend\resources\arduino-cli.exe"),
            r"C:\Users\Alan\AppData\Local\Programs\Arduino IDE\resources\app\lib\backend\resources\arduino-cli.exe"
        ]
        
        for ruta in rutas_posibles:
            if os.path.exists(ruta):
                cli_path = ruta
                break
                
    return cli_path

def arduino_cli(*args, check=True):
    cli_path = get_arduino_cli()
            
    if not cli_path:
        print("❌ ! arduino-cli no encontrado. Asegúrate de tenerlo instalado.")
        return 1
        
    print("+ arduino-cli", " ".join(args))
    r = subprocess.run([cli_path, *args], text=True,
                       capture_output=True, check=False)
    
    if r.stdout: print(r.stdout, end="")
    if r.stderr: print(r.stderr, end="", file=sys.stderr)
    if check and r.returncode != 0:
        return r.returncode
    return 0

def verify_llvm_ir(ll_path: str):
    """Verifica la integridad del CFG usando opt -verify."""
    print(f"\n🔍 Verificando integridad del CFG (Subtema 7.2) en {ll_path}...")
    opt_path = shutil.which("opt")
    if not opt_path and os.path.exists(r"C:\msys64\ucrt64\bin\opt.exe"):
        opt_path = r"C:\msys64\ucrt64\bin\opt.exe"
        
    if not opt_path:
        print("⚠️ LLVM 'opt' no encontrado. Salteando verificación automática.")
        return

    cmd = [opt_path, "-passes=verify", "-disable-output", ll_path]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode == 0:
            print("✅ ¡Verificación exitosa! El CFG y las reglas SSA son válidos.")
        else:
            print("❌ ERROR DE VERIFICACIÓN EN EL IR:")
            print(res.stderr)
    except Exception as e:
        print(f"⚠️ Error al ejecutar opt: {e}")

def main(argv=None):
    ap = argparse.ArgumentParser(description="Compilador DSL -> Arduino CLI")
    ap.add_argument("source", help="archivo .dsl")
    ap.add_argument("--report", action="store_true", help="imprime reporte de optimización")
    ap.add_argument("--compile", action="store_true", help="compila con arduino-cli sin subir")
    ap.add_argument("--port", metavar="PORT", help="puerto para flashear (ej. COM3) y abrir monitor serial")
    ap.add_argument("--out", default=".", help="directorio de salida")
    args = ap.parse_args(argv)

    quads, symtab = compile_dsl(args.source)
    if not quads:
        print("⚠️ No se generaron cuádruplos.")
        return 0

    opt = optimize(quads, symtab)
    if args.report:
        print(report(quads, opt))

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    sketch_path = out_dir / SKETCH_DIR

    ir = generate_llvm(opt.quads, symtab,
                       module_name=Path(args.source).stem,
                       mem_vars=opt.mem_vars)
    ll_path = out_dir / f"{Path(args.source).stem}_opt.ll"
    ll_path.write_text(ir, encoding="utf-8")
    verify_llvm_ir(str(ll_path))

    ino = generate_arduino(opt.quads, symtab, args.source,
                           reuse_temps=False, mem_vars=opt.mem_vars)
    write_sketch(ino, sketch_path)
    
    print(f"\n✅ Archivos generados con éxito en {out_dir}")

    if args.compile or args.port:
        print(f"\n🚀 Compilando sketch para Arduino Uno...")
        if arduino_cli("compile", "--fqbn", FQBN, str(sketch_path)) != 0:
            print("❌ Error al compilar con arduino-cli.")
            return 1
            
    if args.port:
        print(f"\n🔌 Subiendo a la placa por el puerto {args.port}...")
        if arduino_cli("upload", "--fqbn", FQBN, "-p", args.port, str(sketch_path)) != 0:
            print("❌ Error al subir a la placa. ¿Está conectada?")
            return 1
            
        print(f"\n📟 Abriendo Monitor Serial en {args.port} (9600 baudios)... (Ctrl+C para salir)")
        try:
            cli_path = get_arduino_cli() # <-- FIX: usamos la ruta encontrada
            if cli_path:
                subprocess.run([cli_path, "monitor", "-p", args.port, "-c", "baudrate=9600"])
        except KeyboardInterrupt:
            print("\nMonitor Serial cerrado.")

    return 0

if __name__ == "__main__":
    sys.exit(main())