#include "led.h"
sbit LED = P5^5;

void LED_OnOff(bool status) {
	LED = status ? 1 : 0;
}
