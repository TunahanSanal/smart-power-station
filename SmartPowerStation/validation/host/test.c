#include "main.h"
#include "adc.h"
#include "app.h"
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <assert.h>
TIM_TypeDef timer2={.ARR=999},timer3={.ARR=9599};
TIM_HandleTypeDef htim2={&timer2},htim3={&timer3};
ADC_HandleTypeDef hadc1={1};
static uint32_t tick;
static int stop,mode,green,red,pa6_low,pa6_output,pwm_started,adc_started;
static volatile uint16_t *dma;
static uint32_t dma_len;
static char response[129];
static unsigned seq,passes;
uint32_t HAL_GetTick(void){return tick;}
int HAL_TIM_Base_Start_IT(TIM_HandleTypeDef *h){assert(h==&htim2&&adc_started&&pwm_started);return 0;}
int HAL_TIM_PWM_Start(TIM_HandleTypeDef *h,uint32_t c){assert(h==&htim3&&c==TIM_CHANNEL_2&&pa6_low&&pa6_output);pwm_started++;return 0;}
int HAL_ADC_Start_DMA(ADC_HandleTypeDef *h,uint32_t *p,uint32_t n){assert(h==&hadc1&&n==32);dma=(volatile uint16_t*)p;dma_len=n;adc_started=1;return 0;}
void Error_Handler(void){abort();}
void HAL_GPIO_Init(int a,GPIO_InitTypeDef*b){(void)a;assert(b->Pin==GPIO_PIN_6);pa6_output=1;}
void HAL_GPIO_WritePin(int a,int b,int c){(void)a;if(b==GPIO_PIN_6){assert(c==0);pa6_low=1;}if(b==LED_GREEN_Pin)green=c;if(b==LED_RED_Pin)red=c;}
void HAL_GPIO_TogglePin(int a,int b){(void)a;(void)b;}
int HAL_GPIO_ReadPin(int a,int b){(void)a;return b==ESTOP_BTN_Pin?!stop:b==MODE_BTN_Pin?!mode:1;}
uint8_t CDC_Transmit_FS(uint8_t*b,uint16_t n){memcpy(response,b,n);response[n]=0;SPS_TxDone();return 0;}
void HAL_GPIO_EXTI_Callback(uint16_t pin);
static void sample(unsigned p,unsigned r,int half){unsigned start=half?dma_len/2:0;for(unsigned i=start;i<start+dma_len/2;i+=2){dma[i]=p;dma[i+1]=r;}if(half)HAL_ADC_ConvCpltCallback(&hadc1);else HAL_ADC_ConvHalfCpltCallback(&hadc1);SPS_Poll();}
static void reqraw(const char *s,const char *expected){response[0]=0;SPS_Rx((const uint8_t*)s,strlen(s));for(int i=0;i<5;i++)SPS_Poll();printf("%s",response);assert(!strcmp(response,expected));passes++;}
static void req(const char *cmd,const char *expected){char s[129],e[129];seq++;snprintf(s,sizeof s,"%u,%s\n",seq,cmd);snprintf(e,sizeof e,"%u,%s\n",seq,expected);reqraw(s,e);}
static void get(unsigned ref,unsigned lim,unsigned duty,const char*state,unsigned faults,unsigned valid){char e[129];snprintf(e,sizeof e,"OK,%u,5000,0,0,0,%u,%u,0,%u,%s,%u,%u",tick,ref,lim,duty,state,faults,valid);req("GET",e);}
static void mode_press(void){mode=1;SPS_Poll();tick+=21;sample(2048,0,0);mode=0;SPS_Poll();tick+=21;sample(2048,0,1);}
static void arm_start(void){req("ARM","OK");req("START","OK");assert(green&&!red);}
int main(void){
 SPS_Init();assert(pwm_started==1&&timer3.CCR1==0&&timer3.CCR2==0);
 req("HELLO","OK,SPS,1");get(0,0,0,"DISARMED",0,0);req("ARM","ERR,SENSOR_INVALID");
 sample(0,0,0);get(0,0,0,"DISARMED",0,1);
 sample(1024,1024,1);get(825,63,0,"DISARMED",0,1);
 sample(2048,2048,0);get(1650,125,0,"DISARMED",0,1);
 sample(3071,3071,1);get(2475,187,0,"DISARMED",0,1);
 sample(4095,4095,0);get(3300,250,0,"DISARMED",0,1);
 /* Deliberately vary individual samples, verifying full eight-pair mean. */
 for(unsigned i=0;i<16;i+=2){dma[i]=i<8?1000:3000;dma[i+1]=i<8?0:4095;}
 HAL_ADC_ConvHalfCpltCallback(&hadc1);SPS_Poll();get(1650,122,0,"DISARMED",0,1);
 sample(2048,0,1);req("SET_REF,500","ERR,BAD_STATE");arm_start();
 req("SET_LOAD,500","OK");assert(timer3.CCR1==0);
 req("GET","OK,0,5000,114,568,0,0,125,500,0,RUNNING,0,1");
 char duplicate[129],duplicate_reply[129];snprintf(duplicate,sizeof duplicate,"%u,GET\n",seq);strcpy(duplicate_reply,response);reqraw(duplicate,duplicate_reply);
 char conflict[129],conflict_reply[129];snprintf(conflict,sizeof conflict,"%u,STOP\n",seq);snprintf(conflict_reply,sizeof conflict_reply,"%u,ERR,SEQ_CONFLICT\n",seq);reqraw(conflict,conflict_reply);
 req("SET_LOAD,0","OK");
 unsigned ds[]={0,250,500,750,1000},rs[]={0,1024,2048,3071,4095},mvs[]={0,825,1650,2475,3300};
 for(unsigned i=0;i<5;i++){char c[40];snprintf(c,sizeof c,"SET_REF,%u",ds[i]);req(c,"OK");assert(timer3.CCR2==ds[i]*9600/1000&&timer3.CCR1==0);tick+=20;sample(2048,rs[i],i%2);get(mvs[i],125,ds[i],"RUNNING",0,1);}
 req("SET_REF,1001","ERR,RANGE");req("STOP","OK");assert(timer3.CCR2==0&&timer3.EGR==TIM_EGR_UG&&!green&&!red);sample(2048,0,1);get(0,125,0,"DISARMED",0,1);
 arm_start();req("SET_REF,1000","OK");stop=1;HAL_GPIO_EXTI_Callback(ESTOP_BTN_Pin);assert(timer3.CCR2==0);SPS_Poll();assert(!green&&red);req("CLEAR","ERR,ESTOP_ACTIVE");stop=0;SPS_Poll();get(0,125,0,"ESTOP",1,1);req("CLEAR","OK");assert(!red);arm_start();req("SET_REF,500","OK");mode_press();assert(timer3.CCR2==0&&!green&&!red);req("ARM","ERR,LOCAL_MODE");req("ARM","ERR,LOCAL_MODE");mode_press();arm_start();req("SET_REF,750","OK");
 SPS_LinkChanged();assert(timer3.CCR2==0);SPS_Poll();req("HELLO","OK,SPS,1");arm_start();req("SET_REF,500","OK");
 tick+=100;SPS_Poll();assert(timer3.CCR2==0&&red&&!green);get(0,125,0,"FAULT",8,0);req("CLEAR","ERR,SENSOR_INVALID");sample(2048,0,0);req("CLEAR","OK");arm_start();req("SET_REF,1000","OK");
 for(unsigned i=0;i<100;i++){tick+=20;sample(2048,0,i%2);}assert(timer3.CCR2==0&&red);get(0,125,0,"FAULT",2,1);req("CLEAR","OK");arm_start();req("SET_REF,500","OK");
 HAL_ADC_ErrorCallback(&hadc1);assert(timer3.CCR2==0);SPS_Poll();get(0,125,0,"FAULT",8,0);sample(2048,0,1);req("CLEAR","ERR,SENSOR_INVALID");assert(timer3.CCR1==0&&pa6_low&&pwm_started==1);
 printf("PASS: %u protocol assertions + hardware mock assertions\n",passes);return 0;
}
