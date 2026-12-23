#ifndef SPS_APP_H
#define SPS_APP_H
#include <stdint.h>
void SPS_Init(void);
void SPS_FatalOutputsLow(void);
void SPS_Poll(void);
void SPS_Rx(const uint8_t *data, uint32_t len);
void SPS_LinkChanged(void);
void SPS_LinkSuspend(void);
void SPS_TxDone(void);
#endif
