/* BobZ96 LoadingFix algorithms, single-threaded detached edition. */
#ifndef BOBZ_LOADING_FIX_H
#define BOBZ_LOADING_FIX_H
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>

static volatile uint64_t g_stat_tactics_calls = 0;

static uint8_t* tactics_lower_bound(uint8_t* begin, uint8_t* end, uint32_t key) {
    g_stat_tactics_calls++;
    if (begin >= end) return end;
    size_t n = (size_t)(end - begin) >> 4;  /* stride 0x10 */
    if (n <= 16) return begin;
    /* Caller must check the full order before reuse */
    uint32_t first_k = **(uint32_t**)begin;
    uint32_t last_k  = **(uint32_t**)(end - 16);
    if (first_k > last_k) return begin;
    size_t lo = 0, hi = n;
    while (lo < hi) {
        size_t mid = (lo + hi) >> 1;
        uint32_t mk = **(uint32_t**)(begin + (mid << 4));
        if (mk < key) lo = mid + 1;
        else hi = mid;
    }
    /* Paranoid neighbor check: if unsorted around lo, fall back to linear from begin */
    if (lo > 0 && **(uint32_t**)(begin + ((lo - 1) << 4)) >= key) return begin;
    return begin + (lo << 4);
}

static int tactics_sorted(uint8_t *begin, uint8_t *end) {
    for (uint8_t *p = begin; p < end; p += 16) {
        if (!*(uint32_t**)p || (p != begin && **(uint32_t**)(p-16) > **(uint32_t**)p)) return 0;
    }
    return 1;
}

#define PLB_BUCKETS 16384u
#define PLB_MASK    (PLB_BUCKETS - 1u)

typedef struct {
    uint64_t key;    /* normalized key: hi32 == 0 -> key = 0; else (hi32 << 32) | lo16 */
    uint32_t bonus;
    uint32_t used;
} plb_entry_t;

static plb_entry_t g_plb[PLB_BUCKETS];
static uint32_t    g_plb_zero_bonus = 0;

static inline uint64_t plb_norm(uint64_t k) {
    uint32_t hi = (uint32_t)(k >> 32);
    if (hi == 0) return 0;
    return ((uint64_t)hi << 32) | (k & 0xffffULL);
}

static inline uint32_t plb_hash(uint64_t k) {
    k ^= k >> 33; k *= 0xff51afd7ed558ccdULL; k ^= k >> 33;
    return (uint32_t)k & PLB_MASK;
}

static int plb_add(uint64_t raw_key) {
    uint64_t nk = plb_norm(raw_key);
    if (nk == 0) { g_plb_zero_bonus += 10; return 1; }
    uint32_t b = plb_hash(nk);
    for (uint32_t s = 0; s < PLB_BUCKETS; s++) {
        plb_entry_t* e = &g_plb[(b + s) & PLB_MASK];
        if (!e->used) { e->key = nk; e->bonus = 10; e->used = 1; return 1; }
        if (e->key == nk) { e->bonus += 10; return 1; }
    }
    return 0;
}

static void plb_reset(void) {
    memset(g_plb, 0, sizeof(g_plb));
    g_plb_zero_bonus = 0;
}

static uint32_t plb_query(uint64_t raw_key) {
    uint64_t nk = plb_norm(raw_key);

    if (nk == 0) return g_plb_zero_bonus;
    uint32_t b = plb_hash(nk);
    for (uint32_t s = 0; s < PLB_BUCKETS; s++) {
        const plb_entry_t* e = &g_plb[(b + s) & PLB_MASK];
        if (!e->used) return 0;
        if (e->key == nk) return e->bonus;
    }
    return 0;
}

#define MLC_BUCKETS 524288u
#define MLC_MASK    (MLC_BUCKETS - 1u)
static uint64_t* g_mlc_tab = NULL;
static const uint64_t* g_mlc_beg = NULL;
static const uint64_t* g_mlc_end = NULL;
static uint64_t g_mlc_first = 0, g_mlc_mid = 0, g_mlc_last = 0;
static uint32_t g_mlc_date = 0;
static int g_mlc_has_zero = 0;
static volatile uint64_t g_stat_mlc_lookups = 0, g_stat_mlc_rebuilds = 0;

static inline uint64_t mlc_norm(uint64_t k) {
    uint32_t hi = (uint32_t)(k >> 32);
    if (hi == 0) return 0;
    return ((uint64_t)hi << 32) | (k & 0xffffULL);
}
static inline uint32_t mlc_hash(uint64_t k) {
    k ^= k >> 33; k *= 0xff51afd7ed558ccdULL; k ^= k >> 33;
    return (uint32_t)k & MLC_MASK;
}

static uint32_t ml_in_club_vec(const uint64_t* beg, const uint64_t* end, uint64_t raw_key, uint32_t dt) {
    if (!beg || beg >= end) return 0;
    g_stat_mlc_lookups++;
    if (!g_mlc_tab) {
        g_mlc_tab = (uint64_t*)calloc(MLC_BUCKETS, sizeof(uint64_t));
        if (!g_mlc_tab) {
            /* Safe linear fallback */
            uint64_t nk = mlc_norm(raw_key);
            for (const uint64_t* p = beg; p < end; p++) if (mlc_norm(*p) == nk) return 1;
            return 0;
        }
    }
    size_t n = (size_t)(end - beg);
    if (n >= MLC_BUCKETS) {
        for (const uint64_t* p = beg; p < end; p++)
            if (mlc_norm(*p) == mlc_norm(raw_key)) return 1;
        return 0;
    }
    if (g_mlc_beg != beg || g_mlc_end != end || g_mlc_date != dt ||
        g_mlc_first != beg[0] || g_mlc_mid != beg[n >> 1] || g_mlc_last != end[-1]) {
        memset(g_mlc_tab, 0, MLC_BUCKETS * sizeof(uint64_t));
        g_mlc_has_zero = 0;
        for (size_t i = 0; i < n; i++) {
            uint64_t nk = mlc_norm(beg[i]);
            if (nk == 0) { g_mlc_has_zero = 1; continue; }
            uint32_t b = mlc_hash(nk);
            for (uint32_t s = 0; s < MLC_BUCKETS; s++) {
                uint64_t v = g_mlc_tab[(b + s) & MLC_MASK];
                if (v == 0) { g_mlc_tab[(b + s) & MLC_MASK] = nk; break; }
                if (v == nk) break;
            }
        }
        g_mlc_beg = beg; g_mlc_end = end; g_mlc_date = dt;
        g_mlc_first = beg[0]; g_mlc_mid = beg[n >> 1]; g_mlc_last = end[-1];
        g_stat_mlc_rebuilds++;
    }
    uint64_t nk = mlc_norm(raw_key);
    if (nk == 0) return (uint32_t)g_mlc_has_zero;
    uint32_t b = mlc_hash(nk);
    for (uint32_t s = 0; s < MLC_BUCKETS; s++) {
        uint64_t v = g_mlc_tab[(b + s) & MLC_MASK];
        if (v == 0) return 0;
        if (v == nk) return 1;
    }
    return 0;
}
#define DUP_BUCKETS 524288u
#define DUP_MASK    (DUP_BUCKETS - 1u)
static uint64_t g_dup_tab[DUP_BUCKETS];
static inline uint32_t dup_hash(uint64_t k) {
    k ^= k >> 33; k *= 0xff51afd7ed558ccdULL; k ^= k >> 33;
    return (uint32_t)k & DUP_MASK;
}

static void dup_reset(void) {
    memset(g_dup_tab, 0, sizeof(g_dup_tab));
}

static int dup_insert(uint32_t eid, uint16_t marker) {
    uint64_t key = (((uint64_t)eid << 16) | marker) + 1ULL;
    uint32_t b = dup_hash(key);
    for (uint32_t s = 0; s < DUP_BUCKETS; s++) {
        uint64_t v = g_dup_tab[(b + s) & DUP_MASK];
        if (v == 0) { g_dup_tab[(b + s) & DUP_MASK] = key; return 1; }
        if (v == key) return 1;
    }
    return 0;
}

static int dup_contains(uint32_t target_id, uint16_t target_144) {

    uint64_t key = (((uint64_t)target_id << 16) | target_144) + 1ULL;
    uint32_t b = dup_hash(key);
    for (uint32_t s = 0; s < DUP_BUCKETS; s++) {
        uint64_t v = g_dup_tab[(b + s) & DUP_MASK];
        if (v == 0) return 0;
        if (v == key) return 1;
    }
    return 0;
}

static void loading_reset(void) {
    free(g_mlc_tab);
    g_mlc_tab = NULL;
    g_mlc_beg = g_mlc_end = NULL;
    plb_reset();
    dup_reset();
}
#endif
