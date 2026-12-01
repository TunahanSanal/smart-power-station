/* SPS v1, stages 4-5: real ADC limit/ref and PA7 reference PWM.
 * Bus/current/power/energy/load remain synthetic; PA6 is forced low. */
#include "app.h"
#include "main.h"
#include "tim.h"
#include "adc.h"
#include "usbd_cdc_if.h"
#include <stdio.h>
#include <string.h>
#include <stdbool.h>
#include <stdlib.h>
#include <limits.h>

enum { DISARMED, ARMED, RUNNING, FAULT, ESTOP };
static const char *const states[]={"DISARMED","ARMED","RUNNING","FAULT","ESTOP"};
static uint8_t state;
static uint32_t faults, boot, updated, last_request;
static uint16_t load, reference;
static double energy;
static bool local;
static volatile uint8_t rx[1024];
static volatile uint16_t head, tail;
static volatile uint8_t overflow, link_changed, stop_irq, tx_busy;
static uint8_t tx[128];
static uint16_t pending;
static char line[129], cached_line[129], cached_reply[128];
static uint16_t used, cached_len, cached_seq;
static bool discard;
static uint32_t button_at, led_at;
static GPIO_PinState button_raw, button_stable;
/* Two ranks per trigger; each DMA half contains eight complete PA0/PA1 pairs.
 * DMA owns the other half while the IRQ publishes a coherent snapshot. */
#define ADC_PAIRS_PER_HALF 8U
#define ADC_DMA_WORDS (4U * ADC_PAIRS_PER_HALF)
#define ADC_STALE_MS 100U
#define ADC_FAULT_BIT 8U
#define ADC_FULL_SCALE 4095U
#define ADC_NOMINAL_MV 3300U
#define LIMIT_MAX_MA 250U
static volatile uint16_t adc_dma[ADC_DMA_WORDS] __attribute__((aligned(4)));
static volatile uint16_t adc_pot_raw, adc_ref_raw;
static volatile uint32_t adc_at;
static volatile uint8_t adc_seen, adc_error, pwm_ready;
static uint16_t limit_ma, ref_mv;
static bool adc_valid;

/* Keep CH2 enabled at zero duty: PA7 is driven low, not floating.
 * UG transfers the zero preload immediately (TIM3 has no IRQ/ADC trigger). */
static void ref_force_low(void) {
    if(pwm_ready) {
        __HAL_TIM_SET_COMPARE(&htim3,TIM_CHANNEL_2,0U);
        htim3.Instance->EGR = TIM_EGR_UG;
    }
}
static void off(uint8_t s) { ref_force_low(); load=reference=0; state=s; }
static void adc_publish(unsigned start) {
    uint32_t pot=0, ref=0;
    if(adc_error)return;
    for(unsigned i=0;i<ADC_PAIRS_PER_HALF;i++) {
        pot+=adc_dma[start+2U*i]; ref+=adc_dma[start+2U*i+1U];
    }
    adc_pot_raw=(uint16_t)((pot+ADC_PAIRS_PER_HALF/2U)/ADC_PAIRS_PER_HALF);
    adc_ref_raw=(uint16_t)((ref+ADC_PAIRS_PER_HALF/2U)/ADC_PAIRS_PER_HALF);
    adc_at=HAL_GetTick(); adc_seen=1;
}
void HAL_ADC_ConvHalfCpltCallback(ADC_HandleTypeDef *h) {
    if(h==&hadc1)adc_publish(0U);
}
void HAL_ADC_ConvCpltCallback(ADC_HandleTypeDef *h) {
    if(h==&hadc1)adc_publish(2U*ADC_PAIRS_PER_HALF);
}
void HAL_ADC_ErrorCallback(ADC_HandleTypeDef *h) {
    if(h==&hadc1){adc_error=1;ref_force_low();}
}
static uint16_t adc_scale(uint16_t raw,uint32_t max) {
    if(raw>ADC_FULL_SCALE)raw=ADC_FULL_SCALE;
    return (uint16_t)(((uint32_t)raw*max+ADC_FULL_SCALE/2U)/ADC_FULL_SCALE);
}
static void adc_refresh(void) {
    uint32_t irq=__get_PRIMASK();__disable_irq();
    uint16_t pot=adc_pot_raw, ref=adc_ref_raw;
    uint32_t stamp=adc_at;
    uint8_t seen=adc_seen, error=adc_error;
    __set_PRIMASK(irq);
    uint32_t now=HAL_GetTick();
    adc_valid=seen&&!error&&(uint32_t)(now-stamp)<ADC_STALE_MS;
    if(adc_valid){limit_ma=adc_scale(pot,LIMIT_MAX_MA);ref_mv=adc_scale(ref,ADC_NOMINAL_MV);}
}
/* Only a fresh, running REMOTE session may write a nonzero CCR2.
 * Serialize against the ESTOP/ADC/USB IRQ flags to prevent re-enabling
 * the output after an IRQ has already forced it low. */
static bool ref_apply(uint16_t permille) {
    uint32_t irq=__get_PRIMASK();__disable_irq();
    bool ok=pwm_ready&&adc_valid&&!adc_error&&!stop_irq&&!link_changed&&!overflow&&
        state==RUNNING&&!faults&&!local&&
        HAL_GPIO_ReadPin(ESTOP_BTN_GPIO_Port,ESTOP_BTN_Pin)==GPIO_PIN_SET;
    if(ok) {
        uint32_t period=__HAL_TIM_GET_AUTORELOAD(&htim3)+1U;
        __HAL_TIM_SET_COMPARE(&htim3,TIM_CHANNEL_2,(period*permille+500U)/1000U);
        reference=permille;
    } else ref_force_low();
    __set_PRIMASK(irq);
    return ok;
}
static void trip(uint32_t bit) { faults|=bit; off((faults&1)?ESTOP:FAULT); }
static void advance(uint32_t now) {
    uint32_t dt=now-updated;
    if(!dt)return;
    energy += (5000.0/22.0*5.0*load/1000.0)*dt/1000.0;
    updated=now;
}
static void service_time(uint32_t now) {
    if ((state==ARMED || state==RUNNING) && now-last_request>=2000U) {
        uint32_t deadline=last_request+2000U;
        if ((uint32_t)(deadline-updated)<=now-updated) advance(deadline);
        trip(2);
    }
    advance(now);
}
void SPS_Rx(const uint8_t *data,uint32_t len) {
    for(uint32_t i=0;i<len;i++) {
        uint16_t next=(head+1U)&1023U;
        if(next==tail){overflow=1;break;}
        rx[head]=data[i]; __DMB(); head=next;
    }
}
void SPS_LinkChanged(void){head=tail=0;link_changed=1;ref_force_low();}
void SPS_TxDone(void){tx_busy=0;}
void HAL_GPIO_EXTI_Callback(uint16_t pin){if(pin==ESTOP_BTN_Pin){stop_irq=1;ref_force_low();}}
/* IRQ provides a real periodic task timebase; no blocking work here. */
static volatile uint32_t timer_ms;
void HAL_TIM_PeriodElapsedCallback(TIM_HandleTypeDef *h){if(h->Instance==TIM2)timer_ms++;}
void SPS_Init(void){
    boot=updated=last_request=HAL_GetTick();
    state=DISARMED;
    button_raw=button_stable=GPIO_PIN_SET;
    __HAL_TIM_SET_COMPARE(&htim3,TIM_CHANNEL_1,0);
    __HAL_TIM_SET_COMPARE(&htim3,TIM_CHANNEL_2,0);
    /* PA6 remains a GPIO output low: CH1 is never started. PA7 retains AF2. */
    HAL_GPIO_WritePin(GPIOA, GPIO_PIN_6, GPIO_PIN_RESET);
    GPIO_InitTypeDef safe = {0};
    safe.Pin=GPIO_PIN_6; safe.Mode=GPIO_MODE_OUTPUT_PP;
    safe.Pull=GPIO_NOPULL; safe.Speed=GPIO_SPEED_FREQ_LOW; HAL_GPIO_Init(GPIOA,&safe);
    if(HAL_TIM_PWM_Start(&htim3,TIM_CHANNEL_2)!=HAL_OK) Error_Handler();
    pwm_ready=1;ref_force_low();
    /* Arm circular DMA before the first TIM2 TRGO. */
    if(HAL_ADC_Start_DMA(&hadc1,(uint32_t *)(uintptr_t)adc_dma,ADC_DMA_WORDS)!=HAL_OK)
        adc_error=1;
    if(HAL_TIM_Base_Start_IT(&htim2)!=HAL_OK) Error_Handler();
}
static int decimal(const char *s,uint32_t max,uint32_t *out){
    uint32_t n=0; bool range=false;
    if(!*s)return 0;
    for(;*s;s++){if(*s<'0'||*s>'9')return 0; unsigned d=*s-'0';
        if(!range){if(n>max/10U||(n==max/10U&&d>max%10U))range=true;else n=n*10U+d;}}
    if(range)return -1;
    *out=n;return 1;
}
/* Avoid %lld: newlib-nano printf may not support 64-bit integers. */
static void energy_decimal(uint64_t value, char out[21]) {
    char reversed[20]; unsigned n=0;
    do { reversed[n++]=(char)('0'+value%10U); value/=10U; } while(value);
    for(unsigned i=0;i<n;i++) out[i]=reversed[n-1-i];
    out[n]=0;
}
static void reply(unsigned seq,const char *status,const char *payload){
    int n=snprintf((char*)tx,sizeof tx,"%u,%s%s%s\n",seq,status,payload?",":"",payload?payload:"");
    pending=(n>0 && n<(int)sizeof tx)?(uint16_t)n:0;
}
static const char *interlock(bool clear){
    if(HAL_GPIO_ReadPin(ESTOP_BTN_GPIO_Port,ESTOP_BTN_Pin)==GPIO_PIN_RESET || ((faults&1)&&!clear))return "ESTOP_ACTIVE";
    if(local)return "LOCAL_MODE";
    if(faults&&!clear)return "FAULT_ACTIVE";
    if(!adc_valid||adc_error)return "SENSOR_INVALID";
    return NULL;
}
static void execute(char *raw){
    char tmp[129]; memcpy(tmp,raw,used+1);
    /* Match Python framing: exact raw line cached, CRLF accepted. */
    tmp[used-1]=0; if(used>=2&&tmp[used-2]=='\r')tmp[used-2]=0;
    char *fields[4]; unsigned count=1; fields[0]=tmp;
    bool malformed=false;
    for(char *p=tmp;*p;p++){
        if((unsigned char)*p<32||(unsigned char)*p>126)malformed=true;
        if(*p==','){*p=0;if(count<4)fields[count++]=p+1;else malformed=true;}
    }
    uint32_t seq=0,arg=0;
    if(decimal(fields[0],65535,&seq)!=1||!seq)return;
    for(unsigned i=0;i<count;i++)if(!*fields[i])malformed=true;
    if(malformed||count<2){reply(seq,"ERR","BAD_FORMAT");return;}
    const char *cmd=fields[1];
    if(cmd[0]<'A'||cmd[0]>'Z'){reply(seq,"ERR","BAD_FORMAT");return;}
    for(const char *p=cmd+1;*p;p++)if(!((*p>='A'&&*p<='Z')||(*p>='0'&&*p<='9')||*p=='_')){reply(seq,"ERR","BAD_FORMAT");return;}
    const char *const cmds[]={"HELLO","GET","ARM","START","SET_LOAD","SET_REF","STOP","CLEAR","RESET_E"};
    unsigned c=0;while(c<9&&strcmp(cmd,cmds[c]))c++;
    if(c==9){reply(seq,"ERR","UNKNOWN_CMD");return;}
    bool set=c==4||c==5;
    if(count!=(set?3U:2U)){reply(seq,"ERR","BAD_FORMAT");return;}
    if(set){int r=decimal(fields[2],1000,&arg);if(r!=1){reply(seq,"ERR",r<0?"RANGE":"BAD_FORMAT");return;}}
    if(seq==cached_seq){
        if(used==cached_len&&!memcmp(raw,cached_line,used)){
            last_request=HAL_GetTick();pending=(uint16_t)strlen(cached_reply);memcpy(tx,cached_reply,pending);return;
        }
        /* A fresh HELLO is safe even if host restarts sequence at one. */
        if(c!=0){reply(seq,"ERR","SEQ_CONFLICT");return;}
    }
    last_request=HAL_GetTick();
    const char *err=NULL;
    if(c==2||c==3||set||c==7)err=interlock(c==7);
    if(!err){
        switch(c){
        case 0: case 6: off(faults&1?ESTOP:faults?FAULT:DISARMED);break;
        case 1:break;
        case 2:if(state!=DISARMED)err="BAD_STATE";else off(ARMED);break;
        case 3:if(state!=ARMED)err="BAD_STATE";else off(RUNNING);break;
        case 4:if(state!=RUNNING)err="BAD_STATE";else load=(uint16_t)arg;break;
        case 5:if(state!=RUNNING)err="BAD_STATE";else if(!ref_apply((uint16_t)arg))err="FAULT_ACTIVE";break;
        case 7:if(state!=FAULT&&state!=ESTOP)err="BAD_STATE";else {faults=0;off(DISARMED);}break;
        case 8:if(state!=DISARMED)err="BAD_STATE";else energy=0;break;
        }
    }
    if(err)reply(seq,"ERR",err);
    else if(c==0)reply(seq,"OK","SPS,1");
    else if(c==1){
        char payload[112];
        double ma=5000.0/22.0*load/1000.0;
        long long mj=energy>=9.22e18?LLONG_MAX:(long long)(energy+0.5);
        char mj_text[21]; energy_decimal((uint64_t)mj,mj_text);
        snprintf(payload,sizeof payload,"%lu,5000,%ld,%ld,%s,%u,%u,%u,%u,%s,%lu,%u",
            (unsigned long)(HAL_GetTick()-boot),(long)(ma+0.5),(long)(ma*5+0.5),mj_text,
            (unsigned)ref_mv,(unsigned)limit_ma,(unsigned)load,(unsigned)reference,states[state],(unsigned long)faults,(unsigned)adc_valid);
        reply(seq,"OK",payload);
    }else reply(seq,"OK",NULL);
    cached_seq=(uint16_t)seq;cached_len=used;memcpy(cached_line,raw,used);memcpy(cached_reply,tx,pending);cached_reply[pending]=0;
}
void SPS_Poll(void){
    uint32_t now=HAL_GetTick();service_time(now);
    uint32_t mask=__get_PRIMASK();__disable_irq();
    uint8_t changed=link_changed, ov=overflow, stop=stop_irq;
    link_changed=overflow=stop_irq=0;
    if(ov){tail=head;}
    __set_PRIMASK(mask);
    if(changed){off(faults&1?ESTOP:faults?FAULT:DISARMED);used=pending=cached_seq=0;discard=false;tx_busy=0;}
    if(ov){trip(16);used=0;discard=true;}
    adc_refresh();
    if(!adc_valid&&(adc_error||now-boot>=ADC_STALE_MS))trip(ADC_FAULT_BIT);
    if(stop||HAL_GPIO_ReadPin(ESTOP_BTN_GPIO_Port,ESTOP_BTN_Pin)==GPIO_PIN_RESET)trip(1);
    GPIO_PinState raw=HAL_GPIO_ReadPin(MODE_BTN_GPIO_Port,MODE_BTN_Pin);
    if(raw!=button_raw){button_raw=raw;button_at=now;}
    if(raw!=button_stable&&now-button_at>=20){button_stable=raw;if(raw==GPIO_PIN_RESET){local=!local;if(local&&(state==ARMED||state==RUNNING))off(DISARMED);}}
    HAL_GPIO_WritePin(LED_GREEN_GPIO_Port,LED_GREEN_Pin,state==RUNNING?GPIO_PIN_SET:GPIO_PIN_RESET);
    HAL_GPIO_WritePin(LED_RED_GPIO_Port,LED_RED_Pin,faults?GPIO_PIN_SET:GPIO_PIN_RESET);
    uint32_t t=timer_ms;if(t-led_at>=500){led_at=t;HAL_GPIO_TogglePin(BOARD_LED_GPIO_Port,BOARD_LED_Pin);}
    if(tx_busy)return;
    if(pending){
        uint32_t irq=__get_PRIMASK();__disable_irq();
        if(!link_changed){tx_busy=1;uint8_t r=CDC_Transmit_FS(tx,pending);if(r==USBD_OK)pending=0;else tx_busy=0;}
        __set_PRIMASK(irq);return;
    }
    for(unsigned budget=0;budget<128&&tail!=head&&!pending&&!link_changed;budget++){
        uint32_t irq=__get_PRIMASK();__disable_irq();
        if(link_changed||tail==head){__set_PRIMASK(irq);break;}
        uint8_t b=rx[tail];tail=(tail+1U)&1023U;__set_PRIMASK(irq);
        if(discard){if(b=='\n')discard=false;continue;}
        if(b==0){discard=true;used=0;continue;}
        line[used++]=(char)b;
        if(b=='\n'){line[used]=0;execute(line);used=0;}
        else if(used==128){trip(16);used=0;discard=true;}
    }
}
