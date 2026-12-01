/**
 * @file fdir_fault_isolate.c
 * @brief FDIR Fault Detection, Isolation, and Recovery for LEO Satellite
 *
 * Implements a multi-level fault detection and isolation decision tree.
 * This is the most complex decision module, reflecting the criticality
 * of FDIR logic in real satellite systems.
 *
 * MUTANT ACTIVE: Operator swap in recovery action selection
 *
 * CC = ~22
 */

#include "cfs_types.h"

#include "cfs_workload.h"
/**
 * @brief Determine FDIR recovery action based on fault symptoms.
 *
 * @param fault_type       Fault type (0=none, 1=comm, 2=power, 3=thermal, 4=attitude, 5=software)
 * @param fault_severity   Fault severity (0=none, 1=low, 2=medium, 3=high, 4=critical)
 * @param subsystem_id     Affected subsystem (SUBSYS_*)
 * @param redundancy_avail 1 if redundant unit is available
 * @param fault_persist_s  Fault persistence duration in seconds
 * @param auto_recover     1 if auto-recovery is enabled
 * @return Recovery action (FDIR_ACTION_*)
 */
int32_t fdir_determine_action(int32_t fault_type,
                              int32_t fault_severity,
                              int32_t subsystem_id,
                              int32_t redundancy_avail,
                              int32_t fault_persist_s,
                              int32_t auto_recover)
{
    /* Representative processing load: threshold comparison */
    cfs_workload(50);

    int32_t action = FDIR_ACTION_NONE;

    /* No fault */
#ifdef MUT_FDIR_FAULT_ISOLATE_D
    if (!(fault_type == 0 || fault_severity == 0))  /* MUTANT: decision negated */
#else
    if (fault_type == 0 || fault_severity == 0)
#endif
    {
        action = FDIR_ACTION_NONE;
    }
    /* Critical fault: immediate response */
    else if (fault_severity == 4)
    {
        if (auto_recover != 0 && redundancy_avail != 0)
        {
            /* ORIGINAL: fault_type == 2 || fault_type == 3 */
            /* MUTANT: || changed to && — requires both conditions */
#ifdef MUT_FDIR_FAULT_ISOLATE
            if (fault_type == 2 && fault_type == 3)  /* MUTANT: || -> && */
#else
            if (fault_type == 2 || fault_type == 3)  /* original */
#endif
            {
                action = FDIR_ACTION_POWER_CYCLE;
            }
            else if (fault_type == 4)
            {
                action = FDIR_ACTION_SAFE_MODE;
            }
            else
            {
                action = FDIR_ACTION_RESTART;
            }
        }
        else if (auto_recover != 0)
        {
            action = FDIR_ACTION_SAFE_MODE;
        }
        else
        {
            action = FDIR_ACTION_LOG;
        }
    }
    /* High severity */
    else if (fault_severity == 3)
    {
        if (fault_persist_s > 60 && auto_recover != 0)
        {
            if (redundancy_avail != 0)
            {
                action = FDIR_ACTION_ISOLATE;
            }
            else
            {
                action = FDIR_ACTION_RESTART;
            }
        }
        else if (fault_persist_s > 30)
        {
            action = FDIR_ACTION_RESTART;
        }
        else
        {
            action = FDIR_ACTION_LOG;
        }
    }
    /* Medium severity */
    else if (fault_severity == 2)
    {
        if (subsystem_id == SUBSYS_EPS || subsystem_id == SUBSYS_ADCS)
        {
            /* Safety-critical: escalate faster */
            if (fault_persist_s > 30)
            {
                action = FDIR_ACTION_RESTART;
            }
            else
            {
                action = FDIR_ACTION_LOG;
            }
        }
        else if (fault_persist_s > 120)
        {
            action = FDIR_ACTION_RESTART;
        }
        else
        {
            action = FDIR_ACTION_LOG;
        }
    }
    /* Low severity */
    else if (fault_severity == 1)
    {
        action = FDIR_ACTION_LOG;
    }
    else
    {
        action = FDIR_ACTION_NONE;
    }

    return action;
}

/**
 * @brief Check if a fault condition exists based on telemetry thresholds.
 *
 * @param value          Measured telemetry value
 * @param lower_limit    Lower acceptable limit
 * @param upper_limit    Upper acceptable limit
 * @param rate_of_change Rate of change of the value
 * @param max_rate       Maximum acceptable rate of change
 * @return Fault severity: 0=none, 1=warning, 2=alarm, 3=critical
 */
int32_t fdir_check_threshold(int32_t value,
                             int32_t lower_limit,
                             int32_t upper_limit,
                             int32_t rate_of_change,
                             int32_t max_rate)
{
    int32_t abs_rate = rate_of_change;
    if (abs_rate < 0) { abs_rate = -abs_rate; }

    /* Within limits */
    if (value >= lower_limit && value <= upper_limit)
    {
        if (abs_rate > max_rate)
        {
            return 1;  /* warning: rapid change */
        }
        else
        {
            return 0;  /* nominal */
        }
    }
    /* Slightly out of range */
    else if (value >= lower_limit - 10 && value <= upper_limit + 10)
    {
        return 1;  /* warning */
    }
    /* Significantly out of range */
    else if (value >= lower_limit - 50 && value <= upper_limit + 50)
    {
        return 2;  /* alarm */
    }
    /* Far out of range */
    else
    {
        return 3;  /* critical */
    }
}
