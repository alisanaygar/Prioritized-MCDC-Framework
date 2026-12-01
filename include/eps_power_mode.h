/**
 * @file eps_power_mode.h
 * @brief Public API for the eps_power_mode cFS module.
 */
#ifndef EPS_POWER_MODE_H
#define EPS_POWER_MODE_H

#include "cfs_types.h"

int32_t eps_select_power_mode(int32_t battery_voltage_mv, int32_t load_current_ma, int32_t solar_power_mw);
int32_t eps_battery_safe(int32_t voltage_mv, int32_t temp_c);

#endif /* EPS_POWER_MODE_H */
