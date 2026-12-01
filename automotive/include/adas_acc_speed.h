#ifndef ADAS_ACC_SPEED_H
#define ADAS_ACC_SPEED_H

#include <stdint.h>

/* Adaptive cruise control (ISO 26262 ASIL B) */
int32_t adas_acc_speed(int32_t set_speed_kph, int32_t veh_speed_kph, int32_t gap_m, int32_t lead_rel_kph, int32_t cut_in, int32_t driver_override);

#endif /* ADAS_ACC_SPEED_H */
