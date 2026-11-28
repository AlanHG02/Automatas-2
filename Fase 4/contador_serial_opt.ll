; ModuleID = 'contador_serial'
source_filename = "contador_serial"
; Generado por el compilador del DSL de Arduino (Fase 2).
; Requiere LLVM >= 15 (punteros opacos `ptr`).

; --- Funciones externas del núcleo de Arduino ---
declare void @pinMode(i32, i32)
declare void @digitalWrite(i32, i32)
declare i32 @digitalRead(i32)
declare void @delay(i32)

define i32 @main() {
entry:
  ; variables: memoria en la pila, inicializadas a 0
  %contador.addr = alloca i32, align 4
  store i32 0, ptr %contador.addr, align 4
  ; --- línea 2 del programa DSL ---
  call void @pinMode(i32 13, i32 1)
  ; --- línea 4 del programa DSL ---
  store i32 1, ptr %contador.addr, align 4
  ; --- línea 8 del programa DSL ---
  br label %while_cond_1

while_cond_1:
  %contador.val1 = load i32, ptr %contador.addr, align 4
  %t1 = icmp sle i32 %contador.val1, 99
  br i1 %t1, label %cont.1, label %while_end_1

cont.1:
  ; --- línea 10 del programa DSL ---
  call void @digitalWrite(i32 13, i32 1)
  ; --- línea 11 del programa DSL ---
  call void @delay(i32 200)
  ; --- línea 14 del programa DSL ---
  call void @digitalWrite(i32 13, i32 0)
  ; --- línea 15 del programa DSL ---
  call void @delay(i32 200)
  ; --- línea 18 del programa DSL ---
  %contador.val2 = load i32, ptr %contador.addr, align 4
  %t2 = add i32 %contador.val2, 1
  store i32 %t2, ptr %contador.addr, align 4
  ; --- línea 8 del programa DSL ---
  br label %while_cond_1

while_end_1:
  ret i32 0
}
