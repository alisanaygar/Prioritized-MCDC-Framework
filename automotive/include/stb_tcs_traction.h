#ifndef STB_TCS_TRACTION_H
#define STB_TCS_TRACTION_H

#include <stdint.h>

/* Traction control (ISO 26262 ASIL B) */
int32_t stb_tcs_traction(int32_t drive_slip_pct, int32_t veh_speed_kph, int32_t throttle_pct, int32_t mu_split, int32_t tcs_off);

#endif /* STB_TCS_TRACTION_H */
