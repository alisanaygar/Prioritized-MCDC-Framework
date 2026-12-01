/**
 * @file obc_health_mon.h
 * @brief Public API for the obc_health_mon cFS module.
 */
#ifndef OBC_HEALTH_MON_H
#define OBC_HEALTH_MON_H

#include "cfs_types.h"

int32_t obc_system_alarm(int32_t cpu_temp_c, int32_t cpu_usage_pct, int32_t memory_free_kb, int32_t bus_errors, int32_t uptime_hours, int32_t reboot_count);
int32_t obc_subsystem_alive(int32_t heartbeat_age_ms, int32_t max_age_ms, int32_t consecutive_miss);

#endif /* OBC_HEALTH_MON_H */
