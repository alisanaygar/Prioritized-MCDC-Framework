/**
 * @file comm_ground_contact.h
 * @brief Public API for the comm_ground_contact cFS module.
 */
#ifndef COMM_GROUND_CONTACT_H
#define COMM_GROUND_CONTACT_H

#include "cfs_types.h"

int32_t comm_contact_schedule(int32_t elevation_deg, int32_t station_priority, int32_t pass_duration_s, int32_t data_pending_mb);

#endif /* COMM_GROUND_CONTACT_H */
