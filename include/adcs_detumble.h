/**
 * @file adcs_detumble.h
 * @brief Public API for the adcs_detumble cFS module.
 */
#ifndef ADCS_DETUMBLE_H
#define ADCS_DETUMBLE_H

#include "cfs_types.h"

int32_t adcs_detumble_torque(int32_t rate_x_dps, int32_t rate_y_dps, int32_t rate_z_dps, int32_t mag_field_valid);
int32_t adcs_is_detumbled(int32_t rate_x, int32_t rate_y, int32_t rate_z, int32_t threshold);

#endif /* ADCS_DETUMBLE_H */
