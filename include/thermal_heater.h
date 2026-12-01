/**
 * @file thermal_heater.h
 * @brief Public API for the thermal_heater cFS module.
 */
#ifndef THERMAL_HEATER_H
#define THERMAL_HEATER_H

#include "cfs_types.h"

int32_t thermal_heater_control(int32_t temp_c, int32_t setpoint_c, int32_t hysteresis_c, int32_t heater_was_on, int32_t power_available, int32_t zone_priority);

#endif /* THERMAL_HEATER_H */
