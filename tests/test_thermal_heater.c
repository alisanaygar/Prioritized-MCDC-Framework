/* Test driver for thermal_heater (MUTANT ACTIVE) */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

int32_t thermal_heater_control(int32_t temp_c, int32_t setpoint_c,
                               int32_t hysteresis_c, int32_t heater_was_on,
                               int32_t power_available, int32_t zone_priority);

typedef struct
{
    int32_t a; int32_t b; int32_t c; int32_t d; int32_t e; int32_t f;
    int32_t expected;
} test_case_t;

/* Expected for ORIGINAL logic (&&).
 * MUTANT (||) will fail at hysteresis boundaries. */
static const test_case_t TEST_CASES[] =
{
    { 200, 250, 20, 0, 50, 0, 0 },    /* low power, low priority → OFF */
    { 200, 250, 20, 0, 600, 2, 1 },   /* below lower, good power → ON */
    { 200, 250, 20, 0, 300, 2, 2 },   /* below lower, low power → PULSE */
    { 240, 250, 20, 1, 600, 2, 1 },   /* in hysteresis, was on → ON (original) */
    { 240, 250, 20, 0, 600, 2, 0 },   /* in hysteresis, was off → OFF (original) */
    { 280, 250, 20, 0, 600, 2, 0 },   /* above upper → OFF (original) */
    { 280, 250, 20, 1, 600, 2, 0 },   /* above upper, was on → OFF (original) */
    { 200, 250, 20, 0, 50, 2, 2 },    /* low power, high priority, cold → PULSE */
};

int main(int argc, char * argv[])
{
    if (argc < 2)
    {
        (void)fprintf(stderr, "usage: test_thermal_heater <index>\n");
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
    const int32_t result = thermal_heater_control(tc.a, tc.b, tc.c, tc.d, tc.e, tc.f);

    if (result != tc.expected)
    {
        (void)printf("FAIL thermal_heater idx=%ld exp=%ld got=%ld\n",
                     (long)index, (long)tc.expected, (long)result);
        return 1;
    }

    (void)printf("OK thermal_heater idx=%ld\n", (long)index);
    return 0;
}
