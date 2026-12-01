/* Test driver for obc_error_handler */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

int32_t obc_classify_error(int32_t error_code, int32_t error_subsystem,
                           int32_t error_count, int32_t system_degraded,
                           int32_t auto_recovery);

typedef struct
{
    int32_t a; int32_t b; int32_t c; int32_t d; int32_t e;
    int32_t expected;
} test_case_t;

static const test_case_t TEST_CASES[] =
{
    { 950, 1, 1, 1, 1, 4 },       /* critical, degraded → safe_mode */
    { 950, 1, 1, 0, 1, 3 },       /* critical, auto_recovery → restart_subsystem */
    { 950, 1, 1, 0, 0, 1 },       /* critical, no auto → log */
    { 600, 1, 6, 0, 1, 3 },       /* severe, many errors, auto → restart_subsystem */
    { 600, 1, 4, 0, 1, 2 },       /* severe, some errors → restart_app */
    { 600, 1, 1, 0, 1, 1 },       /* severe, few errors → log */
    { 300, 2, 4, 0, 1, 2 },       /* moderate, ADCS, many → restart_app */
    { 300, 4, 2, 0, 1, 1 },       /* moderate, non-critical, few → log */
    { 100, 1, 1, 0, 1, 1 },       /* minor → log */
    { 0, 1, 0, 0, 1, 0 },         /* no error → ignore */
};

int main(int argc, char * argv[])
{
    if (argc < 2)
    {
        (void)fprintf(stderr, "usage: test_obc_error_handler <index>\n");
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
    const int32_t result = obc_classify_error(tc.a, tc.b, tc.c, tc.d, tc.e);

    if (result != tc.expected)
    {
        (void)printf("FAIL obc_error_handler idx=%ld exp=%ld got=%ld\n",
                     (long)index, (long)tc.expected, (long)result);
        return 1;
    }

    (void)printf("OK obc_error_handler idx=%ld\n", (long)index);
    return 0;
}
