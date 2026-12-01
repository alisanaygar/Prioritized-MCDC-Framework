/**
 * @file obc_boot_mgr.h
 * @brief Public API for the obc_boot_mgr cFS module.
 */
#ifndef OBC_BOOT_MGR_H
#define OBC_BOOT_MGR_H

#include "cfs_types.h"

int32_t obc_boot_action(int32_t boot_count, int32_t last_image_valid, int32_t watchdog_resets, int32_t memory_ok);

#endif /* OBC_BOOT_MGR_H */
