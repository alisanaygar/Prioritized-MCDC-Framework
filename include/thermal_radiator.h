/**
 * @file thermal_radiator.h
 * @brief Public API for the thermal_radiator cFS module.
 */
#ifndef THERMAL_RADIATOR_H
#define THERMAL_RADIATOR_H

#include "cfs_types.h"

int32_t thermal_radiator_mode(int32_t sun_angle_deg, int32_t internal_temp_c, int32_t heat_load_mw, int32_t eclipse_flag);

#endif /* THERMAL_RADIATOR_H */
