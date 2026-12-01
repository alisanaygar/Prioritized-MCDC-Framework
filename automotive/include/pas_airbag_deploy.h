#ifndef PAS_AIRBAG_DEPLOY_H
#define PAS_AIRBAG_DEPLOY_H

#include <stdint.h>

/* Frontal / side airbag deployment (ISO 26262 ASIL D) */
int32_t pas_airbag_deploy(int32_t decel_g10, int32_t delta_v_kph, int32_t seat_occupied, int32_t belt_buckled, int32_t crash_type);

#endif /* PAS_AIRBAG_DEPLOY_H */
