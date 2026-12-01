#ifndef STB_ESC_YAW_CTRL_H
#define STB_ESC_YAW_CTRL_H

#include <stdint.h>

/* Electronic stability yaw control (ISO 26262 ASIL D) */
int32_t stb_esc_yaw_ctrl(int32_t veh_speed_kph, int32_t yaw_rate_err, int32_t lat_acc_mg, int32_t steer_angle_deg, int32_t esc_off_req);

#endif /* STB_ESC_YAW_CTRL_H */
