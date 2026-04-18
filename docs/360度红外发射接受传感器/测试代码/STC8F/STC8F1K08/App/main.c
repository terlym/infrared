#include "type.h"
#include "hardware.h"

//红外接受回调函数
void Infrared_Callback(uint8_t addr, uint8_t dat) {
	printf("addr = %02bx, dat = %02bx\r\n", addr, dat);
	switch (dat) {
		case 0x00:
			LED_OnOff(true);
			break;
		case 0x01:
			LED_OnOff(false);
			break;
	}
}

//硬件初始化
void InitHardware(void) {
	Uart_Init();
	Infrared_Init(Infrared_Callback);
	EA = 1;
}

//主函数
void main() {
	InitHardware();
	printf("Software start\r\n");
	while (1) {

	}
}
