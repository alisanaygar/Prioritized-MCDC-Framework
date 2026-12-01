/**
 * @file obc_task_sched.h
 * @brief Public API for the obc_task_sched cFS module.
 */
#ifndef OBC_TASK_SCHED_H
#define OBC_TASK_SCHED_H

#include "cfs_types.h"

int32_t obc_task_priority(int32_t task_deadline_ms, int32_t task_period_ms, int32_t cpu_usage_pct, int32_t memory_free_kb, int32_t task_type, int32_t missed_deadlines);

#endif /* OBC_TASK_SCHED_H */
