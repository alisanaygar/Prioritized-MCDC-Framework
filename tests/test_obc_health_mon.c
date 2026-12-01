/* Test driver for obc_health_mon (MUTANT ACTIVE) */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

int32_t obc_system_alarm(int32_t cpu_temp_c, int32_t cpu_usage_pct,
                         int32_t memory_free_kb, int32_t bus_errors,
                         int32_t uptime_hours, int32_t reboot_count);
int32_t obc_subsystem_alive(int32_t heartbeat_age_ms, int32_t max_age_ms,
                            int32_t consecutive_miss);

typedef struct
{
    int32_t a; int32_t b; int32_t c; int32_t d; int32_t e; int32_t f;
    int32_t expected;
} test_case_t;

/* Expected for ORIGINAL logic (<256).
 * MUTANT (>256) will give wrong alarm levels. */
static const test_case_t TEST_CASES[] =
{
    { 900, 50, 1024, 5, 100, 0, 3 },    /* CPU too hot → CRITICAL */
    { 600, 50, 32, 5, 100, 0, 3 },      /* very low memory → CRITICAL */
    { 600, 50, 1024, 150, 100, 5, 3 },   /* bus errors + reboots → CRITICAL */
    { 750, 95, 1024, 5, 100, 0, 3 },    /* hot + high CPU → CRITICAL */
    { 750, 50, 1024, 5, 100, 0, 2 },    /* hot, moderate CPU → CAUTION */
    { 500, 50, 200, 5, 800, 0, 2 },     /* low memory, long uptime → CAUTION (original) */
    { 500, 50, 200, 5, 100, 0, 1 },     /* low memory, short uptime → WARNING (original) */
    { 500, 50, 1024, 30, 100, 0, 1 },   /* bus errors → WARNING */
    { 500, 85, 1024, 5, 200, 0, 1 },    /* high CPU, long uptime → WARNING */
    { 500, 50, 1024, 5, 100, 2, 1 },    /* multiple reboots → WARNING */
    { 500, 50, 1024, 5, 100, 0, 0 },    /* all normal → NONE */
};

int main(int argc, char * argv[])
{
    if (argc < 2)
    {
        (void)fprintf(stderr, "usage: test_obc_health_mon <index>\n");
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
    const int32_t result = obc_system_alarm(tc.a, tc.b, tc.c, tc.d, tc.e, tc.f);

    if (result != tc.expected)
    {
        (void)printf("FAIL obc_health_mon idx=%ld exp=%ld got=%ld\n",
                     (long)index, (long)tc.expected, (long)result);
        return 1;
    }

    (void)printf("OK obc_health_mon idx=%ld\n", (long)index);
    return 0;
}
