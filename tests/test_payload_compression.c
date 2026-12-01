/* Test driver for payload_compression */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

int32_t payload_compress_select(int32_t data_type, int32_t cpu_available,
                                int32_t target_ratio, int32_t quality_req);

typedef struct { int32_t a; int32_t b; int32_t c; int32_t d; int32_t expected; } test_case_t;

static const test_case_t TEST_CASES[] =
{
    { 1, 50, 25, 2, 4 },   /* lossless required, CPU ok -> lossless */
    { 1, 20, 25, 2, 0 },   /* lossless required, no CPU -> none */
    { 0, 50, 25, 0, 1 },   /* housekeeping -> fast lossy */
    { 2, 20, 25, 0, 1 },   /* heavy product, low CPU -> fast lossy */
    { 2, 50, 40, 0, 3 },   /* heavy, high ratio target -> aggressive */
    { 2, 50, 25, 1, 2 },   /* heavy, near-lossless -> balanced */
    { 1, 50, 25, 1, 2 },   /* image, near-lossless, CPU ok -> balanced */
    { 1, 50, 35, 0, 3 },   /* image, high ratio -> aggressive */
};

int main(int argc, char * argv[])
{
    if (argc < 2) { (void)fprintf(stderr, "usage: test_payload_compression <index>\n"); return 2; }
    const int32_t index = (int32_t)atoi(argv[1]);
    const int32_t count = (int32_t)(sizeof(TEST_CASES) / sizeof(TEST_CASES[0]));
    if ((index < 0) || (index >= count)) { (void)fprintf(stderr, "invalid index\n"); return 2; }
    const test_case_t tc = TEST_CASES[index];
    const int32_t result = payload_compress_select(tc.a, tc.b, tc.c, tc.d);
    if (result != tc.expected) {
        (void)printf("FAIL payload_compression idx=%ld exp=%ld got=%ld\n", (long)index, (long)tc.expected, (long)result);
        return 1;
    }
    (void)printf("OK payload_compression idx=%ld\n", (long)index);
    return 0;
}
