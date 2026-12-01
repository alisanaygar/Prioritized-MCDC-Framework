#ifndef STR_STEER_TORQUE_LIMIT_H
#define STR_STEER_TORQUE_LIMIT_H

#include <stdint.h>

/* Steering overlay torque limiter (ISO 26262 ASIL D) */
int32_t str_steer_torque_limit(int32_t req_torque_cnm, int32_t veh_speed_kph, int32_t lka_active, int32_t driver_hands_on, int32_t lat_acc_mg, int32_t motor_temp_c);

#endif /* STR_STEER_TORQUE_LIMIT_H */
