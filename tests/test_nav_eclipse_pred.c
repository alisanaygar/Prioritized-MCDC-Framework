/* Test driver for nav_eclipse_pred */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

int32_t nav_eclipse_action(int32_t sun_angle_deg, int32_t orbital_period_min,
                           int32_t time_to_eclipse_s, int32_t battery_soc_pct,
                           int32_t payload_active);

typedef struct
{
    int32_t a; int32_t b; int32_t c; int32_t d; int32_t e;
    int32_t expected;
} test_case_t;

static const test_case_t TEST_CASES[] =
{
    { 170, 900, -1, 15, 0, 4 },       /* in eclipse, low battery → shed load */
    { 170, 900, -1, 30, 1, 4 },       /* in eclipse, low-ish bat, payload → shed */
    { 170, 900, -1, 60, 0, 2 },       /* in eclipse, normal → in_eclipse */
    { 90, 900, 200, 40, 0, 4 },       /* approaching eclipse, low bat → shed */
    { 90, 900, 200, 60, 0, 1 },       /* approaching eclipse, OK bat → prepare */
    { 140, 900, -1, 50, 0, 1 },       /* near-terminator, low-ish bat → prepare early */
    { 140, 900, -1, 70, 0, 0 },       /* near-terminator, good bat → none */
    { 10, 900, -1, 80, 0, 3 },        /* exiting eclipse → prepare exit */
    { 60, 900, 600, 80, 0, 0 },       /* sunlit, no eclipse concern → none */
};

int main(int argc, char * argv[])
{
    if (argc < 2)
    {
        (void)fprintf(stderr, "usage: test_nav_eclipse_pred <index>\n");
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
    const int32_t result = nav_eclipse_action(tc.a, tc.b, tc.c, tc.d, tc.e);

    if (result != tc.expected)
    {
        (void)printf("FAIL nav_eclipse_pred idx=%ld exp=%ld got=%ld\n",
                     (long)index, (long)tc.expected, (long)result);
        return 1;
    }

    (void)printf("OK nav_eclipse_pred idx=%ld\n", (long)index);
    return 0;
}
