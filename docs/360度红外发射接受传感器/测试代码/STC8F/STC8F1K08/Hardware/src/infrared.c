#include "infrared.h"
InfraredStruct irStr;

sbit IR = P3^2;

void INT0_Isr() interrupt 0 using 1 {
	uint16_t cnt;
	switch (irStr.state) {
		case 0:
			irStr.state = 1;
			TL1 = 0;
			TH1 = 0;
			TR1 = 1;
			break;
		case 1:
			cnt = TH1 * 256 + TL1;
			if (cnt >= 12140 && cnt <= 14850) {
				TL1 = 0;
				TH1 = 0;
				irStr.cnt = 0;
				irStr.nec = 0;
				irStr.state = 2;
			}
			else {
				TR1 = 0;
				irStr.state = 0;
			}
			break;
		case 2:
			cnt = TH1 * 256 + TL1;
			if ((cnt < 1008 || cnt > 2475) || (cnt > 1232 && cnt < 2025)) {
				TR1 = 0;
				irStr.state = 0;
			}
			else {
				TL1 = 0;
				TH1 = 0;
				irStr.nec <<= 1;
				if (cnt >= 2025 && cnt <= 2475) {
					irStr.nec |= 1;
				}
				irStr.cnt++;
				if (irStr.cnt >= 32) {
					uint8_t addr, addr_neg, dat, dat_neg;
					TR1 = 0;
					irStr.state = 0;
					addr = (uint8_t)(irStr.nec >> 24);
					addr_neg = (uint8_t)(irStr.nec >> 16);
					dat = (uint8_t)(irStr.nec >> 8);
					dat_neg = (uint8_t)irStr.nec;
					if ((addr + addr_neg == 0xff) && (dat + dat_neg == 0xff)) {
						irStr.cb(addr, dat);
					}
				}
			}
			break;
	}
}

void TM1_Isr() interrupt 3 { 
	TR1 = 0;
	irStr.state = 0;
} 

void Infrared_Init(InfraredCallback cb) {
	irStr.state = 0;
	irStr.cb = cb;
    IT0 = 1;		//下降沿触发			                      
    EX0 = 1;		//开启外部中断
	TMOD |= 0x10;	//定时器1初始化
	TL1 = 0xB0;		//50ms移除
	TH1 = 0x3C;		
	ET1 = 1;		//开启定时中断
}