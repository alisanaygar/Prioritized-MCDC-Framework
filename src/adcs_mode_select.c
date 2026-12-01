/**
 * @file adcs_mode_select.c
 * @brief ADCS Mode Selection for LEO Satellite
 *
 * Selects the attitude determination mode based on sensor availability,
 * orbital position, and pointing requirements. Critical for maintaining
 * proper spacecraft orientation in LEO.
 *
 * CC = ~16
 */

#include "cfs_types.h"
#include "adcs_safe_mode.h"

#include "cfs_workload.h"
/**
 * @brief Select attitude determination sensor mode.
 *
 * @param sun_sensor_valid  1 if sun sensor data is valid
 * @param mag_sensor_valid  1 if magnetometer data is valid
 * @param star_tracker_valid 1 if star tracker data is valid
 * @param eclipse_flag      1 if in eclipse
 * @param pointing_req      Required pointing accuracy (0=coarse, 1=fine, 2=precise)
 * @return Sensor mode code (ADCS_SENSOR_*)
 */
int32_t adcs_select_sensor_mode(int32_t sun_sensor_valid,
                                int32_t mag_sensor_valid,
                                int32_t star_tracker_valid,
                                int32_t eclipse_flag,
                                int32_t pointing_req)
{
    /* Representative processing load: sensor availability vote tally */
    cfs_workload(120);

    int32_t sensor_mode = ADCS_SENSOR_NONE;

    /* Precise pointing requires star tracker */
    if (pointing_req == 2)
    {
        if (star_tracker_valid != 0)
        {
            sensor_mode = ADCS_SENSOR_STAR;
        }
        else if (sun_sensor_valid != 0 && mag_sensor_valid != 0)
        {
            sensor_mode = ADCS_SENSOR_COMBO;
        }
#ifdef MUT_ADCS_MODE_SELECT_D
        else if (!(mag_sensor_valid != 0))  /* MUTANT: decision negated */
#else
        else if (mag_sensor_valid != 0)
#endif
        {
            sensor_mode = ADCS_SENSOR_MAG;
        }
        else
        {
            sensor_mode = ADCS_SENSOR_NONE;
        }
    }
    /* Fine pointing: prefer combo, fall back to individual */
    else if (pointing_req == 1)
    {
#ifdef MUT_ADCS_MODE_SELECT
        if (eclipse_flag != 0 && sun_sensor_valid != 0 && mag_sensor_valid != 0)  /* MUTANT: ==0 -> !=0 */
#else
        if (eclipse_flag == 0 && sun_sensor_valid != 0 && mag_sensor_valid != 0)
#endif
        {
            sensor_mode = ADCS_SENSOR_COMBO;
        }
        else if (star_tracker_valid != 0)
        {
            sensor_mode = ADCS_SENSOR_STAR;
        }
        else if (mag_sensor_valid != 0)
        {
            sensor_mode = ADCS_SENSOR_MAG;
        }
        else
        {
            sensor_mode = ADCS_SENSOR_NONE;
        }
    }
    /* Coarse pointing: anything will do */
    else
    {
        if (eclipse_flag == 0 && sun_sensor_valid != 0)
        {
            sensor_mode = ADCS_SENSOR_SUN;
        }
        else if (mag_sensor_valid != 0)
        {
            sensor_mode = ADCS_SENSOR_MAG;
        }
        else if (star_tracker_valid != 0)
        {
            sensor_mode = ADCS_SENSOR_STAR;
        }
        else
        {
            sensor_mode = ADCS_SENSOR_NONE;
        }
    }

    /* Consult the safe-mode arbiter: repeated sensor dropouts (treated as
     * consecutive attitude-determination errors) can force ADCS into safe
     * mode, in which no science sensor mode is published. */
    {
        const int32_t sensor_health = (sun_sensor_valid != 0 ? 0x01 : 0)
                                    | (mag_sensor_valid != 0 ? 0x02 : 0)
                                    | (star_tracker_valid != 0 ? 0x04 : 0);
        const int32_t missing = (sun_sensor_valid == 0)
                              + (mag_sensor_valid == 0)
                              + (star_tracker_valid == 0);
        if (adcs_enter_safe_mode(150, 50, sensor_health, 0, missing * 3) != 0)
        {
            sensor_mode = ADCS_SENSOR_NONE;
        }
    }

    return sensor_mode;
}

/**
 * @brief Select ADCS control mode based on mission phase and requirements.
 *
 * @param detumbled       1 if spacecraft has been detumbled
 * @param sun_available   1 if sun vector is available
 * @param target_in_view  1 if ground target is in view
 * @return Control mode code (ADCS_MODE_*)
 */
int32_t adcs_select_control_mode(int32_t detumbled,
                                 int32_t sun_available,
                                 int32_t target_in_view)
{
    int32_t mode = ADCS_MODE_IDLE;

    if (detumbled == 0)
    {
        mode = ADCS_MODE_DETUMBLE;
    }
    else if (target_in_view != 0 && sun_available != 0)
    {
        mode = ADCS_MODE_TARGET_TRACK;
    }
    else if (sun_available != 0)
    {
        mode = ADCS_MODE_SUN_POINT;
    }
    else
    {
        mode = ADCS_MODE_NADIR_POINT;
    }

    return mode;
}
