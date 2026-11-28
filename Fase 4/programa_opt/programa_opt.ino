// Generado por el compilador del DSL de Arduino desde ejemplos/contador_serial.dsl
// Ruta: DSL -> cuadruplos -> este sketch.
// Todo el programa corre una vez en setup(); para repetirlo, presione RESET.

#include <Arduino.h>

void setup() {
  long v_contador = 0;
  long t1 = 0;
  long t2 = 0;

  // --- linea 2 del programa DSL ---
  pinMode(13, OUTPUT);
  // --- linea 4 del programa DSL ---
  v_contador = 1;
  // --- linea 8 del programa DSL ---
while_cond_1:;
  t1 = v_contador <= 99;
  if (!t1) goto while_end_1;
  // --- linea 10 del programa DSL ---
  digitalWrite(13, HIGH);
  // --- linea 11 del programa DSL ---
  delay(200);
  // --- linea 14 del programa DSL ---
  digitalWrite(13, LOW);
  // --- linea 15 del programa DSL ---
  delay(200);
  // --- linea 18 del programa DSL ---
  t2 = (long)v_contador + 1;
  v_contador = t2;
  // --- linea 8 del programa DSL ---
  goto while_cond_1;
while_end_1:;
}

void loop() {
  // vacio: el programa ya se ejecuto en setup()
}
