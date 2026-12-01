#ifndef BMS_CELL_PROTECT_H
#define BMS_CELL_PROTECT_H

#include <stdint.h>

/* HV battery cell protection (ISO 26262 ASIL D) */
int32_t bms_cell_protect(int32_t cell_max_mv, int32_t cell_min_mv, int32_t cell_temp_c, int32_t current_a, int32_t charging, int32_t isolation_kohm);

#endif /* BMS_CELL_PROTECT_H */
