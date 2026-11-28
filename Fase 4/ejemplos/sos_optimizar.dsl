// ==========================================
// PROGRAMA DE PRUEBA: "SOS" CON CÓDIGO BASURA

pin 13 as OUTPUT;

// 2. Variables 
var base = 100;
var multiplicador = 3;
var punto = base * multiplicador;           // Constant Folding: 100 * 3 = 300
var raya = punto * 3;                       // Constant Folding: 300 * 3 = 900
var extra_letra = (raya * 2) - 300;         // Constant Folding: 1800 - 300 = 1500
var extra_palabra = punto + raya + extra_letra; // 300 + 900 + 1500 = 2700

// Variables de propagación 
var copia1 = punto;
var copia2 = copia1;
var delay_punto = copia2;                   

// Variables de Código Muerto (DCE) 
var basura_matematica = 50 * 50 * 50 * 50;
var texto_inutil = 1234 + 5678;
var variable_fantasma = raya - punto + 10;

// Variable estática para Mem2Reg (SSA)
var luces_prendidas = HIGH; 


// 3. Lógica del programa SOS

// --- LETRA S ---
repeat 2 times {
    repeat 3 times {
        set 13 = HIGH;
        delay delay_punto;                  // Usa la variable propagada
        set 13 = LOW;
        delay delay_punto;
    }
    delay extra_letra;
}

// --- LETRA O ---
repeat 3 times {
    set 13 = luces_prendidas;               // Usa variable SSA
    delay raya;
    set 13 = LOW;
    delay delay_punto;
}
delay extra_letra;

// --- LETRA S ---
repeat 2 times {
    repeat 3 times {
        set 13 = HIGH;
        delay delay_punto;
        set 13 = LOW;
        delay delay_punto;
    }
    delay extra_palabra;
}