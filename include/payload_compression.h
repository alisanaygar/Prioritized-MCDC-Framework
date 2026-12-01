/**
 * @file payload_compression.h
 * @brief Public API for the payload_compression cFS module.
 */
#ifndef PAYLOAD_COMPRESSION_H
#define PAYLOAD_COMPRESSION_H

#include "cfs_types.h"

int32_t payload_compress_select(int32_t data_type, int32_t cpu_available, int32_t target_ratio, int32_t quality_req);

#endif /* PAYLOAD_COMPRESSION_H */
