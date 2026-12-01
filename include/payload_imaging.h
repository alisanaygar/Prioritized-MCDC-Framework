/**
 * @file payload_imaging.h
 * @brief Public API for the payload_imaging cFS module.
 */
#ifndef PAYLOAD_IMAGING_H
#define PAYLOAD_IMAGING_H

#include "cfs_types.h"

int32_t payload_select_imaging(int32_t target_visible, int32_t sun_elevation, int32_t memory_free_mb, int32_t imager_temp_c, int32_t slant_range_km, int32_t power_budget_mw);

#endif /* PAYLOAD_IMAGING_H */
