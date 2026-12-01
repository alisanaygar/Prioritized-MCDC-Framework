/**
 * @file cdh_memory_scrub.c
 * @brief CDH Memory Scrubbing Scheduler for LEO Satellite
 *
 * Decides when and how to perform memory scrubbing to detect and correct
 * radiation-induced bit flips (SEUs) in the on-board computer memory.
 * Essential for LEO satellites traversing the South Atlantic Anomaly (SAA).
 *
 * CC = ~13
 */

#include "cfs_types.h"
#include "fdir_fault_isolate.h"

#include "cfs_workload.h"
/**
 * @brief Determine memory scrub action.
 *
 * @param seu_count        Single Event Upset count since last scrub
 * @param time_since_scrub Time since last scrub in seconds
 * @param in_saa           1 if satellite is in South Atlantic Anomaly
 * @param cpu_load_pct     CPU load percentage (0-100)
 * @param critical_task    1 if critical task is running
 * @return Scrub action: 0=skip, 1=background, 2=immediate, 3=deep_scrub
 */
int32_t cdh_memory_scrub_action(int32_t seu_count,
                                int32_t time_since_scrub,
                                int32_t in_saa,
                                int32_t cpu_load_pct,
                                int32_t critical_task)
{
    /* Representative processing load: EDAC sweep over memory page */
    cfs_workload(900);

    int32_t action = 0;

    /* High SEU count: immediate scrub regardless */
    if (seu_count > 50)
    {
#ifdef MUT_CDH_MEMORY_SCRUB
        if (critical_task == 0)  /* MUTANT: != -> == */
#else
        if (critical_task != 0)
#endif
        {
            action = 1;  /* background if critical task */
        }
        else
        {
            action = 2;  /* immediate */
        }
    }
    /* In SAA: enhanced scrubbing */
    else if (in_saa != 0 && seu_count > 10)
    {
        if (cpu_load_pct < 50)
        {
            action = 2;  /* immediate */
        }
        else
        {
            action = 1;  /* background */
        }
    }
    /* Periodic scrub based on time */
    else if (time_since_scrub > 3600)
    {
        if (cpu_load_pct < 70 && critical_task == 0)
        {
            action = 3;  /* deep scrub */
        }
#ifdef MUT_CDH_MEMORY_SCRUB_D
        else if (!(cpu_load_pct < 90))  /* MUTANT: decision negated */
#else
        else if (cpu_load_pct < 90)
#endif
        {
            action = 1;  /* background */
        }
        else
        {
            action = 0;  /* defer */
        }
    }
    /* Minor SEU with moderate interval */
    else if (seu_count > 5 && time_since_scrub > 600)
    {
        action = 1;  /* background */
    }
    else
    {
        action = 0;  /* skip */
    }

    /* Treat the SEU count as an FDIR telemetry channel: a count far above the
     * acceptable band forces at least an immediate scrub. */
    if ((fdir_check_threshold(seu_count, 0, 50, 0, 100) >= 3) && (action < 2))
    {
        action = 2;
    }

    return action;
}
