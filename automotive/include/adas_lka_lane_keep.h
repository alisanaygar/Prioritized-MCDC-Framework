#ifndef ADAS_LKA_LANE_KEEP_H
#define ADAS_LKA_LANE_KEEP_H

#include <stdint.h>

/* Lane keeping assist (ISO 26262 ASIL B) */
int32_t adas_lka_lane_keep(int32_t lat_offset_cm, int32_t lat_vel_cms, int32_t turn_signal, int32_t veh_speed_kph, int32_t hands_on, int32_t road_edge);

#endif /* ADAS_LKA_LANE_KEEP_H */
