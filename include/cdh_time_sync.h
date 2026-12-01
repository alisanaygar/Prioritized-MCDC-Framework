/**
 * @file cdh_time_sync.h
 * @brief Public API for the cdh_time_sync cFS module.
 */
#ifndef CDH_TIME_SYNC_H
#define CDH_TIME_SYNC_H

#include "cfs_types.h"

int32_t cdh_time_sync_action(int32_t gps_time_valid, int32_t drift_ms, int32_t last_sync_s, int32_t oscillator_stable);

#endif /* CDH_TIME_SYNC_H */
