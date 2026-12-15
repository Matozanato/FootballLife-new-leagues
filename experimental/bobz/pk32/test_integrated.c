#include <stdlib.h>
#include "match_pk32.c"

int main(void) {
    const uint64_t empty = 0xffffu;
    const uint64_t low = ((uint64_t)501 << 32) | 21u;
    const uint64_t high = ((uint64_t)501 << 32) | 0xffffu;
    g_player_cap = g_pl_cap = 65537;
    g_pl_none = (const uint8_t *)&empty;
    uint8_t *rows = calloc(g_pl_cap, PLAYER_STRIDE);
    if (!rows) return 1;
    uint8_t *first = pl_rec(rows, 21), *last = pl_rec(rows, 65536);
    memcpy(first + PLAYER_KEY_OFF, &low, 8);
    memcpy(last + PLAYER_KEY_OFF, &high, 8);
    pl_fill(rows);
    if (pl_key(rows, high) != last || pl_key(rows, high) != last) return 2;
    if (pl_key(rows, low) != first || pl_key(rows, empty)) return 3;
    memcpy(last + PLAYER_KEY_OFF, &empty, 8);
    if (pl_key(rows, high) != first) return 4;
    memcpy(last + PLAYER_KEY_OFF, &high, 8);
    if (pl_key(rows, high) != last) return 5;
    free(rows);
    puts("Studio + PK32 lookup passed");
    return 0;
}
