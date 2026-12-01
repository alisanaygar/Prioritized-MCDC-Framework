/* Test driver for thermal_radiator */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

int32_t thermal_radiator_mode(int32_t sun_angle_deg, int32_t internal_temp_c,
                              int32_t heat_load_mw, int32_t eclipse_flag);

typedef struct
{
    int32_t a; int32_t b; int32_t c; int32_t d;
    int32_t expected;
} test_case_t;

static const test_case_t TEST_CASES[] =
{
    { 90, 450, 3000, 1, 3 },      /* eclipse, hot → max reject */
    { 90, 300, 6000, 1, 2 },      /* eclipse, high load → active */
    { 90, 300, 3000, 1, 1 },      /* eclipse, normal → passive */
    { 120, 400, 9000, 0, 3 },     /* sun > 90, hot or high load → max */
    { 120, 300, 5000, 0, 2 },     /* sun > 90, normal → active */
    { 60, 350, 4000, 0, 2 },      /* sun 45-90, hot and high load → active */
    { 60, 200, 2000, 0, 1 },      /* sun 45-90, cool → passive */
    { 30, 300, 3000, 0, 0 },      /* sun < 45 → idle */
};

int main(int argc, char * argv[])
{
    if (argc < 2)
    {
        (void)fprintf(stderr, "usage: test_thermal_radiator <index>\n");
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
    const int32_t result = thermal_radiator_mode(tc.a, tc.b, tc.c, tc.d);

    if (result != tc.expected)
    {
        (void)printf("FAIL thermal_radiator idx=%ld exp=%ld got=%ld\n",
                     (long)index, (long)tc.expected, (long)result);
        return 1;
    }

    (void)printf("OK thermal_radiator idx=%ld\n", (long)index);
    return 0;
}
