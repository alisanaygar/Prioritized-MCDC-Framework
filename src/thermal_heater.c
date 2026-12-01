/**
 * @file thermal_heater.c
 * @brief Thermal Heater Control with Hysteresis for LEO Satellite
 *
 * Controls heater elements based on temperature readings with hysteresis
 * to prevent rapid on/off cycling. Manages zone priorities for power
 * constrained operation.
 *
 * MUTANT ACTIVE: && changed to || in hysteresis check
 *
 * CC = ~14
 */

#include "cfs_types.h"
#include "fdir_fault_isolate.h"

#include "cfs_workload.h"
/**
 * @brief Determine heater action for a thermal zone.
 *
 * @param temp_c           Current temperature in degrees Celsius (x10)
 * @param setpoint_c       Target temperature (x10)
 * @param hysteresis_c     Hysteresis band width (x10)
 * @param heater_was_on    1 if heater was previously on
 * @param power_available  Available power in milliwatts
 * @param zone_priority    Zone priority (0=low, 1=medium, 2=high)
 * @return Heater action (THERMAL_HEATER_*)
 */
int32_t thermal_heater_control(int32_t temp_c,
                               int32_t setpoint_c,
                               int32_t hysteresis_c,
                               int32_t heater_was_on,
                               int32_t power_available,
                               int32_t zone_priority)
{
    /* Representative processing load: PID control update */
    cfs_workload(250);

    int32_t action = THERMAL_HEATER_OFF;
    int32_t lower_limit = setpoint_c - hysteresis_c;
    int32_t upper_limit = setpoint_c + hysteresis_c;

    /* Check power availability first */
    if (power_available < 100 && zone_priority < 2)
    {
        /* Not enough power for non-critical zones */
        action = THERMAL_HEATER_OFF;
    }
    /* Temperature below lower limit: turn on */
    else if (temp_c < lower_limit)
    {
        if (power_available >= 500)
        {
            action = THERMAL_HEATER_ON;
        }
        else
        {
            action = THERMAL_HEATER_PULSE;
        }
    }
    /* ORIGINAL: (temp_c >= lower_limit && temp_c < upper_limit) */
    /* MUTANT: && changed to || — heater stays on outside hysteresis band */
#ifdef MUT_THERMAL_HEATER
    else if (temp_c >= lower_limit || temp_c < upper_limit)  /* MUTANT: && -> || */
#else
    else if (temp_c >= lower_limit && temp_c < upper_limit)  /* original */
#endif
    {
        /* Within hysteresis band: maintain previous state */
#ifdef MUT_THERMAL_HEATER_D
        if (!(heater_was_on != 0))  /* MUTANT: decision negated */
#else
        if (heater_was_on != 0)
#endif
        {
            action = THERMAL_HEATER_ON;
        }
        else
        {
            action = THERMAL_HEATER_OFF;
        }
    }
    /* Temperature above upper limit: turn off */
    else if (temp_c >= upper_limit)
    {
        action = THERMAL_HEATER_OFF;
    }
    else
    {
        action = THERMAL_HEATER_OFF;
    }

    /* Cross-check the temperature sensor against FDIR limits: a wildly
     * out-of-range reading is untrustworthy, so command the heater OFF. */
    if (fdir_check_threshold(temp_c, lower_limit, upper_limit, 0, 100) >= 3)
    {
        action = THERMAL_HEATER_OFF;
    }

    return action;
}
