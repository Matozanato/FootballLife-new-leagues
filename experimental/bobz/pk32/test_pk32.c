#include "pk32_lookup.h"

#include <stdlib.h>

#define CHECK(cond) do { \
    if (!(cond)) { \
        fprintf(stderr, "FAIL at line %d: %s\n", __LINE__, #cond); \
        return 1; \
    } \
} while (0)

static void set_player_key(uint8_t *blk, uint32_t idx, uint16_t lo, uint32_t hi) {
    uint64_t k = ((uint64_t)hi << 32) | (uint64_t)lo;
    memcpy(blk + (uint64_t)idx * PLAYER_STRIDE + PLAYER_KEY_OFF, &k, 8);
}

static void set_mctx_slot(uint8_t *mctx, int side, int slot, uint16_t lo, uint32_t hi, uint8_t tag) {
    uint8_t *p = mctx + MCTX_PLAYERS_OFF + (size_t)side * MCTX_SIDE_STRIDE + (size_t)slot * MCTX_SLOT_STRIDE;
    uint64_t k = ((uint64_t)hi << 32) | (uint64_t)lo;
    memcpy(p + PLAYER_KEY_OFF, &k, 8);
    p[MCTX_BYTE_OFF] = tag;
}

int main(void) {
    const uint32_t test_cap = 65540u;
    const size_t blk_sz = (size_t)(test_cap + 2u) * PLAYER_STRIDE;
    uint8_t *blk = (uint8_t *)calloc(1, blk_sz);
    CHECK(blk != NULL);

    uint64_t fake_null_key = 0x000000000000FFFFull;
    g_player_cap  = test_cap;
    g_dummy_off   = test_cap * PLAYER_STRIDE;
    g_null_key_va = (uintptr_t)&fake_null_key;

    /* Synthetic duplicate: same pid 501 at BOTH row 21 (lo=0x0015) AND row 65536 (lo=0xFFFF) */
    set_player_key(blk, 21u, 21u, 501u);
    set_player_key(blk, 22u, 22u, 504u);      /* Only exists < 0xFFFD */
    set_player_key(blk, 65533u, 0xFFFFu, 505u);     /* Boundary 0xFFFD */
    set_player_key(blk, 65535u, 0xFFFFu, 506u);     /* Boundary 0xFFFF */
    set_player_key(blk, 65536u, 0xFFFFu, 501u);    /* ML clone (>= 0xFFFD) */
    set_player_key(blk, 65537u, 0xFFFFu, 502u);    /* Only exists >= 0xFFFD */

    set_player_key(blk, 65532u, 65532u, 510u);
    CHECK(hook_player_lookup(blk, ((uint64_t)510u << 32) | 65532u) == blk + 65532ull * PLAYER_STRIDE);
    /* 1. Low-index request returns row 21 (NOT 65536) */
    CHECK(hook_player_lookup(blk, ((uint64_t)501u << 32) | 21u) == blk + 21ull * PLAYER_STRIDE);
    /* 2. Overflow request (lo=0xFFFF) MUST return row 65536 (NEVER row 21!) */
    CHECK(hook_player_lookup(blk, ((uint64_t)501u << 32) | 0xFFFFu) == blk + 65536ull * PLAYER_STRIDE);
    /* 3. Boundary rows 65533 and 65535 */
    CHECK(hook_player_lookup(blk, ((uint64_t)505u << 32) | 0xFFFFu) == blk + 65533ull * PLAYER_STRIDE);
    CHECK(hook_player_lookup(blk, ((uint64_t)506u << 32) | 0xFFFFu) == blk + 65535ull * PLAYER_STRIDE);
    /* 4. Defensive low fallback when a lo=0xFFFF query asks for a pid that ONLY exists < 0xFFFD */
    CHECK(hook_player_lookup(blk, ((uint64_t)504u << 32) | 0xFFFFu) == blk + 22ull * PLAYER_STRIDE);
    /* 5. Absent pid & null key return NULL */
    CHECK(hook_player_lookup(blk, ((uint64_t)507u << 32) | 0xFFFFu) == NULL);
    CHECK(hook_player_lookup(blk, 0xFFFFu) == NULL);
    /* 6. Standalone dummy wrapper */
    CHECK(hook_find_player_or_dummy_standalone(blk, ((uint64_t)502u << 32) | 0xFFFFu) == blk + 65537ull * PLAYER_STRIDE);
    CHECK(hook_find_player_or_dummy_standalone(blk, ((uint64_t)507u << 32) | 0xFFFFu) == blk + g_dummy_off);
    /* 7. Live mutation + zero negative cache */
    set_player_key(blk, 65537u, 0, 0);
    set_player_key(blk, 65538u, 0xFFFFu, 502u);
    CHECK(hook_player_lookup(blk, ((uint64_t)502u << 32) | 0xFFFFu) == blk + 65538ull * PLAYER_STRIDE);
    CHECK(hook_player_lookup(blk, ((uint64_t)508u << 32) | 0xFFFFu) == NULL);
    set_player_key(blk, 65539u, 0xFFFFu, 508u);
    CHECK(hook_player_lookup(blk, ((uint64_t)508u << 32) | 0xFFFFu) == blk + 65539ull * PLAYER_STRIDE);

    /* 8. MatchContext Pass 1 (exact) + Pass 2 (mismatch rescue) + fallback */
    uint8_t *mctx = (uint8_t *)calloc(1, 0x9000);
    CHECK(mctx != NULL);
    set_mctx_slot(mctx, 0, 0, 0x0009u, 503u, 11u);
    set_mctx_slot(mctx, 1, 0, 0x0015u, 501u, 77u);
    set_mctx_slot(mctx, 1, 1, 0xFFFFu, 502u, 88u);

    uint64_t k_home  = ((uint64_t)503u << 32) | 0x0009u;
    uint64_t k_mism  = ((uint64_t)501u  << 32) | 0xFFFFu;
    uint64_t k_exact = ((uint64_t)502u  << 32) | 0xFFFFu;
    uint64_t k_miss  = ((uint64_t)509u << 32) | 0xFFFFu;

    CHECK(hook_matchctx_find_player(mctx, &k_home)  == mctx + MCTX_PLAYERS_OFF);
    CHECK(hook_matchctx_find_player(mctx, &k_mism)  == mctx + MCTX_PLAYERS_OFF + MCTX_SIDE_STRIDE);
    CHECK(hook_matchctx_find_player(mctx, &k_exact) == mctx + MCTX_PLAYERS_OFF + MCTX_SIDE_STRIDE + MCTX_SLOT_STRIDE);
    CHECK(hook_matchctx_find_player(mctx, &k_miss)  == mctx + MCTX_PLAYERS_OFF);
    CHECK(hook_matchctx_find_player_byte(mctx, &k_mism)  == 77u);
    CHECK(hook_matchctx_find_player_byte(mctx, &k_exact) == 88u);
    CHECK(hook_matchctx_find_player_byte(mctx, &k_miss)  == 11u);

    free(mctx);
    free(blk);
    printf("FL26PK32FIX_SELFTEST_PASSED (ovf_hits=%lld low_fb=%lld rebuilds=%lld mctx_p2=%lld)\n",
           (long long)g_cnt_ovf_hits, (long long)g_cnt_low_fallback,
           (long long)g_cnt_rebuilds, (long long)g_cnt_mctx_pass2);
    return 0;
}
