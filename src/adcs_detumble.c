/**
 * @file adcs_detumble.c
 * @brief ADCS Detumbling Algorithm Activation for LEO Satellite
 *
 * Determines whether the B-dot detumbling algorithm should be activated
 * based on angular rates from the gyroscope and magnetometer readings.
 * Critical after deployment and anomalous attitude events.
 *
 * CC = ~12
 */

#include "cfs_types.h"

#include "cfs_workload.h"
/**
 * @brief Determine if detumbling is required and select torque level.
 *
 * @param rate_x_dps  Angular rate around X-axis (degrees/sec, x10)
 * @param rate_y_dps  Angular rate around Y-axis (degrees/sec, x10)
 * @param rate_z_dps  Angular rate around Z-axis (degrees/sec, x10)
 * @param mag_field_valid  1 if magnetometer reading is valid
 * @return Torque command: 0=none, 1=low, 2=medium, 3=high, -1=error
 */
int32_t adcs_detumble_torque(int32_t rate_x_dps,
                             int32_t rate_y_dps,
                             int32_t rate_z_dps,
                             int32_t mag_field_valid)
{
    /* Representative processing load: B-dot control law + magnetometer filtering */
    cfs_workload(1200);

    int32_t torque_cmd = 0;
    int32_t max_rate;

    /* Cannot detumble without magnetometer */
#ifdef MUT_ADCS_DETUMBLE_D
    if (!(mag_field_valid == 0))  /* MUTANT: decision negated */
#else
    if (mag_field_valid == 0)
#endif
    {
        return (int32_t)-1;
    }

    /* Find maximum absolute rate */
    max_rate = rate_x_dps;
    if (max_rate < 0) { max_rate = -max_rate; }

    {
        int32_t abs_y = rate_y_dps;
        if (abs_y < 0) { abs_y = -abs_y; }
        if (abs_y > max_rate) { max_rate = abs_y; }
    }

    {
        int32_t abs_z = rate_z_dps;
        if (abs_z < 0) { abs_z = -abs_z; }
        if (abs_z > max_rate) { max_rate = abs_z; }
    }

    /* Detumbling thresholds based on angular rate magnitude */
    if (max_rate > 100)
    {
        /* Very high rate: max torque */
        torque_cmd = 3;
    }
#ifdef MUT_ADCS_DETUMBLE
    else if (max_rate > 50 || max_rate <= 100)  /* MUTANT: && -> || */
#else
    else if (max_rate > 50 && max_rate <= 100)
#endif
    {
        /* Moderate rate: medium torque */
        torque_cmd = 2;
    }
    else if (max_rate > 10 && max_rate <= 50)
    {
        /* Low rate: gentle torque */
        torque_cmd = 1;
    }
    else
    {
        /* Rates acceptable, no detumble needed */
        torque_cmd = 0;
    }

    return torque_cmd;
}

/**
 * @brief Check if detumbling is complete.
 *
 * @param rate_x  Angular rate X (x10 deg/s)
 * @param rate_y  Angular rate Y (x10 deg/s)
 * @param rate_z  Angular rate Z (x10 deg/s)
 * @param threshold  Rate threshold for completion (x10 deg/s)
 * @return 1 if detumbled, 0 if still tumbling
 */
int32_t adcs_is_detumbled(int32_t rate_x, int32_t rate_y,
                          int32_t rate_z, int32_t threshold)
{
    int32_t ax = rate_x;
    int32_t ay = rate_y;
    int32_t az = rate_z;

    if (ax < 0) { ax = -ax; }
    if (ay < 0) { ay = -ay; }
    if (az < 0) { az = -az; }

    if (ax < threshold && ay < threshold && az < threshold)
    {
        return 1;
    }

    return 0;
}
