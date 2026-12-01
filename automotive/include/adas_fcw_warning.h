#ifndef ADAS_FCW_WARNING_H
#define ADAS_FCW_WARNING_H

#include <stdint.h>

/* Forward collision warning (ISO 26262 ASIL B) */
int32_t adas_fcw_warning(int32_t speed_kph, int32_t ttc_ms, int32_t driver_attn_pct, int32_t obj_conf_pct);

#endif /* ADAS_FCW_WARNING_H */
