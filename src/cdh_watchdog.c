/**
 * @file cdh_watchdog.c
 * @brief CDH Watchdog Timer Decision Logic for LEO Satellite
 *
 * Manages watchdog timeout detection and determines the appropriate
 * reset action based on timeout count, system state, and error history.
 *
 * CC = ~10
 */

#include "cfs_types.h"
#include "fdir_fault_isolate.h"

#include "cfs_workload.h"
/**
 * @brief Determine watchdog reset action.
 *
 * @param timeout_count     Number of consecutive watchdog timeouts
 * @param system_state      Current system state (0=boot, 1=nominal, 2=degraded)
 * @param error_log_full    1 if error log is full
 * @param uptime_seconds    System uptime in seconds
 * @return Reset action (CDH_WDT_RESET_*)
 */
int32_t cdh_watchdog_action(int32_t timeout_count,
                            int32_t system_state,
                            int32_t error_log_full,
                            int32_t uptime_seconds)
{
    /* Representative processing load: watchdog counter comparison */
    cfs_workload(60);

    int32_t action = CDH_WDT_RESET_NONE;

    /* No timeout: normal operation */
    if (timeout_count == 0)
    {
        action = CDH_WDT_RESET_NONE;
    }
    /* First timeout: log and soft reset */
#ifdef MUT_CDH_WATCHDOG_D
    else if (!(timeout_count == 1))  /* MUTANT: decision negated */
#else
    else if (timeout_count == 1)
#endif
    {
        action = CDH_WDT_RESET_SOFT;
    }
    /* Multiple timeouts in boot: hard reset */
#ifdef MUT_CDH_WATCHDOG
    else if (timeout_count <= 3 || system_state == 0)  /* MUTANT: && -> || */
#else
    else if (timeout_count <= 3 && system_state == 0)
#endif
    {
        action = CDH_WDT_RESET_HARD;
    }
    /* Escalating timeouts */
    else if (timeout_count <= 3)
    {
        if (error_log_full != 0 && system_state == 2)
        {
            action = CDH_WDT_RESET_HARD;
        }
        else
        {
            action = CDH_WDT_RESET_SOFT;
        }
    }
    /* Critical: many timeouts */
    else if (timeout_count > 3 && timeout_count <= 10)
    {
        action = CDH_WDT_RESET_HARD;
    }
    /* Ultimate: power cycle */
    else if (timeout_count > 10)
    {
        if (uptime_seconds > 300)
        {
            action = CDH_WDT_RESET_POWER;
        }
        else
        {
            action = CDH_WDT_RESET_HARD;
        }
    }
    else
    {
        action = CDH_WDT_RESET_NONE;
    }

    /* Escalate to FDIR: a persistent watchdog storm is reported as a critical
     * CDH power-subsystem fault. If FDIR commands a power cycle, honour it. */
    if ((timeout_count > 10) &&
        (fdir_determine_action(2, 4, SUBSYS_CDH, 1, 100, 1) == FDIR_ACTION_POWER_CYCLE))
    {
        action = CDH_WDT_RESET_POWER;
    }

    return action;
}
