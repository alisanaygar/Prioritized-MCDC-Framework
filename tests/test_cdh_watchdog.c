/* Test driver for cdh_watchdog */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

int32_t cdh_watchdog_action(int32_t timeout_count, int32_t system_state,
                            int32_t error_log_full, int32_t uptime_seconds);

typedef struct
{
    int32_t a; int32_t b; int32_t c; int32_t d;
    int32_t expected;
} test_case_t;

static const test_case_t TEST_CASES[] =
{
    { 0, 1, 0, 1000, 0 },     /* no timeout → NONE */
    { 1, 1, 0, 1000, 1 },     /* first timeout → SOFT */
    { 2, 0, 0, 1000, 2 },     /* boot with multiple → HARD */
    { 3, 2, 1, 1000, 2 },     /* degraded, log full → HARD */
    { 2, 1, 0, 1000, 1 },     /* nominal, few timeouts → SOFT */
    { 5, 1, 0, 1000, 2 },     /* many timeouts → HARD */
    { 15, 1, 0, 500, 3 },     /* extreme, uptime > 300 → POWER */
    { 15, 1, 0, 100, 3 },     /* extreme timeout storm → FDIR commands POWER cycle */
};

int main(int argc, char * argv[])
{
    if (argc < 2)
    {
        (void)fprintf(stderr, "usage: test_cdh_watchdog <index>\n");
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
    const int32_t result = cdh_watchdog_action(tc.a, tc.b, tc.c, tc.d);

    if (result != tc.expected)
    {
        (void)printf("FAIL cdh_watchdog idx=%ld exp=%ld got=%ld\n",
                     (long)index, (long)tc.expected, (long)result);
        return 1;
    }

    (void)printf("OK cdh_watchdog idx=%ld\n", (long)index);
    return 0;
}
