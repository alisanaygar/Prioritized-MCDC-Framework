/* Test driver for comm_ground_contact */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

int32_t comm_contact_schedule(int32_t elevation_deg, int32_t station_priority,
                              int32_t pass_duration_s, int32_t data_pending_mb);

typedef struct { int32_t a; int32_t b; int32_t c; int32_t d; int32_t expected; } test_case_t;

static const test_case_t TEST_CASES[] =
{
    { 3,  1, 300, 100, 0 },  /* below horizon -> skip */
    { 10, 2, 300, 100, 2 },  /* marginal, primary station -> command */
    { 10, 1, 300, 100, 1 },  /* marginal, normal -> beacon */
    { 30, 1, 60,  100, 2 },  /* good but short -> command */
    { 30, 1, 300, 100, 4 },  /* long pass, backlog -> full duplex */
    { 30, 0, 300, 100, 3 },  /* long pass, backup station -> downlink */
    { 30, 1, 300, 0,   2 },  /* long pass, nothing pending -> command */
    { 15, 1, 300, 100, 2 },  /* link will not close -> fall back to command */
};

int main(int argc, char * argv[])
{
    if (argc < 2) { (void)fprintf(stderr, "usage: test_comm_ground_contact <index>\n"); return 2; }
    const int32_t index = (int32_t)atoi(argv[1]);
    const int32_t count = (int32_t)(sizeof(TEST_CASES) / sizeof(TEST_CASES[0]));
    if ((index < 0) || (index >= count)) { (void)fprintf(stderr, "invalid index\n"); return 2; }
    const test_case_t tc = TEST_CASES[index];
    const int32_t result = comm_contact_schedule(tc.a, tc.b, tc.c, tc.d);
    if (result != tc.expected) {
        (void)printf("FAIL comm_ground_contact idx=%ld exp=%ld got=%ld\n", (long)index, (long)tc.expected, (long)result);
        return 1;
    }
    (void)printf("OK comm_ground_contact idx=%ld\n", (long)index);
    return 0;
}
