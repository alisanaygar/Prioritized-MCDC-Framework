/* Test driver for obc_boot_mgr */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>

int32_t obc_boot_action(int32_t boot_count, int32_t last_image_valid,
                        int32_t watchdog_resets, int32_t memory_ok);

typedef struct { int32_t a; int32_t b; int32_t c; int32_t d; int32_t expected; } test_case_t;

static const test_case_t TEST_CASES[] =
{
    { 0, 1, 0, 0, 3 },   /* memory bad, few resets -> hold safe */
    { 0, 1, 3, 0, 4 },   /* memory bad, latch-up -> power cycle */
    { 0, 0, 0, 1, 2 },   /* image corrupt -> golden */
    { 3, 1, 3, 1, 2 },   /* repeated boots + resets -> golden */
    { 3, 1, 1, 1, 1 },   /* repeated boots -> active safe */
    { 0, 1, 1, 1, 1 },   /* some watchdog activity -> cautious safe */
    { 0, 1, 0, 1, 0 },   /* clean -> nominal boot */
    { 5, 1, 0, 1, 1 },   /* many boots, healthy -> active safe */
};

int main(int argc, char * argv[])
{
    if (argc < 2) { (void)fprintf(stderr, "usage: test_obc_boot_mgr <index>\n"); return 2; }
    const int32_t index = (int32_t)atoi(argv[1]);
    const int32_t count = (int32_t)(sizeof(TEST_CASES) / sizeof(TEST_CASES[0]));
    if ((index < 0) || (index >= count)) { (void)fprintf(stderr, "invalid index\n"); return 2; }
    const test_case_t tc = TEST_CASES[index];
    const int32_t result = obc_boot_action(tc.a, tc.b, tc.c, tc.d);
    if (result != tc.expected) {
        (void)printf("FAIL obc_boot_mgr idx=%ld exp=%ld got=%ld\n", (long)index, (long)tc.expected, (long)result);
        return 1;
    }
    (void)printf("OK obc_boot_mgr idx=%ld\n", (long)index);
    return 0;
}
