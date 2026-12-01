/* Test driver for adcs_wheel_desat */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

int32_t adcs_wheel_desaturation(int32_t wheel_speed_rpm, int32_t momentum_pct,
                                int32_t mag_field_valid, int32_t thruster_avail);

typedef struct { int32_t a; int32_t b; int32_t c; int32_t d; int32_t expected; } test_case_t;

static const test_case_t TEST_CASES[] =
{
    { 3000, 95, 1, 1, 3 },   /* critical, thruster available */
    { 6000, 50, 1, 0, 2 },   /* overspeed, magnetic aggressive */
    { 3000, 95, 0, 0, 4 },   /* critical, no means -> inhibit science */
    { 3000, 75, 1, 0, 2 },   /* high momentum, magnetic */
    { 3000, 75, 0, 1, 3 },   /* high momentum, thruster fallback */
    { 3000, 75, 0, 0, 0 },   /* high momentum, no actuator */
    { 3000, 50, 1, 0, 1 },   /* moderate, slow magnetic trim */
    { 3000, 20, 1, 1, 0 },   /* within capacity */
};

int main(int argc, char * argv[])
{
    if (argc < 2) { (void)fprintf(stderr, "usage: test_adcs_wheel_desat <index>\n"); return 2; }
    const int32_t index = (int32_t)atoi(argv[1]);
    const int32_t count = (int32_t)(sizeof(TEST_CASES) / sizeof(TEST_CASES[0]));
    if ((index < 0) || (index >= count)) { (void)fprintf(stderr, "invalid index\n"); return 2; }
    const test_case_t tc = TEST_CASES[index];
    const int32_t result = adcs_wheel_desaturation(tc.a, tc.b, tc.c, tc.d);
    if (result != tc.expected) {
        (void)printf("FAIL adcs_wheel_desat idx=%ld exp=%ld got=%ld\n", (long)index, (long)tc.expected, (long)result);
        return 1;
    }
    (void)printf("OK adcs_wheel_desat idx=%ld\n", (long)index);
    return 0;
}
