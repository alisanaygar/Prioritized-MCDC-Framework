/**
 * @file eps_battery_charge.h
 * @brief Public API for the eps_battery_charge cFS module.
 */
#ifndef EPS_BATTERY_CHARGE_H
#define EPS_BATTERY_CHARGE_H

#include "cfs_types.h"

int32_t eps_charge_control(int32_t soc_pct, int32_t batt_temp_c, int32_t sun_available, int32_t charge_current_ma);

#endif /* EPS_BATTERY_CHARGE_H */
