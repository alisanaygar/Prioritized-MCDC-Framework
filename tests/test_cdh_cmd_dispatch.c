/* Test driver for cdh_cmd_dispatch */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

int32_t cdh_validate_command(int32_t cmd_id, int32_t cmd_src,
                             int32_t auth_level, int32_t sys_mode,
                             int32_t cmd_seq_num, int32_t last_seq_num);

typedef struct
{
    int32_t a; int32_t b; int32_t c; int32_t d; int32_t e; int32_t f;
    int32_t expected;
} test_case_t;

static const test_case_t TEST_CASES[] =
{
    { -1, 0, 2, 1, 10, 5, 1 },    /* invalid cmd_id → INVALID */
    { 50, 0, 2, 1, 5, 10, 2 },    /* duplicate seq → REJECTED */
    { 10, 0, 2, 0, 10, 5, 0 },    /* safe mode, critical ID, high auth → VALID */
    { 10, 0, 0, 0, 10, 5, 0 },    /* safe mode, critical ID, ground → VALID */
    { 50, 0, 2, 0, 10, 5, 2 },    /* safe mode, non-critical → REJECTED */
    { 50, 0, 1, 1, 10, 5, 3 },    /* nominal, auth, local cmd → ROUTE_LOCAL */
    { 200, 0, 1, 1, 10, 5, 4 },   /* nominal, auth, remote cmd → ROUTE_REMOTE */
    { 50, 0, 0, 1, 10, 5, 2 },    /* nominal, no auth → REJECTED */
    { 50, 1, 0, 2, 10, 5, 0 },    /* science, onboard src → VALID */
    { 50, 2, 0, 2, 10, 5, 2 },    /* science, no auth → REJECTED */
};

int main(int argc, char * argv[])
{
    if (argc < 2)
    {
        (void)fprintf(stderr, "usage: test_cdh_cmd_dispatch <index>\n");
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
    const int32_t result = cdh_validate_command(tc.a, tc.b, tc.c, tc.d, tc.e, tc.f);

    if (result != tc.expected)
    {
        (void)printf("FAIL cdh_cmd_dispatch idx=%ld exp=%ld got=%ld\n",
                     (long)index, (long)tc.expected, (long)result);
        return 1;
    }

    (void)printf("OK cdh_cmd_dispatch idx=%ld\n", (long)index);
    return 0;
}
