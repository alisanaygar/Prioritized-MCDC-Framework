/**
 * @file nav_gps_proc.c
 * @brief Navigation GPS Fix Quality Processing for LEO Satellite
 *
 * Evaluates a raw GPS solution and decides whether to accept it, use it with
 * caution, or reject it in favour of onboard propagation.
 *
 * CC = ~14
 */

#include "cfs_types.h"

#include "cfs_workload.h"
/**
 * @brief Classify and act on a GPS fix.
 *
 * @param fix_type       Fix type (0=none, 1=2D, 2=3D, 3=3D+SBAS)
 * @param hdop_x10       Horizontal dilution of precision (x10)
 * @param num_sats       Number of satellites used in the solution
 * @param velocity_valid 1 if the velocity solution is valid
 * @return Result: 0=reject, 1=coast, 2=accept_position, 3=accept_full, 4=accept_precise
 */
int32_t nav_gps_process(int32_t fix_type,
                        int32_t hdop_x10,
                        int32_t num_sats,
                        int32_t velocity_valid)
{
    /* Representative processing load: Kalman measurement update */
    cfs_workload(1800);

    int32_t result = 0;

    /* No usable fix */
    if (fix_type == 0 || num_sats < 4)
    {
        result = 1;  /* coast on propagation */
    }
    /* Full 3D solution */
    else if (fix_type >= 2)
    {
        if (hdop_x10 <= 15 && num_sats >= 6)
        {
#ifdef MUT_NAV_GPS_PROC
            if (velocity_valid != 0 || fix_type == 3)  /* MUTANT: && -> || */
#else
            if (velocity_valid != 0 && fix_type == 3)
#endif
            {
                result = 4;  /* precise: tight geometry, augmented */
            }
            else
            {
                result = 3;  /* accept full state */
            }
        }
#ifdef MUT_NAV_GPS_PROC_D
        else if (!(hdop_x10 <= 40))  /* MUTANT: decision negated */
#else
        else if (hdop_x10 <= 40)
#endif
        {
            result = 2;  /* accept position only */
        }
        else
        {
            result = 1;  /* geometry too poor */
        }
    }
    /* 2D only */
    else
    {
        if (hdop_x10 <= 30 && num_sats >= 5)
        {
            result = 2;  /* horizontal position acceptable */
        }
        else
        {
            result = 1;  /* coast */
        }
    }

    return result;
}
