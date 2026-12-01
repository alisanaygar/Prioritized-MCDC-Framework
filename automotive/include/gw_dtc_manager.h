#ifndef GW_DTC_MANAGER_H
#define GW_DTC_MANAGER_H

#include <stdint.h>

/* Diagnostic trouble code manager (ISO 26262 ASIL QM) */
int32_t gw_dtc_manager(int32_t fault_code, int32_t fault_count, int32_t ign_cycles_ok, int32_t freeze_frame, int32_t veh_speed_kph);

#endif /* GW_DTC_MANAGER_H */
