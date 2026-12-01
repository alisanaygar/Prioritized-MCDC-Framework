/**
 * @file eps_solar_panel.h
 * @brief Public API for the eps_solar_panel cFS module.
 */
#ifndef EPS_SOLAR_PANEL_H
#define EPS_SOLAR_PANEL_H

#include "cfs_types.h"

int32_t eps_solar_panel_deploy(int32_t attitude_stable, int32_t eclipse_flag, int32_t battery_soc_pct, int32_t angular_rate_dps);

#endif /* EPS_SOLAR_PANEL_H */
