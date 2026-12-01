/* Test driver for cdh_time_sync */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

int32_t cdh_time_sync_action(int32_t gps_time_valid, int32_t drift_ms,
                             int32_t last_sync_s, int32_t oscillator_stable);

typedef struct { int32_t a; int32_t b; int32_t c; int32_t d; int32_t expected; } test_case_t;

static const test_case_t TEST_CASES[] =
{
    { 1, 5,   100, 1, 0 },   /* disciplined -> hold */
    { 1, 600, 100, 1, 4 },   /* huge drift -> FDIR flag */
    { 1, 100, 100, 1, 1 },   /* moderate, stable -> slew */
    { 1, 100, 100, 0, 2 },   /* moderate, unstable -> step */
    { 0, 0,   1000, 1, 3 },  /* no GPS, stable, recent -> freewheel */
    { 0, 0,   5000, 1, 4 },  /* no GPS, stale -> flag */
    { 0, 0,   100, 0, 4 },   /* no GPS, unstable -> flag */
    { 1, 530, 100, 1, 2 },   /* just above step threshold, in limit band -> step */
};

int main(int argc, char * argv[])
{
    if (argc < 2) { (void)fprintf(stderr, "usage: test_cdh_time_sync <index>\n"); return 2; }
    const int32_t index = (int32_t)atoi(argv[1]);
    const int32_t count = (int32_t)(sizeof(TEST_CASES) / sizeof(TEST_CASES[0]));
    if ((index < 0) || (index >= count)) { (void)fprintf(stderr, "invalid index\n"); return 2; }
    const test_case_t tc = TEST_CASES[index];
    const int32_t result = cdh_time_sync_action(tc.a, tc.b, tc.c, tc.d);
    if (result != tc.expected) {
        (void)printf("FAIL cdh_time_sync idx=%ld exp=%ld got=%ld\n", (long)index, (long)tc.expected, (long)result);
        return 1;
    }
    (void)printf("OK cdh_time_sync idx=%ld\n", (long)index);
    return 0;
}
