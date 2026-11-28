; arduino_stub.ll
; Simulación en LLVM IR del núcleo de Arduino, SOLO para pruebas en el
; equipo anfitrión. Cada función imprime la llamada que recibe, de modo
; que ejecutar el programa con `lli` produce una traza comparable con la
; salida esperada. No duerme en delay() para que las pruebas sean rápidas.
;
; digitalRead() es determinista: alterna 0, 1, 0, 1, ... en cada llamada
; (global @read_count), lo que permite probar condiciones y bucles que
; dependen de una lectura.
;
; Uso:  llvm-link programa.ll runtime/arduino_stub.ll -S -o enlazado.ll
;       lli enlazado.ll

@.fmt.pinMode = private unnamed_addr constant [17 x i8] c"pinMode(%d, %d)\0A\00", align 1
@.fmt.digitalWrite = private unnamed_addr constant [22 x i8] c"digitalWrite(%d, %d)\0A\00", align 1
@.fmt.digitalRead = private unnamed_addr constant [23 x i8] c"digitalRead(%d) -> %d\0A\00", align 1
@.fmt.delay = private unnamed_addr constant [11 x i8] c"delay(%u)\0A\00", align 1

@read_count = internal global i32 0, align 4

declare i32 @printf(ptr, ...)

define void @pinMode(i32 %pin, i32 %mode) {
entry:
  %r = call i32 (ptr, ...) @printf(ptr @.fmt.pinMode, i32 %pin, i32 %mode)
  ret void
}

define void @digitalWrite(i32 %pin, i32 %value) {
entry:
  %r = call i32 (ptr, ...) @printf(ptr @.fmt.digitalWrite, i32 %pin, i32 %value)
  ret void
}

define i32 @digitalRead(i32 %pin) {
entry:
  %n = load i32, ptr @read_count, align 4
  %next = add i32 %n, 1
  store i32 %next, ptr @read_count, align 4
  %value = and i32 %n, 1
  %r = call i32 (ptr, ...) @printf(ptr @.fmt.digitalRead, i32 %pin, i32 %value)
  ret i32 %value
}

define void @delay(i32 %ms) {
entry:
  %r = call i32 (ptr, ...) @printf(ptr @.fmt.delay, i32 %ms)
  ret void
}
