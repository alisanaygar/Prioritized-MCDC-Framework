/**
 * @file cfs_types.h
 * @brief Common type definitions for cFS-inspired LEO satellite modules.
 *
 * This header provides satellite-specific type definitions, status codes,
 * and constants used across all decision logic modules in the
 * Prioritized MC/DC Verification Framework.
 *
 * Inspired by NASA cFS (Core Flight System) type conventions.
 * All types use fixed-width integers per MISRA-C guidelines.
 */

#ifndef CFS_TYPES_H
#define CFS_TYPES_H

#include <stdint.h>
#include <stdbool.h>

/* ======================================================================
 * Status Codes
 * ====================================================================== */

#define CFE_SUCCESS            ((int32_t)0)
#define CFE_ERROR              ((int32_t)-1)
#define CFE_STATUS_INVALID     ((int32_t)-2)

/* ======================================================================
 * Subsystem Identifiers
 * ====================================================================== */

#define SUBSYS_EPS             ((int32_t)1)
#define SUBSYS_ADCS            ((int32_t)2)
#define SUBSYS_CDH             ((int32_t)3)
#define SUBSYS_COMMS           ((int32_t)4)
#define SUBSYS_THERMAL         ((int32_t)5)
#define SUBSYS_OBC             ((int32_t)6)
#define SUBSYS_NAV             ((int32_t)7)
#define SUBSYS_PAYLOAD         ((int32_t)8)
#define SUBSYS_FDIR            ((int32_t)9)
#define SUBSYS_PROP            ((int32_t)10)

/* ======================================================================
 * EPS (Electrical Power System) Constants
 * ====================================================================== */

#define EPS_MODE_NOMINAL       ((int32_t)0)
#define EPS_MODE_LOW_POWER     ((int32_t)1)
#define EPS_MODE_CRITICAL      ((int32_t)2)
#define EPS_MODE_SAFE          ((int32_t)3)
#define EPS_MODE_CHARGING      ((int32_t)4)

#define EPS_PANEL_STOW         ((int32_t)0)
#define EPS_PANEL_DEPLOY       ((int32_t)1)
#define EPS_PANEL_PARTIAL      ((int32_t)2)
#define EPS_PANEL_ERROR        ((int32_t)3)

/* ======================================================================
 * ADCS (Attitude Determination and Control System) Constants
 * ====================================================================== */

#define ADCS_MODE_IDLE         ((int32_t)0)
#define ADCS_MODE_DETUMBLE     ((int32_t)1)
#define ADCS_MODE_SUN_POINT    ((int32_t)2)
#define ADCS_MODE_NADIR_POINT  ((int32_t)3)
#define ADCS_MODE_TARGET_TRACK ((int32_t)4)
#define ADCS_MODE_SAFE         ((int32_t)5)

#define ADCS_SENSOR_NONE       ((int32_t)0)
#define ADCS_SENSOR_SUN        ((int32_t)1)
#define ADCS_SENSOR_MAG        ((int32_t)2)
#define ADCS_SENSOR_STAR       ((int32_t)3)
#define ADCS_SENSOR_COMBO      ((int32_t)4)

/* ======================================================================
 * CDH (Command and Data Handling) Constants
 * ====================================================================== */

#define CDH_CMD_VALID          ((int32_t)0)
#define CDH_CMD_INVALID        ((int32_t)1)
#define CDH_CMD_REJECTED       ((int32_t)2)
#define CDH_CMD_ROUTE_LOCAL    ((int32_t)3)
#define CDH_CMD_ROUTE_REMOTE   ((int32_t)4)

#define CDH_WDT_RESET_NONE     ((int32_t)0)
#define CDH_WDT_RESET_SOFT     ((int32_t)1)
#define CDH_WDT_RESET_HARD     ((int32_t)2)
#define CDH_WDT_RESET_POWER    ((int32_t)3)

/* ======================================================================
 * COMMS (Communications) Constants
 * ====================================================================== */

#define COMM_ANTENNA_OMNI      ((int32_t)0)
#define COMM_ANTENNA_PATCH     ((int32_t)1)
#define COMM_ANTENNA_DIPOLE    ((int32_t)2)

#define COMM_PRIORITY_LOW      ((int32_t)0)
#define COMM_PRIORITY_NORMAL   ((int32_t)1)
#define COMM_PRIORITY_HIGH     ((int32_t)2)
#define COMM_PRIORITY_CRITICAL ((int32_t)3)

/* ======================================================================
 * Thermal Constants
 * ====================================================================== */

#define THERMAL_HEATER_OFF     ((int32_t)0)
#define THERMAL_HEATER_ON      ((int32_t)1)
#define THERMAL_HEATER_PULSE   ((int32_t)2)

/* ======================================================================
 * OBC (On-Board Computer) Constants
 * ====================================================================== */

#define OBC_ALARM_NONE         ((int32_t)0)
#define OBC_ALARM_WARNING      ((int32_t)1)
#define OBC_ALARM_CAUTION      ((int32_t)2)
#define OBC_ALARM_CRITICAL     ((int32_t)3)

/* ======================================================================
 * Navigation Constants
 * ====================================================================== */

#define NAV_MODE_IDLE          ((int32_t)0)
#define NAV_MODE_COAST         ((int32_t)1)
#define NAV_MODE_GPS           ((int32_t)2)
#define NAV_MODE_PROPAGATE     ((int32_t)3)

/* ======================================================================
 * FDIR (Fault Detection, Isolation, and Recovery) Constants
 * ====================================================================== */

#define FDIR_ACTION_NONE       ((int32_t)0)
#define FDIR_ACTION_LOG        ((int32_t)1)
#define FDIR_ACTION_RESTART    ((int32_t)2)
#define FDIR_ACTION_ISOLATE    ((int32_t)3)
#define FDIR_ACTION_SAFE_MODE  ((int32_t)4)
#define FDIR_ACTION_POWER_CYCLE ((int32_t)5)

#endif /* CFS_TYPES_H */
