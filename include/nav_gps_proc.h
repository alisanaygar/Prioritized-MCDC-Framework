/**
 * @file nav_gps_proc.h
 * @brief Public API for the nav_gps_proc cFS module.
 */
#ifndef NAV_GPS_PROC_H
#define NAV_GPS_PROC_H

#include "cfs_types.h"

int32_t nav_gps_process(int32_t fix_type, int32_t hdop_x10, int32_t num_sats, int32_t velocity_valid);

#endif /* NAV_GPS_PROC_H */
