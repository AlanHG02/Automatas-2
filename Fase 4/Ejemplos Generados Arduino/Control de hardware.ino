// Generado por el compilador del DSL de Arduino desde ejemplos/control_hardware.dsl
// Ruta: DSL -> cuadruplos -> este sketch.
// Todo el programa corre una vez en setup(); para repetirlo, presione RESET.

#include <Arduino.h>

void setup() {
  long v_estado_entrada = 0;
  long t1 = 0;
  long t2 = 0;

  // --- linea 2 del programa DSL ---
  pinMode(2, INPUT);
  // --- linea 3 del programa DSL ---
  pinMode(9, OUTPUT);
  // --- linea 7 del programa DSL ---
while_cond_1:;
  goto while_end_1;
  // --- linea 9 del programa DSL ---
  t1 = digitalRead(2);
  // --- linea 12 del programa DSL ---
  t2 = t1 == HIGH;
  if (!t2) goto if_else_1;
  // --- linea 13 del programa DSL ---
  digitalWrite(9, HIGH);
  goto if_end_1;
if_else_1:;
  // --- linea 15 del programa DSL ---
  digitalWrite(9, LOW);
if_end_1:;
  // --- linea 18 del programa DSL ---
  delay(100);
  // --- linea 7 del programa DSL ---
  goto while_cond_1;
while_end_1:;
}

void loop() {
  // vacio: el programa ya se ejecuto en setup()
}
