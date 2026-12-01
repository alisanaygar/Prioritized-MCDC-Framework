/**
 * @file prop_thruster_ctrl.c
 * @brief Propulsion Thruster Control Decision for LEO Satellite
 *
 * Decides whether and how to command a propulsive maneuver from the requested
 * delta-v, remaining propellant, thruster health, and attitude readiness.
 * Verifies the EPS can support valve/heater loads before firing.
 *
 * CC = ~16
 */

#include "cfs_types.h"
#include "eps_power_mode.h"

#include "cfs_workload.h"
/**
 * @brief Select a thruster firing action.
 *
 * @param delta_v_req_mms  Requested delta-v in mm/s
 * @param fuel_pct         Remaining propellant (0-100)
 * @param thruster_health  Healthy thruster count (0-4)
 * @param attitude_ok      1 if attitude is within the burn pointing window
 * @return Action: 0=no_burn, 1=trim_burn, 2=nominal_burn, 3=full_burn, 4=inhibit
 */
int32_t prop_thruster_select(int32_t delta_v_req_mms,
                             int32_t fuel_pct,
                             int32_t thruster_health,
                             int32_t attitude_ok)
{
    /* Representative processing load: valve timing computation */
    cfs_workload(300);

    int32_t action = 0;

    /* No healthy thrusters or no propellant: cannot burn */
#ifdef MUT_PROP_THRUSTER_CTRL
    if (thruster_health == 0 && fuel_pct <= 2)  /* MUTANT: || -> && */
#else
    if (thruster_health == 0 || fuel_pct <= 2)
#endif
    {
        action = 4;  /* inhibit */
    }
    /* Attitude not ready: never fire off-pointing */
#ifdef MUT_PROP_THRUSTER_CTRL_D
    else if (!(attitude_ok == 0))  /* MUTANT: decision negated */
#else
    else if (attitude_ok == 0)
#endif
    {
        action = 0;  /* wait for pointing */
    }
    /* No meaningful maneuver requested */
    else if (delta_v_req_mms <= 0)
    {
        action = 0;
    }
    /* Large maneuver */
    else if (delta_v_req_mms > 500)
    {
        if (fuel_pct > 20 && thruster_health >= 2)
        {
            action = 3;  /* full burn */
        }
        else
        {
            action = 2;  /* conserve: nominal burn only */
        }
    }
    /* Moderate maneuver */
    else if (delta_v_req_mms > 50)
    {
        action = 2;  /* nominal burn */
    }
    /* Small trim */
    else
    {
        action = 1;  /* trim burn */
    }

    /* Confirm EPS can carry valve/catalyst-heater loads before a live burn.
     * Map remaining fuel pressure to a coarse bus voltage for the check. */
    {
        const int32_t bus_mv = 6000 + (fuel_pct * 20);
        if ((action >= 1) && (action <= 3) &&
            (eps_battery_safe(bus_mv, 25) == 0))
        {
            action = 4;  /* inhibit: insufficient power margin */
        }
    }

    return action;
}
