// Prueba de Hardware: Control con entrada analógica (leída como digital)
pin 2 as INPUT;      // El potenciómetro
pin 9 as OUTPUT;     // El LED

var estado_entrada = 0;

while 1 {
    // Leemos el pin 2. Si el potenciómetro pasa de la mitad, será HIGH.
    read 2 into estado_entrada;
    
    // Si la lectura es HIGH (potenciómetro girado a la derecha)
    si estado_entrada == HIGH {
        set 9 = HIGH;
    } sino {
        set 9 = LOW;
    }
    
    delay 100; 
}