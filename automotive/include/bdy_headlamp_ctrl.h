#ifndef BDY_HEADLAMP_CTRL_H
#define BDY_HEADLAMP_CTRL_H

#include <stdint.h>

/* Headlamp and auto high beam control (ISO 26262 ASIL B) */
int32_t bdy_headlamp_ctrl(int32_t ambient_lux, int32_t oncoming, int32_t veh_speed_kph, int32_t lamp_fault, int32_t switch_pos);

#endif /* BDY_HEADLAMP_CTRL_H */
