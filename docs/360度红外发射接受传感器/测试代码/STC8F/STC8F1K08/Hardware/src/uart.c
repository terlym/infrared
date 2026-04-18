#include "uart.h"

#define FOSC            12000000UL
#define BRT             (65536 - FOSC / 115200 / 4)

void UartIsr() interrupt 4 using 1 {
    if (TI) {
        TI = 0;
    }
    if (RI) {
        RI = 0;
    }
}

void Uart_Init(void) {
	SCON = 0x50;
    T2L = BRT;
    T2H = BRT >> 8;
    AUXR |= 0x15;
	
}

char putchar(char c) {             
    SBUF = c;        
    while(TI == 0);        
    TI = 0;            
    return 0;
}
