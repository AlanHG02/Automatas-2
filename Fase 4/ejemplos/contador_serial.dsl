// Prueba 3: Bucle de 1 a 99 (Control de tiempos y variables)
pin 13 as OUTPUT;

var contador = 1;
var limite = 99;
var tiempo = 200;

mientras contador <= limite {
    // Enciende el LED
    set 13 = HIGH;
    delay tiempo;
    
    // Apaga el LED
    set 13 = LOW;
    delay tiempo;
    
    // Incrementa el contador
    contador = contador + 1;
}