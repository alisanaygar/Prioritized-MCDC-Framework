/**
 * @file thermal_radiator.c
 * @brief Thermal Radiator Orientation Decision for LEO Satellite
 *
 * Determines radiator orientation based on orbital position, sun angle,
 * and heat rejection requirements. Critical for managing thermal balance
 * during LEO orbital cycles.
 *
 * CC = ~11
 */

#include "cfs_types.h"
#include "fdir_fault_isolate.h"

#include "cfs_workload.h"
/**
 * @brief Select radiator operating mode.
 *
 * @param sun_angle_deg    Sun angle relative to radiator normal (0-180)
 * @param internal_temp_c  Internal temperature (x10)
 * @param heat_load_mw     Heat load to reject in milliwatts
 * @param eclipse_flag     1 if in eclipse
 * @return Radiator mode: 0=idle, 1=passive, 2=active, 3=max_reject
 */
int32_t thermal_radiator_mode(int32_t sun_angle_deg,
                              int32_t internal_temp_c,
                              int32_t heat_load_mw,
                              int32_t eclipse_flag)
{
    /* Representative processing load: radiator thermal balance */
    cfs_workload(350);

    int32_t mode = 0;

    /* Eclipse: maximize heat rejection */
#ifdef MUT_THERMAL_RADIATOR
    if (eclipse_flag == 0)  /* MUTANT: != -> == */
#else
    if (eclipse_flag != 0)
#endif
    {
        if (internal_temp_c > 400)   /* > 40.0 C */
        {
            mode = 3;  /* max rejection */
        }
#ifdef MUT_THERMAL_RADIATOR_D
        else if (!(heat_load_mw > 5000))  /* MUTANT: decision negated */
#else
        else if (heat_load_mw > 5000)
#endif
        {
            mode = 2;  /* active */
        }
        else
        {
            mode = 1;  /* passive */
        }
    }
    /* Sunlit: consider sun angle */
    else if (sun_angle_deg > 90)
    {
        /* Radiator facing away from sun: good for rejection */
        if (internal_temp_c > 350 || heat_load_mw > 8000)
        {
            mode = 3;  /* max rejection */
        }
        else
        {
            mode = 2;  /* active */
        }
    }
    else if (sun_angle_deg > 45)
    {
        /* Partial sun exposure */
        if (internal_temp_c > 300 && heat_load_mw > 3000)
        {
            mode = 2;  /* active with reduced efficiency */
        }
        else
        {
            mode = 1;  /* passive */
        }
    }
    else
    {
        /* Sun directly on radiator: minimal rejection capability */
        mode = 0;  /* idle */
    }

    /* Safety: if the internal temperature is far outside its limit band,
     * force maximum heat rejection regardless of geometry. */
    if ((fdir_check_threshold(internal_temp_c, 0, 400, 0, 100) >= 3) && (mode < 3))
    {
        mode = 3;
    }

    return mode;
}
