#include "main.h"
#include "app.h"
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <assert.h>
TIM_HandleTypeDef htim2={2},htim3={3};
static uint32_t tick;
static int stop=0,mode=0;
static char response[129];
uint32_t HAL_GetTick(void){return tick;}
int HAL_TIM_Base_Start_IT(TIM_HandleTypeDef *h){return 0;}
void Error_Handler(void){abort();}
void HAL_GPIO_Init(int a,GPIO_InitTypeDef*b){}
void HAL_GPIO_WritePin(int a,int b,int c){}
void HAL_GPIO_TogglePin(int a,int b){}
int HAL_GPIO_ReadPin(int a,int b){return b==1?!stop:b==2?!mode:1;}
uint8_t CDC_Transmit_FS(uint8_t*b,uint16_t n){memcpy(response,b,n);response[n]=0;SPS_TxDone();return 0;}
static void req(const char*s,const char*expected){response[0]=0;SPS_Rx((const uint8_t*)s,strlen(s));for(int i=0;i<5;i++)SPS_Poll();printf("%s",response);assert(!strcmp(response,expected));}
int main(void){SPS_Init();req("1,HELLO\n","1,OK,SPS,1\n");req("2,GET\n","2,OK,0,5000,0,0,0,0,250,0,0,DISARMED,0,1\n");req("3,SET_LOAD,500\n","3,ERR,BAD_STATE\n");req("4,ARM\n","4,OK\n");req("5,START\n","5,OK\n");req("6,SET_LOAD,500\n","6,OK\n");req("7,SET_REF,1000\n","7,OK\n");tick=1000;req("8,GET\n","8,OK,1000,5000,114,568,568,3300,250,500,1000,RUNNING,0,1\n");req("8,GET\n","8,OK,1000,5000,114,568,568,3300,250,500,1000,RUNNING,0,1\n");req("8,STOP\n","8,ERR,SEQ_CONFLICT\n");req("9,SET_LOAD,1001\n","9,ERR,RANGE\n");tick=3000;req("10,GET\n","10,OK,3000,5000,0,0,1705,3300,250,0,0,FAULT,2,1\n");req("11,CLEAR\n","11,OK\n");req("12,RESET_E\n","12,OK\n");stop=1;req("13,ARM\n","13,ERR,ESTOP_ACTIVE\n");req("14,CLEAR\n","14,ERR,ESTOP_ACTIVE\n");stop=0;req("15,CLEAR\r\n","15,OK\n");req("16,NOPE\n","16,ERR,UNKNOWN_CMD\n");req("17,ARM\n","17,OK\n");SPS_LinkChanged();SPS_Poll();req("1,HELLO\n","1,OK,SPS,1\n");puts("PASS");}
