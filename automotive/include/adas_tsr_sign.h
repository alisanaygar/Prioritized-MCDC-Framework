#ifndef ADAS_TSR_SIGN_H
#define ADAS_TSR_SIGN_H

#include <stdint.h>

/* Traffic sign recognition (ISO 26262 ASIL QM) */
int32_t adas_tsr_sign(int32_t sign_kph, int32_t conf_pct, int32_t nav_limit_kph, int32_t veh_speed_kph, int32_t sign_type);

#endif /* ADAS_TSR_SIGN_H */
