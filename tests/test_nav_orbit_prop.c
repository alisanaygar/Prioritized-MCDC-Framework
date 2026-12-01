/* Test driver for nav_orbit_prop */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

int32_t nav_select_prop_mode(int32_t gps_fix_quality, int32_t gps_satellites,
                             int32_t time_since_fix, int32_t imu_valid,
                             int32_t tle_age_hours);

typedef struct
{
    int32_t a; int32_t b; int32_t c; int32_t d; int32_t e;
    int32_t expected;
} test_case_t;

static const test_case_t TEST_CASES[] =
{
    { 3, 8, 10, 1, 10, 2 },       /* good GPS fix → GPS */
    { 2, 6, 10, 1, 10, 2 },       /* 3D fix, enough sats → GPS */
    { 1, 4, 30, 1, 10, 2 },       /* degraded GPS, recent → GPS */
    { 2, 4, 100, 1, 10, 3 },      /* 3D fix but too few sats, stale → PROPAGATE */
    { 0, 2, 200, 1, 10, 3 },      /* no GPS, IMU valid, recent-ish → PROPAGATE */
    { 0, 0, 1000, 0, 30, 1 },     /* no GPS, no IMU, fresh TLE → COAST */
    { 0, 0, 1000, 1, 60, 1 },     /* no GPS, IMU, old TLE → COAST */
    { 0, 0, 1000, 0, 60, 0 },     /* no GPS, no IMU, old TLE → IDLE */
};

int main(int argc, char * argv[])
{
    if (argc < 2)
    {
        (void)fprintf(stderr, "usage: test_nav_orbit_prop <index>\n");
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
    const int32_t result = nav_select_prop_mode(tc.a, tc.b, tc.c, tc.d, tc.e);

    if (result != tc.expected)
    {
        (void)printf("FAIL nav_orbit_prop idx=%ld exp=%ld got=%ld\n",
                     (long)index, (long)tc.expected, (long)result);
        return 1;
    }

    (void)printf("OK nav_orbit_prop idx=%ld\n", (long)index);
    return 0;
}
