#include "wave.h"
#include "delay.h"
WaveStruct waveStr;

void Wave_Init(void) {
	GPIO_InitTypeDef GPIO_InitStruct;
	GPIO_InitStruct.GPIO_Speed = GPIO_Speed_50MHz;
	GPIO_InitStruct.GPIO_Mode = GPIO_Mode_Out_PP;
	GPIO_InitStruct.GPIO_Pin = WAVE_PIN;
	GPIO_Init(WAVE_GPIO, &GPIO_InitStruct);
	WAVE_HIGH();
	waveStr.state = WAVE_IDLE;
	waveStr.data = NULL;
	waveStr.dataLen = 0;
}

int Wave_Start(char *data, int dataLen) {
	uint16_t i, j;
	char temp;
	LevelStruct *p, levelStr;
	if (waveStr.state != WAVE_IDLE) {
		return -1;
	}
	waveStr.count = 0;
	waveStr.dataLen = 1 + 16 * dataLen;
	waveStr.data = (LevelStruct *)malloc(waveStr.dataLen * sizeof(LevelStruct));
	if (!waveStr.data) {
		return -2;
	}
	waveStr.state = WAVE_BUSY;
	p = waveStr.data;
	levelStr.level = LEVEL_LOW;
	levelStr.period = 5000;
	*p++ = levelStr;
	for (i = 0; i < dataLen; i++) {
		temp = data[i];
		for (j = 0; j < 8; j++) {
			if (temp & 0x01) {
				levelStr.level = LEVEL_HIGH;
				levelStr.period = 600;
				*p++ = levelStr;
				levelStr.level = LEVEL_LOW;
				levelStr.period = 200;
				*p++ = levelStr;
			}
			else {
				levelStr.level = LEVEL_HIGH;
				levelStr.period = 200;
				*p++ = levelStr;
				levelStr.level = LEVEL_LOW;
				levelStr.period = 600;
				*p++ = levelStr;
			}
			temp >>= 1;
		}
	}
	for (i = 0; i <waveStr.dataLen; i++) {
		p = &waveStr.data[i];
		if (p->level) WAVE_HIGH();
		else WAVE_LOW();
		delay_us(p->period);
	}
	WAVE_HIGH();
	free(waveStr.data);
	waveStr.data = NULL;
	waveStr.state = WAVE_IDLE;
	return 0;
}
