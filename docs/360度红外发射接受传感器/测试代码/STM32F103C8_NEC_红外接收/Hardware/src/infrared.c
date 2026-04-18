#include "infrared.h"

InfraredStruct irStr;

static void GPIO_Config(void) {
	GPIO_InitTypeDef GPIO_InitStructure;
	GPIO_InitStructure.GPIO_Pin = IR_PIN;
	GPIO_InitStructure.GPIO_Speed = GPIO_Speed_50MHz;
	GPIO_InitStructure.GPIO_Mode = GPIO_Mode_IN_FLOATING;
	GPIO_Init(IR_GPIO, &GPIO_InitStructure);
}

static void EXTI_Config(void) {
	EXTI_InitTypeDef EXTI_InitStructure;
	GPIO_EXTILineConfig(GPIO_PortSourceGPIOA, GPIO_PinSource5);
	EXTI_InitStructure.EXTI_Line = EXTI_Line5;
	EXTI_InitStructure.EXTI_Mode = EXTI_Mode_Interrupt;
	EXTI_InitStructure.EXTI_Trigger = EXTI_Trigger_Falling;
	EXTI_InitStructure.EXTI_LineCmd = ENABLE;
	EXTI_Init(&EXTI_InitStructure);
}

static void EXTI_NVIC_Config(void) {
	NVIC_InitTypeDef NVIC_InitStructure;
	NVIC_InitStructure.NVIC_IRQChannel = EXTI9_5_IRQn;
	NVIC_InitStructure.NVIC_IRQChannelPreemptionPriority = 0;
	NVIC_InitStructure.NVIC_IRQChannelSubPriority = 0;
	NVIC_InitStructure.NVIC_IRQChannelCmd = ENABLE;
	NVIC_Init(&NVIC_InitStructure);
}

void TIM3_Config(void) {
	TIM_TimeBaseInitTypeDef TIM_TimBaseStructure;
	TIM_TimBaseStructure.TIM_Period = 19999;
	TIM_TimBaseStructure.TIM_Prescaler = 71;
	TIM_TimBaseStructure.TIM_ClockDivision = TIM_CKD_DIV1;
	TIM_TimBaseStructure.TIM_CounterMode = TIM_CounterMode_Up;
	TIM_TimeBaseInit(TIM3, &TIM_TimBaseStructure);
	TIM_ClearITPendingBit(TIM3, TIM_IT_Update);
	TIM_ITConfig(TIM3, TIM_IT_Update, ENABLE);
	TIM_Cmd(TIM3, DISABLE);
}

void TIM3_NVIC_Config(void) {
	NVIC_InitTypeDef NVIC_InitStructure;
	NVIC_InitStructure.NVIC_IRQChannel = TIM3_IRQn;
	NVIC_InitStructure.NVIC_IRQChannelPreemptionPriority = 0; 
	NVIC_InitStructure.NVIC_IRQChannelSubPriority = 0;
	NVIC_InitStructure.NVIC_IRQChannelCmd = ENABLE;
	NVIC_Init(&NVIC_InitStructure); 
}

void Infrared_Init(InfraredCallback cb) {
	irStr.state = 0;
	irStr.cb = cb;
	irStr.head_min = (1 - ERROR_RATE) * NEC_HEAD_PERIOD;
	irStr.head_max = (1 + ERROR_RATE) * NEC_HEAD_PERIOD;
	irStr.low_min = (1 - ERROR_RATE) * NEC_LOW_PERIOD;
	irStr.low_max = (1 + ERROR_RATE) * NEC_LOW_PERIOD;
	irStr.high_min = (1 - ERROR_RATE) * NEC_HIGH_PERIOD;
	irStr.high_max = (1 + ERROR_RATE) * NEC_HIGH_PERIOD;
	GPIO_Config();
	EXTI_Config();
	EXTI_NVIC_Config();
	TIM3_Config();
	TIM3_NVIC_Config();
}

static uint8_t Reverse(uint8_t c) {
	c = (c & 0xaa) >> 1 | (c & 0x55) << 1;
	c = (c & 0xcc) >> 2 | (c & 0x33) << 2;
	c = (c & 0xf0) >> 4 | (c & 0x0f) << 4;
	return c;
}

void EXTI9_5_IRQHandler(void) {
	uint16_t cnt;
	if (EXTI_GetITStatus(EXTI_Line5) != RESET) {
		EXTI_ClearITPendingBit(EXTI_Line5);
		switch (irStr.state) {
			case 0:
				irStr.state++;
				TIM3->CNT = 0;
				TIM_Cmd(TIM3, ENABLE);
				break;
			case 1:
				cnt = TIM_GetCounter(TIM3);
				TIM_SetCounter(TIM3, 0);
				if (cnt <= irStr.head_max && cnt >= irStr.head_min) {
					irStr.state++;
					irStr.cnt = 0;
					irStr.coding = 0;
				}
				else {
					irStr.state = 0;
					TIM_Cmd(TIM3, DISABLE);
				}
				break;
			case 2:
				cnt = TIM_GetCounter(TIM3);
				TIM3->CNT = 0;
				if ((cnt < irStr.low_min) || (cnt > irStr.high_max) || ((cnt > irStr.low_max) && (cnt < irStr.high_min))) {
					irStr.state = 0;
					TIM_Cmd(TIM3, DISABLE);
				}
				else {
					irStr.coding <<= 1;
					if ((cnt <= irStr.high_max) && (cnt >= irStr.high_min)) {
						irStr.coding |= 0x01;
					}
					irStr.cnt++;
					if (irStr.cnt >= 32) {
						irStr.state = 0;
						TIM_Cmd(TIM3, DISABLE);
						irStr.dat[0] = Reverse((uint8_t)(irStr.coding >> 24));
						irStr.dat[1] = Reverse((uint8_t)(irStr.coding >> 16));
						irStr.dat[2] = Reverse((uint8_t)(irStr.coding >> 8));
						irStr.dat[3] = Reverse((uint8_t)irStr.coding);
						if ((irStr.dat[0] + irStr.dat[1] == 0xff) && (irStr.dat[2] + irStr.dat[3] == 0xff)) {
							irStr.cb(irStr.dat[0], irStr.dat[2]);
						}
					}
				}
				break;
		}
	}
}

void TIM3_IRQHandler(void) {
	if (TIM_GetITStatus(TIM3, TIM_IT_Update) != RESET) {
		TIM_ClearITPendingBit(TIM3, TIM_IT_Update);
		TIM_Cmd(TIM3, DISABLE);
		irStr.state = 0;
	}
}
