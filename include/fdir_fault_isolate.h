/**
 * @file fdir_fault_isolate.h
 * @brief Public API for the fdir_fault_isolate cFS module.
 */
#ifndef FDIR_FAULT_ISOLATE_H
#define FDIR_FAULT_ISOLATE_H

#include "cfs_types.h"

int32_t fdir_determine_action(int32_t fault_type, int32_t fault_severity, int32_t subsystem_id, int32_t redundancy_avail, int32_t fault_persist_s, int32_t auto_recover);
int32_t fdir_check_threshold(int32_t value, int32_t lower_limit, int32_t upper_limit, int32_t rate_of_change, int32_t max_rate);

#endif /* FDIR_FAULT_ISOLATE_H */
