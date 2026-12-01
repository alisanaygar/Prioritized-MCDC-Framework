#ifndef PWT_THROTTLE_MONITOR_H
#define PWT_THROTTLE_MONITOR_H

#include <stdint.h>

/* E-Gas level-2 throttle monitor (ISO 26262 ASIL C) */
int32_t pwt_throttle_monitor(int32_t pedal_pct, int32_t throttle_pct, int32_t pedal2_pct, int32_t brake_on, int32_t veh_speed_kph);

#endif /* PWT_THROTTLE_MONITOR_H */
