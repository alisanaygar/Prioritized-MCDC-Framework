/* Test driver for adcs_detumble */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

int32_t adcs_detumble_torque(int32_t rate_x_dps, int32_t rate_y_dps,
                             int32_t rate_z_dps, int32_t mag_field_valid);
int32_t adcs_is_detumbled(int32_t rate_x, int32_t rate_y,
                          int32_t rate_z, int32_t threshold);

typedef struct
{
    int32_t a; int32_t b; int32_t c; int32_t d;
    int32_t expected;
} test_case_t;

/* MC/DC test cases for adcs_detumble_torque */
static const test_case_t TEST_CASES[] =
{
    { 50, 30, 20, 0, -1 },    /* mag not valid → error */
    { 150, 30, 20, 1, 3 },    /* max_rate > 100 → high torque */
    { -120, 30, 20, 1, 3 },   /* negative high rate → high torque */
    { 50, 80, 20, 1, 2 },     /* max_rate 50-100 → medium torque */
    { 20, 30, 40, 1, 1 },     /* max_rate 10-50 → low torque */
    { 5, 3, 7, 1, 0 },        /* max_rate < 10 → no torque */
    { 0, 0, 0, 1, 0 },        /* zero rates → no torque */
    { 30, -60, 10, 1, 2 },    /* negative Y dominant → medium torque */
};

int main(int argc, char * argv[])
{
    if (argc < 2)
    {
        (void)fprintf(stderr, "usage: test_adcs_detumble <index>\n");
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
    const int32_t result = adcs_detumble_torque(tc.a, tc.b, tc.c, tc.d);

    if (result != tc.expected)
    {
        (void)printf("FAIL adcs_detumble idx=%ld exp=%ld got=%ld\n",
                     (long)index, (long)tc.expected, (long)result);
        return 1;
    }

    (void)printf("OK adcs_detumble idx=%ld\n", (long)index);
    return 0;
}
