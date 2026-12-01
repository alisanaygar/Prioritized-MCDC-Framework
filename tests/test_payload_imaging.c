/* Test driver for payload_imaging (MUTANT ACTIVE) */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

int32_t payload_select_imaging(int32_t target_visible, int32_t sun_elevation,
                               int32_t memory_free_mb, int32_t imager_temp_c,
                               int32_t slant_range_km, int32_t power_budget_mw);

typedef struct
{
    int32_t a; int32_t b; int32_t c; int32_t d; int32_t e; int32_t f;
    int32_t expected;
} test_case_t;

/* Expected for ORIGINAL logic (sun_elevation > 15).
 * MUTANT (< 15) inverts the condition. */
static const test_case_t TEST_CASES[] =
{
    { 0, 45, 100, 300, 500, 1000, 1 },   /* not visible, has power → standby */
    { 0, 45, 100, 300, 500, 200, 0 },    /* not visible, low power → off */
    { 1, 45, 100, 600, 500, 3000, 1 },   /* visible, sensor hot → standby */
    { 1, 45, 5, 300, 500, 3000, 0 },     /* visible, no memory → off */
    { 1, 45, 200, 300, 400, 5000, 5 },   /* visible, good light, close, resources → burst (original) */
    { 1, 30, 80, 300, 600, 3000, 4 },    /* visible, good light, medium range → high_res (original) */
    { 1, 20, 40, 300, 1000, 3000, 3 },   /* visible, good light, far → medium_res (original) */
    { 1, 10, 80, 300, 600, 3000, 2 },    /* visible, poor light, resources → low_res (original) */
    { 1, 3, 80, 300, 600, 3000, 0 },     /* visible, too dark → off */
};

int main(int argc, char * argv[])
{
    if (argc < 2)
    {
        (void)fprintf(stderr, "usage: test_payload_imaging <index>\n");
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
    const int32_t result = payload_select_imaging(tc.a, tc.b, tc.c, tc.d, tc.e, tc.f);

    if (result != tc.expected)
    {
        (void)printf("FAIL payload_imaging idx=%ld exp=%ld got=%ld\n",
                     (long)index, (long)tc.expected, (long)result);
        return 1;
    }

    (void)printf("OK payload_imaging idx=%ld\n", (long)index);
    return 0;
}
