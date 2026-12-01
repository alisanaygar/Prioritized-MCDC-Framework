/**
 * @file comm_ground_contact.c
 * @brief COMMS Ground Station Contact Scheduling for LEO Satellite
 *
 * Decides how to use an upcoming ground-station pass based on geometry,
 * station priority, pass length, and pending downlink volume. Confirms the
 * RF link is actually viable before scheduling a high-rate downlink.
 *
 * CC = ~15
 */

#include "cfs_types.h"
#include "comm_link_budget.h"

#include "cfs_workload.h"
/**
 * @brief Plan the use of a ground-station contact window.
 *
 * @param elevation_deg    Peak elevation of the pass in degrees
 * @param station_priority Ground station priority (0=backup, 1=normal, 2=primary)
 * @param pass_duration_s  Predicted contact duration in seconds
 * @param data_pending_mb  Downlink backlog in megabytes
 * @return Plan: 0=skip, 1=beacon_only, 2=command_only, 3=downlink, 4=full_duplex
 */
int32_t comm_contact_schedule(int32_t elevation_deg,
                              int32_t station_priority,
                              int32_t pass_duration_s,
                              int32_t data_pending_mb)
{
    /* Representative processing load: ground-pass geometry prediction */
    cfs_workload(550);

    int32_t plan = 0;

    /* Too low on the horizon to be useful */
    if (elevation_deg < 5)
    {
        plan = 0;  /* skip */
    }
    /* Marginal geometry */
    else if (elevation_deg < 15)
    {
        if (station_priority >= 2)
        {
            plan = 2;  /* squeeze in commanding on a primary station */
        }
        else
        {
            plan = 1;  /* beacon only */
        }
    }
    /* Good geometry */
    else
    {
        if (pass_duration_s < 120)
        {
            plan = 2;  /* short pass: prioritize commanding */
        }
#ifdef MUT_COMM_GROUND_CONTACT
        else if (data_pending_mb > 50 || station_priority >= 1)  /* MUTANT: && -> || */
#else
        else if (data_pending_mb > 50 && station_priority >= 1)
#endif
        {
            plan = 4;  /* long pass, backlog: full duplex */
        }
#ifdef MUT_COMM_GROUND_CONTACT_D
        else if (!(data_pending_mb > 0))  /* MUTANT: decision negated */
#else
        else if (data_pending_mb > 0)
#endif
        {
            plan = 3;  /* downlink */
        }
        else
        {
            plan = 2;  /* nothing to send: command only */
        }
    }

    /* If a high-rate downlink is planned, confirm the link actually closes.
     * Derive an expected signal level from the pass elevation. */
    {
        const int32_t signal_dbm = -120 + (elevation_deg / 2);
        if ((plan >= 3) && (comm_link_viable(signal_dbm, -120, 8) == 0))
        {
            plan = 2;  /* link will not close: fall back to commanding */
        }
    }

    return plan;
}
