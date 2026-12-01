#ifndef CHS_TPMS_MONITOR_H
#define CHS_TPMS_MONITOR_H

#include <stdint.h>

/* Tyre pressure monitoring (ISO 26262 ASIL A) */
int32_t chs_tpms_monitor(int32_t press_kpa, int32_t nominal_kpa, int32_t temp_c, int32_t sensor_batt_pct, int32_t veh_speed_kph);

#endif /* CHS_TPMS_MONITOR_H */
