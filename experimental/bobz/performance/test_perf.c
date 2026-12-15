#include "fl26perf.c"
#include <assert.h>

int main(void) {
    uint32_t sentinel = 0, a = 2026u | 12u << 16 | 31u << 24, b = 2027u | 1u << 16 | 1u << 24;
    g_exe = (uintptr_t)&sentinel - 0x37f47f8;
    assert(days_between_hook(&a, &b) == 1);
    assert(days_between_hook(&b, &sentinel) == 0);
    assert(crc32_buf((const uint8_t*)"123456789", 9) == 0xcbf43926u);
    char data[128] = {0};
    memcpy(data + 63, "abc", 3);
    assert(avx2_kmp_search_scalar("abc", 3, data, data + 128) == data + 63);
    if (detect_avx2())
        assert(avx2_kmp_search_avx2("abc", 3, data, data + 128) == data + 63);
    puts("FL26Perf synthetic checks passed");
    return 0;
}
