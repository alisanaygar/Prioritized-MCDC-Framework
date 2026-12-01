#ifndef BRK_EBD_DISTRIBUTION_H
#define BRK_EBD_DISTRIBUTION_H

#include <stdint.h>

/* Electronic brake-force distribution (ISO 26262 ASIL C) */
int32_t brk_ebd_distribution(int32_t front_slip_pct, int32_t rear_slip_pct, int32_t decel_pct_g, int32_t load_kg, int32_t abs_active);

#endif /* BRK_EBD_DISTRIBUTION_H */
