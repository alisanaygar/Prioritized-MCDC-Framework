/**
 * @file adcs_wheel_desat.h
 * @brief Public API for the adcs_wheel_desat cFS module.
 */
#ifndef ADCS_WHEEL_DESAT_H
#define ADCS_WHEEL_DESAT_H

#include "cfs_types.h"

int32_t adcs_wheel_desaturation(int32_t wheel_speed_rpm, int32_t momentum_pct, int32_t mag_field_valid, int32_t thruster_avail);

#endif /* ADCS_WHEEL_DESAT_H */
