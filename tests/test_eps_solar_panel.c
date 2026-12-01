/* Test driver for eps_solar_panel */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

int32_t eps_solar_panel_deploy(int32_t attitude_stable,
                               int32_t eclipse_flag,
                               int32_t battery_soc_pct,
                               int32_t angular_rate_dps);

typedef struct
{
    int32_t a;
    int32_t b;
    int32_t c;
    int32_t d;
    int32_t expected;
} test_case_t;

/* MC/DC test cases for eps_solar_panel_deploy */
static const test_case_t TEST_CASES[] =
{
    { 1, 0, 50, 60, 0 },      /* high angular rate → STOW */
    { 1, 1, 20, 10, 1 },      /* eclipse, low bat, stable → DEPLOY */
    { 0, 1, 20, 10, 2 },      /* eclipse, low bat, not stable → PARTIAL */
    { 1, 0, 50, 5, 1 },       /* sunlight, stable, bat < 80 → DEPLOY */
    { 1, 0, 90, 5, 1 },       /* sunlight, stable, bat >= 80, rate < 10 → DEPLOY */
    { 1, 0, 90, 15, 2 },      /* sunlight, stable, bat >= 80, rate >= 10 → PARTIAL */
    { 0, 0, 50, 15, 2 },      /* sunlight, unstable, rate < 20 → PARTIAL */
    { 0, 0, 50, 25, 0 },      /* sunlight, unstable, rate >= 20 → STOW */
};

int main(int argc, char * argv[])
{
    if (argc < 2)
    {
        (void)fprintf(stderr, "usage: test_eps_solar_panel <index>\n");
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
    const int32_t result = eps_solar_panel_deploy(tc.a, tc.b, tc.c, tc.d);

    if (result != tc.expected)
    {
        (void)printf("FAIL eps_solar_panel idx=%ld exp=%ld got=%ld\n",
                     (long)index, (long)tc.expected, (long)result);
        return 1;
    }

    (void)printf("OK eps_solar_panel idx=%ld\n", (long)index);
    return 0;
}
