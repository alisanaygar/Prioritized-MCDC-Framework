#ifndef ADAS_AEB_DECISION_H
#define ADAS_AEB_DECISION_H

#include <stdint.h>

/* Autonomous emergency braking decision (ISO 26262 ASIL D) */
int32_t adas_aeb_decision(int32_t speed_kph, int32_t ttc_ms, int32_t obj_conf_pct, int32_t driver_brake, int32_t sensor_ok, int32_t overlap_pct);

#endif /* ADAS_AEB_DECISION_H */
