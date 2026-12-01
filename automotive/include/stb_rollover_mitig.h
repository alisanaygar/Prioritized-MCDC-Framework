#ifndef STB_ROLLOVER_MITIG_H
#define STB_ROLLOVER_MITIG_H

#include <stdint.h>

/* Rollover mitigation (ISO 26262 ASIL C) */
int32_t stb_rollover_mitig(int32_t roll_rate_dps, int32_t lat_acc_mg, int32_t veh_speed_kph, int32_t ssf_x100, int32_t load_kg);

#endif /* STB_ROLLOVER_MITIG_H */
