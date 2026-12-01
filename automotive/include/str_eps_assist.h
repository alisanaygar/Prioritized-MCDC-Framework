#ifndef STR_EPS_ASSIST_H
#define STR_EPS_ASSIST_H

#include <stdint.h>

/* Electric power steering assist (ISO 26262 ASIL D) */
int32_t str_eps_assist(int32_t driver_torque_cnm, int32_t veh_speed_kph, int32_t motor_temp_c, int32_t steer_rate_dps, int32_t sensor_ok);

#endif /* STR_EPS_ASSIST_H */
