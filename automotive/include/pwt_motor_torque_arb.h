#ifndef PWT_MOTOR_TORQUE_ARB_H
#define PWT_MOTOR_TORQUE_ARB_H

#include <stdint.h>

/* EV motor torque arbitration (ISO 26262 ASIL D) */
int32_t pwt_motor_torque_arb(int32_t driver_req_nm, int32_t esc_req_nm, int32_t veh_speed_kph, int32_t drive_slip_pct, int32_t inv_temp_c, int32_t gear_dir);

#endif /* PWT_MOTOR_TORQUE_ARB_H */
