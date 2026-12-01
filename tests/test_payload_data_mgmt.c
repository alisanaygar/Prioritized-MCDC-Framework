/* Test driver for payload_data_mgmt */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

int32_t payload_data_action(int32_t data_volume_mb, int32_t storage_free_mb,
                            int32_t next_contact_min, int32_t downlink_rate_kbps,
                            int32_t data_priority);

typedef struct
{
    int32_t a; int32_t b; int32_t c; int32_t d; int32_t e;
    int32_t expected;
} test_case_t;

static const test_case_t TEST_CASES[] =
{
    { 10, 100, 5, 200, 2, 2 },     /* high pri; router congested → compress+store */
    { 10, 50, 60, 100, 2, 1 },     /* high pri, lots of storage → raw */
    { 10, 15, 60, 100, 2, 2 },     /* high pri, moderate storage → compress */
    { 10, 5, 60, 100, 2, 2 },      /* high pri, low storage; router congested → compress+store */
    { 10, 100, 60, 100, 1, 1 },    /* med pri, lots of storage → raw */
    { 10, 12, 60, 100, 1, 2 },     /* med pri, moderate storage → compress */
    { 10, 5, 20, 100, 1, 2 },      /* med pri, low storage; router congested → compress+store */
    { 10, 5, 90, 100, 1, 0 },      /* med pri, low storage, no contact → discard */
    { 5, 80, 30, 100, 0, 1 },      /* low pri, very free, contact → raw */
    { 5, 20, 90, 100, 0, 2 },      /* low pri, moderate → compress */
    { 5, 5, 90, 100, 0, 0 },       /* low pri, no room → discard */
};

int main(int argc, char * argv[])
{
    if (argc < 2)
    {
        (void)fprintf(stderr, "usage: test_payload_data_mgmt <index>\n");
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
    const int32_t result = payload_data_action(tc.a, tc.b, tc.c, tc.d, tc.e);

    if (result != tc.expected)
    {
        (void)printf("FAIL payload_data_mgmt idx=%ld exp=%ld got=%ld\n",
                     (long)index, (long)tc.expected, (long)result);
        return 1;
    }

    (void)printf("OK payload_data_mgmt idx=%ld\n", (long)index);
    return 0;
}
