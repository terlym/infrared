#include "hardware.h"

//00ffa857 on 00ffe01f off
//addr 00 data 15 on addr 00 data 07 off
void Infrared_Callback(uint8_t addr, uint8_t data) {
	printf("addr=%02x data=%02x\r\n", addr, data);
	if (data == 0x15) {
		LED_OnOff(LED1_PIN, true);
	}
	else if (data == 0x07) {
		LED_OnOff(LED1_PIN, false);
	}
}

//硬件初始化
void InitHardware(void) {
	RCC_Init();
	LED_Init();
	USART1_Config();
	Infrared_Init(Infrared_Callback);	//注册红外接收回调函数
}

//主函数
int main() {
	InitHardware();
    while (1) {
		delay_ms(1000);
    }
}
