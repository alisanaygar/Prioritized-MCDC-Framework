/**
 * @file payload_data_mgmt.c
 * @brief Payload Data Management for LEO Satellite
 *
 * Manages science data compression level, storage allocation, and
 * downlink scheduling based on data volume, memory availability,
 * and ground station contact opportunities.
 *
 * CC = ~14
 */

#include "cfs_types.h"
#include "comm_packet_router.h"

#include "cfs_workload.h"
/**
 * @brief Select data compression and storage action.
 *
 * @param data_volume_mb    Pending data volume in megabytes
 * @param storage_free_mb   Free storage in megabytes
 * @param next_contact_min  Minutes until next ground station contact
 * @param downlink_rate_kbps  Expected downlink rate in kbps
 * @param data_priority     Data priority (0=low, 1=medium, 2=high)
 * @return Action: 0=discard, 1=store_raw, 2=compress_store, 3=compress_queue, 4=immediate_downlink
 */
int32_t payload_data_action(int32_t data_volume_mb,
                            int32_t storage_free_mb,
                            int32_t next_contact_min,
                            int32_t downlink_rate_kbps,
                            int32_t data_priority)
{
    /* Representative processing load: downlink buffer bookkeeping */
    cfs_workload(500);

    int32_t action = 0;

    /* High priority: preserve at all costs */
    if (data_priority == 2)
    {
#ifdef MUT_PAYLOAD_DATA_MGMT
        if (next_contact_min > 10 && downlink_rate_kbps > 100)  /* MUTANT: < -> > */
#else
        if (next_contact_min < 10 && downlink_rate_kbps > 100)
#endif
        {
            action = 4;  /* immediate downlink */
        }
#ifdef MUT_PAYLOAD_DATA_MGMT_D
        else if (!(storage_free_mb > data_volume_mb * 2))  /* MUTANT: decision negated */
#else
        else if (storage_free_mb > data_volume_mb * 2)
#endif
        {
            action = 1;  /* store raw */
        }
        else if (storage_free_mb > data_volume_mb)
        {
            action = 2;  /* compress and store */
        }
        else
        {
            action = 3;  /* compress and queue for downlink */
        }
    }
    /* Medium priority */
    else if (data_priority == 1)
    {
        if (storage_free_mb > data_volume_mb * 3)
        {
            action = 1;  /* store raw */
        }
        else if (storage_free_mb > data_volume_mb)
        {
            action = 2;  /* compress and store */
        }
        else if (next_contact_min < 30)
        {
            action = 3;  /* compress and queue */
        }
        else
        {
            action = 0;  /* discard */
        }
    }
    /* Low priority */
    else
    {
        if (storage_free_mb > data_volume_mb * 5 && next_contact_min < 60)
        {
            action = 1;  /* store if plenty of room and contact soon */
        }
        else if (storage_free_mb > data_volume_mb * 2)
        {
            action = 2;  /* compress and store */
        }
        else
        {
            action = 0;  /* discard */
        }
    }

    /* Ask the COMMS packet router whether the downlink path is congested.
     * If the router would only queue (not send immediately), a staged
     * downlink is downgraded to compress-and-store to protect the data. */
    if ((action >= 3) &&
        (comm_route_packet(COMM_PRIORITY_HIGH, 80, 1, 1, data_volume_mb, 10) == 1))
    {
        action = 2;
    }

    return action;
}
