/**
 * @file obc_boot_mgr.c
 * @brief OBC Boot Image and Reset Management for LEO Satellite
 *
 * Selects which software image to boot and whether to fall back to a golden
 * image after repeated failures. Inspired by NASA cFS Executive Services
 * boot/reset handling.
 *
 * CC = ~15
 */

#include "cfs_types.h"

#include "cfs_workload.h"
/**
 * @brief Decide the boot / recovery action after a reset.
 *
 * @param boot_count       Consecutive boot attempts of the active image
 * @param last_image_valid 1 if the last image passed its CRC check
 * @param watchdog_resets  Watchdog-induced resets this power cycle
 * @param memory_ok        1 if the memory self-test passed
 * @return Action: 0=boot_active, 1=boot_active_safe, 2=boot_golden, 3=hold_safe, 4=power_cycle
 */
int32_t obc_boot_action(int32_t boot_count,
                        int32_t last_image_valid,
                        int32_t watchdog_resets,
                        int32_t memory_ok)
{
    /* Representative processing load: boot flag evaluation */
    cfs_workload(90);

    int32_t action = 0;

    /* Memory failed self-test: do not trust RAM-resident image */
    if (memory_ok == 0)
    {
        if (watchdog_resets > 2)
        {
            action = 4;  /* hard power cycle to clear latch-up */
        }
        else
        {
            action = 3;  /* hold in safe with minimal software */
        }
    }
    /* Active image corrupt */
    else if (last_image_valid == 0)
    {
        action = 2;  /* boot the golden image */
    }
    /* Repeated boots of the active image */
#ifdef MUT_OBC_BOOT_MGR
    else if (boot_count > 3)  /* MUTANT: >= -> > */
#else
    else if (boot_count >= 3)
#endif
    {
        if (watchdog_resets >= 3)
        {
            action = 2;  /* give up on active image */
        }
        else
        {
            action = 1;  /* boot active but drop to safe mode */
        }
    }
    /* Some watchdog activity but image healthy */
#ifdef MUT_OBC_BOOT_MGR_D
    else if (!(watchdog_resets >= 1))  /* MUTANT: decision negated */
#else
    else if (watchdog_resets >= 1)
#endif
    {
        action = 1;  /* cautious boot into safe mode */
    }
    else
    {
        action = 0;  /* nominal boot of the active image */
    }

    return action;
}
