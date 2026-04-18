#ifndef __INFRARED_H
#define __INFRARED_H
#include "type.h"
#define IR_GPIO		GPIOA
#define IR_PIN		GPIO_Pin_5
#define IR_IN	GPIO_ReadInputDataBit(GPIOA, GPIO_Pin_5)

typedef void (*InfraredCallback)(uint8_t, uint8_t);

#define NEC_HEAD_PERIOD		13500
#define NEC_LOW_PERIOD		1120
#define NEC_HIGH_PERIOD		2810
#define ERROR_RATE	0.3

typedef struct {
	uint8_t state;
	uint8_t cnt;
	uint8_t dat[4];
	uint16_t head_min;
	uint16_t head_max;
	uint16_t low_min;
	uint16_t low_max;
	uint16_t high_min;
	uint16_t high_max;
	uint32_t coding;
	InfraredCallback cb;
} InfraredStruct;

void Infrared_Init(InfraredCallback cb);
#endif
