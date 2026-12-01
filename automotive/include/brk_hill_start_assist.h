#ifndef BRK_HILL_START_ASSIST_H
#define BRK_HILL_START_ASSIST_H

#include <stdint.h>

/* Hill-start assist rollback prevention (ISO 26262 ASIL B) */
int32_t brk_hill_start_assist(int32_t grade_pct, int32_t brake_released_ms, int32_t gear_dir, int32_t engine_torque_nm, int32_t veh_speed_kph);

#endif /* BRK_HILL_START_ASSIST_H */
