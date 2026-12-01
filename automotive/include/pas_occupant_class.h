#ifndef PAS_OCCUPANT_CLASS_H
#define PAS_OCCUPANT_CLASS_H

#include <stdint.h>

/* Occupant classification (ISO 26262 ASIL B) */
int32_t pas_occupant_class(int32_t seat_weight_kg, int32_t child_seat_tag, int32_t seat_pos_mm, int32_t belt_tension_n, int32_t sensor_ok);

#endif /* PAS_OCCUPANT_CLASS_H */
