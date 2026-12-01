/**
 * @file eps_power_mode.c
 * @brief EPS Power Mode Selection for LEO Satellite
 *
 * Determines the satellite's power operating mode based on battery voltage,
 * current draw, solar array output, and system flags. This is a critical
 * decision function in any LEO satellite's Electrical Power System (EPS).
 *
 * Inspired by NASA cFS EPS application decision logic.
 *
 * Decision: D1 = power_mode based on voltage thresholds, current limits,
 *           and solar panel status.
 */

#include "cfs_types.h"

#include "cfs_workload.h"
/**
 * @brief Select EPS power mode based on battery and solar panel telemetry.
 *
 * @param battery_voltage_mv  Battery voltage in millivolts (0-8400)
 * @param load_current_ma     System load current in milliamps
 * @param solar_power_mw      Solar panel output in milliwatts
 * @return Power mode code (EPS_MODE_*)
 *
 * CC = ~14
 */
int32_t eps_select_power_mode(int32_t battery_voltage_mv,
                              int32_t load_current_ma,
                              int32_t solar_power_mw)
{
    /* Representative processing load: power budget tally */
    cfs_workload(150);

    int32_t mode = EPS_MODE_NOMINAL;

    /* Critical: battery below absolute minimum */
    if (battery_voltage_mv < 5800)
    {
        mode = EPS_MODE_SAFE;
    }
    /* Low power: battery below nominal threshold */
    else if (battery_voltage_mv < 6400 && solar_power_mw < 500)
    {
#ifdef MUT_EPS_POWER_MODE
        if (load_current_ma < 800)  /* MUTANT: > -> < */
#else
        if (load_current_ma > 800)
#endif
        {
            mode = EPS_MODE_CRITICAL;
        }
        else
        {
            mode = EPS_MODE_LOW_POWER;
        }
    }
    /* Charging: solar output exceeds load */
    else if (solar_power_mw > 2000 && battery_voltage_mv < 8200)
    {
#ifdef MUT_EPS_POWER_MODE_D
        if (!(load_current_ma < 400 && battery_voltage_mv > 7000))  /* MUTANT: decision negated */
#else
        if (load_current_ma < 400 && battery_voltage_mv > 7000)
#endif
        {
            mode = EPS_MODE_NOMINAL;
        }
        else
        {
            mode = EPS_MODE_CHARGING;
        }
    }
    /* Nominal with high load check */
    else if (battery_voltage_mv >= 6400)
    {
        if (load_current_ma > 1200 && solar_power_mw < 1000)
        {
            mode = EPS_MODE_LOW_POWER;
        }
        else if (load_current_ma > 1500)
        {
            mode = EPS_MODE_CRITICAL;
        }
        else
        {
            mode = EPS_MODE_NOMINAL;
        }
    }
    else
    {
        mode = EPS_MODE_LOW_POWER;
    }

    return mode;
}

/**
 * @brief Check if battery voltage is within safe operating range.
 *
 * @param voltage_mv  Battery voltage in millivolts
 * @param temp_c      Battery temperature in degrees Celsius
 * @return 1 if safe, 0 if unsafe
 *
 * CC = ~6
 */
int32_t eps_battery_safe(int32_t voltage_mv, int32_t temp_c)
{
    int32_t safe = 0;

    if (voltage_mv >= 5800 && voltage_mv <= 8400)
    {
        if (temp_c >= -20 && temp_c <= 60)
        {
            safe = 1;
        }
        else if (temp_c > 60 && voltage_mv < 7500)
        {
            /* High temp OK if voltage not too high */
            safe = 1;
        }
        else
        {
            safe = 0;
        }
    }
    else
    {
        safe = 0;
    }

    return safe;
}
