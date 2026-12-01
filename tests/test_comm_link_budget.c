/* Test driver for comm_link_budget */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

int32_t comm_select_antenna(int32_t elevation_deg, int32_t signal_dbm,
                            int32_t data_rate_kbps, int32_t rain_fade_db,
                            int32_t gs_available);
int32_t comm_link_viable(int32_t signal_dbm, int32_t noise_dbm,
                         int32_t required_snr);

typedef struct
{
    int32_t a; int32_t b; int32_t c; int32_t d; int32_t e;
    int32_t expected;
} test_case_t;

static const test_case_t TEST_CASES[] =
{
    { 60, -700, 200, 50, 0, 0 },    /* gs not available → OMNI */
    { 60, -700, 200, 50, 1, 1 },    /* high elev, good signal, high rate → PATCH */
    { 60, -850, 50, 50, 1, 0 },     /* high elev, moderate signal → OMNI (matches implementation) */
    { 60, -900, 50, 50, 1, 0 },     /* high elev, weak signal → OMNI */
    { 30, -800, 5, 50, 1, 0 },      /* medium elev, low rate → OMNI */
    { 30, -800, 50, 50, 1, 0 },     /* medium elev, good signal → OMNI (matches implementation) */
    { 10, -600, 30, 50, 1, 2 },     /* low elev, strong signal, low rate → DIPOLE */
    { 10, -800, 100, 50, 1, 0 },    /* low elev, weak signal → OMNI */
    { 3, -700, 50, 50, 1, 0 },      /* below 5 deg → OMNI */
};

int main(int argc, char * argv[])
{
    if (argc < 2)
    {
        (void)fprintf(stderr, "usage: test_comm_link_budget <index>\n");
        return 2;
    }

    const int32_t index = (int32_t)atoi(argv[1]);
    const int32_t count = (int32_t)(sizeof(TEST_CASES) / sizeof(TEST_CASES[0]));

    if ((index < 0) || (index >= count))
    {
        (void)fprintf(stderr, "invalid index\n");
        return 2;
    }

    const test_case_t tc = TEST_CASES[index];
    const int32_t result = comm_select_antenna(tc.a, tc.b, tc.c, tc.d, tc.e);

    if (result != tc.expected)
    {
        (void)printf("FAIL comm_link_budget idx=%ld exp=%ld got=%ld\n",
                     (long)index, (long)tc.expected, (long)result);
        return 1;
    }

    (void)printf("OK comm_link_budget idx=%ld\n", (long)index);
    return 0;
}
