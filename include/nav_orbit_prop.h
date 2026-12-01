/**
 * @file nav_orbit_prop.h
 * @brief Public API for the nav_orbit_prop cFS module.
 */
#ifndef NAV_ORBIT_PROP_H
#define NAV_ORBIT_PROP_H

#include "cfs_types.h"

int32_t nav_select_prop_mode(int32_t gps_fix_quality, int32_t gps_satellites, int32_t time_since_fix, int32_t imu_valid, int32_t tle_age_hours);

#endif /* NAV_ORBIT_PROP_H */
