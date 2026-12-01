#ifndef BRK_EPB_HOLD_H
#define BRK_EPB_HOLD_H

#include <stdint.h>

/* Electric parking brake apply / release (ISO 26262 ASIL C) */
int32_t brk_epb_hold(int32_t grade_pct, int32_t veh_speed_kph, int32_t switch_req, int32_t driver_door_open, int32_t throttle_pct, int32_t clamp_kn);

#endif /* BRK_EPB_HOLD_H */
