#ifndef PAS_BELT_PRETENSION_H
#define PAS_BELT_PRETENSION_H

#include <stdint.h>

/* Seat-belt pretensioner (ISO 26262 ASIL C) */
int32_t pas_belt_pretension(int32_t decel_g10, int32_t delta_v_kph, int32_t belt_buckled, int32_t aeb_active, int32_t lat_acc_mg);

#endif /* PAS_BELT_PRETENSION_H */
