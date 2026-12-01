#ifndef ADAS_BSD_BLIND_SPOT_H
#define ADAS_BSD_BLIND_SPOT_H

#include <stdint.h>

/* Blind-spot detection (ISO 26262 ASIL A) */
int32_t adas_bsd_blind_spot(int32_t obj_in_zone, int32_t obj_rel_kph, int32_t turn_signal, int32_t veh_speed_kph, int32_t obj_dist_m);

#endif /* ADAS_BSD_BLIND_SPOT_H */
