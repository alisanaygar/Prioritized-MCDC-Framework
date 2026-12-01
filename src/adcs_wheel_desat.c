/**
 * @file adcs_wheel_desat.c
 * @brief ADCS Reaction Wheel Desaturation Decision for LEO Satellite
 *
 * Decides how to bleed off accumulated reaction-wheel momentum using
 * magnetic torque rods or, if available, thrusters. Prevents wheel
 * saturation that would cost attitude control authority.
 *
 * CC = ~16
 */

#include "cfs_types.h"

#include "cfs_workload.h"
/**
 * @brief Select a momentum desaturation action.
 *
 * @param wheel_speed_rpm  Highest reaction-wheel speed (RPM)
 * @param momentum_pct     Stored momentum as percent of capacity (0-100)
 * @param mag_field_valid  1 if magnetometer/torque-rod control is available
 * @param thruster_avail   1 if the propulsion system can assist
 * @return Action: 0=none, 1=magnetic_slow, 2=magnetic_aggressive, 3=thruster, 4=inhibit_science
 */
int32_t adcs_wheel_desaturation(int32_t wheel_speed_rpm,
                                int32_t momentum_pct,
                                int32_t mag_field_valid,
                                int32_t thruster_avail)
{
    /* Representative processing load: wheel momentum vector computation */
    cfs_workload(700);

    int32_t action = 0;

    /* Critical saturation */
#ifdef MUT_ADCS_WHEEL_DESAT
    if (momentum_pct >= 90 && wheel_speed_rpm > 5500)  /* MUTANT: || -> && */
#else
    if (momentum_pct >= 90 || wheel_speed_rpm > 5500)
#endif
    {
#ifdef MUT_ADCS_WHEEL_DESAT_D
        if (!(thruster_avail != 0))  /* MUTANT: decision negated */
#else
        if (thruster_avail != 0)
#endif
        {
            action = 3;  /* fastest authority: thruster desat */
        }
        else if (mag_field_valid != 0)
        {
            action = 2;  /* aggressive magnetic desat */
        }
        else
        {
            action = 4;  /* no means to desat: protect by inhibiting slews */
        }
    }
    /* High momentum */
    else if (momentum_pct >= 70)
    {
        if (mag_field_valid != 0)
        {
            action = 2;
        }
        else if (thruster_avail != 0)
        {
            action = 3;
        }
        else
        {
            action = 0;
        }
    }
    /* Moderate momentum: manage gently when torque rods work */
    else if (momentum_pct >= 40)
    {
        if (mag_field_valid != 0)
        {
            action = 1;  /* slow magnetic trim */
        }
        else
        {
            action = 0;
        }
    }
    else
    {
        action = 0;  /* well within capacity */
    }

    return action;
}
