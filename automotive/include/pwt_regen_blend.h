#ifndef PWT_REGEN_BLEND_H
#define PWT_REGEN_BLEND_H

#include <stdint.h>

/* Regenerative / friction brake blending (ISO 26262 ASIL C) */
int32_t pwt_regen_blend(int32_t brake_req_bar, int32_t veh_speed_kph, int32_t soc_pct, int32_t wheel_speed_kph, int32_t batt_temp_c);

#endif /* PWT_REGEN_BLEND_H */
