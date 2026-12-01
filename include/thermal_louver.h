/**
 * @file thermal_louver.h
 * @brief Public API for the thermal_louver cFS module.
 */
#ifndef THERMAL_LOUVER_H
#define THERMAL_LOUVER_H

#include "cfs_types.h"

int32_t thermal_louver_position(int32_t internal_temp_c, int32_t external_temp_c, int32_t power_mode, int32_t louver_stuck);

#endif /* THERMAL_LOUVER_H */
