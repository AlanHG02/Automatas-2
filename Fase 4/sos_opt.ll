; ModuleID = 'sos'
source_filename = "sos"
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
  %$rep1.addr = alloca i32, align 4
  %$rep2.addr = alloca i32, align 4
  %$rep3.addr = alloca i32, align 4
  %$rep4.addr = alloca i32, align 4
  store i32 0, ptr %$rep1.addr, align 4
  store i32 0, ptr %$rep2.addr, align 4
  store i32 0, ptr %$rep3.addr, align 4
  store i32 0, ptr %$rep4.addr, align 4
  ; --- línea 1 del programa DSL ---
  call void @pinMode(i32 13, i32 1)
  ; --- línea 4 del programa DSL ---
  %t1 = mul i32 200, 3
  ; --- línea 5 del programa DSL ---
  %t2 = mul i32 200, 2
  ; --- línea 6 del programa DSL ---
  %t3 = mul i32 200, 6
  ; --- línea 8 del programa DSL ---
  store i32 2, ptr %$rep1.addr, align 4
  br label %repeat_cond_1

repeat_cond_1:
  %$rep1.val1 = load i32, ptr %$rep1.addr, align 4
  %t4 = icmp sgt i32 %$rep1.val1, 0
  br i1 %t4, label %cont.1, label %repeat_end_1

cont.1:
  ; --- línea 11 del programa DSL ---
  store i32 3, ptr %$rep2.addr, align 4
  br label %repeat_cond_2

repeat_cond_2:
  %$rep2.val2 = load i32, ptr %$rep2.addr, align 4
  %t5 = icmp sgt i32 %$rep2.val2, 0
  br i1 %t5, label %cont.2, label %repeat_end_2

cont.2:
  ; --- línea 12 del programa DSL ---
  call void @digitalWrite(i32 13, i32 1)
  ; --- línea 13 del programa DSL ---
  call void @delay(i32 200)
  ; --- línea 14 del programa DSL ---
  call void @digitalWrite(i32 13, i32 0)
  ; --- línea 15 del programa DSL ---
  call void @delay(i32 200)
  ; --- línea 11 del programa DSL ---
  %$rep2.val3 = load i32, ptr %$rep2.addr, align 4
  %t6 = sub i32 %$rep2.val3, 1
  store i32 %t6, ptr %$rep2.addr, align 4
  br label %repeat_cond_2

repeat_end_2:
  ; --- línea 17 del programa DSL ---
  call void @delay(i32 %t2)
  ; --- línea 20 del programa DSL ---
  store i32 3, ptr %$rep3.addr, align 4
  br label %repeat_cond_3

repeat_cond_3:
  %$rep3.val4 = load i32, ptr %$rep3.addr, align 4
  %t7 = icmp sgt i32 %$rep3.val4, 0
  br i1 %t7, label %cont.3, label %repeat_end_3

cont.3:
  ; --- línea 21 del programa DSL ---
  call void @digitalWrite(i32 13, i32 1)
  ; --- línea 22 del programa DSL ---
  call void @delay(i32 %t1)
  ; --- línea 23 del programa DSL ---
  call void @digitalWrite(i32 13, i32 0)
  ; --- línea 24 del programa DSL ---
  call void @delay(i32 200)
  ; --- línea 20 del programa DSL ---
  %$rep3.val5 = load i32, ptr %$rep3.addr, align 4
  %t8 = sub i32 %$rep3.val5, 1
  store i32 %t8, ptr %$rep3.addr, align 4
  br label %repeat_cond_3

repeat_end_3:
  ; --- línea 26 del programa DSL ---
  call void @delay(i32 %t2)
  ; --- línea 29 del programa DSL ---
  store i32 3, ptr %$rep4.addr, align 4
  br label %repeat_cond_4

repeat_cond_4:
  %$rep4.val6 = load i32, ptr %$rep4.addr, align 4
  %t9 = icmp sgt i32 %$rep4.val6, 0
  br i1 %t9, label %cont.4, label %repeat_end_4

cont.4:
  ; --- línea 30 del programa DSL ---
  call void @digitalWrite(i32 13, i32 1)
  ; --- línea 31 del programa DSL ---
  call void @delay(i32 200)
  ; --- línea 32 del programa DSL ---
  call void @digitalWrite(i32 13, i32 0)
  ; --- línea 33 del programa DSL ---
  call void @delay(i32 200)
  ; --- línea 29 del programa DSL ---
  %$rep4.val7 = load i32, ptr %$rep4.addr, align 4
  %t10 = sub i32 %$rep4.val7, 1
  store i32 %t10, ptr %$rep4.addr, align 4
  br label %repeat_cond_4

repeat_end_4:
  ; --- línea 35 del programa DSL ---
  call void @delay(i32 %t3)
  ; --- línea 8 del programa DSL ---
  %$rep1.val8 = load i32, ptr %$rep1.addr, align 4
  %t11 = sub i32 %$rep1.val8, 1
  store i32 %t11, ptr %$rep1.addr, align 4
  br label %repeat_cond_1

repeat_end_1:
  ret i32 0
}
