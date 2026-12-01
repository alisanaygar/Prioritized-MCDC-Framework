/* Test driver for thermal_louver */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

int32_t thermal_louver_position(int32_t internal_temp_c, int32_t external_temp_c,
                                int32_t power_mode, int32_t louver_stuck);

typedef struct { int32_t a; int32_t b; int32_t c; int32_t d; int32_t expected; } test_case_t;

static const test_case_t TEST_CASES[] =
{
    { 200, 100, 0, 1, 4 },   /* stuck -> hold last */
    { 400, 100, 0, 0, 3 },   /* hot, environment sink -> full open */
    { 400, 500, 0, 0, 2 },   /* hot, warm outside -> half */
    { 300, 100, 3, 0, 1 },   /* warm, safe power mode -> quarter */
    { 300, 100, 0, 0, 2 },   /* warm, nominal power -> half */
    { 50,  100, 0, 0, 0 },   /* cold -> closed */
    { 150, 100, 0, 0, 1 },   /* nominal -> quarter */
    { 460, 500, 0, 0, 3 },   /* wild sensor reading -> forced full open */
};

int main(int argc, char * argv[])
{
    if (argc < 2) { (void)fprintf(stderr, "usage: test_thermal_louver <index>\n"); return 2; }
    const int32_t index = (int32_t)atoi(argv[1]);
    const int32_t count = (int32_t)(sizeof(TEST_CASES) / sizeof(TEST_CASES[0]));
    if ((index < 0) || (index >= count)) { (void)fprintf(stderr, "invalid index\n"); return 2; }
    const test_case_t tc = TEST_CASES[index];
    const int32_t result = thermal_louver_position(tc.a, tc.b, tc.c, tc.d);
    if (result != tc.expected) {
        (void)printf("FAIL thermal_louver idx=%ld exp=%ld got=%ld\n", (long)index, (long)tc.expected, (long)result);
        return 1;
    }
    (void)printf("OK thermal_louver idx=%ld\n", (long)index);
    return 0;
}
