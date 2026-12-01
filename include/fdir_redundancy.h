/**
 * @file fdir_redundancy.h
 * @brief Public API for the fdir_redundancy cFS module.
 */
#ifndef FDIR_REDUNDANCY_H
#define FDIR_REDUNDANCY_H

#include "cfs_types.h"

int32_t fdir_redundancy_switch(int32_t unit_a_health, int32_t unit_b_health, int32_t current_unit, int32_t switchover_count);

#endif /* FDIR_REDUNDANCY_H */
