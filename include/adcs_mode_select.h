/**
 * @file adcs_mode_select.h
 * @brief Public API for the adcs_mode_select cFS module.
 */
#ifndef ADCS_MODE_SELECT_H
#define ADCS_MODE_SELECT_H

#include "cfs_types.h"

int32_t adcs_select_sensor_mode(int32_t sun_sensor_valid, int32_t mag_sensor_valid, int32_t star_tracker_valid, int32_t eclipse_flag, int32_t pointing_req);
int32_t adcs_select_control_mode(int32_t detumbled, int32_t sun_available, int32_t target_in_view);

#endif /* ADCS_MODE_SELECT_H */
