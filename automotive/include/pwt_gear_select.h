#ifndef PWT_GEAR_SELECT_H
#define PWT_GEAR_SELECT_H

#include <stdint.h>

/* Shift-by-wire and park lock (ISO 26262 ASIL B) */
int32_t pwt_gear_select(int32_t req_gear, int32_t veh_speed_kph, int32_t brake_on, int32_t door_open, int32_t grade_pct);

#endif /* PWT_GEAR_SELECT_H */
