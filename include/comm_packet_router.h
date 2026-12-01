/**
 * @file comm_packet_router.h
 * @brief Public API for the comm_packet_router cFS module.
 */
#ifndef COMM_PACKET_ROUTER_H
#define COMM_PACKET_ROUTER_H

#include "cfs_types.h"

int32_t comm_route_packet(int32_t pkt_priority, int32_t buffer_pct, int32_t link_active, int32_t in_contact, int32_t pkt_size_bytes, int32_t queue_depth);

#endif /* COMM_PACKET_ROUTER_H */
