/**
 * @file adcs_safe_mode.h
 * @brief Public API for the adcs_safe_mode cFS module.
 */
#ifndef ADCS_SAFE_MODE_H
#define ADCS_SAFE_MODE_H

#include "cfs_types.h"

int32_t adcs_enter_safe_mode(int32_t attitude_error_deg, int32_t battery_soc_pct, int32_t sensor_health, int32_t cmd_override, int32_t consecutive_errors);
int32_t adcs_exit_safe_mode(int32_t attitude_stable, int32_t battery_soc_pct, int32_t sensor_count, int32_t ground_cmd_exit);

#endif /* ADCS_SAFE_MODE_H */
