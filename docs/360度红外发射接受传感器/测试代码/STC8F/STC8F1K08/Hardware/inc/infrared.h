#ifndef __INFRARED_H
#define __INFRARED_H
#include "type.h"
typedef void (*InfraredCallback)(uint8_t, uint8_t);
typedef struct {
	uint8_t state;
	uint8_t cnt;
	uint32_t nec;
	InfraredCallback cb;
} InfraredStruct;

void Infrared_Init(InfraredCallback cb);
#endif
