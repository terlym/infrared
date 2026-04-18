#include "hardware.h"

KeyStruct keyStructMatrix[] = {
	{KEY_IDLE_STATE, 0, K1},
	{KEY_IDLE_STATE, 0, K2}
};

char *keyName[] = {"K1", "K2"};

//硬件初始化
void Init_Hardware(void) {
	RCC_Init();
	USART1_Config();
	LED_Init();
	Infrared_Init();
	Key_Init();
}

//主函数
int main() {
	Init_Hardware();
    while (1) {
		Key_Read();
		switch (Key_Scan(&keyStructMatrix[0])) {
			case KEY_IDLE:
				break;
			case KEY_SHORT_CLICK:	//双击开灯
				printf("k11 short press\r\n");
				LED_OnOff(LED1_PIN, true);
				Infrared_Send(0x00, 0x15);
				LED_OnOff(LED1_PIN, false);
				break;
			case KEY_DOUBLE_CLICK:	//双击关灯
				printf("k11 double press\r\n");
				LED_OnOff(LED1_PIN, true);
				Infrared_Send(0x00, 0x07);
				LED_OnOff(LED1_PIN, false);
				break;
			default:
				break;
		}
		delay_ms(10);
    }
}
