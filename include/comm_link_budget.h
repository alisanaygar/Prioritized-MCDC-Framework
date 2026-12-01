/**
 * @file comm_link_budget.h
 * @brief Public API for the comm_link_budget cFS module.
 */
#ifndef COMM_LINK_BUDGET_H
#define COMM_LINK_BUDGET_H

#include "cfs_types.h"

int32_t comm_select_antenna(int32_t elevation_deg, int32_t signal_dbm, int32_t data_rate_kbps, int32_t rain_fade_db, int32_t gs_available);
int32_t comm_link_viable(int32_t signal_dbm, int32_t noise_dbm, int32_t required_snr);

#endif /* COMM_LINK_BUDGET_H */
