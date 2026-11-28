; ModuleID = 'sos_optimizar'
source_filename = "sos_optimizar"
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
  %$rep5.addr = alloca i32, align 4
  store i32 0, ptr %$rep1.addr, align 4
  store i32 0, ptr %$rep2.addr, align 4
  store i32 0, ptr %$rep3.addr, align 4
  store i32 0, ptr %$rep4.addr, align 4
  store i32 0, ptr %$rep5.addr, align 4
  ; --- línea 4 del programa DSL ---
  call void @pinMode(i32 13, i32 1)
  ; --- línea 9 del programa DSL ---
  %t1 = mul i32 100, 3
  ; --- línea 10 del programa DSL ---
  %t2 = mul i32 %t1, 3
  ; --- línea 11 del programa DSL ---
  %t3 = mul i32 %t2, 2
  %t4 = sub i32 %t3, 300
  ; --- línea 12 del programa DSL ---
  %t5 = add i32 %t1, %t2
  %t6 = add i32 %t5, %t4
  ; --- línea 31 del programa DSL ---
  store i32 2, ptr %$rep1.addr, align 4
  br label %repeat_cond_1

repeat_cond_1:
  %$rep1.val1 = load i32, ptr %$rep1.addr, align 4
  %t13 = icmp sgt i32 %$rep1.val1, 0
  br i1 %t13, label %cont.1, label %repeat_end_1

cont.1:
  ; --- línea 32 del programa DSL ---
  store i32 3, ptr %$rep2.addr, align 4
  br label %repeat_cond_2

repeat_cond_2:
  %$rep2.val2 = load i32, ptr %$rep2.addr, align 4
  %t14 = icmp sgt i32 %$rep2.val2, 0
  br i1 %t14, label %cont.2, label %repeat_end_2

cont.2:
  ; --- línea 33 del programa DSL ---
  call void @digitalWrite(i32 13, i32 1)
  ; --- línea 34 del programa DSL ---
  call void @delay(i32 %t1)
  ; --- línea 35 del programa DSL ---
  call void @digitalWrite(i32 13, i32 0)
  ; --- línea 36 del programa DSL ---
  call void @delay(i32 %t1)
  ; --- línea 32 del programa DSL ---
  %$rep2.val3 = load i32, ptr %$rep2.addr, align 4
  %t15 = sub i32 %$rep2.val3, 1
  store i32 %t15, ptr %$rep2.addr, align 4
  br label %repeat_cond_2

repeat_end_2:
  ; --- línea 38 del programa DSL ---
  call void @delay(i32 %t4)
  ; --- línea 31 del programa DSL ---
  %$rep1.val4 = load i32, ptr %$rep1.addr, align 4
  %t16 = sub i32 %$rep1.val4, 1
  store i32 %t16, ptr %$rep1.addr, align 4
  br label %repeat_cond_1

repeat_end_1:
  ; --- línea 42 del programa DSL ---
  store i32 3, ptr %$rep3.addr, align 4
  br label %repeat_cond_3

repeat_cond_3:
  %$rep3.val5 = load i32, ptr %$rep3.addr, align 4
  %t17 = icmp sgt i32 %$rep3.val5, 0
  br i1 %t17, label %cont.3, label %repeat_end_3

cont.3:
  ; --- línea 43 del programa DSL ---
  call void @digitalWrite(i32 13, i32 1)
  ; --- línea 44 del programa DSL ---
  call void @delay(i32 %t2)
  ; --- línea 45 del programa DSL ---
  call void @digitalWrite(i32 13, i32 0)
  ; --- línea 46 del programa DSL ---
  call void @delay(i32 %t1)
  ; --- línea 42 del programa DSL ---
  %$rep3.val6 = load i32, ptr %$rep3.addr, align 4
  %t18 = sub i32 %$rep3.val6, 1
  store i32 %t18, ptr %$rep3.addr, align 4
  br label %repeat_cond_3

repeat_end_3:
  ; --- línea 48 del programa DSL ---
  call void @delay(i32 %t4)
  ; --- línea 51 del programa DSL ---
  store i32 2, ptr %$rep4.addr, align 4
  br label %repeat_cond_4

repeat_cond_4:
  %$rep4.val7 = load i32, ptr %$rep4.addr, align 4
  %t19 = icmp sgt i32 %$rep4.val7, 0
  br i1 %t19, label %cont.4, label %repeat_end_4

cont.4:
  ; --- línea 52 del programa DSL ---
  store i32 3, ptr %$rep5.addr, align 4
  br label %repeat_cond_5

repeat_cond_5:
  %$rep5.val8 = load i32, ptr %$rep5.addr, align 4
  %t20 = icmp sgt i32 %$rep5.val8, 0
  br i1 %t20, label %cont.5, label %repeat_end_5

cont.5:
  ; --- línea 53 del programa DSL ---
  call void @digitalWrite(i32 13, i32 1)
  ; --- línea 54 del programa DSL ---
  call void @delay(i32 %t1)
  ; --- línea 55 del programa DSL ---
  call void @digitalWrite(i32 13, i32 0)
  ; --- línea 56 del programa DSL ---
  call void @delay(i32 %t1)
  ; --- línea 52 del programa DSL ---
  %$rep5.val9 = load i32, ptr %$rep5.addr, align 4
  %t21 = sub i32 %$rep5.val9, 1
  store i32 %t21, ptr %$rep5.addr, align 4
  br label %repeat_cond_5

repeat_end_5:
  ; --- línea 58 del programa DSL ---
  call void @delay(i32 %t6)
  ; --- línea 51 del programa DSL ---
  %$rep4.val10 = load i32, ptr %$rep4.addr, align 4
  %t22 = sub i32 %$rep4.val10, 1
  store i32 %t22, ptr %$rep4.addr, align 4
  br label %repeat_cond_4

repeat_end_4:
  ret i32 0
}
