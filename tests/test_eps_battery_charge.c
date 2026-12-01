/* Test driver for eps_battery_charge */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

int32_t eps_charge_control(int32_t soc_pct, int32_t batt_temp_c,
                           int32_t sun_available, int32_t charge_current_ma);

typedef struct { int32_t a; int32_t b; int32_t c; int32_t d; int32_t expected; } test_case_t;

static const test_case_t TEST_CASES[] =
{
    { 50, 25, 1, 500,  3 },   /* mid soc, room to fast charge */
    { 10, 25, 1, 500,  3 },   /* depleted -> fast */
    { 98, 25, 1, 500,  4 },   /* full -> inhibit */
    { 50, 25, 0, 500,  0 },   /* eclipse -> off */
    { 50, -10, 1, 500, 4 },   /* cold, not critical -> inhibit */
    { 10, -10, 1, 500, 1 },   /* cold but critically low -> trickle */
    { 85, 25, 1, 500,  2 },   /* near full -> normal top-off */
    { 50, 70, 1, 1500, 4 },   /* hot -> inhibit */
};

int main(int argc, char * argv[])
{
    if (argc < 2) { (void)fprintf(stderr, "usage: test_eps_battery_charge <index>\n"); return 2; }
    const int32_t index = (int32_t)atoi(argv[1]);
    const int32_t count = (int32_t)(sizeof(TEST_CASES) / sizeof(TEST_CASES[0]));
    if ((index < 0) || (index >= count)) { (void)fprintf(stderr, "invalid index\n"); return 2; }
    const test_case_t tc = TEST_CASES[index];
    const int32_t result = eps_charge_control(tc.a, tc.b, tc.c, tc.d);
    if (result != tc.expected) {
        (void)printf("FAIL eps_battery_charge idx=%ld exp=%ld got=%ld\n", (long)index, (long)tc.expected, (long)result);
        return 1;
    }
    (void)printf("OK eps_battery_charge idx=%ld\n", (long)index);
    return 0;
}
