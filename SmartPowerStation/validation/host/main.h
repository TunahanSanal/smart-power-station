#ifndef HOST_MAIN_H
#define HOST_MAIN_H
#include <stdint.h>
typedef int GPIO_PinState;
#define GPIO_PIN_SET 1
#define GPIO_PIN_RESET 0
#define ESTOP_BTN_Pin 1
#define MODE_BTN_Pin 2
#define BOARD_LED_Pin 4
#define LED_GREEN_Pin 8
#define LED_RED_Pin 16
#define GPIO_PIN_6 64
#define GPIO_PIN_7 128
typedef struct {uint32_t BSRR,MODER;} MockGPIO;
extern MockGPIO mock_gpioa;
#define GPIOA (&mock_gpioa)
#define __HAL_RCC_GPIOA_CLK_ENABLE() ((void)0)
#define ESTOP_BTN_GPIO_Port 0
#define MODE_BTN_GPIO_Port 0
#define BOARD_LED_GPIO_Port 0
#define LED_GREEN_GPIO_Port 0
#define LED_RED_GPIO_Port 0
#define GPIO_MODE_OUTPUT_PP 0
#define GPIO_NOPULL 0
#define GPIO_SPEED_FREQ_LOW 0
#define HAL_OK 0
#define TIM_CHANNEL_1 1
#define TIM_CHANNEL_2 2
#define TIM_EGR_UG 1U
#define __DMB() ((void)0)
#define __disable_irq() ((void)0)
#define __get_PRIMASK() 0U
#define __set_PRIMASK(x) ((void)(x))
typedef struct {int Pin, Mode, Pull, Speed;} GPIO_InitTypeDef;
typedef struct {uint32_t ARR, CCR1, CCR2, EGR;} TIM_TypeDef;
typedef struct {TIM_TypeDef *Instance;} TIM_HandleTypeDef;
extern TIM_TypeDef timer2, timer3;
#define TIM2 (&timer2)
#define __HAL_TIM_SET_COMPARE(h,c,v) do { if((c)==TIM_CHANNEL_1)(h)->Instance->CCR1=(v);else (h)->Instance->CCR2=(v); }while(0)
#define __HAL_TIM_GET_AUTORELOAD(h) ((h)->Instance->ARR)
uint32_t HAL_GetTick(void);
int HAL_TIM_Base_Start_IT(TIM_HandleTypeDef*);
int HAL_TIM_PWM_Start(TIM_HandleTypeDef*,uint32_t);
void Error_Handler(void);
void HAL_GPIO_Init(void*,GPIO_InitTypeDef*);
void HAL_GPIO_WritePin(void*,int,int);
void HAL_GPIO_TogglePin(void*,int);
int HAL_GPIO_ReadPin(void*,int);
extern TIM_HandleTypeDef htim2,htim3;
#endif
