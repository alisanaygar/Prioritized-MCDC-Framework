/**
 * @file adcs_safe_mode.c
 * @brief ADCS Safe Mode Entry/Exit Decision for LEO Satellite
 *
 * Determines whether the spacecraft should enter or exit safe mode
 * based on multiple conditions: power state, attitude errors, sensor
 * health, and ground command overrides.
 *
 * MUTANT ACTIVE: One condition has && mutated to ||
 *
 * CC = ~18
 */

#include "cfs_types.h"
#include "fdir_fault_isolate.h"

#include "cfs_workload.h"
/**
 * @brief Decide if safe mode should be entered.
 *
 * @param attitude_error_deg  Attitude pointing error in degrees (x10)
 * @param battery_soc_pct     Battery state of charge (0-100)
 * @param sensor_health       Bitmask of healthy sensors (bit0=sun, bit1=mag, bit2=star)
 * @param cmd_override        1 if ground commanded safe mode
 * @param consecutive_errors  Count of consecutive attitude determination errors
 * @return 1 if safe mode should be entered, 0 otherwise
 */
int32_t adcs_enter_safe_mode(int32_t attitude_error_deg,
                             int32_t battery_soc_pct,
                             int32_t sensor_health,
                             int32_t cmd_override,
                             int32_t consecutive_errors)
{
    /* Representative processing load: safing sequence table walk */
    cfs_workload(140);

    int32_t enter_safe = 0;

    /* Ground override always triggers safe mode */
#ifdef MUT_ADCS_SAFE_MODE_D
    if (!(cmd_override != 0))  /* MUTANT: decision negated */
#else
    if (cmd_override != 0)
#endif
    {
        enter_safe = 1;
    }
    /* ORIGINAL: (attitude_error_deg > 300 && consecutive_errors > 5) */
    /* MUTANT: && changed to || — safe mode enters too easily */
#ifdef MUT_ADCS_SAFE_MODE
    else if (attitude_error_deg > 300 || consecutive_errors > 5)  /* MUTANT: && -> || */
#else
    else if (attitude_error_deg > 300 && consecutive_errors > 5)  /* original */
#endif
    {
        enter_safe = 1;
    }
    /* Critical power state forces safe mode */
    else if (battery_soc_pct < 15)
    {
        enter_safe = 1;
    }
    /* Multiple sensor failures */
    else if (sensor_health == 0)
    {
        /* No sensors available */
        enter_safe = 1;
    }
    /* Degraded sensor with high attitude error */
    else if ((sensor_health & 0x04) == 0 && attitude_error_deg > 150)
    {
        /* No star tracker and significant error */
        if ((sensor_health & 0x03) != 0x03)
        {
            /* Also missing sun or mag sensor */
            enter_safe = 1;
        }
        else if (battery_soc_pct < 30)
        {
            enter_safe = 1;
        }
        else
        {
            enter_safe = 0;
        }
    }
    else
    {
        enter_safe = 0;
    }

    /* Cross-check attitude error against FDIR limits: an attitude reading far
     * outside the pointing envelope forces safe-mode entry. */
    if ((enter_safe == 0) &&
        (fdir_check_threshold(attitude_error_deg, 0, 300, 0, 100) >= 3))
    {
        enter_safe = 1;
    }

    return enter_safe;
}

/**
 * @brief Decide if safe mode can be exited.
 *
 * @param attitude_stable     1 if attitude has been stable for required duration
 * @param battery_soc_pct     Battery state of charge (0-100)
 * @param sensor_count        Number of healthy sensors (0-3)
 * @param ground_cmd_exit     1 if ground commanded exit from safe mode
 * @return 1 if safe mode can be exited, 0 otherwise
 */
int32_t adcs_exit_safe_mode(int32_t attitude_stable,
                            int32_t battery_soc_pct,
                            int32_t sensor_count,
                            int32_t ground_cmd_exit)
{
    int32_t can_exit = 0;

    if (ground_cmd_exit != 0 && battery_soc_pct > 25)
    {
        can_exit = 1;
    }
    else if (attitude_stable != 0 && sensor_count >= 2 && battery_soc_pct > 40)
    {
        can_exit = 1;
    }
    else if (attitude_stable != 0 && sensor_count >= 1 && battery_soc_pct > 60)
    {
        can_exit = 1;
    }
    else
    {
        can_exit = 0;
    }

    return can_exit;
}
