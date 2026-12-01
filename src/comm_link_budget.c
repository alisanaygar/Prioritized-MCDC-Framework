/**
 * @file comm_link_budget.c
 * @brief COMMS Link Budget and Antenna Selection for LEO Satellite
 *
 * Evaluates communication link margin and selects the optimal antenna
 * configuration based on elevation angle, signal strength, and data rate
 * requirements.
 *
 * CC = ~15
 */

#include "cfs_types.h"

#include "cfs_workload.h"
/**
 * @brief Select antenna based on link budget analysis.
 *
 * @param elevation_deg    Ground station elevation angle (0-90 degrees)
 * @param signal_dbm       Received signal strength in dBm (x10 for integer)
 * @param data_rate_kbps   Required data rate in kbps
 * @param rain_fade_db     Rain fade attenuation in dB (x10)
 * @param gs_available     1 if ground station is available
 * @return Antenna selection (COMM_ANTENNA_*)
 */
int32_t comm_select_antenna(int32_t elevation_deg,
                            int32_t signal_dbm,
                            int32_t data_rate_kbps,
                            int32_t rain_fade_db,
                            int32_t gs_available)
{
    /* Representative processing load: RF link-margin computation */
    cfs_workload(800);

    int32_t antenna = COMM_ANTENNA_OMNI;
    int32_t effective_signal;

    if (gs_available == 0)
    {
        return COMM_ANTENNA_OMNI;
    }

    /* Calculate effective signal considering rain fade */
    effective_signal = signal_dbm - rain_fade_db;

    /* High elevation: use patch antenna for best performance */
#ifdef MUT_COMM_LINK_BUDGET_D
    if (!(elevation_deg > 45))  /* MUTANT: decision negated */
#else
    if (elevation_deg > 45)
#endif
    {
#ifdef MUT_COMM_LINK_BUDGET
        if (effective_signal > -800 && data_rate_kbps < 100)  /* MUTANT: > -> < */
#else
        if (effective_signal > -800 && data_rate_kbps > 100)
#endif
        {
            antenna = COMM_ANTENNA_PATCH;
        }
        else if (effective_signal > -900)
        {
            antenna = COMM_ANTENNA_DIPOLE;
        }
        else
        {
            antenna = COMM_ANTENNA_OMNI;
        }
    }
    /* Medium elevation */
    else if (elevation_deg > 15)
    {
        if (data_rate_kbps <= 10)
        {
            antenna = COMM_ANTENNA_OMNI;
        }
        else if (effective_signal > -850)
        {
            antenna = COMM_ANTENNA_DIPOLE;
        }
        else
        {
            antenna = COMM_ANTENNA_OMNI;
        }
    }
    /* Low elevation: omni only */
    else if (elevation_deg > 5)
    {
        if (effective_signal > -700 && data_rate_kbps <= 50)
        {
            antenna = COMM_ANTENNA_DIPOLE;
        }
        else
        {
            antenna = COMM_ANTENNA_OMNI;
        }
    }
    else
    {
        /* Below horizon: no link */
        antenna = COMM_ANTENNA_OMNI;
    }

    return antenna;
}

/**
 * @brief Determine if link margin is sufficient for communication.
 *
 * @param signal_dbm   Received signal strength (x10)
 * @param noise_dbm    Noise floor (x10)
 * @param required_snr Required SNR for modulation scheme (x10)
 * @return 1 if link is viable, 0 if not
 */
int32_t comm_link_viable(int32_t signal_dbm, int32_t noise_dbm,
                         int32_t required_snr)
{
    int32_t snr = signal_dbm - noise_dbm;

    if (snr >= required_snr + 30)
    {
        return 1;  /* Good margin */
    }
    else if (snr >= required_snr)
    {
        return 1;  /* Marginal but OK */
    }
    else
    {
        return 0;  /* Insufficient */
    }
}
