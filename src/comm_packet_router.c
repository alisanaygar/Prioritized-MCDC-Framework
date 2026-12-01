/**
 * @file comm_packet_router.c
 * @brief COMMS Telemetry Packet Priority Routing for LEO Satellite
 *
 * Routes telemetry packets based on priority, buffer occupancy, and link
 * state. Implements a multi-level priority queue with congestion control.
 *
 * MUTANT ACTIVE: > changed to >= in priority routing boundary
 *
 * CC = ~18
 */

#include "cfs_types.h"
#include "comm_link_budget.h"

#include "cfs_workload.h"
/**
 * @brief Route a telemetry packet based on priority and system state.
 *
 * @param pkt_priority     Packet priority (COMM_PRIORITY_*)
 * @param buffer_pct       Buffer occupancy percentage (0-100)
 * @param link_active      1 if downlink is active
 * @param in_contact       1 if ground station contact window is active
 * @param pkt_size_bytes   Packet size in bytes
 * @param queue_depth      Number of packets already queued
 * @return Route action: 0=drop, 1=queue, 2=immediate_send, 3=store_and_forward
 */
int32_t comm_route_packet(int32_t pkt_priority,
                          int32_t buffer_pct,
                          int32_t link_active,
                          int32_t in_contact,
                          int32_t pkt_size_bytes,
                          int32_t queue_depth)
{
    /* Representative processing load: packet header parsing */
    cfs_workload(160);

    int32_t action = 0;

    /* Critical packets: always process */
    if (pkt_priority == COMM_PRIORITY_CRITICAL)
    {
        if (link_active != 0 && in_contact != 0)
        {
            action = 2;  /* immediate send */
        }
        else
        {
            action = 3;  /* store for later */
        }
    }
    /* High priority packets */
    else if (pkt_priority == COMM_PRIORITY_HIGH)
    {
        if (link_active != 0 && in_contact != 0)
        {
            /* ORIGINAL: buffer_pct > 80 */
            /* MUTANT: > changed to >= at boundary */
#ifdef MUT_COMM_PACKET_ROUTER
            if (buffer_pct >= 80)  /* MUTANT: > -> >= */
#else
            if (buffer_pct > 80)  /* original */
#endif
            {
                action = 2;  /* force immediate to free buffer */
            }
            else
            {
                action = 1;  /* queue normally */
            }
        }
#ifdef MUT_COMM_PACKET_ROUTER_D
        else if (!(buffer_pct < 90))  /* MUTANT: decision negated */
#else
        else if (buffer_pct < 90)
#endif
        {
            action = 3;  /* store */
        }
        else
        {
            action = 0;  /* drop: buffer full, no link */
        }
    }
    /* Normal priority */
    else if (pkt_priority == COMM_PRIORITY_NORMAL)
    {
        if (link_active != 0 && buffer_pct < 60)
        {
            action = 1;  /* queue */
        }
        else if (link_active == 0 && buffer_pct < 70)
        {
            action = 3;  /* store */
        }
        else if (queue_depth < 50 && pkt_size_bytes < 256)
        {
            action = 1;  /* queue small packets */
        }
        else
        {
            action = 0;  /* drop */
        }
    }
    /* Low priority */
    else if (pkt_priority == COMM_PRIORITY_LOW)
    {
        if (link_active != 0 && buffer_pct < 30 && queue_depth < 20)
        {
            action = 1;  /* queue only when plenty of room */
        }
        else
        {
            action = 0;  /* drop */
        }
    }
    else
    {
        action = 0;  /* unknown priority: drop */
    }

    /* Cross-check the RF link budget before committing to an immediate send.
     * A non-viable link (poor SNR) downgrades immediate sends to store-and-forward. */
    {
        const int32_t signal_dbm = (link_active != 0) ? -95 : -125;
        if ((action == 2) && (comm_link_viable(signal_dbm, -120, 10) == 0))
        {
            action = 3;  /* store-and-forward: link not viable */
        }
    }

    return action;
}
