/* Test driver for fdir_fault_isolate (MUTANT ACTIVE) */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

int32_t fdir_determine_action(int32_t fault_type, int32_t fault_severity,
                              int32_t subsystem_id, int32_t redundancy_avail,
                              int32_t fault_persist_s, int32_t auto_recover);
int32_t fdir_check_threshold(int32_t value, int32_t lower_limit,
                             int32_t upper_limit, int32_t rate_of_change,
                             int32_t max_rate);

typedef struct
{
    int32_t a; int32_t b; int32_t c; int32_t d; int32_t e; int32_t f;
    int32_t expected;
} test_case_t;

/* Expected for ORIGINAL logic (fault_type == 2 || fault_type == 3).
 * MUTANT (&& instead of ||) means power_cycle never triggers. */
static const test_case_t TEST_CASES[] =
{
    { 0, 0, 1, 1, 10, 1, 0 },     /* no fault → NONE */
    { 2, 4, 1, 1, 10, 1, 5 },     /* critical, power type, redundancy → POWER_CYCLE (original) */
    { 3, 4, 1, 1, 10, 1, 5 },     /* critical, thermal type, redundancy → POWER_CYCLE (original) */
    { 4, 4, 2, 1, 10, 1, 4 },     /* critical, attitude → SAFE_MODE */
    { 5, 4, 1, 1, 10, 1, 2 },     /* critical, software, redundancy → RESTART */
    { 1, 4, 1, 0, 10, 1, 4 },     /* critical, auto, no redundancy → SAFE_MODE */
    { 1, 4, 1, 0, 10, 0, 1 },     /* critical, no auto → LOG */
    { 1, 3, 1, 1, 90, 1, 3 },     /* high, persistent, redundancy → ISOLATE */
    { 1, 3, 1, 0, 90, 1, 2 },     /* high, persistent, no redundancy → RESTART */
    { 1, 3, 1, 0, 40, 1, 2 },     /* high, moderate → RESTART */
    { 1, 3, 1, 0, 10, 1, 1 },     /* high, brief → LOG */
    { 1, 2, 2, 0, 40, 1, 2 },     /* medium, ADCS, persistent → RESTART */
    { 1, 1, 1, 0, 10, 1, 1 },     /* low → LOG */
};

int main(int argc, char * argv[])
{
    if (argc < 2)
    {
        (void)fprintf(stderr, "usage: test_fdir_fault_isolate <index>\n");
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
    const int32_t result = fdir_determine_action(tc.a, tc.b, tc.c, tc.d, tc.e, tc.f);

    if (result != tc.expected)
    {
        (void)printf("FAIL fdir_fault_isolate idx=%ld exp=%ld got=%ld\n",
                     (long)index, (long)tc.expected, (long)result);
        return 1;
    }

    (void)printf("OK fdir_fault_isolate idx=%ld\n", (long)index);
    return 0;
}
