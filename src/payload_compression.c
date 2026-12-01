/**
 * @file payload_compression.c
 * @brief Payload Compression Mode Selection for LEO Satellite
 *
 * Chooses an image/science compression scheme from data type, available CPU,
 * the requested compression ratio, and the science quality requirement.
 *
 * CC = ~15
 */

#include "cfs_types.h"

#include "cfs_workload.h"
/**
 * @brief Select a compression mode for a science product.
 *
 * @param data_type      Product type (0=housekeeping, 1=image, 2=hyperspectral, 3=video)
 * @param cpu_available  Spare CPU headroom in percent
 * @param target_ratio   Desired compression ratio (x10, e.g. 25 = 2.5:1)
 * @param quality_req    Quality requirement (0=lossy_ok, 1=near_lossless, 2=lossless)
 * @return Mode: 0=none, 1=fast_lossy, 2=balanced, 3=high_ratio, 4=lossless
 */
int32_t payload_compress_select(int32_t data_type,
                                int32_t cpu_available,
                                int32_t target_ratio,
                                int32_t quality_req)
{
    /* Representative processing load: DCT block transform */
    cfs_workload(2000);

    int32_t mode = 0;

    /* Lossless mandated: only choice is an entropy coder */
    if (quality_req == 2)
    {
#ifdef MUT_PAYLOAD_COMPRESSION
        if (cpu_available < 30)  /* MUTANT: > -> < */
#else
        if (cpu_available > 30)
#endif
        {
            mode = 4;  /* lossless */
        }
        else
        {
            mode = 0;  /* not enough CPU: store uncompressed */
        }
    }
    /* Housekeeping: cheap and simple */
#ifdef MUT_PAYLOAD_COMPRESSION_D
    else if (!(data_type == 0))  /* MUTANT: decision negated */
#else
    else if (data_type == 0)
#endif
    {
        mode = 1;  /* fast lossy is plenty */
    }
    /* Heavy products (hyperspectral / video) */
    else if (data_type >= 2)
    {
        if (cpu_available < 25)
        {
            mode = 1;  /* cannot afford the good coder */
        }
        else if (target_ratio >= 40 && quality_req == 0)
        {
            mode = 3;  /* aggressive high ratio */
        }
        else
        {
            mode = 2;  /* balanced */
        }
    }
    /* Ordinary imagery */
    else
    {
        if (quality_req == 1 && cpu_available > 40)
        {
            mode = 2;  /* balanced for near-lossless */
        }
        else if (target_ratio >= 30)
        {
            mode = 3;
        }
        else
        {
            mode = 1;
        }
    }

    return mode;
}
