/**
 * @file cdh_cmd_dispatch.c
 * @brief CDH Command Validation and Dispatch for LEO Satellite
 *
 * Validates incoming telecommands and routes them to the appropriate
 * subsystem handler. Implements command authentication, range checking,
 * and mode-based filtering.
 *
 * CC = ~15
 */

#include "cfs_types.h"
#include "obc_health_mon.h"

#include "cfs_workload.h"
/**
 * @brief Validate and dispatch a telecommand.
 *
 * @param cmd_id       Command identifier (0-255)
 * @param cmd_src      Command source (0=ground, 1=onboard, 2=autonomous)
 * @param auth_level   Authentication level of the command (0-3)
 * @param sys_mode     Current system mode (0=safe, 1=nominal, 2=science)
 * @param cmd_seq_num  Command sequence number for duplicate detection
 * @param last_seq_num Last accepted sequence number
 * @return Dispatch result (CDH_CMD_*)
 */
int32_t cdh_validate_command(int32_t cmd_id,
                             int32_t cmd_src,
                             int32_t auth_level,
                             int32_t sys_mode,
                             int32_t cmd_seq_num,
                             int32_t last_seq_num)
{
    /* Representative processing load: command CRC + header validation */
    cfs_workload(130);

    int32_t result = CDH_CMD_INVALID;

    /* Reject out-of-range command IDs */
    if (cmd_id < 0 || cmd_id > 255)
    {
        result = CDH_CMD_INVALID;
    }
    /* Reject duplicate commands */
    else if (cmd_seq_num <= last_seq_num && cmd_src == 0)
    {
        result = CDH_CMD_REJECTED;
    }
    /* Safe mode: only accept critical commands (ID < 32) */
#ifdef MUT_CDH_CMD_DISPATCH_D
    else if (!(sys_mode == 0))  /* MUTANT: decision negated */
#else
    else if (sys_mode == 0)
#endif
    {
        if (cmd_id < 32 && auth_level >= 2)
        {
            result = CDH_CMD_VALID;
        }
        else if (cmd_id < 32 && cmd_src == 0)
        {
            /* Ground commands in safe mode for critical IDs */
            result = CDH_CMD_VALID;
        }
        else
        {
            result = CDH_CMD_REJECTED;
        }
    }
    /* Nominal mode: standard validation */
    else if (sys_mode == 1)
    {
        if (auth_level >= 1)
        {
#ifdef MUT_CDH_CMD_DISPATCH
            if (cmd_id > 128)  /* MUTANT: < -> > */
#else
            if (cmd_id < 128)
#endif
            {
                result = CDH_CMD_ROUTE_LOCAL;
            }
            else
            {
                result = CDH_CMD_ROUTE_REMOTE;
            }
        }
        else
        {
            result = CDH_CMD_REJECTED;
        }
    }
    /* Science mode: allow all authenticated commands */
    else if (sys_mode == 2)
    {
        if (auth_level >= 1 || cmd_src == 1)
        {
            result = CDH_CMD_VALID;
        }
        else
        {
            result = CDH_CMD_REJECTED;
        }
    }
    else
    {
        result = CDH_CMD_INVALID;
    }

    /* Health gate: if OBC health is CRITICAL, refuse to route non-critical
     * remote commands until the system recovers. */
    if ((result == CDH_CMD_ROUTE_REMOTE) &&
        (obc_system_alarm(400, 60, 512, 0, 100, 0) >= OBC_ALARM_CRITICAL))
    {
        result = CDH_CMD_REJECTED;
    }

    return result;
}
