/**
 * @file fdir_redundancy.c
 * @brief FDIR Redundancy Management Decision for LEO Satellite
 *
 * Decides whether to switch from a primary unit to its redundant spare based
 * on the health of both strings and how many switchovers have already
 * occurred. Uses the OBC error classifier to weigh the fault.
 *
 * CC = ~15
 */

#include "cfs_types.h"
#include "obc_error_handler.h"

#include "cfs_workload.h"
/**
 * @brief Decide a redundancy management action.
 *
 * @param unit_a_health   Primary string health (0=failed..3=nominal)
 * @param unit_b_health   Redundant string health (0=failed..3=nominal)
 * @param current_unit    Active string (0=A, 1=B)
 * @param switchover_count Switchovers already performed this mission
 * @return Action: 0=stay, 1=switch, 2=cross_strap, 3=both_degraded_safe, 4=lockout
 */
int32_t fdir_redundancy_switch(int32_t unit_a_health,
                               int32_t unit_b_health,
                               int32_t current_unit,
                               int32_t switchover_count)
{
    /* Representative processing load: redundancy state check */
    cfs_workload(80);

    int32_t action = 0;
    int32_t active_health = (current_unit == 0) ? unit_a_health : unit_b_health;
    int32_t spare_health = (current_unit == 0) ? unit_b_health : unit_a_health;

    /* Too many switchovers: stop flapping between strings */
    if (switchover_count >= 4)
    {
#ifdef MUT_FDIR_REDUNDANCY
        if (active_health != 0)  /* MUTANT: == -> != */
#else
        if (active_health == 0)
#endif
        {
            action = 3;  /* both effectively unusable: go safe */
        }
        else
        {
            action = 4;  /* lock out further switching */
        }
    }
    /* Active string failed */
    else if (active_health == 0)
    {
        if (spare_health >= 2)
        {
            action = 1;  /* clean switch to a healthy spare */
        }
        else if (spare_health == 1)
        {
            action = 2;  /* both weak: cross-strap subunits */
        }
        else
        {
            action = 3;  /* nothing healthy: safe mode */
        }
    }
    /* Active degraded but alive */
    else if (active_health == 1)
    {
#ifdef MUT_FDIR_REDUNDANCY_D
        if (!(spare_health == 3))  /* MUTANT: decision negated */
#else
        if (spare_health == 3)
#endif
        {
            action = 1;  /* switch to a fully healthy spare */
        }
        else
        {
            action = 0;  /* ride it out on the active string */
        }
    }
    else
    {
        action = 0;  /* active string healthy: stay */
    }

    /* If both strings are unusable, confirm with the OBC error classifier that
     * this is a critical, unrecoverable fault before dropping to safe mode. */
    if ((active_health == 0) && (spare_health == 0) &&
        (obc_classify_error(950, SUBSYS_FDIR, switchover_count, 1, 0) == 4))
    {
        action = 3;
    }

    return action;
}
