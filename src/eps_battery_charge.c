/**
 * @file eps_battery_charge.c
 * @brief EPS Battery Charge Controller for LEO Satellite
 *
 * Selects the battery charge regime from state-of-charge, temperature, and
 * available solar input. Cross-checks the EPS battery-safe predicate before
 * committing to any active charging.
 *
 * CC = ~15
 */

#include "cfs_types.h"
#include "eps_power_mode.h"

#include "cfs_workload.h"
/**
 * @brief Select battery charge mode.
 *
 * @param soc_pct           Battery state of charge (0-100)
 * @param batt_temp_c       Battery temperature in degrees Celsius
 * @param sun_available     1 if the array is illuminated
 * @param charge_current_ma Present charge current in milliamps
 * @return Charge mode: 0=off, 1=trickle, 2=normal, 3=fast, 4=inhibit
 */
int32_t eps_charge_control(int32_t soc_pct,
                           int32_t batt_temp_c,
                           int32_t sun_available,
                           int32_t charge_current_ma)
{
    /* Representative processing load: charge-curve model evaluation */
    cfs_workload(600);

    int32_t mode = 0;

    /* No sunlight: cannot charge */
#ifdef MUT_EPS_BATTERY_CHARGE_D
    if (!(sun_available == 0))  /* MUTANT: decision negated */
#else
    if (sun_available == 0)
#endif
    {
        mode = 0;
    }
    /* Battery essentially full */
    else if (soc_pct >= 95)
    {
        mode = 4;  /* inhibit to protect cells */
    }
    /* Out-of-range temperature */
    else if (batt_temp_c < 0 || batt_temp_c > 45)
    {
        if (soc_pct < 30)
        {
            mode = 1;  /* trickle only, battery critically low */
        }
        else
        {
            mode = 4;  /* inhibit: unsafe temperature */
        }
    }
    /* Deeply depleted: fast charge */
    else if (soc_pct < 20)
    {
        mode = 3;
    }
    /* Mid range */
    else if (soc_pct < 80)
    {
#ifdef MUT_EPS_BATTERY_CHARGE
        if (charge_current_ma < 1000)  /* MUTANT: > -> < */
#else
        if (charge_current_ma > 1000)
#endif
        {
            mode = 2;  /* already drawing a lot: hold normal */
        }
        else
        {
            mode = 3;  /* room to push fast charge */
        }
    }
    /* Near full: normal top-off */
    else
    {
        mode = 2;
    }

    /* Cross-check the battery-safe envelope. Derive a coarse pack voltage from
     * the state of charge; if the pack is unsafe, inhibit active charging. */
    {
        const int32_t pack_mv = 5800 + (soc_pct * 26);
        if ((mode != 0) && (eps_battery_safe(pack_mv, batt_temp_c) == 0))
        {
            mode = 4;
        }
    }

    return mode;
}
