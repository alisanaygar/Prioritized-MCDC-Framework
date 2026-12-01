/* Test driver for prop_thruster_ctrl */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

int32_t prop_thruster_select(int32_t delta_v_req_mms, int32_t fuel_pct,
                             int32_t thruster_health, int32_t attitude_ok);

typedef struct { int32_t a; int32_t b; int32_t c; int32_t d; int32_t expected; } test_case_t;

static const test_case_t TEST_CASES[] =
{
    { 100, 0,  2, 1, 4 },   /* no fuel -> inhibit */
    { 100, 50, 0, 1, 4 },   /* no healthy thruster -> inhibit */
    { 100, 50, 2, 0, 0 },   /* attitude not ready -> no burn */
    { 0,   50, 2, 1, 0 },   /* no maneuver requested -> no burn */
    { 600, 50, 2, 1, 3 },   /* large maneuver, resources ok -> full burn */
    { 600, 10, 2, 1, 2 },   /* large maneuver, low fuel -> nominal */
    { 100, 50, 2, 1, 2 },   /* moderate maneuver -> nominal */
    { 30,  50, 2, 1, 1 },   /* small trim -> trim burn */
};

int main(int argc, char * argv[])
{
    if (argc < 2) { (void)fprintf(stderr, "usage: test_prop_thruster_ctrl <index>\n"); return 2; }
    const int32_t index = (int32_t)atoi(argv[1]);
    const int32_t count = (int32_t)(sizeof(TEST_CASES) / sizeof(TEST_CASES[0]));
    if ((index < 0) || (index >= count)) { (void)fprintf(stderr, "invalid index\n"); return 2; }
    const test_case_t tc = TEST_CASES[index];
    const int32_t result = prop_thruster_select(tc.a, tc.b, tc.c, tc.d);
    if (result != tc.expected) {
        (void)printf("FAIL prop_thruster_ctrl idx=%ld exp=%ld got=%ld\n", (long)index, (long)tc.expected, (long)result);
        return 1;
    }
    (void)printf("OK prop_thruster_ctrl idx=%ld\n", (long)index);
    return 0;
}
