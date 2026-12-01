/**
 * @file cdh_memory_scrub.h
 * @brief Public API for the cdh_memory_scrub cFS module.
 */
#ifndef CDH_MEMORY_SCRUB_H
#define CDH_MEMORY_SCRUB_H

#include "cfs_types.h"

int32_t cdh_memory_scrub_action(int32_t seu_count, int32_t time_since_scrub, int32_t in_saa, int32_t cpu_load_pct, int32_t critical_task);

#endif /* CDH_MEMORY_SCRUB_H */
