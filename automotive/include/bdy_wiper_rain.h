#ifndef BDY_WIPER_RAIN_H
#define BDY_WIPER_RAIN_H

#include <stdint.h>

/* Rain-sensing wiper control (ISO 26262 ASIL QM) */
int32_t bdy_wiper_rain(int32_t rain_level, int32_t veh_speed_kph, int32_t switch_pos, int32_t washer_req, int32_t wiper_stall);

#endif /* BDY_WIPER_RAIN_H */
