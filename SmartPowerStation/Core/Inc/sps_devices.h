#ifndef SPS_DEVICES_H
#define SPS_DEVICES_H
#include <stdint.h>
#include <stdbool.h>
#define SPS_INA_STALE_MS 200U
/* Set only to 0 for staged bench testing; final package defaults to 1.
 * Bench mode never enables PA6 or fabricates measurements. */
#ifndef SPS_POWER_ENABLED
#define SPS_POWER_ENABLED 1
#endif
#ifndef SPS_SHUNT_UOHM
#define SPS_SHUNT_UOHM 100000U
#endif
#ifndef SPS_ADC_MV
#define SPS_ADC_MV 3300U
#endif
#define SPS_INA_ADDR 0x40U
#define SPS_BUS_MIN_MV 4000U
#define SPS_BUS_MAX_MV 5500U
typedef struct {uint32_t at,seq,bus_mv; int32_t current_ua,power_mw; bool valid;} SPS_Measurement;
typedef struct {uint32_t bus_mv;int32_t current_ma,power_mw;uint16_t ref_mv,limit_ma,load,reference;uint32_t faults;const char *state;bool local,valid,adc_valid;} SPS_Display;
void SPS_DevicesInit(void);
void SPS_DevicesPoll(uint32_t now,const SPS_Display *display);
SPS_Measurement SPS_Measure(void);
bool SPS_INA_Decode(uint16_t bus,uint16_t shunt,SPS_Measurement *out);
void SPS_SensorFaultISR(void);
#endif
