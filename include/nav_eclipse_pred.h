/**
 * @file nav_eclipse_pred.h
 * @brief Public API for the nav_eclipse_pred cFS module.
 */
#ifndef NAV_ECLIPSE_PRED_H
#define NAV_ECLIPSE_PRED_H

#include "cfs_types.h"

int32_t nav_eclipse_action(int32_t sun_angle_deg, int32_t orbital_period_min, int32_t time_to_eclipse_s, int32_t battery_soc_pct, int32_t payload_active);

#endif /* NAV_ECLIPSE_PRED_H */
