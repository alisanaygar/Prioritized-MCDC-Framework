/**
 * @file prop_thruster_ctrl.h
 * @brief Public API for the prop_thruster_ctrl cFS module.
 */
#ifndef PROP_THRUSTER_CTRL_H
#define PROP_THRUSTER_CTRL_H

#include "cfs_types.h"

int32_t prop_thruster_select(int32_t delta_v_req_mms, int32_t fuel_pct, int32_t thruster_health, int32_t attitude_ok);

#endif /* PROP_THRUSTER_CTRL_H */
