#ifndef ADAS_PARK_ASSIST_H
#define ADAS_PARK_ASSIST_H

#include <stdint.h>

/* Automated parking assist (ISO 26262 ASIL A) */
int32_t adas_park_assist(int32_t slot_len_cm, int32_t veh_speed_kph, int32_t obstacle_cm, int32_t gear_rev, int32_t driver_steer);

#endif /* ADAS_PARK_ASSIST_H */
