; ModuleID = 'control_hardware'
source_filename = "control_hardware"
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
  %estado_entrada.addr = alloca i32, align 4
  store i32 0, ptr %estado_entrada.addr, align 4
  ; --- línea 2 del programa DSL ---
  call void @pinMode(i32 2, i32 0)
  ; --- línea 3 del programa DSL ---
  call void @pinMode(i32 9, i32 1)
  ; --- línea 7 del programa DSL ---
  br label %while_cond_1

while_cond_1:
  br label %while_end_1
  ; --- línea 9 del programa DSL ---

unreachable.1:
  %t1 = call i32 @digitalRead(i32 2)
  ; --- línea 12 del programa DSL ---
  %t2 = icmp eq i32 %t1, 1
  br i1 %t2, label %cont.2, label %if_else_1

cont.2:
  ; --- línea 13 del programa DSL ---
  call void @digitalWrite(i32 9, i32 1)
  br label %if_end_1

if_else_1:
  ; --- línea 15 del programa DSL ---
  call void @digitalWrite(i32 9, i32 0)
  br label %if_end_1

if_end_1:
  ; --- línea 18 del programa DSL ---
  call void @delay(i32 100)
  ; --- línea 7 del programa DSL ---
  br label %while_cond_1

while_end_1:
  ret i32 0
}
