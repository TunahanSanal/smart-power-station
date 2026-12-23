/* Original minimal drivers; STM32 HAL interrupt transactions; one bus owner. */
#include "sps_devices.h"
#include "main.h"
#include "i2c.h"
#include <stdio.h>
#include <string.h>
#define INA_ADDR (SPS_INA_ADDR<<1)
#define INA_CFG 0x0EEBU /* 16 V, +/-80 mV, 32 samples each, triggered shunt+bus */
#define INA_CAL 4096U /* nominal R100, 100 uA current LSB; raw shunt is used */
#define IO_TIMEOUT 20U
#define RETRY_MS 100U
#define OLED_RETRY 1000U
#define OLED_CHUNK 32U
_Static_assert(SPS_SHUNT_UOHM>=50000U && SPS_SHUNT_UOHM<=200000U,"R100 calibration range");
enum {IO_NONE,IO_CAL,IO_TRIGGER,IO_BUS,IO_SHUNT,IO_VERIFY,IO_OINIT,IO_OADDR,IO_ODATA,IO_OON};
enum {INA_CALIBRATE,INA_TRIGGER,INA_WAIT,INA_SHUNT,INA_VERIFY};
static volatile uint8_t owner,completed; /* completed: 1 success, 2 error */
static uint8_t buf[OLED_CHUNK+1],phase;
static uint32_t began,ina_due,triggered,oled_due;
static uint16_t bus_word,shunt_word;
static SPS_Measurement meas;
static uint8_t oled_addr,oled_phase;
static uint16_t offset;
static uint8_t frame[1024];
static bool display_on;
static bool due(uint32_t now,uint32_t deadline){return (int32_t)(now-deadline)>=0;}
static int32_t round_signed(int64_t x,int32_t d){return (int32_t)((x>=0?x+d/2:x-d/2)/d);}
bool SPS_INA_Decode(uint16_t bus,uint16_t shunt,SPS_Measurement *out){
    int32_t s=(int16_t)shunt;
    uint32_t mv=(bus>>3)*4U;
    if(!(bus&2U)||(bus&1U)||s<=-8000||s>=8000||mv>16000U)return false;
    out->bus_mv=mv;
    out->current_ua=round_signed((int64_t)s*10000000LL,SPS_SHUNT_UOHM);
    out->power_mw=round_signed((int64_t)mv*out->current_ua,1000000);
    return true;
}
static void done(I2C_HandleTypeDef *h,uint8_t result){
    if(h==&hi2c1&&owner){completed=result;if(result==2&&owner<=IO_VERIFY)SPS_SensorFaultISR();}
}
void HAL_I2C_MemTxCpltCallback(I2C_HandleTypeDef *h){done(h,1);}
void HAL_I2C_MemRxCpltCallback(I2C_HandleTypeDef *h){done(h,1);}
void HAL_I2C_MasterTxCpltCallback(I2C_HandleTypeDef *h){done(h,1);}
void HAL_I2C_ErrorCallback(I2C_HandleTypeDef *h){done(h,2);}
/* No blocking transfer. HAL *_IT internally spins for BUSY, so precheck BUSY.
 * A stuck bus is retried after a peripheral reset; no GPIO bus clock pulses. */
static bool start(uint8_t op,uint8_t reg,uint16_t value,uint16_t len,uint32_t now){
    if(owner||HAL_I2C_GetState(&hi2c1)!=HAL_I2C_STATE_READY||__HAL_I2C_GET_FLAG(&hi2c1,I2C_FLAG_BUSY))return false;
    owner=op;completed=0;began=now;
    HAL_StatusTypeDef rc;
    if(op==IO_CAL||op==IO_TRIGGER){buf[0]=(uint8_t)(value>>8);buf[1]=(uint8_t)value;rc=HAL_I2C_Mem_Write_IT(&hi2c1,INA_ADDR,reg,I2C_MEMADD_SIZE_8BIT,buf,2);}
    else if(op==IO_BUS||op==IO_SHUNT||op==IO_VERIFY)rc=HAL_I2C_Mem_Read_IT(&hi2c1,INA_ADDR,reg,I2C_MEMADD_SIZE_8BIT,buf,2);
    else rc=HAL_I2C_Master_Transmit_IT(&hi2c1,(uint16_t)(oled_addr<<1),buf,len);
    if(rc!=HAL_OK){completed=2;if(op<=IO_VERIFY)SPS_SensorFaultISR();}
    return true;
}
static void recover(void){
    uint32_t mask=__get_PRIMASK();__disable_irq();
    owner=completed=0;
    /* Reinitialize the peripheral and flush pending IRQs; callbacks cannot
       consume a retired buffer after reset. HAL init/deinit do not wait on bus. */
    HAL_I2C_DeInit(&hi2c1);
    __HAL_RCC_I2C1_FORCE_RESET();__HAL_RCC_I2C1_RELEASE_RESET();
    HAL_NVIC_ClearPendingIRQ(I2C1_EV_IRQn);HAL_NVIC_ClearPendingIRQ(I2C1_ER_IRQn);
    HAL_StatusTypeDef rc=HAL_I2C_Init(&hi2c1);
    __set_PRIMASK(mask);
    if(rc!=HAL_OK)SPS_SensorFaultISR();
}
static void ina_fail(uint32_t now){meas.valid=false;phase=INA_CALIBRATE;ina_due=now+RETRY_MS;SPS_SensorFaultISR();}
static void oled_fail(uint32_t now){oled_addr=oled_addr==0x3C?0x3D:0x3C;oled_phase=0;display_on=false;oled_due=now+OLED_RETRY;}
/* Small, original 5x7 font for the restricted display alphabet. */
static const uint8_t glyphs[36][5]={
{0x3e,0x51,0x49,0x45,0x3e},{0,0x42,0x7f,0x40,0},{0x42,0x61,0x51,0x49,0x46},{0x21,0x41,0x45,0x4b,0x31},{0x18,0x14,0x12,0x7f,0x10},{0x27,0x45,0x45,0x45,0x39},{0x3c,0x4a,0x49,0x49,0x30},{1,0x71,9,5,3},{0x36,0x49,0x49,0x49,0x36},{6,0x49,0x49,0x29,0x1e},
{0x7e,9,9,9,0x7e},{0x7f,0x49,0x49,0x49,0x36},{0x3e,0x41,0x41,0x41,0x22},{0x7f,0x41,0x41,0x22,0x1c},{0x7f,0x49,0x49,0x49,0x41},{0x7f,9,9,9,1},{0x3e,0x41,0x49,0x49,0x7a},{0x7f,8,8,8,0x7f},{0,0x41,0x7f,0x41,0},{0x20,0x40,0x41,0x3f,1},{0x7f,8,0x14,0x22,0x41},{0x7f,0x40,0x40,0x40,0x40},{0x7f,2,0x0c,2,0x7f},{0x7f,4,8,0x10,0x7f},{0x3e,0x41,0x41,0x41,0x3e},{0x7f,9,9,9,6},{0x3e,0x41,0x51,0x21,0x5e},{0x7f,9,0x19,0x29,0x46},{0x46,0x49,0x49,0x49,0x31},{1,1,0x7f,1,1},{0x3f,0x40,0x40,0x40,0x3f},{0x1f,0x20,0x40,0x20,0x1f},{0x3f,0x40,0x38,0x40,0x3f},{0x63,0x14,8,0x14,0x63},{7,8,0x70,8,7},{0x61,0x51,0x49,0x45,0x43}};
static void text_line(unsigned page,const char *s){
    for(unsigned i=0;i<21&&s[i];i++){
        char c=s[i];uint8_t *p=frame+page*128+i*6;
        if(c>='0'&&c<='9')memcpy(p,glyphs[c-'0'],5);
        else if(c>='A'&&c<='Z')memcpy(p,glyphs[c-'A'+10],5);
        else if(c=='-')p[1]=p[2]=p[3]=8;
        else if(c=='.')p[2]=0x60;
        else if(c==':')p[2]=0x24;
        else if(c=='%'){p[0]=0x63;p[1]=0x13;p[2]=8;p[3]=0x64;p[4]=0x63;}
    }
}
static void render(const SPS_Display *d){
    char s[48];memset(frame,0,sizeof frame);
    text_line(0,"SMART POWER STATION");
    snprintf(s,sizeof s,"%s %s",d->state,d->local?"LOCAL":"REMOTE");text_line(1,s);
    if(d->valid){snprintf(s,sizeof s,"BUS %lu.%03lu V",(unsigned long)(d->bus_mv/1000),(unsigned long)(d->bus_mv%1000));text_line(2,s);
        snprintf(s,sizeof s,"I %ld MA P %ld MW",(long)d->current_ma,(long)d->power_mw);text_line(3,s);}
    else {text_line(2,"BUS - NO VALID DATA");text_line(3,"I - P -");}
    if(d->adc_valid){snprintf(s,sizeof s,"REF %u.%03u V",d->ref_mv/1000U,d->ref_mv%1000U);text_line(4,s);snprintf(s,sizeof s,"LIMIT %u MA",(unsigned)d->limit_ma);text_line(5,s);}
    else {text_line(4,"REF INVALID");text_line(5,"LIMIT INVALID");}
    snprintf(s,sizeof s,"LOAD %u.%u%% REF %u%%",d->load/10U,d->load%10U,d->reference/10U);text_line(6,s);
    snprintf(s,sizeof s,"FAULT %lu",(unsigned long)d->faults);text_line(7,s);
}
void SPS_DevicesInit(void){
    memset(&meas,0,sizeof meas);owner=completed=0;phase=INA_CALIBRATE;ina_due=HAL_GetTick();oled_due=ina_due+100;oled_addr=0x3C;oled_phase=0;display_on=false;
}
SPS_Measurement SPS_Measure(void){return meas;}
void SPS_DevicesPoll(uint32_t now,const SPS_Display *d){
    if(meas.valid&&now-meas.at>=SPS_INA_STALE_MS)ina_fail(now);
    if(owner){
        uint8_t op=owner, result=completed;
        if(!result&&now-began<IO_TIMEOUT)return;
        if(result!=1){if(op<=IO_VERIFY)ina_fail(now);else oled_fail(now);recover();return;}
        owner=completed=0;
        uint16_t word=(uint16_t)((buf[0]<<8)|buf[1]);
        switch(op){
        case IO_CAL:phase=INA_TRIGGER;ina_due=now;break;
        case IO_TRIGGER:phase=INA_WAIT;triggered=now;ina_due=now+35;break;
        case IO_BUS:
            if(word&1U){ina_fail(now);break;}
            if(!(word&2U)){if(now-triggered>=75)ina_fail(now);else ina_due=now+3;break;}
            bus_word=word;phase=INA_SHUNT;ina_due=now;break;
        case IO_SHUNT:shunt_word=word;phase=INA_VERIFY;ina_due=now;break;
        case IO_VERIFY:
            if((word&0x3FF8U)!=(INA_CFG&0x3FF8U)||!SPS_INA_Decode(bus_word,shunt_word,&meas)){ina_fail(now);break;}
            meas.at=now;meas.seq++;meas.valid=true;phase=INA_TRIGGER;ina_due=triggered+50;break;
        case IO_OINIT:oled_phase=1;break;
        case IO_OADDR:oled_phase=2;offset=0;break;
        case IO_ODATA:offset+=OLED_CHUNK;if(offset>=sizeof frame){oled_phase=display_on?1:3;oled_due=now+(display_on?200:0);}break;
        case IO_OON:display_on=true;oled_phase=1;oled_due=now+200;break;
        default:break;
        }
    }
    if(due(now,ina_due)){
        bool started=false;
        switch(phase){case INA_CALIBRATE:started=start(IO_CAL,5,INA_CAL,2,now);break;case INA_TRIGGER:started=start(IO_TRIGGER,0,INA_CFG,2,now);break;case INA_WAIT:started=start(IO_BUS,2,0,2,now);break;case INA_SHUNT:started=start(IO_SHUNT,1,0,2,now);break;case INA_VERIFY:started=start(IO_VERIFY,0,0,2,now);break;}
        if(!started&&now-ina_due>=IO_TIMEOUT){ina_fail(now);recover();}return;
    }
    if(!due(now,oled_due))return;
    if(oled_phase==0){
        static const uint8_t init[]={0x00,0xAE,0xD5,0x80,0xA8,0x3F,0xD3,0,0x40,0x8D,0x14,0x20,0,0xA1,0xC8,0xDA,0x12,0x81,0x7F,0xD9,0xF1,0xDB,0x40,0xA4,0xA6,0x2E};
        memcpy(buf,init,sizeof init);start(IO_OINIT,0,0,sizeof init,now);
    }else if(oled_phase==1){
        render(d);const uint8_t addr[]={0x00,0x21,0,127,0x22,0,7};memcpy(buf,addr,sizeof addr);start(IO_OADDR,0,0,sizeof addr,now);
    }else if(oled_phase==2){buf[0]=0x40;memcpy(buf+1,frame+offset,OLED_CHUNK);start(IO_ODATA,0,0,OLED_CHUNK+1,now);}
    else {buf[0]=0;buf[1]=0xAF;start(IO_OON,0,0,2,now);}
}
