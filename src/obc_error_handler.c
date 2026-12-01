/**
 * @file obc_error_handler.c
 * @brief OBC Error Classification and Recovery for LEO Satellite
 *
 * Classifies system errors by severity and determines the appropriate
 * recovery action. Inspired by NASA cFS Executive Services (ES) error
 * handling patterns.
 *
 * CC = ~16
 */

#include "cfs_types.h"
#include "fdir_fault_isolate.h"

#include "cfs_workload.h"
/**
 * @brief Classify error and determine recovery action.
 *
 * @param error_code       Error code (0-999)
 * @param error_subsystem  Originating subsystem (SUBSYS_*)
 * @param error_count      Number of occurrences of this error
 * @param system_degraded  1 if system is already in degraded state
 * @param auto_recovery    1 if automatic recovery is enabled
 * @return Recovery action: 0=ignore, 1=log, 2=restart_app, 3=restart_subsystem, 4=safe_mode
 */
int32_t obc_classify_error(int32_t error_code,
                           int32_t error_subsystem,
                           int32_t error_count,
                           int32_t system_degraded,
                           int32_t auto_recovery)
{
    /* Representative processing load: error record classification */
    cfs_workload(100);

    int32_t action = 0;

    /* Critical errors (>= 900): immediate action */
#ifdef MUT_OBC_ERROR_HANDLER_D
    if (!(error_code >= 900))  /* MUTANT: decision negated */
#else
    if (error_code >= 900)
#endif
    {
        if (system_degraded != 0)
        {
            action = 4;  /* safe mode */
        }
        else if (auto_recovery != 0)
        {
            action = 3;  /* restart subsystem */
        }
        else
        {
            action = 1;  /* log only */
        }
    }
    /* Severe errors (500-899) */
    else if (error_code >= 500)
    {
#ifdef MUT_OBC_ERROR_HANDLER
        if (error_count > 5 || auto_recovery != 0)  /* MUTANT: && -> || */
#else
        if (error_count > 5 && auto_recovery != 0)
#endif
        {
            action = 3;  /* restart subsystem */
        }
        else if (error_count > 3)
        {
            action = 2;  /* restart application */
        }
        else
        {
            action = 1;  /* log */
        }
    }
    /* Moderate errors (200-499) */
    else if (error_code >= 200)
    {
        if (error_subsystem == SUBSYS_ADCS || error_subsystem == SUBSYS_EPS)
        {
            /* Safety-critical subsystems: escalate faster */
            if (error_count > 3)
            {
                action = 2;  /* restart app */
            }
            else
            {
                action = 1;  /* log */
            }
        }
        else
        {
            if (error_count > 10)
            {
                action = 2;  /* restart app */
            }
            else
            {
                action = 1;  /* log */
            }
        }
    }
    /* Minor errors (1-199) */
    else if (error_code >= 1)
    {
        action = 1;  /* log */
    }
    /* No error */
    else
    {
        action = 0;  /* ignore */
    }

    /* Corroborate with FDIR: a recurrence count well beyond the acceptable
     * band promotes a mere log into an application restart. */
    if ((fdir_check_threshold(error_count, 0, 10, 0, 5) >= 3) && (action < 2))
    {
        action = 2;
    }

    return action;
}
