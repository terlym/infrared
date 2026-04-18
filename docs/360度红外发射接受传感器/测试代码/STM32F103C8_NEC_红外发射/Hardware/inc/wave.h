#ifndef __WAVE_H
#define __WAVE_H
#include "type.h"

#define WAVE_GPIO	GPIOA
#define WAVE_PIN	GPIO_Pin_11
#define WAVE_LOW() GPIO_WriteBit(WAVE_GPIO, WAVE_PIN, Bit_RESET)
#define WAVE_HIGH() GPIO_WriteBit(WAVE_GPIO, WAVE_PIN, Bit_SET)



void Wave_Init(void);
int Wave_Start(char *data, int dataLen);
#endif
