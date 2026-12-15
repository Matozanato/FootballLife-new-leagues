/* Compare against a separate, trusted checkout of Studio 0.5.0. */
#include <stdlib.h>
#include "fl26match.c"
#include "pk32_lookup.h"

int main(void) {
    const uint64_t empty = 0xffffu;
    const uint64_t low = ((uint64_t)501 << 32) | 21u;
    const uint64_t high = ((uint64_t)501 << 32) | 0xffffu;
    g_player_cap = g_pl_cap = 65537;
    g_pl_none = (const uint8_t *)&empty;
    g_null_key_va = (uintptr_t)&empty;
    if (PL_REC != PLAYER_STRIDE) return 2;
    uint8_t *records = calloc(g_player_cap, PLAYER_STRIDE);
    if (!records) return 3;
    memcpy(pl_rec(records, 21) + PLAYER_KEY_OFF, &low, sizeof low);
    memcpy(pl_rec(records, 65536) + PLAYER_KEY_OFF, &high, sizeof high);
    pl_fill(records);
    uint8_t *studio = pl_key(records, high);
    uint8_t *bobz = hook_player_lookup(records, high);
    int ok = studio == pl_rec(records, 21) && bobz == pl_rec(records, 65536);
    free(records);
    puts(ok ? "Studio 0.5.0 selected 21, FL26PK32Fix selected 65536" : "Unexpected lookup result");
    return !ok;
}
