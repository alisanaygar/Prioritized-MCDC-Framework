/**
 * @file auto_types.h
 * @brief Shared definitions for the automotive decision modules.
 *
 * MUT_DECISION(sel, k, c) evaluates decision c, negated when the module's
 * mutant selector equals k. Each module defines its selector MUT_<MODULE>
 * (default -1, i.e. clean), so a build activates at most one mutant per module.
 *
 * auto_workload() is the same deterministic compute kernel as cfs_workload.h:
 * one unit is a fixed block of floating-point work (~10 us on the reference
 * machine). Each module requests units proportional to the duration of the
 * test-drive maneuver its vectors represent.
 */

#ifndef AUTO_TYPES_H
#define AUTO_TYPES_H

#include <stdint.h>

#define MUT_DECISION(sel, k, c) (((sel) == (k)) ? !(c) : (c))

#define AUTO_WORKLOAD_INNER_ITERS ((int32_t)3000)

static inline void auto_workload(int32_t units)
{
    volatile double acc = 1.0;
    int32_t u;

    for (u = 0; u < units; ++u)
    {
        int32_t i;
        for (i = 0; i < AUTO_WORKLOAD_INNER_ITERS; ++i)
        {
            acc += 1.0e-9 * (double)(i - u);
            if (acc > 1.0e6)
            {
                acc = 1.0;
            }
        }
    }
}

#endif /* AUTO_TYPES_H */
