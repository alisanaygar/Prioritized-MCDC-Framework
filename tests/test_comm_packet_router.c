/* Test driver for comm_packet_router (MUTANT ACTIVE) */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

int32_t comm_route_packet(int32_t pkt_priority, int32_t buffer_pct,
                          int32_t link_active, int32_t in_contact,
                          int32_t pkt_size_bytes, int32_t queue_depth);

typedef struct
{
    int32_t a; int32_t b; int32_t c; int32_t d; int32_t e; int32_t f;
    int32_t expected;
} test_case_t;

/* Expected values for ORIGINAL logic (>80).
 * MUTANT (>=80) will cause failures at boundary. */
static const test_case_t TEST_CASES[] =
{
    { 3, 50, 1, 1, 100, 10, 2 },   /* critical, link active → immediate */
    { 3, 50, 0, 0, 100, 10, 3 },   /* critical, no link → store */
    { 2, 85, 1, 1, 100, 10, 2 },   /* high, link, buffer > 80 → immediate (original) */
    { 2, 50, 1, 1, 100, 10, 1 },   /* high, link, buffer OK → queue */
    { 2, 80, 1, 1, 100, 10, 1 },   /* high, link, buffer == 80 → queue (original: >80 false) */
    { 2, 50, 0, 0, 100, 10, 3 },   /* high, no link, buffer OK → store */
    { 2, 95, 0, 0, 100, 10, 0 },   /* high, no link, buffer full → drop */
    { 1, 40, 1, 1, 100, 10, 1 },   /* normal, link, buffer OK → queue */
    { 1, 80, 0, 0, 30, 200, 0 },   /* normal, no link, high buffer → drop */
    { 0, 20, 1, 1, 100, 10, 1 },   /* low, link, low buffer, low queue → queue */
    { 0, 50, 1, 1, 100, 10, 0 },   /* low, high buffer → drop */
};

int main(int argc, char * argv[])
{
    if (argc < 2)
    {
        (void)fprintf(stderr, "usage: test_comm_packet_router <index>\n");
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
    const int32_t result = comm_route_packet(tc.a, tc.b, tc.c, tc.d, tc.e, tc.f);

    if (result != tc.expected)
    {
        (void)printf("FAIL comm_packet_router idx=%ld exp=%ld got=%ld\n",
                     (long)index, (long)tc.expected, (long)result);
        return 1;
    }

    (void)printf("OK comm_packet_router idx=%ld\n", (long)index);
    return 0;
}
