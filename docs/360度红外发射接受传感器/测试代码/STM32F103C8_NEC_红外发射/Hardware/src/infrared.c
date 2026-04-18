#include "infrared.h"
#include "delay.h"

static InfraredStruct irStr;

//GPIO初始化
static void GPIO_Config(void) {
	GPIO_InitTypeDef GPIO_InitStruct;
	GPIO_InitStruct.GPIO_Speed = GPIO_Speed_50MHz;
	GPIO_InitStruct.GPIO_Mode = GPIO_Mode_AF_PP;
	GPIO_InitStruct.GPIO_Pin = IR_PIN;
	GPIO_Init(IR_GPIO, &GPIO_InitStruct);
	IR_LOW();
}

//定时器初始化
static void TIM3_Config(void) {
	TIM_TimeBaseInitTypeDef TIM_TimeBaseInitStruct;
	TIM_OCInitTypeDef TIM_OCInitStructure;
	//时钟配置
	TIM_TimeBaseInitStruct.TIM_CounterMode = TIM_CounterMode_Up;
	TIM_TimeBaseInitStruct.TIM_Period = 1898;
	TIM_TimeBaseInitStruct.TIM_Prescaler = 0;
	TIM_TimeBaseInitStruct.TIM_ClockDivision = TIM_CKD_DIV1;
	TIM_TimeBaseInit(TIM3, &TIM_TimeBaseInitStruct);
	//PWM配置，占空比设置为1/3
	TIM_OCInitStructure.TIM_OCMode = TIM_OCMode_PWM1;
	TIM_OCInitStructure.TIM_OutputState = TIM_OutputState_Enable;
	TIM_OCInitStructure.TIM_Pulse = 474;
	TIM_OCInitStructure.TIM_OCPolarity = TIM_OCPolarity_High;
	TIM_OC2Init(TIM3, &TIM_OCInitStructure);
	TIM_OC2PreloadConfig(TIM3, TIM_OCPreload_Enable);
	TIM_ARRPreloadConfig(TIM3, ENABLE);
	TIM_Cmd(TIM3, ENABLE);
}

//红外初始化
void Infrared_Init(void) {
	GPIO_Config();
	TIM3_Config();
	TIM_SetCompare2(TIM3, 0);
}

//NEC红外发射
int Infrared_Send(uint8_t addr, uint8_t data) {
	LevelStruct *p, levelStr;
	int i, j;
	uint8_t buf[4], temp;
	if (irStr.state != IR_IDLE) {
		return -1;
	}
	irStr.count = 0;
	irStr.dataLen = 2 + 4 * 16;
	irStr.data = (LevelStruct *)malloc(irStr.dataLen * sizeof(LevelStruct));
	if (!irStr.data) {
		return -2;
	}
	irStr.state = IR_BUSY;
	p = irStr.data;
	//引导码
	levelStr.level = LEVEL_LOW;
	levelStr.period = 9000;
	*p++ = levelStr;
	levelStr.level = LEVEL_HIGH;
	levelStr.period = 4500;
	*p++ = levelStr;
	buf[0] = addr;
	buf[1] = 0xff - addr;
	buf[2] = data;
	buf[3] = 0xff - data;
	for (i = 0; i < 4; i++) {
		temp = buf[i];
		for (j = 0; j < 8; j++) {
			if (temp & 0x01) {
				levelStr.level = LEVEL_LOW;
				levelStr.period = 560;
				*p++ = levelStr;
				levelStr.level = LEVEL_HIGH;
				levelStr.period = 1690;
				*p++ = levelStr;
			}
			else {
				levelStr.level = LEVEL_LOW;
				levelStr.period = 560;
				*p++ = levelStr;
				levelStr.level = LEVEL_HIGH;
				levelStr.period = 560;
				*p++ = levelStr;
			}
			temp >>= 1;
		}
	}
	for (i = 0; i < irStr.dataLen; i++) {
		p = &irStr.data[i];
		if (p->level) 
			TIM_SetCompare2(TIM3, 0);
		else 
			TIM_SetCompare2(TIM3, 474);
		delay_us(p->period);
	}
	TIM_SetCompare2(TIM3, 474);
	delay_us(560);
	TIM_SetCompare2(TIM3, 0);
	free(irStr.data);
	irStr.data = NULL;
	irStr.state = IR_IDLE;
	return 0;
}
