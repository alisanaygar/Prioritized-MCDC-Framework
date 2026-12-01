/**
 * @file cdh_time_sync.c
 * @brief CDH Onboard Clock Synchronization Decision for LEO Satellite
 *
 * Decides how to discipline the spacecraft clock from the GPS time source,
 * accounting for measured drift, time since last sync, and oscillator
 * stability. Cross-checks the drift against FDIR telemetry limits.
 *
 * CC = ~14
 */

#include "cfs_types.h"
#include "fdir_fault_isolate.h"

#include "cfs_workload.h"
/**
 * @brief Determine clock synchronization action.
 *
 * @param gps_time_valid   1 if a GPS time solution is available
 * @param drift_ms         Measured clock drift in milliseconds (signed)
 * @param last_sync_s      Seconds since the last successful sync
 * @param oscillator_stable 1 if the local oscillator is within spec
 * @return Action: 0=hold, 1=slew_adjust, 2=step_set, 3=freewheel, 4=flag_fault
 */
int32_t cdh_time_sync_action(int32_t gps_time_valid,
                             int32_t drift_ms,
                             int32_t last_sync_s,
                             int32_t oscillator_stable)
{
    /* Representative processing load: clock drift filter update */
    cfs_workload(450);

    int32_t action = 0;
    int32_t abs_drift = (drift_ms < 0) ? -drift_ms : drift_ms;

    /* No GPS time: coast on the local oscillator */
    if (gps_time_valid == 0)
    {
#ifdef MUT_CDH_TIME_SYNC_D
        if (!(oscillator_stable != 0 && last_sync_s < 3600))  /* MUTANT: decision negated */
#else
        if (oscillator_stable != 0 && last_sync_s < 3600)
#endif
        {
            action = 3;  /* freewheel: trust the oscillator */
        }
        else
        {
            action = 4;  /* stale and drifting: flag for FDIR */
        }
    }
    /* Large offset: step the clock */
    else if (abs_drift > 500)
    {
        action = 2;  /* step set */
    }
    /* Moderate offset: slew gently */
    else if (abs_drift > 20)
    {
#ifdef MUT_CDH_TIME_SYNC
        if (oscillator_stable == 0)  /* MUTANT: != -> == */
#else
        if (oscillator_stable != 0)
#endif
        {
            action = 1;  /* slew adjust */
        }
        else
        {
            action = 2;  /* unstable clock: step instead */
        }
    }
    /* Well disciplined */
    else
    {
        action = 0;  /* hold */
    }

    /* Escalate to a fault flag if the drift is far outside the allowed band. */
    if ((fdir_check_threshold(abs_drift, 0, 500, 0, 100) >= 3) && (action < 4))
    {
        action = 4;
    }

    return action;
}
