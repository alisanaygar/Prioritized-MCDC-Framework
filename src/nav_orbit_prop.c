/**
 * @file nav_orbit_prop.c
 * @brief Navigation Orbit Propagation Mode Selection for LEO Satellite
 *
 * Selects the orbit propagation mode based on GPS fix quality, sensor
 * availability, and time since last state update.
 *
 * CC = ~12
 */

#include "cfs_types.h"
#include "fdir_fault_isolate.h"

#include "cfs_workload.h"
/**
 * @brief Select orbit propagation mode.
 *
 * @param gps_fix_quality  GPS fix quality (0=none, 1=2D, 2=3D, 3=DGPS)
 * @param gps_satellites   Number of GPS satellites in view
 * @param time_since_fix   Time since last GPS fix in seconds
 * @param imu_valid        1 if IMU data is valid
 * @param tle_age_hours    Age of the Two-Line Element set in hours
 * @return Navigation mode (NAV_MODE_*)
 */
int32_t nav_select_prop_mode(int32_t gps_fix_quality,
                             int32_t gps_satellites,
                             int32_t time_since_fix,
                             int32_t imu_valid,
                             int32_t tle_age_hours)
{
    /* Representative processing load: RK4 orbit propagation step */
    cfs_workload(2200);

    int32_t mode = NAV_MODE_IDLE;

    /* High-quality GPS fix */
#ifdef MUT_NAV_ORBIT_PROP
    if (gps_fix_quality >= 2 || gps_satellites >= 6)  /* MUTANT: && -> || */
#else
    if (gps_fix_quality >= 2 && gps_satellites >= 6)
#endif
    {
        mode = NAV_MODE_GPS;
    }
    /* Degraded GPS */
    else if (gps_fix_quality >= 1 && gps_satellites >= 4)
    {
        if (time_since_fix < 60)
        {
            mode = NAV_MODE_GPS;
        }
        else
        {
            mode = NAV_MODE_PROPAGATE;
        }
    }
    /* No GPS: use propagation */
#ifdef MUT_NAV_ORBIT_PROP_D
    else if (!(imu_valid != 0 && time_since_fix < 300))  /* MUTANT: decision negated */
#else
    else if (imu_valid != 0 && time_since_fix < 300)
#endif
    {
        mode = NAV_MODE_PROPAGATE;
    }
    /* Stale data: coast mode */
    else if (tle_age_hours < 48)
    {
        mode = NAV_MODE_COAST;
    }
    /* Very stale: idle */
    else if (imu_valid != 0)
    {
        mode = NAV_MODE_COAST;
    }
    else
    {
        mode = NAV_MODE_IDLE;
    }

    /* If the time since the last GPS fix is far outside the trusted window,
     * demote a nominal GPS solution to onboard propagation. */
    if ((mode == NAV_MODE_GPS) &&
        (fdir_check_threshold(time_since_fix, 0, 300, 0, 100) >= 3))
    {
        mode = NAV_MODE_PROPAGATE;
    }

    return mode;
}
