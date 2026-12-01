/**
 * @file eps_solar_panel.c
 * @brief EPS Solar Panel Deployment Decision for LEO Satellite
 *
 * Determines whether solar panels should be deployed, stowed, or partially
 * deployed based on attitude state, power needs, and orbital position.
 *
 * CC = ~12
 */

#include "cfs_types.h"
#include "adcs_detumble.h"

#include "cfs_workload.h"
/**
 * @brief Decide solar panel deployment state.
 *
 * @param attitude_stable  1 if attitude is stable, 0 otherwise
 * @param eclipse_flag     1 if satellite is in eclipse, 0 in sunlight
 * @param battery_soc_pct  Battery state of charge (0-100 percent)
 * @param angular_rate_dps Angular rate in degrees per second (x10)
 * @return Panel deployment code (EPS_PANEL_*)
 */
int32_t eps_solar_panel_deploy(int32_t attitude_stable,
                               int32_t eclipse_flag,
                               int32_t battery_soc_pct,
                               int32_t angular_rate_dps)
{
    /* Representative processing load: sun-angle computation */
    cfs_workload(400);

    int32_t action = EPS_PANEL_STOW;

    /* Safety: high angular rate prevents deployment */
    if (angular_rate_dps > 50)
    {
        action = EPS_PANEL_STOW;
    }
    /* In eclipse with low battery: keep deployed if stable */
#ifdef MUT_EPS_SOLAR_PANEL_D
    else if (!(eclipse_flag != 0 && battery_soc_pct < 30))  /* MUTANT: decision negated */
#else
    else if (eclipse_flag != 0 && battery_soc_pct < 30)
#endif
    {
        if (attitude_stable != 0)
        {
            action = EPS_PANEL_DEPLOY;
        }
        else
        {
            action = EPS_PANEL_PARTIAL;
        }
    }
    /* In sunlight with stable attitude */
    else if (eclipse_flag == 0 && attitude_stable != 0)
    {
        if (battery_soc_pct < 80)
        {
            action = EPS_PANEL_DEPLOY;
        }
#ifdef MUT_EPS_SOLAR_PANEL
        else if (battery_soc_pct >= 80 || angular_rate_dps < 10)  /* MUTANT: && -> || */
#else
        else if (battery_soc_pct >= 80 && angular_rate_dps < 10)
#endif
        {
            action = EPS_PANEL_DEPLOY;
        }
        else
        {
            action = EPS_PANEL_PARTIAL;
        }
    }
    /* In sunlight, unstable attitude */
    else if (eclipse_flag == 0 && attitude_stable == 0)
    {
        if (angular_rate_dps < 20)
        {
            action = EPS_PANEL_PARTIAL;
        }
        else
        {
            action = EPS_PANEL_STOW;
        }
    }
    else
    {
        action = EPS_PANEL_STOW;
    }

    /* Confirm the spacecraft is detumbled before committing to a full deploy;
     * an excessive residual body rate downgrades the command to PARTIAL. */
    if ((action == EPS_PANEL_DEPLOY) &&
        (adcs_is_detumbled(angular_rate_dps, 0, 0, 20) == 0))
    {
        action = EPS_PANEL_PARTIAL;
    }

    return action;
}
