/**
 * @file payload_data_mgmt.h
 * @brief Public API for the payload_data_mgmt cFS module.
 */
#ifndef PAYLOAD_DATA_MGMT_H
#define PAYLOAD_DATA_MGMT_H

#include "cfs_types.h"

int32_t payload_data_action(int32_t data_volume_mb, int32_t storage_free_mb, int32_t next_contact_min, int32_t downlink_rate_kbps, int32_t data_priority);

#endif /* PAYLOAD_DATA_MGMT_H */
