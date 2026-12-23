#ifndef MOCK_I2C_H
#define MOCK_I2C_H
#include <stdint.h>
typedef struct {int state;} I2C_HandleTypeDef;
extern I2C_HandleTypeDef hi2c1;
typedef int HAL_StatusTypeDef;
#define HAL_I2C_STATE_READY 0
#define I2C_FLAG_BUSY 1
#define I2C_MEMADD_SIZE_8BIT 1
#define I2C1_EV_IRQn 1
#define I2C1_ER_IRQn 2
#define __HAL_RCC_I2C1_FORCE_RESET() ((void)0)
#define __HAL_RCC_I2C1_RELEASE_RESET() ((void)0)
#define HAL_NVIC_ClearPendingIRQ(x) ((void)(x))
extern int stuck_bus;
#define __HAL_I2C_GET_FLAG(h,f) (stuck_bus)
int HAL_I2C_GetState(I2C_HandleTypeDef *);
int HAL_I2C_Init(I2C_HandleTypeDef *);
int HAL_I2C_DeInit(I2C_HandleTypeDef *);
int HAL_I2C_Mem_Write_IT(I2C_HandleTypeDef*,uint16_t,uint16_t,uint16_t,uint8_t*,uint16_t);
int HAL_I2C_Mem_Read_IT(I2C_HandleTypeDef*,uint16_t,uint16_t,uint16_t,uint8_t*,uint16_t);
int HAL_I2C_Master_Transmit_IT(I2C_HandleTypeDef*,uint16_t,uint8_t*,uint16_t);
void HAL_I2C_MemTxCpltCallback(I2C_HandleTypeDef*);
void HAL_I2C_MemRxCpltCallback(I2C_HandleTypeDef*);
void HAL_I2C_MasterTxCpltCallback(I2C_HandleTypeDef*);
void HAL_I2C_ErrorCallback(I2C_HandleTypeDef*);
#endif
