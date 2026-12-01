/**
 * @file cfs_workload.h
 * @brief Deterministic compute kernel emulating per-module processing load.
 *
 * Each decision module executes a representative computational workload
 * (control-law math, filtering, block transforms, table sweeps, ...) sized
 * in abstract work units. One unit is a fixed block of floating-point work,
 * calibrated so a unit costs on the order of 10 microseconds on the
 * reference machine. This makes per-test wall-clock time a genuine,
 * measurable dynamic metric that differs across modules.
 */

#ifndef CFS_WORKLOAD_H
#define CFS_WORKLOAD_H

#include <stdint.h>

/* Calibration constant: inner iterations per work unit. */
#define CFS_WORKLOAD_INNER_ITERS ((int32_t)3000)

/* The volatile accumulator forces the memory traffic so the loop cannot be
 * optimized away regardless of build configuration. */
static inline void cfs_workload(int32_t units)
{
    volatile double acc = 1.0;
    int32_t u;

    for (u = 0; u < units; ++u)
    {
        int32_t i;
        for (i = 0; i < CFS_WORKLOAD_INNER_ITERS; ++i)
        {
            acc += 1.0e-9 * (double)(i - u);
            if (acc > 1.0e6)
            {
                acc = 1.0;
            }
        }
    }
}

#endif /* CFS_WORKLOAD_H */
