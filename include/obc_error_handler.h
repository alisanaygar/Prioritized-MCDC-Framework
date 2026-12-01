/**
 * @file obc_error_handler.h
 * @brief Public API for the obc_error_handler cFS module.
 */
#ifndef OBC_ERROR_HANDLER_H
#define OBC_ERROR_HANDLER_H

#include "cfs_types.h"

int32_t obc_classify_error(int32_t error_code, int32_t error_subsystem, int32_t error_count, int32_t system_degraded, int32_t auto_recovery);

#endif /* OBC_ERROR_HANDLER_H */
