/**
 * @file thermal_louver.c
 * @brief Thermal Louver Positioning Decision for LEO Satellite
 *
 * Sets a passive radiator louver position from internal and external
 * temperatures and the current power mode. Falls back safely if the
 * louver mechanism is reported stuck.
 *
 * CC = ~14
 */

#include "cfs_types.h"
#include "fdir_fault_isolate.h"

#include "cfs_workload.h"
/**
 * @brief Choose a louver position.
 *
 * @param internal_temp_c  Internal bay temperature (x10 degrees C)
 * @param external_temp_c  External skin temperature (x10 degrees C)
 * @param power_mode       EPS power mode (EPS_MODE_*)
 * @param louver_stuck     1 if the louver actuator is jammed
 * @return Position: 0=closed, 1=quarter, 2=half, 3=full_open, 4=hold_last
 */
int32_t thermal_louver_position(int32_t internal_temp_c,
                                int32_t external_temp_c,
                                int32_t power_mode,
                                int32_t louver_stuck)
{
    /* Representative processing load: louver actuator model */
    cfs_workload(300);

    int32_t position = 0;

    /* Stuck actuator: cannot move, report hold */
    if (louver_stuck != 0)
    {
        position = 4;  /* hold last commanded */
    }
    /* Very hot bay: dump heat */
    else if (internal_temp_c > 350)
    {
#ifdef MUT_THERMAL_LOUVER
        if (external_temp_c > internal_temp_c)  /* MUTANT: < -> > */
#else
        if (external_temp_c < internal_temp_c)
#endif
        {
            position = 3;  /* full open, environment is a heat sink */
        }
        else
        {
            position = 2;  /* half: limited benefit */
        }
    }
    /* Warm bay */
    else if (internal_temp_c > 250)
    {
#ifdef MUT_THERMAL_LOUVER_D
        if (!(power_mode == EPS_MODE_SAFE || power_mode == EPS_MODE_CRITICAL))  /* MUTANT: decision negated */
#else
        if (power_mode == EPS_MODE_SAFE || power_mode == EPS_MODE_CRITICAL)
#endif
        {
            position = 1;  /* conserve heat under power stress */
        }
        else
        {
            position = 2;
        }
    }
    /* Cold bay: keep heat in */
    else if (internal_temp_c < 100)
    {
        position = 0;  /* closed */
    }
    else
    {
        position = 1;  /* nominal quarter open */
    }

    /* Sanity-check the internal sensor: a wild reading forces full open as a
     * conservative safe state (unless the actuator is already stuck). */
    if ((louver_stuck == 0) &&
        (fdir_check_threshold(internal_temp_c, -100, 400, 0, 100) >= 3) &&
        (position < 3))
    {
        position = 3;
    }

    return position;
}
