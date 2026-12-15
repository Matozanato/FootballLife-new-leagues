/* FL26PK32Fix by BobZ96 and Pedro Mendes. Offline lookup core. */
#pragma once
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <stdio.h>

#define PLAYER_STRIDE    0x17cu
#define PLAYER_KEY_OFF   0x2cu
#define PLAYER_PID_OFF   0x30u
#define OVF_START_IDX    0xFFFDu
#define HT_BITS          19u
#define HT_SIZE          (1u << HT_BITS)
#define HT_MASK          (HT_SIZE - 1u)
#define HT_MAX_PROBE     16u

#define MCTX_PLAYERS_OFF 0x1308u
#define MCTX_SIDE_STRIDE 0x3d40u
#define MCTX_SLOT_STRIDE 0x188u
#define MCTX_BYTE_OFF    0x17cu

/* Parameters supplied by the caller */
static uint32_t  g_player_cap  = 0;
static uint32_t  g_dummy_off   = 0;
static uintptr_t g_null_key_va = 0;

/* Live-verified overflow index cache for players[0xFFFD .. player_cap):
 * each entry stores ((uint64_t)pid << 32) | idx; 0 = empty.
 * Isolated from players[0 .. 0xFFFC] so DB twins can never poison lo16 == 0xFFFF.
 */
static volatile uint64_t g_ht[HT_SIZE];
static const uint8_t    *g_ht_blk  = NULL;
static uint32_t          g_ht_used = 0;
static SRWLOCK           g_ht_lock = SRWLOCK_INIT;

/* Diagnostic counters (atomic) */
static volatile LONG64 g_cnt_ovf_hits     = 0;
static volatile LONG64 g_cnt_low_fallback = 0;
static volatile LONG64 g_cnt_rebuilds     = 0;
static volatile LONG64 g_cnt_mctx_pass2   = 0;

static inline uint64_t read_record_key(const uint8_t *p) {
    uint64_t key;
    memcpy(&key, p + PLAYER_KEY_OFF, sizeof key);
    return key;
}

static inline uint32_t hash_pid(uint32_t x) {
    x ^= x >> 16;
    x *= 0x7feb352du;
    x ^= x >> 15;
    x *= 0x846ca68bu;
    x ^= x >> 16;
    return x & HT_MASK;
}

static inline void ht_insert_locked(uint32_t pid, uint32_t idx) {
    uint32_t h = hash_pid(pid);
    uint64_t entry = ((uint64_t)pid << 32) | (uint64_t)idx;
    for (uint32_t step = 0; step < HT_MAX_PROBE; step++) {
        uint32_t s = (h + step) & HT_MASK;
        uint64_t cur = g_ht[s];
        if (cur == 0) {
            g_ht[s] = entry;
            g_ht_used++;
            return;
        }
        if ((uint32_t)(cur >> 32) == pid) {
            g_ht[s] = entry;
            return;
        }
    }
    g_ht[h] = entry;
}

static uint8_t *lookup_overflow_player(uint8_t *blk, uint32_t pid) {
    const uint32_t cap = g_player_cap;
    if (!blk || pid == 0 || cap <= OVF_START_IDX) return NULL;

    /* Fast lock-free probe + live verification directly against blk RAM */
    uint32_t h = hash_pid(pid);
    for (uint32_t step = 0; step < HT_MAX_PROBE; step++) {
        uint64_t e = g_ht[(h + step) & HT_MASK];
        if (e == 0) break;
        if ((uint32_t)(e >> 32) == pid) {
            uint32_t idx = (uint32_t)e;
            if (idx >= OVF_START_IDX && idx < cap) {
                uint8_t *p = blk + (uint64_t)idx * PLAYER_STRIDE;
                uint64_t k = read_record_key(p);
                if ((uint16_t)k == 0xFFFFu && (uint32_t)(k >> 32) == pid) {
                    return p;
                }
            }
        }
    }

    /* Slow path: serialize rebuild / miss scan, always live-exact (zero negative cache) */
    AcquireSRWLockExclusive(&g_ht_lock);

    if (g_ht_blk == blk) {
        for (uint32_t step = 0; step < HT_MAX_PROBE; step++) {
            uint64_t e = g_ht[(h + step) & HT_MASK];
            if (e == 0) break;
            if ((uint32_t)(e >> 32) == pid) {
                uint32_t idx = (uint32_t)e;
                if (idx >= OVF_START_IDX && idx < cap) {
                    uint8_t *p = blk + (uint64_t)idx * PLAYER_STRIDE;
                    uint64_t k = read_record_key(p);
                    if ((uint16_t)k == 0xFFFFu && (uint32_t)(k >> 32) == pid) {
                        ReleaseSRWLockExclusive(&g_ht_lock);
                        return p;
                    }
                }
            }
        }
    }

    uint8_t *found = NULL;
    if (g_ht_blk != blk || g_ht_used >= (HT_SIZE / 2u)) {
        /* Aligned 64-bit stores so concurrent lock-free readers never observe torn entries */
        for (uint32_t i = 0; i < HT_SIZE; i++) {
            g_ht[i] = 0;
        }
        g_ht_blk = blk;
        g_ht_used = 0;
        InterlockedIncrement64(&g_cnt_rebuilds);

        uint8_t *p = blk + (uint64_t)OVF_START_IDX * PLAYER_STRIDE;
        for (uint32_t idx = OVF_START_IDX; idx < cap; idx++, p += PLAYER_STRIDE) {
            uint64_t k = read_record_key(p);
            uint32_t kpid = (uint32_t)(k >> 32);
            if (kpid != 0 && (uint16_t)k == 0xFFFFu) {
                if (kpid == pid && !found) {
                    found = p;
                }
                uint32_t kh = hash_pid(kpid);
                int already = 0;
                for (uint32_t s = 0; s < HT_MAX_PROBE; s++) {
                    uint64_t ce = g_ht[(kh + s) & HT_MASK];
                    if (ce == 0) break;
                    if ((uint32_t)(ce >> 32) == kpid) { already = 1; break; }
                }
                if (!already) {
                    ht_insert_locked(kpid, idx);
                }
            }
        }
    } else {
        /* Incremental miss scan (e.g. newly allocated ML player or genuinely absent pid) */
        uint8_t *p = blk + (uint64_t)OVF_START_IDX * PLAYER_STRIDE;
        for (uint32_t idx = OVF_START_IDX; idx < cap; idx++, p += PLAYER_STRIDE) {
            uint64_t k = read_record_key(p);
            if ((uint32_t)(k >> 32) == pid && (uint16_t)k == 0xFFFFu) {
                ht_insert_locked(pid, idx);
                found = p;
                break;
            }
        }
    }

    ReleaseSRWLockExclusive(&g_ht_lock);
    return found;
}


static uint8_t *hook_player_lookup(uint8_t *blk, uint64_t key) {
    if (!blk) return NULL;
    uint32_t hi = (uint32_t)(key >> 32);
    if (hi == 0) return NULL;

    uint16_t lo = (uint16_t)key;
    uint16_t null_lo = *(const uint16_t *)g_null_key_va;
    uint32_t null_hi = *(const uint32_t *)(g_null_key_va + 4);
    if (lo == null_lo && hi == null_hi) return NULL;

    const uint32_t cap = g_player_cap;
    if (lo != 0xFFFFu) {
        /* Fast word-step path (matches the FL27 word-step path): check lo, lo+0x10000, ... */
        for (uint32_t idx = (uint32_t)lo; idx < cap; idx += 0x10000u) {
            uint8_t *p = blk + (uint64_t)idx * PLAYER_STRIDE;
            if (*(const uint32_t *)(p + PLAYER_PID_OFF) == hi) {
                return p;
            }
        }
        /* Rare miss fallback: prefer exact (lo16, hi32), else first hi32 */
        uint8_t *fallback = NULL;
        uint8_t *p = blk;
        for (uint32_t idx = 0; idx < cap; idx++, p += PLAYER_STRIDE) {
            uint64_t k = read_record_key(p);
            if ((uint32_t)(k >> 32) == hi) {
                if ((uint16_t)k == lo) return p;
                if (!fallback) fallback = p;
            }
        }
        return fallback;
    }

    /* lo == 0xFFFF (pk32 overflow key):
     * 1. Search [0xFFFD .. cap) for (lo16 == 0xFFFF && hi32 == hi) first! */
    uint8_t *p = lookup_overflow_player(blk, hi);
    if (p) {
        InterlockedIncrement64(&g_cnt_ovf_hits);
        return p;
    }

    /* 2. Defensive fallback ONLY when no overflow record exists for this pid */
    uint32_t lim = cap < OVF_START_IDX ? cap : OVF_START_IDX;
    uint8_t *q = blk;
    for (uint32_t idx = 0; idx < lim; idx++, q += PLAYER_STRIDE) {
        if (*(const uint32_t *)(q + PLAYER_PID_OFF) == hi) {
            InterlockedIncrement64(&g_cnt_low_fallback);
            return q;
        }
    }
    return NULL;
}


static uint8_t *hook_find_player_or_dummy_standalone(uint8_t *blk, uint64_t key) {
    uint16_t lo = (uint16_t)key;
    if (lo < OVF_START_IDX) {
        return blk + (uint64_t)lo * PLAYER_STRIDE;
    }
    uint8_t *p = hook_player_lookup(blk, key);
    return p ? p : (blk + g_dummy_off);
}


static uint8_t *hook_matchctx_find_player(uint8_t *mctx, const uint64_t *key_ptr) {
    uint64_t want = *key_ptr;
    uint16_t want_lo = (uint16_t)want;
    uint32_t want_hi = (uint32_t)(want >> 32);

    /* Pass 1: exact original match (lo16 + hi32, or hi32 == 0) */
    for (int side = 0; side < 2; side++) {
        uint8_t *slot = mctx + MCTX_PLAYERS_OFF + (size_t)side * MCTX_SIDE_STRIDE;
        for (int i = 0; i < 40; i++, slot += MCTX_SLOT_STRIDE) {
            uint64_t k = read_record_key(slot);
            uint32_t khi = (uint32_t)(k >> 32);
            if (want_hi == 0) {
                if (khi == 0) return slot;
            } else if ((uint16_t)k == want_lo && khi == want_hi) {
                return slot;
            }
        }
    }

    /* Pass 2: rescue any lo16 mismatch by player_id before falling back to Home GK slot 0 */
    if (want_hi != 0) {
        for (int side = 0; side < 2; side++) {
            uint8_t *slot = mctx + MCTX_PLAYERS_OFF + (size_t)side * MCTX_SIDE_STRIDE;
            for (int i = 0; i < 40; i++, slot += MCTX_SLOT_STRIDE) {
                uint32_t khi = (uint32_t)(read_record_key(slot) >> 32);
                if (khi == want_hi) {
                    InterlockedIncrement64(&g_cnt_mctx_pass2);
                    return slot;
                }
            }
        }
    }

    return mctx + MCTX_PLAYERS_OFF;
}


static uint32_t hook_matchctx_find_player_byte(uint8_t *mctx, const uint64_t *key_ptr) {
    uint8_t *slot = hook_matchctx_find_player(mctx, key_ptr);
    return (uint32_t)slot[MCTX_BYTE_OFF];
}
