/* Test driver for adcs_safe_mode (MUTANT ACTIVE) */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

int32_t adcs_enter_safe_mode(int32_t attitude_error_deg,
                             int32_t battery_soc_pct,
                             int32_t sensor_health,
                             int32_t cmd_override,
                             int32_t consecutive_errors);
int32_t adcs_exit_safe_mode(int32_t attitude_stable,
                            int32_t battery_soc_pct,
                            int32_t sensor_count,
                            int32_t ground_cmd_exit);

typedef struct
{
    int32_t a; int32_t b; int32_t c; int32_t d; int32_t e;
    int32_t expected;
} test_case_t;

/* MC/DC test cases for adcs_enter_safe_mode
 * Expected values are for ORIGINAL (non-mutated) logic.
 * The mutant (&&→||) will cause test failures. */
static const test_case_t TEST_CASES[] =
{
    { 100, 50, 7, 1, 0, 1 },  /* cmd_override → safe mode */
    { 350, 50, 7, 0, 6, 1 },  /* high error AND many errors → safe (original) */
    { 100, 50, 7, 0, 6, 0 },  /* low error, many errors but && fails → no safe (original) */
    { 350, 50, 7, 0, 3, 0 },  /* high error but few errors → no safe (original) */
    { 100, 10, 7, 0, 0, 1 },  /* low battery → safe mode */
    { 100, 50, 0, 0, 0, 1 },  /* no sensors → safe mode */
    { 200, 50, 3, 0, 0, 0 },  /* no star, sun+mag present, moderate error → no safe (original logic) */
    { 200, 25, 3, 0, 0, 1 },  /* no star, high error, low battery → safe */
    { 200, 50, 7, 0, 0, 0 },  /* normal conditions → no safe */
    { 100, 80, 7, 0, 2, 0 },  /* healthy system → no safe */
};

int main(int argc, char * argv[])
{
    if (argc < 2)
    {
        (void)fprintf(stderr, "usage: test_adcs_safe_mode <index>\n");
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
    const int32_t result = adcs_enter_safe_mode(tc.a, tc.b, tc.c, tc.d, tc.e);

    if (result != tc.expected)
    {
        (void)printf("FAIL adcs_safe_mode idx=%ld exp=%ld got=%ld\n",
                     (long)index, (long)tc.expected, (long)result);
        return 1;
    }

    (void)printf("OK adcs_safe_mode idx=%ld\n", (long)index);
    return 0;
}
