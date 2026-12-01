/* Test driver for cdh_memory_scrub */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

int32_t cdh_memory_scrub_action(int32_t seu_count, int32_t time_since_scrub,
                                int32_t in_saa, int32_t cpu_load_pct,
                                int32_t critical_task);

typedef struct
{
    int32_t a; int32_t b; int32_t c; int32_t d; int32_t e;
    int32_t expected;
} test_case_t;

static const test_case_t TEST_CASES[] =
{
    { 60, 100, 0, 50, 1, 1 },     /* high SEU, critical task → background */
    { 60, 100, 0, 50, 0, 2 },     /* high SEU, no critical → immediate */
    { 15, 100, 1, 40, 0, 2 },     /* in SAA, SEU > 10, low CPU → immediate */
    { 15, 100, 1, 60, 0, 1 },     /* in SAA, SEU > 10, high CPU → background */
    { 3, 4000, 0, 50, 0, 3 },     /* periodic, low CPU, no critical → deep */
    { 3, 4000, 0, 80, 0, 1 },     /* periodic, moderate CPU → background */
    { 3, 4000, 0, 95, 0, 0 },     /* periodic, high CPU → defer */
    { 8, 700, 0, 50, 0, 1 },      /* minor SEU, moderate time → background */
    { 2, 300, 0, 50, 0, 0 },      /* low SEU, recent scrub → skip */
};

int main(int argc, char * argv[])
{
    if (argc < 2)
    {
        (void)fprintf(stderr, "usage: test_cdh_memory_scrub <index>\n");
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
    const int32_t result = cdh_memory_scrub_action(tc.a, tc.b, tc.c, tc.d, tc.e);

    if (result != tc.expected)
    {
        (void)printf("FAIL cdh_memory_scrub idx=%ld exp=%ld got=%ld\n",
                     (long)index, (long)tc.expected, (long)result);
        return 1;
    }

    (void)printf("OK cdh_memory_scrub idx=%ld\n", (long)index);
    return 0;
}
