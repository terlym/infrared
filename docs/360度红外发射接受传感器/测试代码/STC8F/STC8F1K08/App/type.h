#ifndef __TYPE_H
#define __TYPE_H
#include <string.h>
#include <stdio.h>
#include <intrins.h>
#include "stc8fxx.h"
typedef unsigned char uint8_t;
typedef signed char int8_t;
typedef unsigned short uint16_t;
typedef signed short int16_t;
typedef unsigned long uint32_t;
typedef signed long int32_t;
#ifndef BOOL
	#define BOOL	int
#endif
#ifndef TRUE
	#define TRUE	1
#endif
#ifndef FALSE
	#define FALSE	0
#endif
#ifndef bool
	#define bool	int
#endif
#ifndef true
	#define true	1
#endif
#ifndef false
	#define false	0
#endif
typedef struct {
	char *id;
} App;
#endif
