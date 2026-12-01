/* Test driver for nav_gps_proc */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

int32_t nav_gps_process(int32_t fix_type, int32_t hdop_x10,
                        int32_t num_sats, int32_t velocity_valid);

typedef struct { int32_t a; int32_t b; int32_t c; int32_t d; int32_t expected; } test_case_t;

static const test_case_t TEST_CASES[] =
{
    { 0, 10, 8, 1, 1 },   /* no fix -> coast */
    { 2, 10, 8, 1, 3 },   /* clean 3D -> accept full */
    { 3, 10, 8, 1, 4 },   /* augmented + velocity -> precise */
    { 2, 30, 8, 1, 2 },   /* 3D, weak geometry -> position only */
    { 2, 50, 8, 1, 1 },   /* 3D, very poor -> coast */
    { 2, 10, 4, 1, 2 },   /* 3D but few sats -> position only */
    { 1, 20, 6, 0, 2 },   /* 2D acceptable -> position */
    { 1, 40, 6, 0, 1 },   /* 2D poor -> coast */
};

int main(int argc, char * argv[])
{
    if (argc < 2) { (void)fprintf(stderr, "usage: test_nav_gps_proc <index>\n"); return 2; }
    const int32_t index = (int32_t)atoi(argv[1]);
    const int32_t count = (int32_t)(sizeof(TEST_CASES) / sizeof(TEST_CASES[0]));
    if ((index < 0) || (index >= count)) { (void)fprintf(stderr, "invalid index\n"); return 2; }
    const test_case_t tc = TEST_CASES[index];
    const int32_t result = nav_gps_process(tc.a, tc.b, tc.c, tc.d);
    if (result != tc.expected) {
        (void)printf("FAIL nav_gps_proc idx=%ld exp=%ld got=%ld\n", (long)index, (long)tc.expected, (long)result);
        return 1;
    }
    (void)printf("OK nav_gps_proc idx=%ld\n", (long)index);
    return 0;
}
