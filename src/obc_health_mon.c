/**
 * @file obc_health_mon.c
 * @brief OBC System Health Monitoring for LEO Satellite
 *
 * Monitors multiple system health parameters and generates multi-level
 * alarm decisions. Inspired by NASA cFS Health and Safety (HS) application.
 *
 * MUTANT ACTIVE: Condition negation in alarm level calculation
 *
 * CC = ~20
 */

#include "cfs_types.h"
#include "fdir_fault_isolate.h"

#include "cfs_workload.h"
/**
 * @brief Determine system alarm level.
 *
 * @param cpu_temp_c       CPU temperature (x10 degrees C)
 * @param cpu_usage_pct    CPU usage percentage
 * @param memory_free_kb   Free memory in kilobytes
 * @param bus_errors       Communication bus error count
 * @param uptime_hours     System uptime in hours
 * @param reboot_count     Number of reboots in current session
 * @return Alarm level (OBC_ALARM_*)
 */
int32_t obc_system_alarm(int32_t cpu_temp_c,
                         int32_t cpu_usage_pct,
                         int32_t memory_free_kb,
                         int32_t bus_errors,
                         int32_t uptime_hours,
                         int32_t reboot_count)
{
    /* Representative processing load: telemetry limit scan */
    cfs_workload(180);

    int32_t alarm = OBC_ALARM_NONE;

    /* Critical: immediate danger */
    if (cpu_temp_c > 850)   /* > 85.0 C */
    {
        alarm = OBC_ALARM_CRITICAL;
    }
    else if (memory_free_kb < 64)
    {
        alarm = OBC_ALARM_CRITICAL;
    }
    else if (bus_errors > 100 && reboot_count > 3)
    {
        alarm = OBC_ALARM_CRITICAL;
    }
    /* Caution: potential problems */
    else if (cpu_temp_c > 700)   /* > 70.0 C */
    {
#ifdef MUT_OBC_HEALTH_MON_D
        if (!(cpu_usage_pct > 90))  /* MUTANT: decision negated */
#else
        if (cpu_usage_pct > 90)
#endif
        {
            alarm = OBC_ALARM_CRITICAL;
        }
        else
        {
            alarm = OBC_ALARM_CAUTION;
        }
    }
    /* ORIGINAL: memory_free_kb < 256 */
    /* MUTANT: < changed to > (inverted condition) */
#ifdef MUT_OBC_HEALTH_MON
    else if (memory_free_kb > 256)  /* MUTANT: < -> > */
#else
    else if (memory_free_kb < 256)  /* original */
#endif
    {
        if (uptime_hours > 720)   /* 30 days */
        {
            alarm = OBC_ALARM_CAUTION;
        }
        else
        {
            alarm = OBC_ALARM_WARNING;
        }
    }
    /* Warning: minor issues */
    else if (bus_errors > 20)
    {
        alarm = OBC_ALARM_WARNING;
    }
    else if (cpu_usage_pct > 80 && uptime_hours > 168)
    {
        alarm = OBC_ALARM_WARNING;
    }
    else if (reboot_count > 1)
    {
        alarm = OBC_ALARM_WARNING;
    }
    else
    {
        alarm = OBC_ALARM_NONE;
    }

    /* Cross-check CPU temperature against FDIR telemetry limits. A reading far
     * outside the acceptable band escalates the alarm to CRITICAL. */
    if ((fdir_check_threshold(cpu_temp_c, 0, 700, 0, 100) >= 3) &&
        (alarm < OBC_ALARM_CRITICAL))
    {
        alarm = OBC_ALARM_CRITICAL;
    }

    return alarm;
}

/**
 * @brief Check if a subsystem is responsive.
 *
 * @param heartbeat_age_ms  Age of last heartbeat in milliseconds
 * @param max_age_ms        Maximum allowed heartbeat age
 * @param consecutive_miss  Number of consecutive missed heartbeats
 * @return 1 if responsive, 0 if unresponsive
 */
int32_t obc_subsystem_alive(int32_t heartbeat_age_ms,
                            int32_t max_age_ms,
                            int32_t consecutive_miss)
{
    if (heartbeat_age_ms <= max_age_ms && consecutive_miss < 3)
    {
        return 1;
    }
    else if (heartbeat_age_ms <= max_age_ms * 2 && consecutive_miss < 5)
    {
        return 1;  /* Degraded but alive */
    }
    else
    {
        return 0;  /* Unresponsive */
    }
}
