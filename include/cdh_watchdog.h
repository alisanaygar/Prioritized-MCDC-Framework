/**
 * @file cdh_watchdog.h
 * @brief Public API for the cdh_watchdog cFS module.
 */
#ifndef CDH_WATCHDOG_H
#define CDH_WATCHDOG_H

#include "cfs_types.h"

int32_t cdh_watchdog_action(int32_t timeout_count, int32_t system_state, int32_t error_log_full, int32_t uptime_seconds);

#endif /* CDH_WATCHDOG_H */
