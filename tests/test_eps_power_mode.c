/* Test driver for eps_power_mode */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

int32_t eps_select_power_mode(int32_t battery_voltage_mv,
                              int32_t load_current_ma,
                              int32_t solar_power_mw);
int32_t eps_battery_safe(int32_t voltage_mv, int32_t temp_c);

typedef struct
{
    int32_t a;
    int32_t b;
    int32_t c;
    int32_t expected;
} test_case_t;

/* MC/DC test cases for eps_select_power_mode */
static const test_case_t TEST_CASES[] =
{
    { 5500, 500, 1000, 3 },    /* battery < 5800 → SAFE */
    { 6200, 900, 400, 2 },     /* battery < 6400, solar < 500, load > 800 → CRITICAL */
    { 6200, 500, 400, 1 },     /* battery < 6400, solar < 500, load <= 800 → LOW_POWER */
    { 7200, 300, 3000, 0 },    /* solar > 2000, bat < 8200, load < 400, bat > 7000 → NOMINAL */
    { 6800, 600, 2500, 4 },    /* solar > 2000, bat < 8200, else → CHARGING */
    { 7000, 1300, 800, 1 },    /* bat >= 6400, load > 1200, solar < 1000 → LOW_POWER */
    { 7000, 1600, 1500, 2 },   /* bat >= 6400, load > 1500 → CRITICAL */
    { 7000, 500, 1500, 0 },    /* bat >= 6400, normal load → NOMINAL */
};

int main(int argc, char * argv[])
{
    if (argc < 2)
    {
        (void)fprintf(stderr, "usage: test_eps_power_mode <index>\n");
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
    const int32_t result = eps_select_power_mode(tc.a, tc.b, tc.c);

    if (result != tc.expected)
    {
        (void)printf("FAIL eps_power_mode idx=%ld exp=%ld got=%ld\n",
                     (long)index, (long)tc.expected, (long)result);
        return 1;
    }

    (void)printf("OK eps_power_mode idx=%ld\n", (long)index);
    return 0;
}
