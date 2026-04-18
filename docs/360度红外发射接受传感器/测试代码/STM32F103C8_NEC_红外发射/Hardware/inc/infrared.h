#ifndef __INFRARED_H
#define __INFRARED_H
#include "type.h"
#define IR_GPIO		GPIOA
#define IR_PIN		GPIO_Pin_7
#define IR_LOW()	GPIO_WriteBit(IR_GPIO, IR_PIN, Bit_RESET)
#define IR_HIGH()	GPIO_WriteBit(IR_GPIO, IR_PIN, Bit_SET)

typedef enum {
	IR_IDLE = 0,
	IR_BUSY,
} IR_STATE;

typedef enum {
	LEVEL_LOW = 0,
	LEVEL_HIGH,
} LEVEL_STATE;

typedef struct {
	uint8_t level;
	uint16_t period;
} LevelStruct;

typedef struct {
	IR_STATE state;
	LevelStruct *data;
	int dataLen;
	int count;
} InfraredStruct;

void Infrared_Init(void);
int Infrared_Send(uint8_t addr, uint8_t data);
#endif
