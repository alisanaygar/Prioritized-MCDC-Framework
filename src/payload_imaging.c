/**
 * @file payload_imaging.c
 * @brief Payload Imaging Mode Selection for LEO Satellite
 *
 * Selects imaging mode based on target visibility, lighting conditions,
 * available memory, and thermal state of the imager.
 *
 * MUTANT ACTIVE: > changed to < in lighting threshold
 *
 * CC = ~18
 */

#include "cfs_types.h"
#include "eps_power_mode.h"

#include "cfs_workload.h"
/**
 * @brief Select imaging mode.
 *
 * @param target_visible   1 if ground target is visible
 * @param sun_elevation    Sun elevation angle at target (0-90)
 * @param memory_free_mb   Free image storage in megabytes
 * @param imager_temp_c    Imager sensor temperature (x10 degrees C)
 * @param slant_range_km   Slant range to target in kilometers
 * @param power_budget_mw  Available power budget in milliwatts
 * @return Mode: 0=off, 1=standby, 2=low_res, 3=medium_res, 4=high_res, 5=burst
 */
int32_t payload_select_imaging(int32_t target_visible,
                               int32_t sun_elevation,
                               int32_t memory_free_mb,
                               int32_t imager_temp_c,
                               int32_t slant_range_km,
                               int32_t power_budget_mw)
{
    /* Representative processing load: image frame radiometric correction */
    cfs_workload(1500);

    int32_t mode = 0;

    /* Target not visible: standby or off */
    if (target_visible == 0)
    {
        if (power_budget_mw > 500)
        {
            mode = 1;  /* standby: ready to capture */
        }
        else
        {
            mode = 0;  /* off */
        }
    }
    /* Sensor too hot or too cold */
    else if (imager_temp_c > 500 || imager_temp_c < -200)
    {
        mode = 1;  /* standby: out of thermal range */
    }
    /* Insufficient memory */
    else if (memory_free_mb < 10)
    {
        mode = 0;  /* off: no storage */
    }
    /* ORIGINAL: sun_elevation > 15 (good lighting) */
    /* MUTANT: > changed to < — captures in bad lighting */
#ifdef MUT_PAYLOAD_IMAGING
    else if (sun_elevation < 15)  /* MUTANT: > -> < */
#else
    else if (sun_elevation > 15)  /* original */
#endif
    {
        /* Good lighting conditions */
#ifdef MUT_PAYLOAD_IMAGING_D
        if (!(slant_range_km < 500 && memory_free_mb > 100 && power_budget_mw > 3000))  /* MUTANT: decision negated */
#else
        if (slant_range_km < 500 && memory_free_mb > 100 && power_budget_mw > 3000)
#endif
        {
            mode = 5;  /* burst: close range, plenty of resources */
        }
        else if (slant_range_km < 800 && memory_free_mb > 50)
        {
            mode = 4;  /* high resolution */
        }
        else if (memory_free_mb > 30)
        {
            mode = 3;  /* medium resolution */
        }
        else
        {
            mode = 2;  /* low resolution */
        }
    }
    /* Poor lighting */
    else if (sun_elevation >= 5)
    {
        if (memory_free_mb > 50 && power_budget_mw > 2000)
        {
            mode = 2;  /* low res only */
        }
        else
        {
            mode = 1;  /* standby */
        }
    }
    else
    {
        mode = 0;  /* too dark */
    }

    /* Verify EPS can support imaging: if the battery is not in a safe state,
     * de-rate high-power imaging modes (burst/high/medium) down to low-res. */
    {
        const int32_t bus_mv = (power_budget_mw > 3000) ? 7400 : 6000;
        if ((mode > 2) && (eps_battery_safe(bus_mv, imager_temp_c / 10) == 0))
        {
            mode = 2;
        }
    }

    return mode;
}
