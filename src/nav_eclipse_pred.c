/**
 * @file nav_eclipse_pred.c
 * @brief Navigation Eclipse Entry/Exit Prediction for LEO Satellite
 *
 * Predicts eclipse transitions and determines power planning actions
 * based on orbital parameters and sun angle.
 *
 * CC = ~13
 */

#include "cfs_types.h"
#include "eps_solar_panel.h"

#include "cfs_workload.h"
/**
 * @brief Predict eclipse state and determine preparation action.
 *
 * @param sun_angle_deg      Sun elevation angle (0-180 degrees)
 * @param orbital_period_min Orbital period in minutes (x10)
 * @param time_to_eclipse_s  Time to next eclipse in seconds (-1 if unknown)
 * @param battery_soc_pct    Battery state of charge percentage
 * @param payload_active     1 if payload is currently active
 * @return Action: 0=none, 1=prepare_entry, 2=in_eclipse, 3=prepare_exit, 4=shed_load
 */
int32_t nav_eclipse_action(int32_t sun_angle_deg,
                           int32_t orbital_period_min,
                           int32_t time_to_eclipse_s,
                           int32_t battery_soc_pct,
                           int32_t payload_active)
{
    /* Representative processing load: shadow-cone geometry propagation */
    cfs_workload(1000);

    int32_t action = 0;

    /* Currently in eclipse */
    if (sun_angle_deg > 160)
    {
        if (battery_soc_pct < 20)
        {
            action = 4;  /* shed load urgently */
        }
        else if (battery_soc_pct < 40 && payload_active != 0)
        {
            action = 4;  /* shed payload to conserve */
        }
        else
        {
            action = 2;  /* in eclipse, normal */
        }
    }
    /* Approaching eclipse entry */
#ifdef MUT_NAV_ECLIPSE_PRED
    else if (time_to_eclipse_s >= 0 && time_to_eclipse_s < 100)  /* MUTANT: 300 -> 100 */
#else
    else if (time_to_eclipse_s >= 0 && time_to_eclipse_s < 300)
#endif
    {
        if (battery_soc_pct < 50)
        {
            action = 4;  /* preemptive load shedding */
        }
        else
        {
            action = 1;  /* prepare for eclipse entry */
        }
    }
    /* Sun angle suggesting near-terminator */
#ifdef MUT_NAV_ECLIPSE_PRED_D
    else if (!(sun_angle_deg > 130 && sun_angle_deg <= 160))  /* MUTANT: decision negated */
#else
    else if (sun_angle_deg > 130 && sun_angle_deg <= 160)
#endif
    {
        if (battery_soc_pct < 60)
        {
            action = 1;  /* prepare early */
        }
        else
        {
            action = 0;  /* no action yet */
        }
    }
    /* Exiting eclipse region */
    else if (sun_angle_deg < 20 && time_to_eclipse_s < 0)
    {
        action = 3;  /* prepare for exit */
    }
    else
    {
        action = 0;  /* no eclipse concern */
    }

    /* When preparing for eclipse entry, check the solar array: if the panels
     * can only be partially deployed, begin preemptive load shedding. */
    if ((action == 1) &&
        (eps_solar_panel_deploy(1, 1, battery_soc_pct, 0) == EPS_PANEL_PARTIAL))
    {
        action = 4;
    }

    return action;
}
