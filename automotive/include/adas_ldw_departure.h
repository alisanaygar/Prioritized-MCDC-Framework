#ifndef ADAS_LDW_DEPARTURE_H
#define ADAS_LDW_DEPARTURE_H

#include <stdint.h>

/* Lane departure warning (ISO 26262 ASIL A) */
int32_t adas_ldw_departure(int32_t lat_offset_cm, int32_t lat_vel_cms, int32_t turn_signal, int32_t veh_speed_kph);

#endif /* ADAS_LDW_DEPARTURE_H */
