#ifndef BRK_ABS_SLIP_CTRL_H
#define BRK_ABS_SLIP_CTRL_H

#include <stdint.h>

/* Anti-lock braking wheel-slip control (ISO 26262 ASIL D) */
int32_t brk_abs_slip_ctrl(int32_t veh_speed_kph, int32_t wheel_speed_kph, int32_t brake_press_bar, int32_t mu_est_pct, int32_t sensor_ok);

#endif /* BRK_ABS_SLIP_CTRL_H */
