/**
 * @file cdh_cmd_dispatch.h
 * @brief Public API for the cdh_cmd_dispatch cFS module.
 */
#ifndef CDH_CMD_DISPATCH_H
#define CDH_CMD_DISPATCH_H

#include "cfs_types.h"

int32_t cdh_validate_command(int32_t cmd_id, int32_t cmd_src, int32_t auth_level, int32_t sys_mode, int32_t cmd_seq_num, int32_t last_seq_num);

#endif /* CDH_CMD_DISPATCH_H */
