#ifndef BMS_CONTACTOR_CTRL_H
#define BMS_CONTACTOR_CTRL_H

#include <stdint.h>

/* HV contactor control (ISO 26262 ASIL C) */
int32_t bms_contactor_ctrl(int32_t hv_req, int32_t decel_g10, int32_t delta_v_kph, int32_t precharge_pct, int32_t iso_fault);

#endif /* BMS_CONTACTOR_CTRL_H */
