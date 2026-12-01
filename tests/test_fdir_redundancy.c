/* Test driver for fdir_redundancy */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

int32_t fdir_redundancy_switch(int32_t unit_a_health, int32_t unit_b_health,
                               int32_t current_unit, int32_t switchover_count);

typedef struct { int32_t a; int32_t b; int32_t c; int32_t d; int32_t expected; } test_case_t;

static const test_case_t TEST_CASES[] =
{
    { 3, 3, 0, 0, 0 },   /* active healthy -> stay */
    { 0, 3, 0, 0, 1 },   /* active failed, healthy spare -> switch */
    { 0, 1, 0, 0, 2 },   /* both weak -> cross-strap */
    { 0, 0, 0, 0, 3 },   /* both failed -> safe mode */
    { 1, 3, 0, 0, 1 },   /* active degraded, spare nominal -> switch */
    { 1, 1, 0, 0, 0 },   /* active degraded, spare weak -> ride it out */
    { 3, 3, 0, 4, 4 },   /* too many switchovers -> lockout */
    { 0, 3, 1, 4, 4 },   /* switchover cap reached, active(B) healthy -> lockout */
};

int main(int argc, char * argv[])
{
    if (argc < 2) { (void)fprintf(stderr, "usage: test_fdir_redundancy <index>\n"); return 2; }
    const int32_t index = (int32_t)atoi(argv[1]);
    const int32_t count = (int32_t)(sizeof(TEST_CASES) / sizeof(TEST_CASES[0]));
    if ((index < 0) || (index >= count)) { (void)fprintf(stderr, "invalid index\n"); return 2; }
    const test_case_t tc = TEST_CASES[index];
    const int32_t result = fdir_redundancy_switch(tc.a, tc.b, tc.c, tc.d);
    if (result != tc.expected) {
        (void)printf("FAIL fdir_redundancy idx=%ld exp=%ld got=%ld\n", (long)index, (long)tc.expected, (long)result);
        return 1;
    }
    (void)printf("OK fdir_redundancy idx=%ld\n", (long)index);
    return 0;
}
