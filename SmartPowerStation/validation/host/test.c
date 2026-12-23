#include "main.h"
#include "adc.h"
#include "i2c.h"
#include "app.h"
#include "sps_devices.h"
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <assert.h>
TIM_TypeDef timer2={.ARR=999},timer3={.ARR=9599};
TIM_HandleTypeDef htim2={&timer2},htim3={&timer3};
ADC_HandleTypeDef hadc1={1};I2C_HandleTypeDef hi2c1={0};MockGPIO mock_gpioa;
static uint32_t tick;
static int stop,mode,green,red,pwm_started,adc_started,adc_on=1,ina_on=1,oled_on=1,stall,never_ready,bad_cfg,ovf;
int stuck_bus;
static unsigned resets,oled_chunks,oled_init,oled_frames,ina_triggers,checks,seq;
static unsigned oled_address=0x78;static unsigned long long last_energy;static unsigned last_ref;
static uint16_t pot=4095,ref,shunt,bus_mv=5000,config;
static unsigned tx_kind,tx_reg,tx_addr,tx_len;static uint8_t *tx_buf;
static uint32_t tx_due,conv_at;
static volatile uint16_t *dma;static uint32_t dma_len;
static char response[129];
#define CHECK(x) do{if(!(x)){fprintf(stderr,"FAIL line %d tick %u: %s\n",__LINE__,tick,#x);abort();}checks++;}while(0)
uint32_t HAL_GetTick(void){return tick;}
int HAL_TIM_Base_Start_IT(TIM_HandleTypeDef *h){CHECK(h==&htim2&&adc_started&&pwm_started==2);return 0;}
int HAL_TIM_PWM_Start(TIM_HandleTypeDef *h,uint32_t c){CHECK(h==&htim3&&(c==1||c==2)&&!timer3.CCR1&&!timer3.CCR2);pwm_started++;return 0;}
int HAL_ADC_Start_DMA(ADC_HandleTypeDef *h,uint32_t *p,uint32_t n){CHECK(h==&hadc1&&n==32);dma=(volatile uint16_t*)p;dma_len=n;adc_started=1;return 0;}
void Error_Handler(void){abort();}
void HAL_GPIO_Init(void*a,GPIO_InitTypeDef*b){(void)a;(void)b;}
void HAL_GPIO_WritePin(void*a,int b,int c){(void)a;if(b==LED_GREEN_Pin)green=c;if(b==LED_RED_Pin)red=c;}
void HAL_GPIO_TogglePin(void*a,int b){(void)a;(void)b;}
int HAL_GPIO_ReadPin(void*a,int b){(void)a;return b==ESTOP_BTN_Pin?!stop:b==MODE_BTN_Pin?!mode:1;}
uint8_t CDC_Transmit_FS(uint8_t*b,uint16_t n){assert(n<129);memcpy(response,b,n);response[n]=0;SPS_TxDone();return 0;}
void HAL_GPIO_EXTI_Callback(uint16_t pin);void HAL_TIM_PeriodElapsedCallback(TIM_HandleTypeDef *h);
int HAL_I2C_GetState(I2C_HandleTypeDef*h){return h->state;}
int HAL_I2C_Init(I2C_HandleTypeDef*h){h->state=0;return 0;}
int HAL_I2C_DeInit(I2C_HandleTypeDef*h){h->state=0;tx_kind=0;resets++;return 0;}
static int io(I2C_HandleTypeDef*h,unsigned kind,unsigned addr,unsigned reg,uint8_t*p,unsigned n){assert(h==&hi2c1&&!tx_kind&&!h->state&&!stuck_bus);tx_kind=kind;tx_addr=addr;tx_reg=reg;tx_buf=p;tx_len=n;tx_due=tick+1;h->state=1;return 0;}
int HAL_I2C_Mem_Write_IT(I2C_HandleTypeDef*h,uint16_t a,uint16_t r,uint16_t m,uint8_t*p,uint16_t n){assert(m==1&&n==2);return io(h,1,a,r,p,n);}
int HAL_I2C_Mem_Read_IT(I2C_HandleTypeDef*h,uint16_t a,uint16_t r,uint16_t m,uint8_t*p,uint16_t n){assert(m==1&&n==2);return io(h,2,a,r,p,n);}
int HAL_I2C_Master_Transmit_IT(I2C_HandleTypeDef*h,uint16_t a,uint8_t*p,uint16_t n){return io(h,3,a,0,p,n);}
static void complete_io(void){
 if(!tx_kind||stall||tick<tx_due)return;
 unsigned k=tx_kind;tx_kind=0;hi2c1.state=0;
 if((k<3&&!ina_on)||(k==3&&(!oled_on||tx_addr!=oled_address))){HAL_I2C_ErrorCallback(&hi2c1);return;}
 if(k==1){assert(tx_addr==0x80);unsigned w=(tx_buf[0]<<8)|tx_buf[1];if(tx_reg==5)assert(w==4096);else{assert(tx_reg==0&&w==0x0EEB);config=w;conv_at=tick;ina_triggers++;}HAL_I2C_MemTxCpltCallback(&hi2c1);}
 else if(k==2){assert(tx_addr==0x80);uint16_t w=tx_reg==0?(bad_cfg?0x399F:config):tx_reg==1?shunt:(uint16_t)((bus_mv/4U)<<3)|((!never_ready&&tick-conv_at>=35)?2:0)|(ovf?1:0);tx_buf[0]=w>>8;tx_buf[1]=w;HAL_I2C_MemRxCpltCallback(&hi2c1);}
 else {assert(tx_len<=33&&tx_len>=2);if(tx_buf[0]==0x40){assert(tx_len==33);oled_chunks++;}else{assert(tx_buf[0]==0);if(tx_buf[1]==0xAE)oled_init++;if(tx_buf[1]==0x21)oled_frames++;}HAL_I2C_MasterTxCpltCallback(&hi2c1);}
}
static void adc_sample(void){unsigned start=(tick/8%2)?dma_len/2:0;for(unsigned i=start;i<start+dma_len/2;i+=2){dma[i]=pot;dma[i+1]=ref;}if(start)HAL_ADC_ConvCpltCallback(&hadc1);else HAL_ADC_ConvHalfCpltCallback(&hadc1);}
static void step(unsigned n){for(unsigned j=0;j<n;j++){tick++;if(adc_on&&tick%8==0)adc_sample();HAL_TIM_PeriodElapsedCallback(&htim2);complete_io();SPS_Poll();SPS_Poll();}}
static void raw(const char*s,const char*expected){response[0]=0;SPS_Rx((const uint8_t*)s,strlen(s));for(int i=0;i<5;i++)SPS_Poll();printf("%s",response);CHECK(!strcmp(response,expected));}
static void req(const char *cmd,const char *expected){char s[129],e[129];seq++;snprintf(s,sizeof s,"%u,%s\n",seq,cmd);snprintf(e,sizeof e,"%u,%s\n",seq,expected);raw(s,e);}
static void get(unsigned expect_bus,int expect_ma,int expect_mw,unsigned expect_lim,const char*expect_state,unsigned expect_fault,unsigned expect_valid){char s[40];seq++;snprintf(s,sizeof s,"%u,GET\n",seq);response[0]=0;SPS_Rx((const uint8_t*)s,strlen(s));for(int i=0;i<5;i++)SPS_Poll();printf("%s",response);unsigned rs,tm,bus,rv,lim,l,r,f,v;int ma,mw;unsigned long long energy;char state[20];CHECK(sscanf(response,"%u,OK,%u,%u,%d,%d,%llu,%u,%u,%u,%u,%19[^,],%u,%u",&rs,&tm,&bus,&ma,&mw,&energy,&rv,&lim,&l,&r,state,&f,&v)==13);last_energy=energy;last_ref=rv;CHECK(rs==seq&&bus==expect_bus&&ma==expect_ma&&mw==expect_mw&&lim==expect_lim&&!strcmp(state,expect_state)&&f==expect_fault&&v==expect_valid);}
static void arm(void){req("ARM","OK");req("START","OK");CHECK(green&&!red);}
static void zero(void){CHECK(!timer3.CCR1&&!timer3.CCR2);}
static void both(void){req("SET_LOAD,500","OK");req("SET_REF,750","OK");CHECK(timer3.CCR1==4800&&timer3.CCR2==7200);}
static void clear(void){req("CLEAR","OK");CHECK(!red&&!green);zero();}
static void press(void){mode=1;step(25);mode=0;step(25);}
int main(int argc,char **argv){
 if(argc>1){(void)argv;ina_on=0;oled_address=0x7A;SPS_Init();step(2500);zero();CHECK(oled_init>0&&oled_chunks>=32);get(0,0,0,250,"FAULT",8,0);req("ARM","ERR,FAULT_ACTIVE");ina_on=1;step(250);get(5000,0,0,250,"FAULT",8,1);clear();arm();both();req("STOP","OK");zero();printf("PASS missing-INA/alternate-OLED: %u assertions\n",checks);return 0;}

 SPS_Measurement m={0};CHECK(SPS_INA_Decode(10002,2270,&m)&&m.bus_mv==5000&&m.current_ua==227000&&m.power_mw==1135);CHECK(SPS_INA_Decode(10002,(uint16_t)-1000,&m)&&m.current_ua==-100000&&m.power_mw==-500);CHECK(!SPS_INA_Decode(10000,100,&m));CHECK(!SPS_INA_Decode(10003,100,&m));CHECK(!SPS_INA_Decode(10002,8000,&m));CHECK(!SPS_INA_Decode(65530,100,&m));
 SPS_Init();zero();req("HELLO","OK,SPS,1");req("ARM","ERR,SENSOR_INVALID");step(150);CHECK(ina_triggers>=2);get(5000,0,0,250,"DISARMED",0,1);
 unsigned ps[]={0,1024,2048,3071,4095},ls[]={0,63,125,187,250};for(unsigned i=0;i<5;i++){pot=ps[i];ref=ps[i];step(16);get(5000,0,0,ls[i],"DISARMED",0,1);CHECK(last_ref==(ps[i]*3300U+2047U)/4095U);}ref=0;
 arm();for(unsigned d=0;d<=1000;d+=250){char c[40];snprintf(c,sizeof c,"SET_LOAD,%u",d);req(c,"OK");CHECK(timer3.CCR1==d*9600/1000);snprintf(c,sizeof c,"SET_REF,%u",d);req(c,"OK");CHECK(timer3.CCR2==d*9600/1000);}req("SET_LOAD,1001","ERR,RANGE");req("SET_REF,-1","ERR,BAD_FORMAT");req("UNKNOWN","ERR,UNKNOWN_CMD");req("ARM,1","ERR,BAD_FORMAT");
 req("STOP","OK");zero();
 arm();both();stop=1;HAL_GPIO_EXTI_Callback(ESTOP_BTN_Pin);zero();step(1);CHECK(red&&!green);req("CLEAR","ERR,ESTOP_ACTIVE");stop=0;step(1);get(5000,0,0,250,"ESTOP",1,1);clear();arm();both();press();zero();req("ARM","ERR,LOCAL_MODE");press();arm();both();SPS_LinkChanged();zero();step(1);req("HELLO","OK,SPS,1");arm();both();SPS_LinkSuspend();zero();step(1);get(5000,0,0,250,"FAULT",2,1);clear();
 arm();both();shunt=1140;step(110);get(5000,114,570,250,"RUNNING",0,1);pot=1024;step(120);zero();get(5000,114,570,63,"FAULT",4,1);req("CLEAR","ERR,FAULT_ACTIVE");shunt=0;step(100);clear();pot=4095;step(16);
 arm();both();pot=0;step(16);zero();get(5000,0,0,0,"FAULT",4,1);clear();arm();req("SET_LOAD,500","ERR,FAULT_ACTIVE");zero();req("STOP","OK");pot=4095;step(16);
 bus_mv=0;step(110);arm();req("SET_LOAD,500","ERR,FAULT_ACTIVE");req("SET_REF,250","OK");req("STOP","OK");bus_mv=5000;step(110);arm();both();ina_on=0;step(120);zero();get(0,0,0,250,"FAULT",8,0);req("CLEAR","ERR,SENSOR_INVALID");ina_on=1;step(250);get(5000,0,0,250,"FAULT",8,1);clear();
 arm();both();stall=1;step(240);zero();get(0,0,0,250,"FAULT",8,0);stall=0;step(250);clear();
 arm();both();stuck_bus=1;step(240);zero();get(0,0,0,250,"FAULT",8,0);stuck_bus=0;step(250);clear();
 arm();both();bad_cfg=1;step(120);zero();get(0,0,0,250,"FAULT",8,0);bad_cfg=0;step(250);clear();
 arm();both();never_ready=1;step(200);zero();get(0,0,0,250,"FAULT",8,0);never_ready=0;step(250);clear();
 arm();both();ovf=1;step(120);zero();get(0,0,0,250,"FAULT",8,0);ovf=0;step(250);clear();
 arm();both();oled_on=0;step(1200);get(5000,0,0,250,"RUNNING",0,1);CHECK(timer3.CCR1==4800);oled_on=1;req("STOP","OK");step(2500);CHECK(oled_init&&oled_chunks>=32&&oled_frames>=1);
 arm();both();step(2001);zero();get(5000,0,0,250,"FAULT",2,1);clear();
 arm();both();adc_on=0;step(120);zero();get(5000,0,0,250,"FAULT",8,0);adc_on=1;step(16);clear();
 arm();both();uint8_t junk[1100];memset(junk,'X',sizeof junk);SPS_Rx(junk,sizeof junk);zero();step(1);SPS_LinkChanged();step(1);req("HELLO","OK,SPS,1");get(5000,0,0,250,"FAULT",16,1);clear();
 req("RESET_E","OK");arm();both();shunt=2000;step(500);req("STOP","OK");zero();shunt=0;step(110);get(5000,0,0,250,"DISARMED",0,1);CHECK(last_energy>=450&&last_energy<=550);req("RESET_E","OK");get(5000,0,0,250,"DISARMED",0,1);CHECK(last_energy==0);
 arm();both();char dup[40],expect[40];snprintf(dup,sizeof dup,"%u,SET_REF,750\n",seq);snprintf(expect,sizeof expect,"%u,OK\n",seq);raw(dup,expect);CHECK(timer3.CCR2==7200);snprintf(dup,sizeof dup,"%u,SET_REF,250\n",seq);snprintf(expect,sizeof expect,"%u,ERR,SEQ_CONFLICT\n",seq);raw(dup,expect);CHECK(timer3.CCR2==7200);snprintf(dup,sizeof dup,"%u,STOP\n",seq);snprintf(expect,sizeof expect,"%u,OK\n",seq);raw(dup,expect);zero();
 arm();both();for(unsigned i=0;i<201;i++){tick++;if(tick%8==0)adc_sample();HAL_TIM_PeriodElapsedCallback(&htim2);}zero();step(250);get(5000,0,0,250,"FAULT",8,1);clear();
 arm();both();HAL_ADC_ErrorCallback(&hadc1);zero();step(1);get(5000,0,0,250,"FAULT",8,0);req("CLEAR","ERR,SENSOR_INVALID");
 SPS_FatalOutputsLow();CHECK((mock_gpioa.BSRR&0xC00000U)==0xC00000U&&(mock_gpioa.MODER&0xF000)==0x5000);
 printf("PASS: %u assertions; %u INA triggers; %u OLED chunks; %u I2C resets\n",checks,ina_triggers,oled_chunks,resets);return 0;
}
