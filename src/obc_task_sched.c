/**
 * @file obc_task_sched.c
 * @brief OBC Task Scheduling Priority for LEO Satellite
 *
 * Determines task execution priority based on deadlines, resource
 * requirements, and system state. Implements a priority-based scheduler
 * inspired by NASA cFS scheduler (SCH) application.
 *
 * CC = ~17
 */

#include "cfs_types.h"
#include "obc_health_mon.h"

#include "cfs_workload.h"
/**
 * @brief Calculate task execution priority.
 *
 * @param task_deadline_ms  Task deadline in milliseconds
 * @param task_period_ms    Task period in milliseconds
 * @param cpu_usage_pct     Current CPU usage percentage
 * @param memory_free_kb    Free memory in kilobytes
 * @param task_type         Task type: 0=housekeeping, 1=telemetry, 2=control, 3=payload
 * @param missed_deadlines  Count of missed deadlines for this task
 * @return Priority score: 0=skip, 1=low, 2=medium, 3=high, 4=critical
 */
int32_t obc_task_priority(int32_t task_deadline_ms,
                          int32_t task_period_ms,
                          int32_t cpu_usage_pct,
                          int32_t memory_free_kb,
                          int32_t task_type,
                          int32_t missed_deadlines)
{
    /* Representative processing load: schedule table scan */
    cfs_workload(200);

    int32_t priority = 0;

    /* Control tasks are always critical */
    if (task_type == 2)
    {
#ifdef MUT_OBC_TASK_SCHED
        if (task_deadline_ms > 100)  /* MUTANT: < -> > */
#else
        if (task_deadline_ms < 100)
#endif
        {
            priority = 4;  /* critical */
        }
        else
        {
            priority = 3;  /* high */
        }
    }
    /* Telemetry tasks */
#ifdef MUT_OBC_TASK_SCHED_D
    else if (!(task_type == 1))  /* MUTANT: decision negated */
#else
    else if (task_type == 1)
#endif
    {
        if (missed_deadlines > 3)
        {
            priority = 3;  /* promote to high */
        }
        else if (task_deadline_ms < task_period_ms / 2)
        {
            priority = 2;  /* medium: approaching deadline */
        }
        else
        {
            priority = 1;  /* low */
        }
    }
    /* Payload tasks */
    else if (task_type == 3)
    {
        if (cpu_usage_pct > 80)
        {
            priority = 0;  /* skip under high load */
        }
        else if (memory_free_kb < 512)
        {
            priority = 0;  /* skip if low memory */
        }
        else if (missed_deadlines > 5)
        {
            priority = 2;  /* promote */
        }
        else
        {
            priority = 1;  /* low */
        }
    }
    /* Housekeeping tasks */
    else if (task_type == 0)
    {
        if (cpu_usage_pct > 90)
        {
            priority = 0;  /* defer */
        }
        else if (task_deadline_ms < 50)
        {
            priority = 2;  /* urgent housekeeping */
        }
        else
        {
            priority = 1;  /* low */
        }
    }
    else
    {
        priority = 0;  /* unknown type */
    }

    /* If a task has missed enough deadlines that the health monitor no longer
     * considers it responsive, de-rate it by one priority level. */
    if ((priority > 1) && (obc_subsystem_alive(200, 512, missed_deadlines) == 0))
    {
        priority = priority - 1;
    }

    return priority;
}
