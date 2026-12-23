#ifndef MOCK_ADC_H
#define MOCK_ADC_H
#include <stdint.h>
typedef struct {int Instance;} ADC_HandleTypeDef;
extern ADC_HandleTypeDef hadc1;
int HAL_ADC_Start_DMA(ADC_HandleTypeDef*,uint32_t*,uint32_t);
void HAL_ADC_ConvHalfCpltCallback(ADC_HandleTypeDef*);
void HAL_ADC_ConvCpltCallback(ADC_HandleTypeDef*);
void HAL_ADC_ErrorCallback(ADC_HandleTypeDef*);
#endif
