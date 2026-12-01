/* Test driver for obc_task_sched */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

int32_t obc_task_priority(int32_t task_deadline_ms, int32_t task_period_ms,
                          int32_t cpu_usage_pct, int32_t memory_free_kb,
                          int32_t task_type, int32_t missed_deadlines);

typedef struct
{
    int32_t a; int32_t b; int32_t c; int32_t d; int32_t e; int32_t f;
    int32_t expected;
} test_case_t;

static const test_case_t TEST_CASES[] =
{
    { 50, 1000, 50, 2048, 2, 0, 4 },    /* control, tight deadline → critical */
    { 200, 1000, 50, 2048, 2, 0, 3 },   /* control, normal deadline → high */
    { 100, 1000, 50, 2048, 1, 5, 2 },   /* telemetry, many misses → de-rated by health monitor */
    { 200, 1000, 50, 2048, 1, 0, 2 },   /* telemetry, approaching deadline → medium */
    { 800, 1000, 50, 2048, 1, 0, 1 },   /* telemetry, normal → low */
    { 200, 1000, 85, 2048, 3, 0, 0 },   /* payload, high CPU → skip */
    { 200, 1000, 50, 256, 3, 0, 0 },    /* payload, low memory → skip */
    { 200, 1000, 50, 2048, 3, 7, 1 },   /* payload, many misses → promote then health de-rate */
    { 200, 1000, 50, 2048, 3, 0, 1 },   /* payload, normal → low */
    { 200, 1000, 95, 2048, 0, 0, 0 },   /* housekeeping, very high CPU → defer */
    { 30, 1000, 50, 2048, 0, 0, 2 },    /* housekeeping, urgent → medium */
};

int main(int argc, char * argv[])
{
    if (argc < 2)
    {
        (void)fprintf(stderr, "usage: test_obc_task_sched <index>\n");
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
    const int32_t result = obc_task_priority(tc.a, tc.b, tc.c, tc.d, tc.e, tc.f);

    if (result != tc.expected)
    {
        (void)printf("FAIL obc_task_sched idx=%ld exp=%ld got=%ld\n",
                     (long)index, (long)tc.expected, (long)result);
        return 1;
    }

    (void)printf("OK obc_task_sched idx=%ld\n", (long)index);
    return 0;
}
