/* Test driver for adcs_mode_select */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

int32_t adcs_select_sensor_mode(int32_t sun_sensor_valid,
                                int32_t mag_sensor_valid,
                                int32_t star_tracker_valid,
                                int32_t eclipse_flag,
                                int32_t pointing_req);
int32_t adcs_select_control_mode(int32_t detumbled,
                                 int32_t sun_available,
                                 int32_t target_in_view);

typedef struct
{
    int32_t a; int32_t b; int32_t c; int32_t d; int32_t e;
    int32_t expected;
} test_case_t;

/* MC/DC test cases for adcs_select_sensor_mode */
static const test_case_t TEST_CASES[] =
{
    { 0, 0, 1, 0, 2, 3 },     /* precise, star valid → STAR */
    { 1, 1, 0, 0, 2, 4 },     /* precise, no star, sun+mag → COMBO */
    { 0, 1, 0, 0, 2, 2 },     /* precise, no star, no sun, mag → MAG */
    { 0, 0, 0, 0, 2, 0 },     /* precise, nothing → NONE */
    { 1, 1, 0, 0, 1, 4 },     /* fine, sunlit, sun+mag → COMBO */
    { 0, 0, 1, 0, 1, 3 },     /* fine, star only → STAR */
    { 0, 1, 0, 1, 1, 2 },     /* fine, eclipse, mag → MAG */
    { 1, 0, 0, 0, 0, 1 },     /* coarse, sunlit, sun → SUN */
    { 0, 1, 0, 1, 0, 2 },     /* coarse, eclipse, mag → MAG */
    { 0, 0, 1, 1, 0, 3 },     /* coarse, eclipse, star → STAR */
};

int main(int argc, char * argv[])
{
    if (argc < 2)
    {
        (void)fprintf(stderr, "usage: test_adcs_mode_select <index>\n");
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
    const int32_t result = adcs_select_sensor_mode(tc.a, tc.b, tc.c, tc.d, tc.e);

    if (result != tc.expected)
    {
        (void)printf("FAIL adcs_mode_select idx=%ld exp=%ld got=%ld\n",
                     (long)index, (long)tc.expected, (long)result);
        return 1;
    }

    (void)printf("OK adcs_mode_select idx=%ld\n", (long)index);
    return 0;
}
