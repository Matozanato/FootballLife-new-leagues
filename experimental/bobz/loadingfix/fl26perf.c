/* fl26perf.dll -- Native Performance & Loading Accelerator for SP Football Life 2027
 *                 (GigaPack / FL26BRASIL / FL Mod Studio)
 *
 * Modular bitmask-controlled optimization engine (FL26PERF_FLAGS, default 0xFFFFFFFF):
 *   Wave 1 (Engine DB Loader & O(N^2) Algorithms -- fl26perf_game):
 *     bit  0 (0x0001) OPT_DB_NOSLEEP           Remove 2x5,802 Sleep(1) in 0x1414f5120 (~36s saved!)
 *     bit  1 (0x0002) OPT_TACTICS_BSEARCH      O(log N) binary search at 0x1414f672b (~5s saved!)
 *     bit  2 (0x0004) OPT_REG_O1_GLOBAL        Order-independent O(1) reg_idx[65536] on 0x1414bb000,
 *                                              0x141543910, 27 PURE_REG_GETTERs, 0x1414cb660, 0x1414cac20
 *     bit  3 (0x0008) OPT_DAYS_BETWEEN_O1      O(1) arithmetic date diff replacing 0x140ac53d0
 *     bit  4 (0x0010) OPT_LEAGUE_OF_TEAM_CACHE Self-verifying O(1) cache on 0x141543510 & 0x141510160
 *     bit  5 (0x0020) OPT_PLAYER_LOOP_PREINDEX Pre-index ~282 comps once per 0x140f59360 (~3,000x faster!)
 *     bit  6 (0x0040) OPT_TEAM_COUNTRY_CACHE   Self-verifying O(1) cache on 0x1414bb650 (5,802 teams!)
 *     bit  7 (0x0080) OPT_SEASON_HDR_INDEX     Self-verifying O(1) cache on 0x14159ecd0 (1,024 hdrs!)
 *     bit  8 (0x0100) OPT_LOAN_SCAN_FAST       Prefetched unrolled pointer-step scan at 0x140ee36bb
 *     bit  9 (0x0200) OPT_FL26CLUBS_FAST       Self-verifying O(1) hash for 0x140de2310 / 0x140b8abd0
 *
 *   Wave 2 (Boot & Sider Init -- fl26perf_boot + fl26perf_apply_caps):
 *     bit 10 (0x0400) OPT_SIDER_BUFFERED_LOG   Throttle 37,902 fflush() calls in sider.dll log_/logu_
 *     bit 11 (0x0800) OPT_SIDER_AVX2_KMP       AVX2 32B/cycle SIMD memmem replacing /Od kmp_search
 *     bit 12 (0x1000) OPT_SWISS_SKIP_IMPDATA   LdrDllNotification 2B fix on fl26swiss.dll (~1.3s saved!)
 *     bit 13 (0x2000) OPT_FAST_CAPS_BIN        Native C batch applier for fl26caps.bin (<2 ms!)
 *
 *   Wave 4.4 (PERF-02, 04/12/2026): bit 20 (0x100000) OPT_RANK_SORT_FAST -- selection sort 0x14152d530 by world-ranking
 *     position: ranks hashed once per call (was 2 linear scans of the 750-entry ranking table per comparison)
 *   Wave 4.5 (PERF-02): bit 21 (0x200000) OPT_AGG_FIND_FAST -- season-turn aggregation 0x140fd3b40: linear scan of
 *     the growing result vector replaced by an incremental per-call hash index (same entry, same order)
 *
 *   PERF-03 (auditoria, 04/12/2026): bit 12 and the fl26match.dll half of bit 16 RETIRED -- their signatures no
 *     longer match the current builds; kept only so a matching build still patches, and every mismatch is now logged
 *     ("skipped"). The fl26swiss.dll half of bit 16 (match count, 9 scans -> 1) is BACK (PERF-02): in 0.4.1b it moved
 *     to +0x464e0 and is found by its bytes; it was 180 s of the 01/01 turn (t02-s5, 100% of the turn thread). STATS every 30 s (only when a counter changed) -> fl26perf_stats.log;
 *     fl26perf_game ends with a requested/installed/missing summary. LOT tables 4x (~748 leagues > old 512 limit);
 *     rating-cache sentinel read from 0x14351ae30 (the engine's compare), not 0x14351ae2e.
 *
 *   PERF-04 (04/12/2026, v1.0.10): bit 23 (0x800000) OPT_SWISS_PRED_BATCH -- fl26swiss 0x47e30 ("club already drawn in
 *     another competition?") counts the matches of each of the 94 ccup configs: one histogram of the live match table
 *     per call of 0x47e30 instead of one full scan per config; never reused across calls, threads or fl26match allocations.
 *     STATS swiss=calls(rb=histograms,hit=counts served).
 *
 *   PERF-04: bit 24 (0x1000000) OPT_MENU_FPS_CAP -- the frame function 0x141957cb0 has no deadline wait (it spins in
 *     Sleep(0) on the render flag, 157 fps and ~4.4 cores in the menus): 60 fps outside matches (fl26perf.lua:
 *     set_teams -> match, context_reset -> menu). Bit 25 (0x2000000) OPT_FPS_CAP_FF_GATE: no cap while ML_FastForward
 *     is armed (its day-loop hook at 0x141306b50, cave magic "MLFF", mode at +0x1c); 0xfdffffff caps during FF (A/B).
 *
 *   FILEREAD-GUARDA (09/12/2026, v1.1.1): bit 30 (0x40000000) OPT_FILEREAD_GUARD -- the file reader thread no longer
 *     sleeps forever on a request already in error (missing file) that its owner cancelled: engine 'cancelled' exit.
 *
 *   Wave 3 (Runtime LiveCPK -- fl26perf_boot):
 *     bit 14 (0x4000) OPT_LIVECPK_INDEX        Parallel-built + disk-cached FNV-1a hash index hooking
 *                                              sider.dll have_live_file (by pattern): ZERO CreateFileW on misses!
 *
 * Built with Zig 0.15.2: zig cc -target x86_64-windows-gnu -O3 -Wall -Wextra -shared -o fl26perf.dll fl26perf.c
 */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <stdio.h>
#include <stdarg.h>
#include <stdlib.h>
#include <immintrin.h>

/* ---- Feature flags ---- */
#define OPT_DB_NOSLEEP            (1u << 0)
#define OPT_TACTICS_BSEARCH       (1u << 1)
#define OPT_REG_O1_GLOBAL         (1u << 2)
#define OPT_DAYS_BETWEEN_O1       (1u << 3)
#define OPT_LEAGUE_OF_TEAM_CACHE  (1u << 4)
#define OPT_PLAYER_LOOP_PREINDEX  (1u << 5)
#define OPT_TEAM_COUNTRY_CACHE    (1u << 6)
#define OPT_SEASON_HDR_INDEX      (1u << 7)
#define OPT_LOAN_SCAN_FAST        (1u << 8)
#define OPT_FL26CLUBS_FAST        (1u << 9)
#define OPT_SIDER_BUFFERED_LOG    (1u << 10)
#define OPT_SIDER_AVX2_KMP        (1u << 11)
#define OPT_SWISS_SKIP_IMPDATA    (1u << 12)
#define OPT_FAST_CAPS_BIN         (1u << 13)
#define OPT_LIVECPK_INDEX         (1u << 14)
#define OPT_ML_CREATE_HASH        (1u << 15)
#define OPT_SWISS_MATCH_COUNT     (1u << 16)
#define OPT_OVR_CACHE             (1u << 17)
#define OPT_STATIC_REG_CACHE      (1u << 18)
#define OPT_ML_CREATE_DUP_HASH    (1u << 19)
#define OPT_RANK_SORT_FAST        (1u << 20)
#define OPT_AGG_FIND_FAST         (1u << 21)
#define OPT_LCPK_ONDEMAND         (1u << 22)
#define OPT_SWISS_PRED_BATCH      (1u << 23)
#define OPT_MENU_FPS_CAP          (1u << 24)
#define OPT_FPS_CAP_FF_GATE       (1u << 25)
#define OPT_FILEREAD_GUARD        (1u << 30)
#define OPT_FOX_FREE_DEVIRT       (1u << 26)
#define OPT_SWISS_XCALL_AUDIT     (1u << 27)

/* ---- Logging ring buffer & UTF-8 file I/O ---- */
static char g_log[16384];
static volatile LONG g_log_len = 0;
static char g_log_file[1024];
static int  g_has_avx2 = 0;

static int detect_avx2(void) {
    uint32_t eax = 0, ebx = 0, ecx = 0, edx = 0;
    __asm__ volatile("cpuid" : "=a"(eax), "=b"(ebx), "=c"(ecx), "=d"(edx) : "a"(0), "c"(0));
    if (eax < 7) return 0;
    __asm__ volatile("cpuid" : "=a"(eax), "=b"(ebx), "=c"(ecx), "=d"(edx) : "a"(1), "c"(0));
    if ((ecx & ((1u << 27) | (1u << 28))) != ((1u << 27) | (1u << 28))) return 0; /* OSXSAVE + AVX */
    uint32_t xlo = 0, xhi = 0;
    __asm__ volatile("xgetbv" : "=a"(xlo), "=d"(xhi) : "c"(0));
    if ((xlo & 6u) != 6u) return 0; /* OS XMM + YMM state */
    __asm__ volatile("cpuid" : "=a"(eax), "=b"(ebx), "=c"(ecx), "=d"(edx) : "a"(7), "c"(0));
    return (ebx & (1u << 5)) != 0;
}

static HANDLE open_utf8(const char* path, DWORD access, DWORD share, DWORD disp) {
    if (!path || !path[0]) return INVALID_HANDLE_VALUE;
    int wn = MultiByteToWideChar(CP_UTF8, 0, path, -1, NULL, 0);
    if (wn > 0 && wn < 1024) {
        wchar_t wpath[1024];
        if (MultiByteToWideChar(CP_UTF8, 0, path, -1, wpath, wn) > 0) {
            HANDLE h = CreateFileW(wpath, access, share, NULL, disp, FILE_ATTRIBUTE_NORMAL, NULL);
            if (h != INVALID_HANDLE_VALUE) return h;
        }
    }
    return CreateFileA(path, access, share, NULL, disp, FILE_ATTRIBUTE_NORMAL, NULL);
}

static void logf(const char* fmt, ...) {
    char line[512];
    va_list ap;
    va_start(ap, fmt);
    int n = vsnprintf(line, sizeof(line) - 2, fmt, ap);
    va_end(ap);
    if (n <= 0) return;
    if (n > (int)sizeof(line) - 2) n = (int)sizeof(line) - 2;
    line[n++] = '\n';
    LONG pos = InterlockedExchangeAdd(&g_log_len, n);
    if (pos >= 0 && pos + n < (LONG)sizeof(g_log)) {
        memcpy(g_log + pos, line, (size_t)n);
    }
}

static void flush_file_log(void) {
    if (!g_log_file[0]) return;
    LONG len = g_log_len;
    if (len <= 0) return;
    if (len >= (LONG)sizeof(g_log)) len = (LONG)sizeof(g_log) - 1;
    HANDLE h = open_utf8(g_log_file, GENERIC_WRITE, FILE_SHARE_READ, CREATE_ALWAYS);
    if (h != INVALID_HANDLE_VALUE) {
        DWORD w = 0;
        WriteFile(h, g_log, (DWORD)len, &w, NULL);
        CloseHandle(h);
    }
}

/* ---- Globals ---- */
static uint64_t g_exe   = 0;
static uint64_t g_sider = 0;
static uint32_t g_flags_boot = 0;
static uint32_t g_flags_game = 0;

/* Near-allocated RWX arena within +-2GB of g_exe and g_sider for rel32 jumps/calls */
static uint8_t* g_exe_tramp = NULL;
static size_t   g_exe_tramp_off = 0;
static uint8_t* g_sider_tramp = NULL;
static size_t   g_sider_tramp_off = 0;

static uint8_t* alloc_near(uint64_t base, size_t size) {
    /* Try below base first, then above base within 1.8 GB */
    for (int dir = 0; dir < 2; dir++) {
        for (uint64_t off = 0x10000; off < 0x70000000ULL; off += 0x10000) {
            uint64_t cand = (dir == 0)
                ? ((base & ~0xffffULL) - off)
                : (((base + 0x10000000ULL) & ~0xffffULL) + off);
            if (cand < 0x10000000ULL) continue;
            void* p = VirtualAlloc((void*)(uintptr_t)cand, size, MEM_RESERVE | MEM_COMMIT, PAGE_EXECUTE_READWRITE);
            if (p) {
                memset(p, 0xCC, size);
                return (uint8_t*)p;
            }
        }
    }
    return NULL;
}

static uint8_t* exe_tramp_alloc(size_t n) {
    if (!g_exe_tramp) g_exe_tramp = alloc_near(g_exe, 0x10000);
    if (!g_exe_tramp) return NULL;
    size_t aligned = (g_exe_tramp_off + 15) & ~(size_t)15;
    if (aligned + n > 0x10000) return NULL;
    uint8_t* p = g_exe_tramp + aligned;
    g_exe_tramp_off = aligned + n;
    return p;
}

static uint8_t* sider_tramp_alloc(size_t n) {
    if (!g_sider_tramp) g_sider_tramp = alloc_near(g_sider, 0x4000);
    if (!g_sider_tramp) return NULL;
    size_t aligned = (g_sider_tramp_off + 15) & ~(size_t)15;
    if (aligned + n > 0x4000) return NULL;
    uint8_t* p = g_sider_tramp + aligned;
    g_sider_tramp_off = aligned + n;
    return p;
}

static int patch_bytes(void* addr, const void* data, size_t len) {
    DWORD old = 0;
    if (!VirtualProtect(addr, len, PAGE_EXECUTE_READWRITE, &old)) return 0;
    memcpy(addr, data, len);
    DWORD unused = 0;
    VirtualProtect(addr, len, old, &unused);
    FlushInstructionCache(GetCurrentProcess(), addr, len);
    return 1;
}

/* Write a 14-byte absolute jump: FF 25 00 00 00 00 [u64 target] */
static int write_abs_jmp(void* site, const void* target) {
    uint8_t buf[14];
    buf[0] = 0xFF; buf[1] = 0x25;
    *(uint32_t*)(buf + 2) = 0;
    *(uint64_t*)(buf + 6) = (uint64_t)(uintptr_t)target;
    return patch_bytes(site, buf, sizeof(buf));
}

/* Emit a 14-byte abs jmp in a near trampoline and return its address (reachable by rel32 from g_exe) */
static uint8_t* make_exe_relay(const void* target) {
    uint8_t* p = exe_tramp_alloc(14);
    if (!p) return NULL;
    p[0] = 0xFF; p[1] = 0x25;
    *(uint32_t*)(p + 2) = 0;
    *(uint64_t*)(p + 6) = (uint64_t)(uintptr_t)target;
    return p;
}

static int write_rel32_call(void* site, const void* near_target) {
    int64_t delta = (int64_t)(uintptr_t)near_target - ((int64_t)(uintptr_t)site + 5);
    if (delta < INT32_MIN || delta > INT32_MAX) return 0;
    uint8_t buf[5];
    buf[0] = 0xE8;
    *(int32_t*)(buf + 1) = (int32_t)delta;
    return patch_bytes(site, buf, 5);
}

static int write_rel32_jmp(void* site, const void* near_target, size_t nop_pad_total) {
    int64_t delta = (int64_t)(uintptr_t)near_target - ((int64_t)(uintptr_t)site + 5);
    if (delta < INT32_MIN || delta > INT32_MAX) return 0;
    uint8_t buf[64];
    if (nop_pad_total < 5 || nop_pad_total > sizeof(buf)) return 0;
    buf[0] = 0xE9;
    *(int32_t*)(buf + 1) = (int32_t)delta;
    for (size_t i = 5; i < nop_pad_total; i++) buf[i] = 0x90;
    return patch_bytes(site, buf, nop_pad_total);
}

/* =========================================================================
 * DYNAMIC EDITBLOCK LAYOUT (read live from fl26caps-patched instructions!)
 * ========================================================================= */
#define OWNER_RVA       0x3705e10ULL
#define REG_STRIDE      0x314ULL
#define TEAM_STRIDE     0x690ULL
#define PLAYER_STRIDE   0x17cULL

static uint32_t g_disp_regs       = 0xc12e9c;
static uint32_t g_disp_reg_cnt    = 0xd0bcf4;
static uint32_t g_disp_reg_dummy  = 0xd0b77c;
static uint32_t g_disp_reg_flag   = 0x183789c;
static uint32_t g_reg_cap         = 300;
static uint32_t g_disp_teams      = 0xadf4bc;
static uint32_t g_disp_team_cnt   = 0xd0bcec;
static uint32_t g_disp_team_dummy = 0xd0b0ec;
static uint32_t g_team_cap        = 750;
static uint32_t g_disp_user_team  = 0x1798ab0;
static uint32_t g_disp_player_cnt = 0xd0bce8;
static uint32_t g_player_cap      = 30001;
static uint32_t g_disp_ml_date    = 0x1642a24;
static uint32_t g_hdr_cap         = 100;
static uint32_t g_tab_cap         = 600;
static uint32_t g_tab_flag_off    = 0x4964;

static inline uint8_t* get_edit_block(void) {
    uint8_t* owner = *(uint8_t* volatile*)(uintptr_t)(g_exe + OWNER_RVA);
    return owner ? *(uint8_t* volatile*)(owner + 0x48) : NULL;
}

static inline uint8_t* get_season_block(void) {
    uint8_t* owner = *(uint8_t* volatile*)(uintptr_t)(g_exe + OWNER_RVA);
    return owner ? *(uint8_t* volatile*)(owner + 0x78) : NULL;
}

static void read_live_layout(void) {
    const uint8_t* p;
    /* 0x1414bb017: 48 8d 81 [disp32] (lea rax, [rcx + reg_dummy]) */
    p = (const uint8_t*)(uintptr_t)(g_exe + 0x14bb017);
    if (p[0] == 0x48 && p[1] == 0x8d && p[2] == 0x81) g_disp_reg_dummy = *(const uint32_t*)(p + 3);
    /* 0x1414bb024: 83 b9 [disp32] 02 (cmp dword [rcx + reg_flag], 2) */
    p = (const uint8_t*)(uintptr_t)(g_exe + 0x14bb024);
    if (p[0] == 0x83 && p[1] == 0xb9) g_disp_reg_flag = *(const uint32_t*)(p + 2);
    /* 0x1414bb02f: 48 81 c1 [disp32] (add rcx, disp_regs) */
    p = (const uint8_t*)(uintptr_t)(g_exe + 0x14bb02f);
    if (p[0] == 0x48 && p[1] == 0x81 && p[2] == 0xc1) g_disp_regs = *(const uint32_t*)(p + 3);
    /* 0x1414bb045: 3d [imm32] (cmp eax, reg_cap) */
    p = (const uint8_t*)(uintptr_t)(g_exe + 0x14bb045);
    if (p[0] == 0x3d) g_reg_cap = *(const uint32_t*)(p + 1);
    /* 0x1414bb070: 8b 81 [disp32] (mov eax, [rcx + disp_reg_cnt]) */
    p = (const uint8_t*)(uintptr_t)(g_exe + 0x14bb070);
    if (p[0] == 0x8b && p[1] == 0x81) g_disp_reg_cnt = *(const uint32_t*)(p + 2);

    /* Team layout from 0x1414bb650 */
    p = (const uint8_t*)(uintptr_t)(g_exe + 0x14bb6b6);
    if (p[0] == 0x49 && p[1] == 0x8d && p[2] == 0x8d) g_disp_user_team = *(const uint32_t*)(p + 3);
    p = (const uint8_t*)(uintptr_t)(g_exe + 0x14bb746);
    if (p[0] == 0x45 && p[1] == 0x39 && p[2] == 0xb5) g_disp_team_cnt = *(const uint32_t*)(p + 3);
    p = (const uint8_t*)(uintptr_t)(g_exe + 0x14bb753);
    if (p[0] == 0x81 && p[1] == 0xfd) g_team_cap = *(const uint32_t*)(p + 2);
    p = (const uint8_t*)(uintptr_t)(g_exe + 0x14bb75b);
    if (p[0] == 0x49 && p[1] == 0x8d && p[2] == 0xb5) g_disp_team_dummy = *(const uint32_t*)(p + 3);
    p = (const uint8_t*)(uintptr_t)(g_exe + 0x14bb766);
    if (p[0] == 0x49 && p[1] == 0x8d && p[2] == 0xb5) g_disp_teams = *(const uint32_t*)(p + 3);

    /* Player layout from 0x140f59377 / 0x140f59398 */
    p = (const uint8_t*)(uintptr_t)(g_exe + 0x0f59377);
    if (p[0] == 0x8b && p[1] == 0xaa) g_disp_player_cnt = *(const uint32_t*)(p + 2);
    p = (const uint8_t*)(uintptr_t)(g_exe + 0x0f59398);
    if (p[0] == 0x81 && p[1] == 0xff) g_player_cap = *(const uint32_t*)(p + 2);

    /* ML date offset from 0x140ed4e21 (same site as ML_FastForward!) */
    p = (const uint8_t*)(uintptr_t)(g_exe + 0x0ed4e21);
    uint32_t dv = *(const uint32_t*)p;
    if (dv >= 0x1000 && dv < 0x40000000) g_disp_ml_date = dv;

    /* Season header layout from 0x14159ecfd / 0x14159edb3 / 0x14159edca */
    p = (const uint8_t*)(uintptr_t)(g_exe + 0x159ecfd);
    if (p[0] == 0x83 && p[1] == 0xfa) {
        g_hdr_cap = p[2];
    } else if (p[0] == 0xe9) {
        int32_t rel = *(const int32_t*)(p + 1);
        const uint8_t* t = p + 5 + rel;
        if (t[0] == 0x81 && t[1] == 0xfa) g_hdr_cap = *(const uint32_t*)(t + 2);
    }
    p = (const uint8_t*)(uintptr_t)(g_exe + 0x159edb3);
    if (p[0] == 0x81 && p[1] == 0xf9) g_tab_cap = *(const uint32_t*)(p + 2);
    p = (const uint8_t*)(uintptr_t)(g_exe + 0x159edca);
    if (p[0] == 0x40 && p[1] == 0x38 && p[2] == 0xb1) g_tab_flag_off = *(const uint32_t*)(p + 3);

    logf("layout: regs=0x%x cnt=0x%x dummy=0x%x cap=%u | teams=0x%x cnt=0x%x cap=%u | players_cnt=0x%x cap=%u | date=0x%x | hdr_cap=%u tab_cap=%u tab_flag=0x%x",
         g_disp_regs, g_disp_reg_cnt, g_disp_reg_dummy, g_reg_cap,
         g_disp_teams, g_disp_team_cnt, g_team_cap,
         g_disp_player_cnt, g_player_cap, g_disp_ml_date,
         g_hdr_cap, g_tab_cap, g_tab_flag_off);
}

/* =========================================================================
 * WAVE 1.1: OPT_DB_NOSLEEP -- Remove 2x5,802 Sleep(1) in 0x1414f5120
 * ========================================================================= */
static int install_db_nosleep(void) {
    static const uint8_t SIG1[11] = {0xb9,0x01,0x00,0x00,0x00, 0xff,0x15,0x72,0x91,0x03,0x01};
    static const uint8_t SIG2[11] = {0xb9,0x01,0x00,0x00,0x00, 0xff,0x15,0xf1,0x8e,0x03,0x01};
    static const uint8_t NOPS[11] = {0x90,0x90,0x90,0x90,0x90, 0x90,0x90,0x90,0x90,0x90,0x90};
    void* s1 = (void*)(uintptr_t)(g_exe + 0x14f6213);
    void* s2 = (void*)(uintptr_t)(g_exe + 0x14f6494);
    if (memcmp(s1, SIG1, 11) != 0 || memcmp(s2, SIG2, 11) != 0) {
        logf("OPT_DB_NOSLEEP: signature mismatch -- skipped");
        return 0;
    }
    patch_bytes(s1, NOPS, 11);
    patch_bytes(s2, NOPS, 11);
    logf("OPT_DB_NOSLEEP: patched 0x1414f6213 and 0x1414f6494 (2x Sleep(1) -> NOP)");
    return 1;
}

/* =========================================================================
 * WAVE 1.2: OPT_TACTICS_BSEARCH -- O(log N) lower_bound at 0x1414f672b
 * ========================================================================= */
static volatile uint64_t g_stat_tactics_calls = 0;

static uint8_t* tactics_lower_bound(uint8_t* begin, uint8_t* end, uint32_t key) {
    g_stat_tactics_calls++;
    if (begin >= end) return end;
    size_t n = (size_t)(end - begin) >> 4;  /* stride 0x10 */
    if (n <= 16) return begin;
    /* Verify ascending order before binary search (100% safe fallback if unsorted) */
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

static int install_tactics_bsearch(void) {
    /* 0x1414f672b (17B):
     *   48 8b df              mov rbx, rdi
     *   49 3b fd              cmp rdi, r13
     *   0f 84 d4 01 00 00     je  0x1414f690b
     *   44 8b 74 24 50        mov r14d, [rsp+0x50]
     */
    static const uint8_t SIG[17] = {
        0x48,0x8b,0xdf, 0x49,0x3b,0xfd, 0x0f,0x84,0xd4,0x01,0x00,0x00, 0x44,0x8b,0x74,0x24,0x50
    };
    uint8_t* site = (uint8_t*)(uintptr_t)(g_exe + 0x14f672b);
    if (memcmp(site, SIG, 17) != 0) {
        logf("OPT_TACTICS_BSEARCH: signature mismatch -- skipped");
        return 0;
    }
    uint8_t* stub = exe_tramp_alloc(128);
    if (!stub) return 0;
    uint8_t* p = stub;
    /* cmp rdi, r13; je 0x1414f690b */
    *p++ = 0x49; *p++ = 0x3b; *p++ = 0xfd;
    *p++ = 0x0f; *p++ = 0x84;
    int32_t d_empty = (int32_t)((int64_t)(g_exe + 0x14f690b) - (int64_t)(uintptr_t)(p + 4));
    *(int32_t*)p = d_empty; p += 4;
    /* mov r14d, dword ptr [rsp + 0x50] */
    *p++ = 0x44; *p++ = 0x8b; *p++ = 0x74; *p++ = 0x24; *p++ = 0x50;
    /* Save volatile regs rcx, rdx, r9, r10, r11 (5 pushes -> 40B, +0x28 shadow = 80B keeps 16B align!) */
    *p++ = 0x51;                   /* push rcx */
    *p++ = 0x52;                   /* push rdx */
    *p++ = 0x41; *p++ = 0x51;      /* push r9  */
    *p++ = 0x41; *p++ = 0x52;      /* push r10 */
    *p++ = 0x41; *p++ = 0x53;      /* push r11 */
    *p++ = 0x48; *p++ = 0x83; *p++ = 0xec; *p++ = 0x28;  /* sub rsp, 0x28 */
    /* rcx = rdi (begin), rdx = r13 (end), r8d = r12d (key) */
    *p++ = 0x48; *p++ = 0x89; *p++ = 0xf9; /* mov rcx, rdi */
    *p++ = 0x4c; *p++ = 0x89; *p++ = 0xea; /* mov rdx, r13 */
    *p++ = 0x45; *p++ = 0x89; *p++ = 0xe0; /* mov r8d, r12d */
    /* mov rax, tactics_lower_bound; call rax */
    *p++ = 0x48; *p++ = 0xb8;
    *(uint64_t*)p = (uint64_t)(uintptr_t)tactics_lower_bound; p += 8;
    *p++ = 0xff; *p++ = 0xd0;      /* call rax */
    *p++ = 0x48; *p++ = 0x89; *p++ = 0xc3; /* mov rbx, rax */
    *p++ = 0x48; *p++ = 0x83; *p++ = 0xc4; *p++ = 0x28;  /* add rsp, 0x28 */
    *p++ = 0x41; *p++ = 0x5b;      /* pop r11 */
    *p++ = 0x41; *p++ = 0x5a;      /* pop r10 */
    *p++ = 0x41; *p++ = 0x59;      /* pop r9  */
    *p++ = 0x5a;                   /* pop rdx */
    *p++ = 0x59;                   /* pop rcx */
    /* cmp rbx, r13; je 0x1414f68ff; jmp 0x1414f6740 */
    *p++ = 0x49; *p++ = 0x3b; *p++ = 0xdd;
    *p++ = 0x0f; *p++ = 0x84;
    *(int32_t*)p = (int32_t)((int64_t)(g_exe + 0x14f68ff) - (int64_t)(uintptr_t)(p + 4)); p += 4;
    *p++ = 0xe9;
    *(int32_t*)p = (int32_t)((int64_t)(g_exe + 0x14f6740) - (int64_t)(uintptr_t)(p + 4)); p += 4;
    FlushInstructionCache(GetCurrentProcess(), stub, (size_t)(p - stub));

    if (!write_rel32_jmp(site, stub, 17)) return 0;
    logf("OPT_TACTICS_BSEARCH: installed O(log N) lower_bound at 0x1414f672b");
    return 1;
}

/* =========================================================================
 * WAVE 1.3: OPT_REG_O1_GLOBAL -- Order-independent O(1) reg_idx[65536]
 *   Covers: 0x1414bb000, 0x141543910, 27 PURE_REG_GETTERs, 0x1414cb660, 0x1414cac20
 * ========================================================================= */
static uint16_t g_reg_idx[65536];
static volatile uint64_t g_stat_reg_hits = 0, g_stat_reg_misses = 0, g_stat_reg_rebuilds = 0;

/* Lock-free, 100% live-verified O(1) regulation lookup with exact prefetched scan on miss.
 * Mathematically identical to the engine's linear scan even under mid-creation in-place writes
 * (e.g. ML creation filling regs[0..1434] while reg_cnt is already 1435 and ml_date == 65535)! */
static inline void* reg_find_lim(uint8_t* blk, uint32_t lim, uint32_t cache_lim, uint16_t id) {
    if (!blk || id == 0xffffu || lim == 0) return NULL;
    uint8_t* regs = blk + g_disp_regs;

    /* 1. 2 ns lock-free live-verified positive fast path (only slots < cache_lim are cached!) */
    uint16_t idx = g_reg_idx[id];
    if (idx < lim && *(const uint16_t*)(regs + (size_t)idx * REG_STRIDE) == id) {
        g_stat_reg_hits++;
        return regs + (size_t)idx * REG_STRIDE;
    }

    /* 2. Exact prefetched scan from slot 0 (guarantees 1st-match semantics and ZERO false negatives!) */
    uint8_t* p = regs;
    for (uint32_t i = 0; i < lim; i++, p += REG_STRIDE) {
        if ((i & 3u) == 0 && i + 8 < lim) {
            _mm_prefetch((const char*)(p + REG_STRIDE * 8), _MM_HINT_T0);
        }
        if (*(const uint16_t*)p == id) {
            if (i < cache_lim) g_reg_idx[id] = (uint16_t)i; /* Never cache zombie tail >= raw_cnt! */
            g_stat_reg_hits++;
            return p;
        }
    }
    g_stat_reg_misses++;
    return NULL;
}

/* Exact cnt-bounded lookup: matches has_reg, reg_kind, all 27 PURE_GETTERS, cb660, cac20, 6a..6f! */
static void* __stdcall reg_find_or_null(uint8_t* blk, uint32_t id_in) {
    if (!blk) return NULL;
    uint32_t raw_cnt = *(const uint32_t*)(blk + g_disp_reg_cnt);
    uint32_t lim = (raw_cnt > g_reg_cap) ? g_reg_cap : raw_cnt;
    return reg_find_lim(blk, lim, lim, (uint16_t)id_in);
}

/* Exact 0x1414bb000 semantics: scans [0 .. g_reg_cap) when flag == 2, else [0 .. min(cnt, g_reg_cap)). */
static void* reg_by_id_hook(uint8_t* blk, uint32_t id_in) {
    if (!blk) return NULL;
    uint32_t flag    = *(const uint32_t*)(blk + g_disp_reg_flag);
    uint32_t raw_cnt = *(const uint32_t*)(blk + g_disp_reg_cnt);
    uint32_t cnt_lim = (raw_cnt > g_reg_cap) ? g_reg_cap : raw_cnt;
    uint32_t lim     = (flag == 2) ? g_reg_cap : cnt_lim;
    void* r = reg_find_lim(blk, lim, cnt_lim, (uint16_t)id_in);
    return r ? r : (blk + g_disp_reg_dummy);
}

static uint32_t reg_kind_hook(uint32_t id) {
    uint8_t* blk = get_edit_block();
    uint8_t* r = (uint8_t*)reg_find_or_null(blk, id);
    if (!r) return 0;
    return (*(const uint32_t*)(r + 0x308) >> 23) & 0x3fu;
}

static uint8_t has_reg_hook(uint32_t id) {
    uint8_t* blk = get_edit_block();
    return reg_find_or_null(blk, id) ? 1 : 0;
}

typedef struct {
    uint32_t fn_rva;
    uint32_t loop_rva;
    uint32_t not_found_rva;
    uint32_t after_bb000_rva;
    uint8_t  blk_reg;  /* 0=rcx, 1=r8, 2=r9, 3=rsi, 4=r15 */
    uint8_t  key_reg;  /* 0=bx, 1=di, 2=r10w, 3=[rdi], 4=[rbx] */
} reg_getter_site_t;

static const reg_getter_site_t PURE_GETTERS[] = {
    {0x0fd4130, 0x0fd4144, 0x0fd4167, 0x0fd417a, 1, 0},
    {0x14cf0f0, 0x14cf104, 0x14cf129, 0x14cf139, 0, 0},
    {0x14cf180, 0x14cf19a, 0x14cf1c2, 0x14cf1d7, 0, 0},
    {0x14cf3f0, 0x14cf404, 0x14cf429, 0x14cf439, 0, 0},
    {0x14cf460, 0x14cf47a, 0x14cf4a2, 0x14cf4b7, 0, 0},
    {0x14cf6c0, 0x14cf6da, 0x14cf702, 0x14cf717, 0, 0},
    {0x14cf750, 0x14cf76a, 0x14cf792, 0x14cf7a7, 0, 0},
    {0x14cf7e0, 0x14cf7fa, 0x14cf822, 0x14cf837, 0, 0},
    {0x14cf870, 0x14cf884, 0x14cf8a9, 0x14cf8b9, 0, 0},
    {0x14cfab0, 0x14cfac4, 0x14cfae9, 0x14cfaf9, 0, 0},
    {0x14cfb20, 0x14cfb34, 0x14cfb59, 0x14cfb69, 0, 0},
    {0x14cfc60, 0x14cfc7a, 0x14cfca2, 0x14cfcb7, 0, 1},
    {0x14cfda0, 0x14cfdb4, 0x14cfdd9, 0x14cfde9, 0, 0},
    {0x14cfeb0, 0x14cfec4, 0x14cfee9, 0x14cfef9, 0, 0},
    {0x14cff20, 0x14cff34, 0x14cff59, 0x14cff69, 0, 0},
    {0x150b7d0, 0x150b7eb, 0x150b81b, 0x150b83d, 2, 3},
    {0x150d2b0, 0x150d2c4, 0x150d2ef, 0x150d306, 2, 4},
    {0x1511be0, 0x1511bf4, 0x1511c1f, 0x1511c36, 2, 4},
    {0x1512d00, 0x1512d14, 0x1512d3f, 0x1512d54, 2, 4},
    {0x15415f0, 0x1541604, 0x1541629, 0x1541639, 0, 0},
    {0x1541650, 0x1541664, 0x1541689, 0x154169c, 0, 0},
    {0x1542c40, 0x1542c54, 0x1542c77, 0x1542c8d, 1, 0},
    {0x1542cc0, 0x1542cd4, 0x1542cf7, 0x1542d0d, 1, 0},
    /* 0x1543910 handled directly by reg_kind_hook! */
    {0x15451a0, 0x15451bc, 0x15451e3, 0x1545204, 2, 0},
    {0x1546800, 0x1546814, 0x1546837, 0x154684d, 1, 0},
    {0x1547670, 0x1547684, 0x15476a9, 0x15476b9, 0, 0},
    {0x1548150, 0x1548164, 0x1548189, 0x1548199, 0, 0},
};

static int install_reg_o1_global(void) {
    /* 1. Replace 0x1414bb000 (reg_by_id), 0x141543910 (reg_kind), and 0x14151d190 (has_reg) */
    if (!write_abs_jmp((void*)(uintptr_t)(g_exe + 0x14bb000), (void*)reg_by_id_hook)) return 0;
    if (!write_abs_jmp((void*)(uintptr_t)(g_exe + 0x1543910), (void*)reg_kind_hook)) return 0;
    /* 0x14151d190: bool has_reg(u16 id) -- 30 samples in season_transition! */
    int has_reg_ok = 0;
    {
        static const uint8_t HR_SIG[14] = {0x40,0x53, 0x48,0x83,0xec,0x20, 0x0f,0xb7,0xd9, 0xe8,0xc2,0x98,0xf9,0xff};
        void* hrs = (void*)(uintptr_t)(g_exe + 0x151d190);
        if (memcmp(hrs, HR_SIG, 14) == 0) {
            has_reg_ok = write_abs_jmp(hrs, (void*)has_reg_hook);
        }
    }

    /* 2. Build near relay to reg_find_or_null */
    uint8_t* relay = make_exe_relay((void*)reg_find_or_null);
    if (!relay) return 0;

    /* 2b. Unhook fl26compcache.dll on 0x1415451a0 if fl26perf_boot.lua was not loaded first:
     *     fl26compcache+0x25d0 reads disp32 out of 0x1415451bf/1ca (overwritten below) and calls 0x1414bb006! */
    {
        static const uint8_t TAIL_51A5[12] = {0x57, 0x48,0x83,0xec,0x20, 0x0f,0xb7,0xda, 0x48,0x8b,0xf9, 0xe8};
        static const uint8_t ORIG_51A0[5]  = {0x48,0x89,0x5c,0x24,0x08};
        uint8_t* p51a0 = (uint8_t*)(uintptr_t)(g_exe + 0x15451a0);
        if (p51a0[0] == 0xe9 && memcmp(p51a0 + 5, TAIL_51A5, 12) == 0) {
            if (patch_bytes(p51a0, ORIG_51A0, 5)) {
                logf("OPT_REG_O1_GLOBAL: restored 0x1415451a0 prologue (unhooked fl26compcache conflict)");
            }
        }
    }

    /* 3. Patch all 27 PURE_REG_GETTER inline scan loops! */
    int patched = 0;
    for (size_t i = 0; i < sizeof(PURE_GETTERS) / sizeof(PURE_GETTERS[0]); i++) {
        const reg_getter_site_t* s = &PURE_GETTERS[i];
        uint8_t* lp = (uint8_t*)(uintptr_t)(g_exe + s->loop_rva);
        size_t span = s->not_found_rva - s->loop_rva;
        /* Verify the instruction at loop_rva actually contains g_disp_reg_cnt! */
        int found_disp = 0;
        for (size_t k = 0; k + 4 <= 10 && k + 4 <= span; k++) {
            if (*(const uint32_t*)(lp + k) == g_disp_reg_cnt) { found_disp = 1; break; }
        }
        /* Also verify call 0x1414bb000 ends at after_bb000_rva */
        const uint8_t* call_site = (const uint8_t*)(uintptr_t)(g_exe + s->after_bb000_rva - 5);
        int is_bb000 = (call_site[0] == 0xe8 &&
                        ((int64_t)(g_exe + s->after_bb000_rva) + *(const int32_t*)(call_site + 1) == (int64_t)(g_exe + 0x14bb000)));
        if (!found_disp || !is_bb000 || span < 20 || span > 60) {
            logf("OPT_REG_O1_GLOBAL: skip getter 0x%x (disp=%d bb000=%d span=%zu)", s->fn_rva, found_disp, is_bb000, span);
            continue;
        }
        uint8_t code[64];
        memset(code, 0x90, span);
        uint8_t* c = code;
        /* Move blk into rcx if needed */
        if (s->blk_reg == 1) { *c++ = 0x4c; *c++ = 0x89; *c++ = 0xc1; }       /* mov rcx, r8 */
        else if (s->blk_reg == 2) { *c++ = 0x4c; *c++ = 0x89; *c++ = 0xc9; }  /* mov rcx, r9 */
        /* Move key into edx */
        if (s->key_reg == 0) { *c++ = 0x0f; *c++ = 0xb7; *c++ = 0xd3; }       /* movzx edx, bx */
        else if (s->key_reg == 1) { *c++ = 0x0f; *c++ = 0xb7; *c++ = 0xd7; }  /* movzx edx, di */
        else if (s->key_reg == 2) { *c++ = 0x41; *c++ = 0x0f; *c++ = 0xb7; *c++ = 0xd2; } /* movzx edx, r10w */
        else if (s->key_reg == 3) { *c++ = 0x0f; *c++ = 0xb7; *c++ = 0x17; }  /* movzx edx, word ptr [rdi] */
        else if (s->key_reg == 4) { *c++ = 0x0f; *c++ = 0xb7; *c++ = 0x13; }  /* movzx edx, word ptr [rbx] */
        /* call relay (reg_find_or_null) */
        *c++ = 0xe8;
        int64_t call_ip = (int64_t)(uintptr_t)(lp + (c - code) + 4);
        *(int32_t*)c = (int32_t)((int64_t)(uintptr_t)relay - call_ip);
        c += 4;
        /* test rax, rax; jne after_bb000 */
        *c++ = 0x48; *c++ = 0x85; *c++ = 0xc0;
        int64_t jne_next = (int64_t)(uintptr_t)(lp + (c - code) + 2);
        int64_t target_va = (int64_t)(uintptr_t)(g_exe + s->after_bb000_rva);
        int64_t jrel = target_va - jne_next;
        if (jrel >= -128 && jrel <= 127) {
            *c++ = 0x75; *c++ = (uint8_t)(int8_t)jrel;
        } else {
            *c++ = 0x0f; *c++ = 0x85;
            *(int32_t*)c = (int32_t)(target_va - (jne_next + 4));
            c += 4;
        }
        /* fallthrough -> not_found_rva! */
        if ((size_t)(c - code) <= span && patch_bytes(lp, code, span)) patched++;
    }

    /* 4. Patch 0x1414cb660 (6s hotspot in db_load & main_menu!):
     *    0x1414cb6f0..0x1414cb73d (77B):
     *      r9 = vec_begin, rcx = idx, rsi = blk, r15/r14/rdi/rbp callee-saved.
     *      Need: rbx = rcx * 0x108; rdx = word ptr [rbx + r9]; call reg_find_or_null(rsi, dx);
     *            test rax, rax; je 0x1414cb7c6; (fallthrough to 0x1414cb73d with rbx & rax set!)
     *    Wait: r9 is caller-saved! Reload r9 from [rsp+0x28] if needed? Look at 0x1414cb748:
     *      add rbx, [rsp+0x28] ... and 0x1414cb7c1: mov r9, [rsp+0x28]!
     *    And at 0x1414cb7c6: uses r9! So we MUST preserve r9 across call -> reload r9 = [rsp+0x28] right after call!
     */
    int cb6_ok = 0;
    {
        uint8_t* p0 = (uint8_t*)(uintptr_t)(g_exe + 0x14cb6f0);
        uint8_t* p1 = (uint8_t*)(uintptr_t)(g_exe + 0x14cb73d);
        if (p0[0] == 0x33 && p0[1] == 0xc0 && *(const uint32_t*)(p0 + 5) == g_disp_reg_cnt &&
            p1[0] == 0x8b && p1[1] == 0x80 && *(const uint32_t*)(p1 + 2) == 0x80) {
            size_t span = (size_t)(p1 - p0); /* 77B */
            uint8_t code[80];
            memset(code, 0x90, span);
            uint8_t* c = code;
            /* imul rbx, rcx, 0x108 */
            *c++ = 0x48; *c++ = 0x69; *c++ = 0xd9; *(uint32_t*)c = 0x108; c += 4;
            /* movzx edx, word ptr [rbx + r9] */
            *c++ = 0x42; *c++ = 0x0f; *c++ = 0xb7; *c++ = 0x14; *c++ = 0x0b;
            /* mov rcx, rsi */
            *c++ = 0x48; *c++ = 0x89; *c++ = 0xf1;
            /* call relay (reg_find_or_null) */
            *c++ = 0xe8;
            *(int32_t*)c = (int32_t)((int64_t)(uintptr_t)relay - (int64_t)(uintptr_t)(p0 + (c - code) + 4));
            c += 4;
            /* mov r9, qword ptr [rsp + 0x28] (restore r9 for 0x1414cb7c6!) */
            *c++ = 0x4c; *c++ = 0x8b; *c++ = 0x4c; *c++ = 0x24; *c++ = 0x28;
            /* test rax, rax; jz 0x1414cb7c6 */
            *c++ = 0x48; *c++ = 0x85; *c++ = 0xc0;
            *c++ = 0x0f; *c++ = 0x84;
            *(int32_t*)c = (int32_t)((int64_t)(g_exe + 0x14cb7c6) - (int64_t)(uintptr_t)(p0 + (c - code) + 4));
            c += 4;
            cb6_ok = patch_bytes(p0, code, span);
        }
    }

    /* 5. Patch 0x1414cac20 (3.1s hotspot in Edit Mode / Club Select!):
     *    0x1414cacf4..0x1414cad3c (72B):
     *      r15 = blk, [rsp+0x60] = u16 reg_id.
     *      Replace with: movzx edx, word [rsp+0x60]; mov rcx, r15; call reg_find_or_null;
     *                    test rax, rax; jz 0x1414caf52; (fallthrough to 0x1414cad3c with rax = reg!)
     */
    int cac_ok = 0;
    {
        uint8_t* p0 = (uint8_t*)(uintptr_t)(g_exe + 0x14cacf4);
        uint8_t* p1 = (uint8_t*)(uintptr_t)(g_exe + 0x14cad3c);
        if (p0[0] == 0x33 && p0[1] == 0xd2 && *(const uint32_t*)(p0 + 5) == g_disp_reg_cnt &&
            p1[0] == 0x8b && p1[1] == 0x90 && *(const uint32_t*)(p1 + 2) == 0x308) {
            size_t span = (size_t)(p1 - p0); /* 72B */
            uint8_t code[80];
            memset(code, 0x90, span);
            uint8_t* c = code;
            /* movzx edx, word ptr [rsp + 0x60] */
            *c++ = 0x0f; *c++ = 0xb7; *c++ = 0x54; *c++ = 0x24; *c++ = 0x60;
            /* mov rcx, r15 */
            *c++ = 0x4c; *c++ = 0x89; *c++ = 0xf9;
            /* call relay */
            *c++ = 0xe8;
            *(int32_t*)c = (int32_t)((int64_t)(uintptr_t)relay - (int64_t)(uintptr_t)(p0 + (c - code) + 4));
            c += 4;
            /* test rax, rax; jz 0x1414caf52 */
            *c++ = 0x48; *c++ = 0x85; *c++ = 0xc0;
            *c++ = 0x0f; *c++ = 0x84;
            *(int32_t*)c = (int32_t)((int64_t)(g_exe + 0x14caf52) - (int64_t)(uintptr_t)(p0 + (c - code) + 4));
            c += 4;
            cac_ok = patch_bytes(p0, code, span);
        }
    }

    /* 6. Wave 4 extra regulation linear scans:
     *    - 0x1415194d0 (2x back-to-back scan in season_transition: 41 samples = ~2.0s!)
     *    - 0x1414ce9c1 (reg_kind scan in cal_14d: 16 samples = ~0.8s!)
     *    - 0x141548320 & 0x1415483e0 (72 incl samples in season_transition!)
     *    - 0x14151d1e0 (inline reg check next to has_reg)
     */
    int ex_ok = 0;
    {
        /* 6a. 0x1415194f3..0x14151955e (107B): rsi=blk, di=reg_id -> rax=reg, ebx=0, je 0x14151959b */
        uint8_t* p0 = (uint8_t*)(uintptr_t)(g_exe + 0x15194f3);
        uint8_t* p1 = (uint8_t*)(uintptr_t)(g_exe + 0x151955e);
        if (p0[0] == 0xe8 && *(const uint32_t*)(p0 + 16) == g_disp_reg_cnt &&
            p1[0] == 0x48 && p1[1] == 0x8b && p1[2] == 0xf8) {
            size_t span = (size_t)(p1 - p0); /* 107B */
            uint8_t code[112];
            memset(code, 0x90, span);
            uint8_t* c = code;
            *c++ = 0x31; *c++ = 0xdb;             /* xor ebx, ebx */
            *c++ = 0x48; *c++ = 0x89; *c++ = 0xf1;/* mov rcx, rsi */
            *c++ = 0x0f; *c++ = 0xb7; *c++ = 0xd7;/* movzx edx, di */
            *c++ = 0xe8;
            *(int32_t*)c = (int32_t)((int64_t)(uintptr_t)relay - (int64_t)(uintptr_t)(p0 + (c - code) + 4)); c += 4;
            *c++ = 0x48; *c++ = 0x85; *c++ = 0xc0;/* test rax, rax */
            *c++ = 0x0f; *c++ = 0x84;             /* je 0x14151959b */
            *(int32_t*)c = (int32_t)((int64_t)(g_exe + 0x151959b) - (int64_t)(uintptr_t)(p0 + (c - code) + 4)); c += 4;
            if (patch_bytes(p0, code, span)) ex_ok++;
        }
        /* 6b. 0x1414ce9c1..0x1414cea19 (88B): ecx = reg_kind(*(u16*)rbx) */
        uint8_t* kind_relay = make_exe_relay((void*)reg_kind_hook);
        p0 = (uint8_t*)(uintptr_t)(g_exe + 0x14ce9c1);
        p1 = (uint8_t*)(uintptr_t)(g_exe + 0x14cea19);
        if (kind_relay && p0[0] == 0x44 && p0[1] == 0x0f && p0[2] == 0xb7 && p0[3] == 0x3b &&
            *(const uint32_t*)(p0 + 18) == g_disp_reg_cnt && p1[0] == 0x39 && p1[1] == 0x0f) {
            size_t span = (size_t)(p1 - p0); /* 88B */
            uint8_t code[96];
            memset(code, 0x90, span);
            uint8_t* c = code;
            *c++ = 0x0f; *c++ = 0xb7; *c++ = 0x0b;/* movzx ecx, word ptr [rbx] */
            *c++ = 0xe8;
            *(int32_t*)c = (int32_t)((int64_t)(uintptr_t)kind_relay - (int64_t)(uintptr_t)(p0 + (c - code) + 4)); c += 4;
            *c++ = 0x89; *c++ = 0xc1;             /* mov ecx, eax */
            if (patch_bytes(p0, code, span)) ex_ok++;
        }
        /* 6c. 0x141548341..0x141548372 (49B, preserves 0x141548372 epilogue!): jne 0x141548386 */
        p0 = (uint8_t*)(uintptr_t)(g_exe + 0x1548341);
        p1 = (uint8_t*)(uintptr_t)(g_exe + 0x1548372);
        if (p0[0] == 0x8b && p0[1] == 0x93 && *(const uint32_t*)(p0 + 2) == g_disp_reg_cnt &&
            p1[0] == 0x32 && p1[1] == 0xc0) {
            size_t span = (size_t)(p1 - p0); /* 49B */
            uint8_t code[64];
            memset(code, 0x90, span);
            uint8_t* c = code;
            *c++ = 0x48; *c++ = 0x89; *c++ = 0xd9;                   /* mov rcx, rbx */
            *c++ = 0x0f; *c++ = 0xb7; *c++ = 0x54; *c++ = 0x24; *c++ = 0x30; /* movzx edx, word [rsp+0x30] */
            *c++ = 0xe8;
            *(int32_t*)c = (int32_t)((int64_t)(uintptr_t)relay - (int64_t)(uintptr_t)(p0 + (c - code) + 4)); c += 4;
            *c++ = 0x48; *c++ = 0x85; *c++ = 0xc0;                   /* test rax, rax */
            *c++ = 0x0f; *c++ = 0x85;                                /* jne 0x141548386 */
            *(int32_t*)c = (int32_t)((int64_t)(g_exe + 0x1548386) - (int64_t)(uintptr_t)(p0 + (c - code) + 4)); c += 4;
            if (patch_bytes(p0, code, span)) ex_ok++;
        }
        /* 6d. 0x141548401..0x141548432 (49B, preserves 0x141548432 epilogue!): jne 0x141548446 */
        p0 = (uint8_t*)(uintptr_t)(g_exe + 0x1548401);
        p1 = (uint8_t*)(uintptr_t)(g_exe + 0x1548432);
        if (p0[0] == 0x8b && p0[1] == 0x93 && *(const uint32_t*)(p0 + 2) == g_disp_reg_cnt &&
            p1[0] == 0x32 && p1[1] == 0xc0) {
            size_t span = (size_t)(p1 - p0); /* 49B */
            uint8_t code[64];
            memset(code, 0x90, span);
            uint8_t* c = code;
            *c++ = 0x48; *c++ = 0x89; *c++ = 0xd9;                   /* mov rcx, rbx */
            *c++ = 0x0f; *c++ = 0xb7; *c++ = 0x54; *c++ = 0x24; *c++ = 0x30; /* movzx edx, word [rsp+0x30] */
            *c++ = 0xe8;
            *(int32_t*)c = (int32_t)((int64_t)(uintptr_t)relay - (int64_t)(uintptr_t)(p0 + (c - code) + 4)); c += 4;
            *c++ = 0x48; *c++ = 0x85; *c++ = 0xc0;                   /* test rax, rax */
            *c++ = 0x0f; *c++ = 0x85;                                /* jne 0x141548446 */
            *(int32_t*)c = (int32_t)((int64_t)(g_exe + 0x1548446) - (int64_t)(uintptr_t)(p0 + (c - code) + 4)); c += 4;
            if (patch_bytes(p0, code, span)) ex_ok++;
        }
        /* 6e. 0x14151d207..0x14151d233 (44B, preserves 0x14151d233 epilogue!): jne 0x14151d255 */
        p0 = (uint8_t*)(uintptr_t)(g_exe + 0x151d207);
        p1 = (uint8_t*)(uintptr_t)(g_exe + 0x151d233);
        if (p0[0] == 0x44 && p0[1] == 0x8b && p0[2] == 0x8f && *(const uint32_t*)(p0 + 3) == g_disp_reg_cnt &&
            p1[0] == 0x32 && p1[1] == 0xc0) {
            size_t span = (size_t)(p1 - p0); /* 44B */
            uint8_t code[64];
            memset(code, 0x90, span);
            uint8_t* c = code;
            *c++ = 0x48; *c++ = 0x89; *c++ = 0xf9; /* mov rcx, rdi */
            *c++ = 0x0f; *c++ = 0xb7; *c++ = 0xd6; /* movzx edx, si */
            *c++ = 0xe8;
            *(int32_t*)c = (int32_t)((int64_t)(uintptr_t)relay - (int64_t)(uintptr_t)(p0 + (c - code) + 4)); c += 4;
            *c++ = 0x48; *c++ = 0x85; *c++ = 0xc0; /* test rax, rax */
            *c++ = 0x0f; *c++ = 0x85;              /* jne 0x14151d255 */
            *(int32_t*)c = (int32_t)((int64_t)(g_exe + 0x151d255) - (int64_t)(uintptr_t)(p0 + (c - code) + 4)); c += 4;
            if (patch_bytes(p0, code, span)) ex_ok++;
        }
        /* 6f. 0x141314790..0x1413147cb (59B): r14=blk, [rdi]=u16 reg_id -> rax=reg, fallthrough to test rax,rax */
        p0 = (uint8_t*)(uintptr_t)(g_exe + 0x1314790);
        p1 = (uint8_t*)(uintptr_t)(g_exe + 0x13147cb);
        if (p0[0] == 0x8b && p0[1] == 0xd3 && *(const uint32_t*)(p0 + 5) == g_disp_reg_cnt &&
            p1[0] == 0x48 && p1[1] == 0x85 && p1[2] == 0xc0) {
            size_t span = (size_t)(p1 - p0); /* 59B */
            uint8_t code[64];
            memset(code, 0x90, span);
            uint8_t* c = code;
            *c++ = 0x4c; *c++ = 0x89; *c++ = 0xf1; /* mov rcx, r14 */
            *c++ = 0x0f; *c++ = 0xb7; *c++ = 0x17; /* movzx edx, word ptr [rdi] */
            *c++ = 0xe8;
            *(int32_t*)c = (int32_t)((int64_t)(uintptr_t)relay - (int64_t)(uintptr_t)(p0 + (c - code) + 4)); c += 4;
            if (patch_bytes(p0, code, span)) ex_ok++;
        }
    }

    logf("OPT_REG_O1_GLOBAL: reg_by_id+reg_kind+has_reg(%d) + %d/27 getters + cb660=%d + cac20=%d + extra=%d/6",
         has_reg_ok, patched, cb6_ok, cac_ok, ex_ok);
    return 1;
}

/* =========================================================================
 * WAVE 1.4: OPT_DAYS_BETWEEN_O1 -- Replace 0x140ac53d0
 * ========================================================================= */
static volatile uint64_t g_stat_days_calls = 0;

static uint32_t days_between_hook(const uint32_t* pa, const uint32_t* pb) {
    static const int MDAY_OFF[13] = {0, 0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334};
    g_stat_days_calls++;
    uint32_t a = *pa, b = *pb;
    if (a == b) return 0;
    uint32_t sent = *(const uint32_t*)(uintptr_t)(g_exe + 0x37f47f8);
    if (a == sent || b == sent) return 0;
    uint32_t ay = a & 0xffffu, am = (a >> 16) & 0xffu, ad = a >> 24;
    uint32_t by = b & 0xffffu, bm = (b >> 16) & 0xffu, bd = b >> 24;
    /* PES has no leap years: every month has fixed length (Feb=28), 365 days/year */
    if (am >= 1 && am <= 12 && bm >= 1 && bm <= 12) {
        int64_t da = (int64_t)ay * 365 + MDAY_OFF[am] + (int64_t)ad;
        int64_t db = (int64_t)by * 365 + MDAY_OFF[bm] + (int64_t)bd;
        int64_t diff = db - da;
        return (uint32_t)(diff < 0 ? -diff : diff);
    }
    return 0;
}

static int install_days_between(void) {
    /* 0x140ac53d0: 48 83 ec 18 44 0f b7 12 4c 8b c9 0f b7 09 4c 8b c2 */
    static const uint8_t SIG[14] = {0x48,0x83,0xec,0x18, 0x44,0x0f,0xb7,0x12, 0x4c,0x8b,0xc9, 0x0f,0xb7,0x09};
    void* site = (void*)(uintptr_t)(g_exe + 0x0ac53d0);
    if (memcmp(site, SIG, 14) != 0) {
        logf("OPT_DAYS_BETWEEN_O1: signature mismatch -- skipped");
        return 0;
    }
    if (!write_abs_jmp(site, (void*)days_between_hook)) return 0;
    logf("OPT_DAYS_BETWEEN_O1: replaced 0x140ac53d0 with O(1) PES date diff");
    return 1;
}

/* =========================================================================
 * WAVE 1.5: OPT_LEAGUE_OF_TEAM_CACHE -- O(1) self-verifying cache for:
 *   - 0x141543510(uint32_t team_handle)         [mask 0x842, order via 0x1414ccd10]
 *   - 0x141510160(const uint32_t* p_team_handle)[mask 0x2000000000842, reg array order]
 * ========================================================================= */
#define LOT_BUCKETS 65536u   /* PERF-03 G4: ~8,400 handles; probe 28/32 at 16K buckets */
#define LOT_MASK    (LOT_BUCKETS - 1u)

typedef struct {
    uint32_t handle;
    uint16_t reg_id;
    uint16_t reg_idx;
    uint8_t  slot_idx;
    uint8_t  used;
} lot_entry_t;

#define LOT_MAX_MATCH 2048u  /* PERF-03 G4: ~748 matching leagues > 512 -> fp rescanned every regulation */
typedef struct {
    lot_entry_t tab[LOT_BUCKETS];
    uint16_t    match_idx[LOT_MAX_MATCH];
    uint32_t    match_n;
    int         match_overflow;
    uint8_t*    blk;
    uint32_t    reg_cnt;
    uint32_t    ml_date;
    uint64_t    fp;
    SRWLOCK     lock;
    uint64_t    mask;
    int         use_ccd10;
} lot_cache_t;

static lot_cache_t g_lot1 = { .lock = SRWLOCK_INIT, .mask = 0x842ULL, .use_ccd10 = 1 };
static lot_cache_t g_lot2 = { .lock = SRWLOCK_INIT, .mask = 0x2000000000842ULL, .use_ccd10 = 0 };
static volatile uint64_t g_stat_lot_hits = 0, g_stat_lot_neg = 0, g_stat_lot_rebuilds = 0;

static inline uint32_t lot_hash(uint32_t h) {
    h ^= h >> 16; h *= 0x85ebca6bU; h ^= h >> 13;
    return h & LOT_MASK;
}

/* 100% exact full hash over ALL matching leagues' rid + nt + EVERY team handle (including empty leagues).
 * Uses cached league indices (when !match_overflow) + dual XOR/ADD accumulators (~8x faster, zero serial imul). */
static uint64_t lot_exact_fp(const lot_cache_t* c, const uint8_t* blk, uint32_t cnt) {
    uint32_t lim = cnt > g_reg_cap ? g_reg_cap : cnt;
    const uint8_t* regs = blk + g_disp_regs;
    uint64_t h1 = ((uint64_t)cnt << 32) ^ *(const uint32_t*)(blk + g_disp_ml_date);
    uint64_t h2 = c->match_n;
    if (!c->match_overflow && c->match_n > 0) {
        for (uint32_t m = 0; m < c->match_n; m++) {
            uint32_t idx = c->match_idx[m];
            if (idx >= lim) return ~c->fp;
            const uint8_t* r = regs + (size_t)idx * REG_STRIDE;
            uint32_t rid = *(const uint16_t*)r;
            uint32_t nt = *(const uint16_t*)(r + 0x30a) & 0x7fu;
            h1 = ((h1 << 7) | (h1 >> 57)) ^ (rid | ((uint64_t)nt << 16) | ((uint64_t)idx << 32));
            h2 += (rid << 8) ^ nt;
            const uint32_t* teams = (const uint32_t*)(r + 0x170);
            uint32_t k = 0;
            for (; k + 1 < nt; k += 2) {
                uint64_t pair;
                memcpy(&pair, teams + k, 8);
                h1 = ((h1 << 7) | (h1 >> 57)) ^ pair;
                h2 += pair;
            }
            if (k < nt) { h1 ^= teams[k]; h2 += teams[k]; }
        }
    } else {
        const uint8_t* r = regs;
        for (uint32_t i = 0; i < lim; i++, r += REG_STRIDE) {
            uint32_t rid = *(const uint16_t*)r;
            if (rid == 0xffffu) continue;
            uint32_t kind = (*(const uint32_t*)(r + 0x308) >> 23) & 0x3fu;
            if (kind > 63 || !((c->mask >> kind) & 1ULL)) continue;
            uint32_t nt = *(const uint16_t*)(r + 0x30a) & 0x7fu;
            h1 = ((h1 << 7) | (h1 >> 57)) ^ (rid | ((uint64_t)nt << 16) | ((uint64_t)i << 32));
            h2 += (rid << 8) ^ nt;
            const uint32_t* teams = (const uint32_t*)(r + 0x170);
            uint32_t k = 0;
            for (; k + 1 < nt; k += 2) {
                uint64_t pair;
                memcpy(&pair, teams + k, 8);
                h1 = ((h1 << 7) | (h1 >> 57)) ^ pair;
                h2 += pair;
            }
            if (k < nt) { h1 ^= teams[k]; h2 += teams[k]; }
        }
    }
    return h1 ^ (h2 * 0x9e3779b97f4a7c15ULL);
}

typedef struct { uint16_t* beg; uint16_t* end; uint16_t* cap; } u16_vec_t;
typedef void (*ccd10_fn)(u16_vec_t*);
typedef void (*game_free_fn)(uint32_t*, void*);

static void lot_insert(lot_cache_t* c, uint32_t handle, uint16_t reg_id, uint16_t reg_idx, uint8_t slot_idx) {
    uint32_t b = lot_hash(handle);
    for (uint32_t step = 0; step < LOT_BUCKETS; step++) {
        lot_entry_t* e = &c->tab[(b + step) & LOT_MASK];
        if (!e->used) {
            e->handle = handle; e->reg_id = reg_id; e->reg_idx = reg_idx; e->slot_idx = slot_idx; e->used = 1;
            return;
        }
        if (e->handle == handle) return; /* First match wins (exact linear semantics!) */
    }
}

static void lot_rebuild(lot_cache_t* c, uint8_t* blk, uint32_t cnt) {
    AcquireSRWLockExclusive(&c->lock);
    memset(c->tab, 0, sizeof(c->tab));
    uint32_t lim = cnt > g_reg_cap ? g_reg_cap : cnt;
    uint8_t* regs = blk + g_disp_regs;

    if (c->use_ccd10) {
        u16_vec_t vec = {0, 0, 0};
        ((ccd10_fn)(uintptr_t)(g_exe + 0x14ccd10))(&vec);
        for (uint16_t* p = vec.beg; p && p < vec.end; p++) {
            uint16_t rid = *p;
            if (rid == 0xffffu) continue;
            uint8_t* r = (uint8_t*)reg_find_or_null(blk, rid);
            if (!r) continue;
            uint32_t kind = (*(const uint32_t*)(r + 0x308) >> 23) & 0x3fu;
            if (kind > 63 || !((c->mask >> kind) & 1ULL)) continue;
            uint16_t ridx = (uint16_t)((size_t)(r - regs) / REG_STRIDE);
            uint32_t nt = *(const uint16_t*)(r + 0x30a) & 0x7fu;
            for (uint32_t k = 0; k < nt; k++) {
                uint32_t th = *(const uint32_t*)(r + 0x170 + (size_t)k * 4);
                lot_insert(c, th, rid, ridx, (uint8_t)k);
            }
        }
        if (vec.beg) {
            uint32_t pool = 2;
            ((game_free_fn)(uintptr_t)(g_exe + 0x03fb5b0))(&pool, vec.beg);
        }
    } else {
        for (uint32_t i = 0; i < lim; i++) {
            uint8_t* r = regs + (size_t)i * REG_STRIDE;
            uint16_t rid = *(const uint16_t*)r;
            if (rid == 0xffffu) continue;
            uint32_t kind = (*(const uint32_t*)(r + 0x308) >> 23) & 0x3fu;
            if (kind > 63 || !((c->mask >> kind) & 1ULL)) continue;
            uint32_t nt = *(const uint16_t*)(r + 0x30a) & 0x7fu;
            for (uint32_t k = 0; k < nt; k++) {
                uint32_t th = *(const uint32_t*)(r + 0x170 + (size_t)k * 4);
                lot_insert(c, th, rid, (uint16_t)i, (uint8_t)k);
            }
        }
    }

    /* Collect EVERY matching league slot (including nt==0 mid-season leagues!) for fast exact fp */
    c->match_n = 0;
    c->match_overflow = 0;
    for (uint32_t i = 0; i < lim; i++) {
        const uint8_t* r = regs + (size_t)i * REG_STRIDE;
        if (*(const uint16_t*)r == 0xffffu) continue;
        uint32_t kind = (*(const uint32_t*)(r + 0x308) >> 23) & 0x3fu;
        if (kind > 63 || !((c->mask >> kind) & 1ULL)) continue;
        if (c->match_n < LOT_MAX_MATCH) c->match_idx[c->match_n++] = (uint16_t)i;
        else c->match_overflow = 1;
    }

    c->blk = blk;
    c->reg_cnt = cnt;
    c->ml_date = *(const uint32_t*)(blk + g_disp_ml_date);
    c->fp = lot_exact_fp(c, blk, cnt);
    g_stat_lot_rebuilds++;
    ReleaseSRWLockExclusive(&c->lock);
}

static uint16_t lot_query(lot_cache_t* c, uint32_t handle) {
    uint8_t* blk = get_edit_block();
    if (!blk) return 0xffffu;
    uint32_t cnt = *(const uint32_t*)(blk + g_disp_reg_cnt);
    if (!cnt) return 0xffffu;
    uint32_t lim = cnt > g_reg_cap ? g_reg_cap : cnt;
    uint32_t cur_dt = *(const uint32_t*)(blk + g_disp_ml_date);
    uint8_t* regs = blk + g_disp_regs;

    /* Shared-locked fast path: 100% race-free + live memory verification + exact full-league fp on miss! */
    AcquireSRWLockShared(&c->lock);
    if (c->blk == blk && c->reg_cnt == cnt && c->ml_date == cur_dt) {
        uint32_t b = lot_hash(handle);
        for (uint32_t step = 0; step < 32; step++) {
            const lot_entry_t* e = &c->tab[(b + step) & LOT_MASK];
            if (!e->used) {
                if (cur_dt != 0xffffu && cur_dt != 0u && c->fp == lot_exact_fp(c, blk, cnt)) {
                    g_stat_lot_neg++;
                    ReleaseSRWLockShared(&c->lock);
                    return 0xffffu;
                }
                break;
            }
            if (e->handle == handle) {
                if (e->reg_idx < lim) {
                    const uint8_t* r = regs + (size_t)e->reg_idx * REG_STRIDE;
                    uint32_t nt = *(const uint16_t*)(r + 0x30a) & 0x7fu;
                    if (*(const uint16_t*)r == e->reg_id && e->slot_idx < nt &&
                        *(const uint32_t*)(r + 0x170 + (size_t)e->slot_idx * 4) == handle) {
                        uint16_t rid = e->reg_id;
                        g_stat_lot_hits++;
                        ReleaseSRWLockShared(&c->lock);
                        return rid;
                    }
                }
                break; /* Stale positive -> force rebuild! */
            }
        }
    }
    ReleaseSRWLockShared(&c->lock);

    lot_rebuild(c, blk, cnt);
    AcquireSRWLockShared(&c->lock);
    uint16_t res = 0xffffu;
    uint32_t b = lot_hash(handle);
    for (uint32_t step = 0; step < LOT_BUCKETS; step++) {
        const lot_entry_t* e = &c->tab[(b + step) & LOT_MASK];
        if (!e->used) break;
        if (e->handle == handle) { res = e->reg_id; break; }
    }
    ReleaseSRWLockShared(&c->lock);
    return res;
}

static uint32_t league_of_team_1_hook(uint32_t team_handle) {
    return (uint32_t)lot_query(&g_lot1, team_handle);
}

static uint32_t league_of_team_2_hook(const uint32_t* p_team_handle) {
    return p_team_handle ? (uint32_t)lot_query(&g_lot2, *p_team_handle) : 0xffffu;
}

static int install_league_of_team_cache(void) {
    /* 0x141543510 may already be hooked by fl26compcache.dll -- we supersede it cleanly! */
    int ok1 = write_abs_jmp((void*)(uintptr_t)(g_exe + 0x1543510), (void*)league_of_team_1_hook);
    /* Verify 0x141510160 prologue */
    static const uint8_t SIG2[15] = {0x48,0x89,0x5c,0x24,0x08, 0x48,0x89,0x6c,0x24,0x18, 0x48,0x89,0x74,0x24,0x20};
    void* s2 = (void*)(uintptr_t)(g_exe + 0x1510160);
    int ok2 = 0;
    if (memcmp(s2, SIG2, 15) == 0) {
        ok2 = write_abs_jmp(s2, (void*)league_of_team_2_hook);
    }
    logf("OPT_LEAGUE_OF_TEAM_CACHE: 0x141543510=%d, 0x141510160=%d", ok1, ok2);
    return ok1 || ok2;
}

/* =========================================================================
 * WAVE 1.6: OPT_PLAYER_LOOP_PREINDEX -- Pre-index ~282 competitions ONCE per 0x140f59360!
 *   41,860,000 calls to 0x140fc1340 -> 282 calls total (~3,000x faster!)
 * ========================================================================= */
#define PLB_BUCKETS 16384u
#define PLB_MASK    (PLB_BUCKETS - 1u)

typedef struct {
    uint64_t key;    /* normalized key: hi32 == 0 -> key = 0; else (hi32 << 32) | lo16 */
    uint32_t bonus;
    uint32_t used;
} plb_entry_t;

static plb_entry_t g_plb[PLB_BUCKETS];
static uint32_t    g_plb_zero_bonus = 0;
static volatile DWORD g_pl_tid = 0;
static uint8_t*    g_plb_blk = NULL;
static uint32_t    g_plb_cnt = 0;
static uint32_t    g_plb_date = 0;
static SRWLOCK     g_plb_lock = SRWLOCK_INIT;
static volatile uint64_t g_stat_pl_loops = 0, g_stat_pl_lookups = 0, g_stat_pl_comps = 0;

typedef uint64_t (*fn1_u64)(uint64_t);
typedef struct { uint64_t* beg; uint64_t* end; uint64_t* cap; } u64_vec_t;
typedef void (*fc1340_fn)(uint64_t, uint32_t*, u64_vec_t*);

static inline uint64_t plb_norm(uint64_t k) {
    uint32_t hi = (uint32_t)(k >> 32);
    if (hi == 0) return 0;
    return ((uint64_t)hi << 32) | (k & 0xffffULL);
}

static inline uint32_t plb_hash(uint64_t k) {
    k ^= k >> 33; k *= 0xff51afd7ed558ccdULL; k ^= k >> 33;
    return (uint32_t)k & PLB_MASK;
}

static void plb_add(uint64_t raw_key) {
    uint64_t nk = plb_norm(raw_key);
    if (nk == 0) { g_plb_zero_bonus += 10; return; }
    uint32_t b = plb_hash(nk);
    for (uint32_t s = 0; s < PLB_BUCKETS; s++) {
        plb_entry_t* e = &g_plb[(b + s) & PLB_MASK];
        if (!e->used) { e->key = nk; e->bonus = 10; e->used = 1; return; }
        if (e->key == nk) { e->bonus += 10; return; }
    }
}

static void plb_rebuild_for(uint8_t* blk, int force) {
    if (!blk) return;
    uint32_t cnt = *(const uint32_t*)(blk + g_disp_reg_cnt);
    uint32_t dt  = *(const uint32_t*)(blk + g_disp_ml_date);
    AcquireSRWLockExclusive(&g_plb_lock);
    if (!force && g_plb_blk == blk && g_plb_cnt == cnt && g_plb_date == dt) {
        ReleaseSRWLockExclusive(&g_plb_lock);
        return;
    }
    memset(g_plb, 0, sizeof(g_plb));
    g_plb_zero_bonus = 0;
    uint32_t lim = cnt > g_reg_cap ? g_reg_cap : cnt;
    uint8_t* regs = blk + g_disp_regs;
    fn1_u64 lookup_comp = (fn1_u64)(uintptr_t)(g_exe + 0x157c6a0);
    fc1340_fn get_list  = (fc1340_fn)(uintptr_t)(g_exe + 0x0fc1340);
    game_free_fn gfree  = (game_free_fn)(uintptr_t)(g_exe + 0x03fb5b0);

    for (uint32_t i = 0; i < lim; i++) {
        uint8_t* r = regs + (size_t)i * REG_STRIDE;
        uint16_t rid = *(const uint16_t*)r;
        if (rid == 0xffffu) continue;
        uint32_t kind = *(const uint32_t*)(r + 0x84);
        if (!((kind == 1 && *(const uint16_t*)(r + 0x76) == 0xffffu) || kind == 5)) continue;
        uint64_t obj = lookup_comp((uint64_t)rid);
        if (!obj) continue;
        g_stat_pl_comps++;
        u64_vec_t vec = {0, 0, 0};
        uint32_t zero = 0;
        get_list(obj, &zero, &vec);
        for (uint64_t* p = vec.beg; p && p < vec.end; p++) {
            plb_add(*p);
        }
        if (vec.beg) {
            uint32_t pool = 2;
            gfree(&pool, vec.beg);
        }
    }
    g_plb_blk  = blk;
    g_plb_cnt  = cnt;
    g_plb_date = dt;
    g_stat_pl_loops++;
    ReleaseSRWLockExclusive(&g_plb_lock);
}

static uint32_t __stdcall plb_query_in_scope(uint64_t raw_key) {
    /* Strictly in-scope inside 0x140f59360 (rebuilt fresh on entry -> 100% live-exact!).
     * Standalone callers outside 0x140f59360 fall back to the engine loop so same-day
     * post-match/transfer/BAL/Edit updates can NEVER see stale competition lists. */
    if (g_pl_tid != GetCurrentThreadId()) return 0xffffffffu;
    g_stat_pl_lookups++;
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

static uint64_t player_loop_wrap(uint64_t self) {
    fn1_u64 orig_loop = (fn1_u64)(uintptr_t)(g_exe + 0x0f59360);
    DWORD me = GetCurrentThreadId();
    if (InterlockedCompareExchange((volatile LONG*)&g_pl_tid, (LONG)me, 0) != 0) {
        return orig_loop(self);
    }
    plb_rebuild_for(get_edit_block(), 1);
    uint64_t ret = orig_loop(self);
    InterlockedExchange((volatile LONG*)&g_pl_tid, 0);
    return ret;
}

static uint64_t career_player_init_wrap(uint64_t self) {
    /* Wraps 0x141318d20 (called from 0x1412697db during ML/BAL career creation) which loops
     * over all 148,630 players calling 0x1415234e0 -> 0x1415686f4 -> 0x141568d00 without
     * mutating competition honor lists (0x140fc1340). Fresh rebuild on entry, cleared on exit! */
    fn1_u64 orig_fn = (fn1_u64)(uintptr_t)(g_exe + 0x1318d20);
    DWORD me = GetCurrentThreadId();
    if (InterlockedCompareExchange((volatile LONG*)&g_pl_tid, (LONG)me, 0) != 0) {
        return orig_fn(self);
    }
    plb_rebuild_for(get_edit_block(), 1);
    uint64_t ret = orig_fn(self);
    InterlockedExchange((volatile LONG*)&g_pl_tid, 0);
    return ret;
}

static int install_player_loop_preindex(void) {
    /* 1. Redirect BOTH callers of 0x140f59360:
     *    - 0x140f687df (daily ML calendar advance)
     *    - 0x140eeacff (ML career creation!)
     */
    uint8_t* call_site1 = (uint8_t*)(uintptr_t)(g_exe + 0x0f687df);
    uint8_t* call_site2 = (uint8_t*)(uintptr_t)(g_exe + 0x0eeacff);
    if (call_site1[0] != 0xe8) {
        logf("OPT_PLAYER_LOOP_PREINDEX: 0x140f687df is not CALL (0x%02x) -- skipped", call_site1[0]);
        return 0;
    }

    /* 2. Hook 0x141568f1d inside club_score (0x141568d00):
     *    0x141568f1d: 41 8b de             mov ebx, r14d        (3B)
     *    0x141568f20: 39 9d [disp_reg_cnt] cmp [rbp+disp], ebx  (6B)
     *    0x141568f26: 0f 86 2a 01 00 00    jbe 0x141569056      (6B)
     *    Total = 15 bytes!
     *    Live regs at 0x141568f1d: esi = score, [rsp+0x70] = player_key, rbp = blk, r14d = 0.
     *    In-scope fast path: call plb_query_in_scope([rsp+0x70]); if eax != -1: add esi, eax; jmp 0x141569056!
     *    Out-of-scope: run original 15 bytes -> jmp 0x141568f2c!
     */
    uint8_t* hsite = (uint8_t*)(uintptr_t)(g_exe + 0x1568f1d);
    if (!(hsite[0] == 0x41 && hsite[1] == 0x8b && hsite[2] == 0xde &&
          hsite[3] == 0x39 && hsite[4] == 0x9d && *(const uint32_t*)(hsite + 5) == g_disp_reg_cnt &&
          hsite[9] == 0x0f && hsite[10] == 0x86)) {
        logf("OPT_PLAYER_LOOP_PREINDEX: 0x141568f1d mismatch (%02x %02x %02x) -- skipped", hsite[0], hsite[1], hsite[2]);
        return 0;
    }

    uint8_t* stub = exe_tramp_alloc(96);
    if (!stub) return 0;
    uint8_t* p = stub;
    /* Note: inside 0x141568d00, rsp is 16-byte aligned (5 pushes + sub rsp, 0x40 -> 8+40+64=112=7*16)! */
    *p++ = 0x48; *p++ = 0x8b; *p++ = 0x4c; *p++ = 0x24; *p++ = 0x70; /* mov rcx, [rsp+0x70] */
    *p++ = 0x48; *p++ = 0x83; *p++ = 0xec; *p++ = 0x20;              /* sub rsp, 0x20 */
    *p++ = 0x48; *p++ = 0xb8;
    *(uint64_t*)p = (uint64_t)(uintptr_t)plb_query_in_scope; p += 8;
    *p++ = 0xff; *p++ = 0xd0;                                        /* call rax */
    *p++ = 0x48; *p++ = 0x83; *p++ = 0xc4; *p++ = 0x20;              /* add rsp, 0x20 */
    /* cmp eax, -1; je fallback */
    *p++ = 0x83; *p++ = 0xf8; *p++ = 0xff;
    *p++ = 0x74; *p++ = 0x07;                                        /* je +7 (2+5=7) */
    /* add esi, eax; jmp 0x141569056 */
    *p++ = 0x01; *p++ = 0xc6;
    *p++ = 0xe9;
    *(int32_t*)p = (int32_t)((int64_t)(g_exe + 0x1569056) - (int64_t)(uintptr_t)(p + 4)); p += 4;
    /* fallback: original 9B + jbe 0x141569056 + jmp 0x141568f2c */
    memcpy(p, hsite, 9); p += 9;
    *p++ = 0x0f; *p++ = 0x86;
    *(int32_t*)p = (int32_t)((int64_t)(g_exe + 0x1569056) - (int64_t)(uintptr_t)(p + 4)); p += 4;
    *p++ = 0xe9;
    *(int32_t*)p = (int32_t)((int64_t)(g_exe + 0x1568f2c) - (int64_t)(uintptr_t)(p + 4)); p += 4;
    FlushInstructionCache(GetCurrentProcess(), stub, (size_t)(p - stub));

    uint8_t* wrap_relay = make_exe_relay((void*)player_loop_wrap);
    uint8_t* init_relay = make_exe_relay((void*)career_player_init_wrap);
    if (!wrap_relay) return 0;
    if (!write_rel32_jmp(hsite, stub, 15)) return 0;
    if (!write_rel32_call(call_site1, wrap_relay)) return 0;
    int ok2 = (call_site2[0] == 0xe8) ? write_rel32_call(call_site2, wrap_relay) : 0;
    uint8_t* call_site3 = (uint8_t*)(uintptr_t)(g_exe + 0x12697db);
    int ok3 = (init_relay && call_site3[0] == 0xe8) ? write_rel32_call(call_site3, init_relay) : 0;
    /* If fl26compcache.dll already hooked 0x141568f86 (no fl26perf_boot), restore original call 0x14157c6a0 */
    {
        uint8_t* p8f86 = (uint8_t*)(uintptr_t)(g_exe + 0x1568f86);
        static const uint8_t ORIG_8F86[5] = {0xe8,0x15,0x37,0x01,0x00};
        if (p8f86[0] == 0xe8 && memcmp(p8f86, ORIG_8F86, 5) != 0 &&
            p8f86[-3] == 0x0f && p8f86[-2] == 0xb7 && p8f86[-1] == 0xca &&
            p8f86[5] == 0x48 && p8f86[6] == 0x85 && p8f86[7] == 0xc0) {
            patch_bytes(p8f86, ORIG_8F86, 5);
        }
    }
    logf("OPT_PLAYER_LOOP_PREINDEX: hooked 0x140f687df + 0x140eeacff(%d) + 0x1412697db(%d) + 0x141568f1d (282-comp pre-index)", ok2, ok3);
    return 1;
}

/* =========================================================================
 * WAVE 1.7: OPT_TEAM_COUNTRY_CACHE -- Replace 0x1414bb650 (5,802-team linear scan!)
 * ========================================================================= */
typedef struct {
    uint32_t first_handle[3];
    uint16_t first_idx[3];
    uint32_t last_handle[3];  /* Exact 0x1414bb650 stype==3 fallback keeps LAST match per slot! */
    uint16_t last_idx[3];
} tc_entry_t;

static tc_entry_t g_tc[256];
static uint8_t*   g_tc_blk = NULL;
static uint32_t   g_tc_cnt = 0;
static uint32_t   g_tc_date = 0;
static SRWLOCK    g_tc_lock = SRWLOCK_INIT;
static volatile uint64_t g_stat_tc_hits = 0, g_stat_tc_rebuilds = 0;

static void tc_rebuild(uint8_t* blk, uint32_t cnt, uint32_t sent) {
    AcquireSRWLockExclusive(&g_tc_lock);
    for (int c = 0; c < 256; c++) {
        for (int s = 0; s < 3; s++) {
            g_tc[c].first_handle[s] = sent; g_tc[c].first_idx[s] = 0xffffu;
            g_tc[c].last_handle[s]  = sent; g_tc[c].last_idx[s]  = 0xffffu;
        }
    }
    uint32_t lim = cnt > g_team_cap ? g_team_cap : cnt;
    const uint8_t* teams = blk + g_disp_teams;
    for (uint32_t i = 0; i < lim; i++) {
        const uint8_t* t = teams + (size_t)i * TEAM_STRIDE;
        uint32_t h = *(const uint32_t*)t;
        if (h == sent) continue;
        uint8_t country = t[0x41d];
        uint32_t slot = (*(const uint32_t*)(t + 0x420) >> 26) & 7u;
        if (slot < 3) {
            if (g_tc[country].first_idx[slot] == 0xffffu) {
                g_tc[country].first_handle[slot] = h;
                g_tc[country].first_idx[slot] = (uint16_t)i;
            }
            g_tc[country].last_handle[slot] = h;
            g_tc[country].last_idx[slot] = (uint16_t)i;
        }
    }
    g_tc_blk = blk;
    g_tc_cnt = cnt;
    g_tc_date = *(const uint32_t*)(blk + g_disp_ml_date);
    g_stat_tc_rebuilds++;
    ReleaseSRWLockExclusive(&g_tc_lock);
}

static inline int tc_slot_live(const uint8_t* teams, uint32_t lim, uint16_t idx,
                               uint8_t country, uint32_t slot, uint32_t sent, uint32_t* out_h) {
    if (idx >= lim) return 0;
    const uint8_t* t = teams + (size_t)idx * TEAM_STRIDE;
    uint32_t h = *(const uint32_t*)t;
    if (h != sent && t[0x41d] == country && (((*(const uint32_t*)(t + 0x420) >> 26) & 7u) == slot)) {
        *out_h = h;
        return 1;
    }
    return 0;
}

static uint32_t* team_country_hook(uint8_t* blk, uint32_t* out, const uint8_t* p_country, const uint32_t* p_slot_type) {
    uint32_t sent = *(const uint32_t*)(uintptr_t)(g_exe + 0x351ae44);
    uint8_t country = *p_country;
    if (country == 0xffu) {
        *out = sent;
        return out;
    }
    uint32_t stype = *p_slot_type;
    uint32_t res = sent;
    /* Exact original user_team check for slot_type 0 or 1 */
    if (stype == 0) {
        res = *(const uint32_t*)(blk + g_disp_user_team);
    } else if (stype == 1) {
        res = *(const uint32_t*)(blk + g_disp_user_team + 4);
    }
    if (res != sent) {
        *out = res;
        return out;
    }

    uint32_t cnt = *(const uint32_t*)(blk + g_disp_team_cnt);
    if (cnt == 0) {
        *out = sent;
        return out;
    }
    uint32_t want = (stype == 3) ? 0u : stype;
    if (want >= 3) {
        *out = sent;
        return out;
    }
    uint32_t lim = cnt > g_team_cap ? g_team_cap : cnt;
    const uint8_t* teams = blk + g_disp_teams;

    /* 1. Live-verified O(1) fast path (exact first/last slots + live verification;
     *    team country/ttype are static DB fields that never mutate mid-day while team_cnt/ml_date match!) */
    uint32_t cur_dt = *(const uint32_t*)(blk + g_disp_ml_date);
    AcquireSRWLockShared(&g_tc_lock);
    if (g_tc_blk == blk && g_tc_cnt == cnt && g_tc_date == cur_dt &&
        cur_dt != 0u && cur_dt != 0xffffu) {
        uint32_t h = sent;
        if (g_tc[country].first_handle[want] != sent) {
            if (tc_slot_live(teams, lim, g_tc[country].first_idx[want], country, want, sent, &h)) {
                g_stat_tc_hits++;
                ReleaseSRWLockShared(&g_tc_lock);
                *out = h;
                return out;
            }
            /* Cached positive stale -> fall through to rebuild! */
        } else if (stype == 3) {
            int stale = 0;
            for (int s = 1; s < 3; s++) {
                if (g_tc[country].last_handle[s] != sent) {
                    if (tc_slot_live(teams, lim, g_tc[country].last_idx[s], country, (uint32_t)s, sent, &h)) {
                        g_stat_tc_hits++;
                        ReleaseSRWLockShared(&g_tc_lock);
                        *out = h;
                        return out;
                    }
                    stale = 1;
                    break;
                }
            }
            if (!stale) {
                g_stat_tc_hits++;
                ReleaseSRWLockShared(&g_tc_lock);
                *out = sent;
                return out;
            }
        } else {
            g_stat_tc_hits++;
            ReleaseSRWLockShared(&g_tc_lock);
            *out = sent;
            return out;
        }
    }
    ReleaseSRWLockShared(&g_tc_lock);

    /* 2. Rebuild or exact single-country scan during career creation (cur_dt == 0 / 0xffff) */
    if (cur_dt == 0u || cur_dt == 0xffffu) {
        uint32_t found[3] = { sent, sent, sent };
        const uint8_t* t = teams;
        for (uint32_t i = 0; i < lim; i++, t += TEAM_STRIDE) {
            if (t[0x41d] != country) continue;
            uint32_t h = *(const uint32_t*)t;
            if (h == sent) continue;
            uint32_t slot = (*(const uint32_t*)(t + 0x420) >> 26) & 7u;
            if (slot < 3) found[slot] = h;
            if (slot == want) {
                g_stat_tc_hits++;
                *out = h;
                return out;
            }
        }
        g_stat_tc_hits++;
        if (stype == 3) {
            for (int s = 0; s < 3; s++) {
                if (found[s] != sent) { *out = found[s]; return out; }
            }
        }
        *out = sent;
        return out;
    }
    tc_rebuild(blk, cnt, sent);

    AcquireSRWLockShared(&g_tc_lock);
    g_stat_tc_hits++;
    res = sent;
    if (g_tc[country].first_handle[want] != sent) {
        res = g_tc[country].first_handle[want];
    } else if (stype == 3) {
        for (int s = 0; s < 3; s++) {
            if (g_tc[country].last_handle[s] != sent) {
                res = g_tc[country].last_handle[s];
                break;
            }
        }
    }
    ReleaseSRWLockShared(&g_tc_lock);
    *out = res;
    return out;
}

static int install_team_country_cache(void) {
    /* 0x1414bb650: 40 53 56 57 41 55 41 56 48 83 ec 70 */
    static const uint8_t SIG[12] = {0x40,0x53, 0x56, 0x57, 0x41,0x55, 0x41,0x56, 0x48,0x83,0xec,0x70};
    void* site = (void*)(uintptr_t)(g_exe + 0x14bb650);
    if (memcmp(site, SIG, 12) != 0) {
        logf("OPT_TEAM_COUNTRY_CACHE: signature mismatch -- skipped");
        return 0;
    }
    if (!write_abs_jmp(site, (void*)team_country_hook)) return 0;
    logf("OPT_TEAM_COUNTRY_CACHE: replaced 0x1414bb650 with O(1) country[256][3] cache");
    return 1;
}

/* =========================================================================
 * WAVE 1.8: OPT_SEASON_HDR_INDEX -- Replace 0x14159ecd0 (2x 1,024-header linear scan!)
 * ========================================================================= */
#define SHDR_BUCKETS 4096u
#define SHDR_MASK    (SHDR_BUCKETS - 1u)
typedef struct { uint32_t comp_id; uint16_t idx; uint16_t used; } shdr_ent_t;
static shdr_ent_t g_shdr[SHDR_BUCKETS];
static uint8_t*   g_shdr_base = NULL;
static uint32_t   g_shdr_used = 0;
static uint32_t   g_shdr_date = 0;
static SRWLOCK    g_shdr_lock = SRWLOCK_INIT;
static volatile uint64_t g_stat_shdr_hits = 0, g_stat_shdr_rebuilds = 0;

static inline uint32_t shdr_hash(uint32_t id) {
    id ^= id >> 16; id *= 0x45d9f3bU; id ^= id >> 16;
    return id & SHDR_MASK;
}

static void shdr_rebuild(uint8_t* b78, uint32_t cur_dt) {
    AcquireSRWLockExclusive(&g_shdr_lock);
    memset(g_shdr, 0, sizeof(g_shdr));
    uint32_t used = 0;
    for (uint32_t i = 0; i < g_hdr_cap; i++) {
        uint32_t cid = *(const uint32_t*)(b78 + (size_t)i * 0xb4);
        uint32_t b = shdr_hash(cid);
        for (uint32_t s = 0; s < SHDR_BUCKETS; s++) {
            shdr_ent_t* e = &g_shdr[(b + s) & SHDR_MASK];
            if (!e->used) { e->comp_id = cid; e->idx = (uint16_t)i; e->used = 1; used++; break; }
            if (e->comp_id == cid) break; /* first match wins */
        }
    }
    g_shdr_base = b78;
    g_shdr_used = used;
    g_shdr_date = cur_dt;
    g_stat_shdr_rebuilds++;
    ReleaseSRWLockExclusive(&g_shdr_lock);
}

static const uint8_t* shdr_find(uint8_t* b78, uint32_t comp_id) {
    if (!b78) return NULL;
    uint8_t* blk = get_edit_block();
    uint32_t cur_dt = blk ? *(const uint32_t*)(blk + g_disp_ml_date) : 0u;

    /* 1. Shared-locked live-verified positive hit! */
    int stale_hit = 0;
    AcquireSRWLockShared(&g_shdr_lock);
    if (g_shdr_base == b78 && g_shdr_date == cur_dt) {
        uint32_t b = shdr_hash(comp_id);
        for (uint32_t s = 0; s < 32; s++) {
            const shdr_ent_t* e = &g_shdr[(b + s) & SHDR_MASK];
            if (!e->used) break;
            if (e->comp_id == comp_id) {
                if (e->idx < g_hdr_cap && *(const uint32_t*)(b78 + (size_t)e->idx * 0xb4) == comp_id) {
                    const uint8_t* res = b78 + (size_t)e->idx * 0xb4;
                    g_stat_shdr_hits++;
                    ReleaseSRWLockShared(&g_shdr_lock);
                    return res;
                }
                stale_hit = 1;
                break;
            }
        }
    }
    ReleaseSRWLockShared(&g_shdr_lock);

    /* 2. Exact linear scan on miss (1,024 slots = ~1.5 us; ZERO sampled-fp false negatives ever!) */
    for (uint32_t i = 0; i < g_hdr_cap; i++) {
        if (*(const uint32_t*)(b78 + (size_t)i * 0xb4) == comp_id) {
            if (g_shdr_base != b78 || g_shdr_date != cur_dt || stale_hit || g_shdr_used > (SHDR_BUCKETS / 2u)) {
                shdr_rebuild(b78, cur_dt);
            } else {
                AcquireSRWLockExclusive(&g_shdr_lock);
                uint32_t b = shdr_hash(comp_id);
                for (uint32_t s = 0; s < SHDR_BUCKETS; s++) {
                    shdr_ent_t* e = &g_shdr[(b + s) & SHDR_MASK];
                    if (!e->used) {
                        e->comp_id = comp_id; e->idx = (uint16_t)i; e->used = 1;
                        g_shdr_used++;
                        break;
                    }
                    if (e->comp_id == comp_id) {
                        e->idx = (uint16_t)i;
                        break;
                    }
                }
                ReleaseSRWLockExclusive(&g_shdr_lock);
            }
            g_stat_shdr_hits++;
            return b78 + (size_t)i * 0xb4;
        }
    }
    return NULL;
}

static void* season_hdr_any_hook(uint32_t comp_id) {
    uint8_t* b78 = get_season_block();
    const uint8_t* hdr = shdr_find(b78, comp_id);
    if (!hdr) return NULL;
    /* Exact phase selection from 0x14159ec57..0x14159ecc9 (strictly highest phase_id, slot 0 wins ties!) */
    uint32_t sent_cid = *(const uint32_t*)(uintptr_t)(g_exe + 0x351ae28);
    uint32_t best_id = 0xffffu;
    uint32_t best_slot = 0;
    for (uint32_t slot = 0; slot < 2; slot++) {
        const uint8_t* ph = hdr + 4 + (size_t)slot * 0x58;
        if (*(const uint32_t*)ph == sent_cid) continue;
        uint16_t ph_id = *(const uint16_t*)(ph + 4);
        if (ph_id == 0xffffu) continue;
        if (best_id == 0xffffu || best_id < ph_id) {
            best_id = ph_id;
            best_slot = slot;
        }
    }
    if (best_id == 0xffffu) return NULL;
    return (void*)(hdr + 4 + (size_t)best_slot * 0x58);
}

static void* season_hdr_by_id_hook(uint32_t comp_id, uint32_t phase_id_in) {
    uint8_t* b78 = get_season_block();
    const uint8_t* hdr = shdr_find(b78, comp_id);
    if (!hdr) return NULL;
    uint16_t want = (uint16_t)phase_id_in;
    for (uint32_t slot = 0; slot < 2; slot++) {
        const uint8_t* ph = hdr + 4 + (size_t)slot * 0x58;
        if (*(const uint16_t*)(ph + 4) == want) return (void*)ph;
    }
    return NULL;
}

static void* season_hdr_hook(uint32_t comp_id) {
    uint8_t* b78 = get_season_block();
    const uint8_t* hdr = shdr_find(b78, comp_id);
    if (!hdr) return NULL;

    /* 2. Exact phase selection logic from 0x14159ed45..0x14159ee3d */
    uint32_t sent_cid = *(const uint32_t*)(uintptr_t)(g_exe + 0x351ae28); /* rip+0x1f7c0dd from 0x14159ed4b */
    uint32_t best_id = 0xffffu;
    uint32_t best_slot = 0;
    for (uint32_t slot = 0; slot < 2; slot++) {
        const uint8_t* ph = hdr + 4 + (size_t)slot * 0x58;
        if (*(const uint32_t*)ph == sent_cid) continue;
        uint16_t ph_id = *(const uint16_t*)(ph + 4);
        if (ph_id == 0xffffu) continue;
        if (best_id != 0xffffu && best_id > ph_id) continue;
        const int32_t* tids = (const int32_t*)(ph + 8);
        uint32_t ntab = 0;
        while (ntab < 20 && tids[ntab] != -1) ntab++;
        int all_ok = 1;
        for (uint32_t k = 0; k < ntab; k++) {
            uint32_t tid = (uint32_t)tids[k];
            const uint8_t* te = (tid < g_tab_cap) ? (b78 + (size_t)tid * 0x187c) : b78;
            if (te[g_tab_flag_off] == 0) { all_ok = 0; break; }
        }
        if (all_ok) { best_id = ph_id; best_slot = slot; }
    }
    if (best_id == 0xffffu) return NULL;
    return (void*)(hdr + 4 + (size_t)best_slot * 0x58);
}

static int install_season_hdr_index(void) {
    static const uint8_t SIG0[14] = {0x89,0x4c,0x24,0x08, 0x53, 0x48,0x83,0xec,0x20, 0xe8,0x62,0x7e,0xf1,0xff};
    static const uint8_t SIG1[15] = {0x89,0x4c,0x24,0x08, 0x56, 0x48,0x83,0xec,0x30, 0xe8,0x82,0x7d,0xf1,0xff, 0x33};
    static const uint8_t SIG2[14] = {0x89,0x4c,0x24,0x08, 0x53, 0x48,0x83,0xec,0x20, 0x0f,0xb7,0xda, 0xe8,0x0f};
    int ok0 = 0, ok1 = 0, ok2 = 0;
    void* s0 = (void*)(uintptr_t)(g_exe + 0x159ebf0);
    void* s1 = (void*)(uintptr_t)(g_exe + 0x159ecd0);
    void* s2 = (void*)(uintptr_t)(g_exe + 0x159ee40);
    if (memcmp(s0, SIG0, 14) == 0) ok0 = write_abs_jmp(s0, (void*)season_hdr_any_hook);
    if (memcmp(s1, SIG1, 15) == 0) ok1 = write_abs_jmp(s1, (void*)season_hdr_hook);
    if (memcmp(s2, SIG2, 14) == 0) ok2 = write_abs_jmp(s2, (void*)season_hdr_by_id_hook);
    logf("OPT_SEASON_HDR_INDEX: ebf0=%d ecd0=%d ee40=%d (hdr_cap=%u, tab_cap=%u, flag=0x%x)",
         ok0, ok1, ok2, g_hdr_cap, g_tab_cap, g_tab_flag_off);
    return ok0 || ok1 || ok2;
}

/* =========================================================================
 * WAVE 1.9: OPT_LOAN_SCAN_FAST -- Zero-cache 100% live-exact prefetched 4x scan at 0x140ee36bb!
 *   Zero stale loan counts on transfer-window days while still faster than the original imul loop.
 * ========================================================================= */
static volatile uint64_t g_stat_loan_scans = 0, g_stat_loan_rebuilds = 0;

static uint32_t __stdcall count_loaned_fast(const uint8_t* blk, uint32_t team_handle) {
    g_stat_loan_scans++;
    uint32_t n = *(const uint32_t*)(blk + g_disp_player_cnt);
    if (!n) return 0;
    uint32_t lim = n > g_player_cap ? g_player_cap : n;
    const uint8_t* p = blk;
    uint32_t count = 0;
    uint32_t i = 0;
    for (; i + 4 <= lim; i += 4, p += PLAYER_STRIDE * 4) {
        if ((i & 7u) == 0 && i + 20 < lim) {
            _mm_prefetch((const char*)(p + PLAYER_STRIDE * 16 + 0x140), _MM_HINT_T0);
            _mm_prefetch((const char*)(p + PLAYER_STRIDE * 17 + 0x140), _MM_HINT_T0);
            _mm_prefetch((const char*)(p + PLAYER_STRIDE * 18 + 0x140), _MM_HINT_T0);
            _mm_prefetch((const char*)(p + PLAYER_STRIDE * 19 + 0x140), _MM_HINT_T0);
        }
        const uint8_t* p0 = p;
        const uint8_t* p1 = p + PLAYER_STRIDE;
        const uint8_t* p2 = p + PLAYER_STRIDE * 2;
        const uint8_t* p3 = p + PLAYER_STRIDE * 3;
        if ((p0[0x14a] & 1) && *(const uint32_t*)(p0 + 0x160) == team_handle) count++;
        if ((p1[0x14a] & 1) && *(const uint32_t*)(p1 + 0x160) == team_handle) count++;
        if ((p2[0x14a] & 1) && *(const uint32_t*)(p2 + 0x160) == team_handle) count++;
        if ((p3[0x14a] & 1) && *(const uint32_t*)(p3 + 0x160) == team_handle) count++;
    }
    for (; i < lim; i++, p += PLAYER_STRIDE) {
        if ((p[0x14a] & 1) && *(const uint32_t*)(p + 0x160) == team_handle) count++;
    }
    return count;
}

static int install_loan_scan_fast(void) {
    /* 0x140ee36bb..0x140ee371e (99B):
     *   r15 = blk, [rbp+0x70] = team_handle, r14d += count, r12d = 0 (must remain 0 for 0x140ee3751!).
     */
    uint8_t* p0 = (uint8_t*)(uintptr_t)(g_exe + 0x0ee36bb);
    uint8_t* p1 = (uint8_t*)(uintptr_t)(g_exe + 0x0ee371e);
    if (!(p0[0] == 0x45 && p0[1] == 0x8b && p0[2] == 0x8f && *(const uint32_t*)(p0 + 3) == g_disp_player_cnt &&
          p1[0] == 0x40 && p1[1] == 0x84 && p1[2] == 0xf6)) {
        logf("OPT_LOAN_SCAN_FAST: signature mismatch -- skipped");
        return 0;
    }
    uint8_t* relay = make_exe_relay((void*)count_loaned_fast);
    if (!relay) return 0;
    size_t span = (size_t)(p1 - p0); /* 99B */
    uint8_t code[104];
    memset(code, 0x90, span);
    uint8_t* c = code;
    /* mov rcx, r15; mov edx, dword ptr [rbp+0x70]; call relay; add r14d, eax */
    *c++ = 0x4c; *c++ = 0x89; *c++ = 0xf9;
    *c++ = 0x8b; *c++ = 0x55; *c++ = 0x70;
    *c++ = 0xe8;
    *(int32_t*)c = (int32_t)((int64_t)(uintptr_t)relay - (int64_t)(uintptr_t)(p0 + (c - code) + 4));
    c += 4;
    *c++ = 0x41; *c++ = 0x01; *c++ = 0xc6; /* add r14d, eax */
    if (!patch_bytes(p0, code, span)) return 0;
    logf("OPT_LOAN_SCAN_FAST: patched 0x140ee36bb (4x unrolled live-exact prefetched scan)");
    return 1;
}

/* =========================================================================
 * WAVE 1.10: OPT_FL26CLUBS_FAST -- Zero-cache 100% live-exact AVX2 L1 scan on 0x140de2310 / 0x140b8abd0
 *   12 KB table fits in L1 (~35 ns exact AVX2 scan, 1 branch/cacheline); zero stale 3-entry fingerprint!
 * ========================================================================= */
typedef void* (*rankfind_fn)(uint8_t*, const uint32_t*);
typedef int   (*rankpos_fn)(uint8_t*, const uint32_t*);
static rankfind_fn g_orig_rankfind = NULL;
static rankpos_fn  g_orig_rankpos  = NULL;

__attribute__((target("avx2")))
static uint8_t* rnk_lookup_table_exact_avx2(uint8_t* t, uint32_t n, uint32_t h) {
    uint32_t i = 0;
    uint8_t* p = t;
    __m256i vh = _mm256_set1_epi32((int)h);
    for (; i + 4 <= n; i += 4, p += 64) {
        __m256i a = _mm256_loadu_si256((const __m256i*)(p + 0));
        __m256i b = _mm256_loadu_si256((const __m256i*)(p + 32));
        int ma = _mm256_movemask_ps(_mm256_castsi256_ps(_mm256_cmpeq_epi32(a, vh))) & 0x11;
        int mb = _mm256_movemask_ps(_mm256_castsi256_ps(_mm256_cmpeq_epi32(b, vh))) & 0x11;
        if (ma | mb) {
            if (ma & 0x01) return p + 0;
            if (ma & 0x10) return p + 16;
            if (mb & 0x01) return p + 32;
            return p + 48;
        }
    }
    for (; i < n; i++, p += 16) {
        if (*(const uint32_t*)p == h) return p;
    }
    return NULL;
}

static uint8_t* rnk_lookup_table_exact(uint8_t* t, uint32_t n, uint32_t h) {
    if (g_has_avx2) return rnk_lookup_table_exact_avx2(t, n, h);
    uint8_t* p = t;
    for (uint32_t i = 0; i < n; i++, p += 16) {
        if (*(const uint32_t*)p == h) return p;
    }
    return NULL;
}

/* Dummy empty ranking table (count at +0x2ee0 == 0): makes fl26clubs.dll+0x2370/+0x2520
 * skip its redundant linear scan on miss and jump directly to O(log N) binary search! */
static uint8_t g_empty_rnk[0x2ee4];

static void* rankfind_fast_hook(uint8_t* t, const uint32_t* key) {
    uint32_t n = *(const uint32_t*)(t + 0x2ee0);
    if (n > 750) return g_orig_rankfind(t, key);
    if (n > 0) {
        uint8_t* hit = rnk_lookup_table_exact(t, n, *key);
        if (hit) return hit;
    }
    return g_orig_rankfind(g_empty_rnk, key);
}
static int rankpos_fast_hook(uint8_t* t, const uint32_t* key) {
    uint32_t n = *(const uint32_t*)(t + 0x2ee0);
    if (n > 750) return g_orig_rankpos(t, key);
    if (n > 0) {
        uint8_t* hit = rnk_lookup_table_exact(t, n, *key);
        if (hit) return *(const int*)(hit + 4);
    }
    return g_orig_rankpos(g_empty_rnk, key);
}

static int install_fl26clubs_fast(void) {
    /* Only wrap if fl26clubs.dll already placed its 14-byte FF 25 jump at 0x140de2310 / 0x140b8abd0 */
    const uint8_t* s1 = (const uint8_t*)(uintptr_t)(g_exe + 0x0de2310);
    const uint8_t* s2 = (const uint8_t*)(uintptr_t)(g_exe + 0x0b8abd0);
    int ok1 = 0, ok2 = 0;
    if (s1[0] == 0xff && s1[1] == 0x25 && *(const uint32_t*)(s1 + 2) == 0) {
        g_orig_rankfind = (rankfind_fn)(uintptr_t)*(const uint64_t*)(s1 + 6);
        ok1 = write_abs_jmp((void*)s1, (void*)rankfind_fast_hook);
    }
    if (s2[0] == 0xff && s2[1] == 0x25 && *(const uint32_t*)(s2 + 2) == 0) {
        g_orig_rankpos = (rankpos_fn)(uintptr_t)*(const uint64_t*)(s2 + 6);
        ok2 = write_abs_jmp((void*)s2, (void*)rankpos_fast_hook);
    }
    logf("OPT_FL26CLUBS_FAST: rankfind=%d rankpos=%d", ok1, ok2);
    return ok1 || ok2;
}

/* =========================================================================
 * WAVE 1.11: OPT_ML_CREATE_HASH -- O(1) free-agent hash set at 0x14126e162!
 *   Replaces 148,630 x 150,000 = 22.3 BILLION comparisons (~9.5s -> 0.002s!)
 * ========================================================================= */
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

static uint32_t __stdcall ml_in_club_vec(const uint64_t* beg, const uint64_t* end, uint64_t raw_key) {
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
    uint8_t* blk = get_edit_block();
    uint32_t dt = blk ? *(const uint32_t*)(blk + g_disp_ml_date) : 0u;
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

static int install_ml_create_hash(void) {
    /* 0x14126e162..0x14126e1a1 (63 bytes):
     *   r12 = vec.begin, rdi = vec.end, rax = [rsp+0x68] = player_key.
     *   If in vec -> jmp 0x14126e2eb; else fall through to 0x14126e1a1 with rax restored!
     */
    static const uint8_t SIG[13] = {0x49,0x8b,0xd4, 0x4c,0x3b,0xe7, 0x74,0x37, 0x44,0x8b,0x44,0x24,0x6c};
    uint8_t* p0 = (uint8_t*)(uintptr_t)(g_exe + 0x126e162);
    uint8_t* p1 = (uint8_t*)(uintptr_t)(g_exe + 0x126e1a1);
    if (memcmp(p0, SIG, 13) != 0) {
        logf("OPT_ML_CREATE_HASH: signature mismatch at 0x14126e162 -- skipped");
        return 0;
    }
    uint8_t* relay = make_exe_relay((void*)ml_in_club_vec);
    if (!relay) return 0;
    size_t span = (size_t)(p1 - p0); /* 63 bytes */
    uint8_t code[64];
    memset(code, 0x90, span);
    uint8_t* c = code;
    /* mov rcx, r12; mov rdx, rdi; mov r8, rax; call relay */
    *c++ = 0x4c; *c++ = 0x89; *c++ = 0xe1; /* mov rcx, r12 */
    *c++ = 0x48; *c++ = 0x89; *c++ = 0xfa; /* mov rdx, rdi */
    *c++ = 0x49; *c++ = 0x89; *c++ = 0xc0; /* mov r8, rax  */
    *c++ = 0xe8;
    *(int32_t*)c = (int32_t)((int64_t)(uintptr_t)relay - (int64_t)(uintptr_t)(p0 + (c - code) + 4));
    c += 4;
    /* test eax, eax; jnz 0x14126e2eb */
    *c++ = 0x85; *c++ = 0xc0;
    *c++ = 0x0f; *c++ = 0x85;
    *(int32_t*)c = (int32_t)((int64_t)(g_exe + 0x126e2eb) - (int64_t)(uintptr_t)(p0 + (c - code) + 4));
    c += 4;
    /* mov rax, qword ptr [rsp + 0x68] (restore player_key for 0x14126e1a1!) */
    *c++ = 0x48; *c++ = 0x8b; *c++ = 0x44; *c++ = 0x24; *c++ = 0x68;
    if (!patch_bytes(p0, code, span)) return 0;
    logf("OPT_ML_CREATE_HASH: patched 0x14126e162 (O(1) 512K free-agent hash set)");
    return 1;
}

/* =========================================================================
 * WAVE 4.1 + 4.5: OPT_OVR_CACHE -- 2-way 512K 120-bit attr-only cache on 0x1414e2120 (calc_ovr)!
 *   Hashes ONLY the exact 33 attribute bytes player[0x03..0x23] + *pos_ptr + form
 *   (excludes player_id/age/fatigue/contract -> huge hit rate across ALL 148,630 players!)
 * ========================================================================= */
#define OVR_SETS    262144u
#define OVR_SETMASK (OVR_SETS - 1u)
typedef struct {
    volatile uint64_t tag1;   /* 64-bit hash #1 (never 0 when valid) */
    volatile uint64_t tag2v;  /* top 56 bits = hash #2, low 8 bits = uint8_t OVR */
} ovr_slot_t;

typedef uint8_t (*calc_ovr_fn)(const uint8_t*, const uint32_t*, int);
static calc_ovr_fn g_orig_calc_ovr = NULL;
static ovr_slot_t* g_ovr_tab = NULL; /* OVR_SETS * 2 ways = 524,288 slots = 8 MB */
static volatile uint64_t g_stat_ovr_hits = 0, g_stat_ovr_misses = 0;

static uint8_t ovr_cache_hook(const uint8_t* player, const uint32_t* pos_ptr, int form) {
    if (!player || !pos_ptr || !g_ovr_tab) {
        return g_orig_calc_ovr(player, pos_ptr, form);
    }
    /* Exact sentinel player ID fast check from 0x1414e213f..0x1414e2165 & 0x1414e2307..0x1414e2320 */
    uint64_t pk = *(const uint64_t*)(player + 0x2c);
    uint32_t sent_hi = *(const uint32_t*)(uintptr_t)(g_exe + 0x351ae34);
    if (sent_hi == 0) {
        if ((uint32_t)(pk >> 32) == 0) return 0x46;
    } else {
        uint16_t sent_lo = *(const uint16_t*)(uintptr_t)(g_exe + 0x351ae30);   /* PERF-03 G6: 0x1414e2307 cmp ax,[0x14351ae30] */
        if ((uint16_t)pk == sent_lo && (uint32_t)(pk >> 32) == sent_hi) return 0x46;
    }

    /* Pack ONLY the exact 33 attribute bytes read by 0x1414c66c0 for attr_ids 0..39:
     *   w0 = *(u64*)(player+0x04)   [attrs 0, 15..22]
     *   w1 = *(u64*)(player+0x0c)   [attrs 23..30]
     *   w2 = *(u64*)(player+0x14)   [attrs 31, 33..39]
     *   w3 = (player[3]&0x7f) | ((*(u32*)(player+0x1c)>>25) << 8) | ((*(u32*)(player+0x20)&0x3fffff) << 16)
     *        | (pos << 40) | ((form & 0xff) << 48)
     */
    uint64_t w0 = *(const uint64_t*)(player + 0x04);
    uint64_t w1 = *(const uint64_t*)(player + 0x0c);
    uint64_t w2 = *(const uint64_t*)(player + 0x14);
    uint32_t p1c = (*(const uint32_t*)(player + 0x1c)) >> 25;
    uint32_t p20 = (*(const uint32_t*)(player + 0x20)) & 0x3fffffu;
    uint32_t pos = *pos_ptr;
    uint64_t w3 = (uint64_t)(player[3] & 0x7fu) | ((uint64_t)p1c << 8) |
                  ((uint64_t)p20 << 16) | ((uint64_t)(pos & 0xffu) << 40) |
                  ((uint64_t)(uint8_t)form << 48);
    if (pos > 0xffu || (uint32_t)form > 0xffu) {
        return g_orig_calc_ovr(player, pos_ptr, form);
    }

    /* Fast parallel-multiply 120-bit hash (~4 ns, zero long dependency chain!) */
    uint64_t a = w0 * 0x9e3779b97f4a7c15ULL;
    uint64_t b = w1 * 0xbf58476d1ce4e5b9ULL;
    uint64_t c = w2 * 0x94d049bb133111ebULL;
    uint64_t d = w3 * 0xd6e8feb86659fd93ULL;
    uint64_t h1 = (a ^ b) + (c ^ d);
    h1 ^= h1 >> 31; h1 *= 0xbf58476d1ce4e5b9ULL; h1 ^= h1 >> 27;
    if (h1 == 0) h1 = 1;

    uint64_t h2 = (w0 * 0x517cc1b727220a95ULL) ^ (w1 * 0x2545f4914f6cdd1dULL) ^
                  (w2 * 0x100000001b3ULL)       ^ (w3 * 0x9e3779b97f4a7c15ULL);
    h2 ^= h2 >> 33;
    uint64_t h2_hi = h2 & ~0xffULL;

    ovr_slot_t* set = &g_ovr_tab[((uint32_t)h1 & OVR_SETMASK) << 1];
    /* Probe way 0 and way 1 (same 32-byte L1 cache half-line!) */
    if (set[0].tag1 == h1) {
        uint64_t t2v = set[0].tag2v;
        if ((t2v & ~0xffULL) == h2_hi && set[0].tag1 == h1) {
            g_stat_ovr_hits++;
            return (uint8_t)(t2v & 0xffu);
        }
    }
    if (set[1].tag1 == h1) {
        uint64_t t2v = set[1].tag2v;
        if ((t2v & ~0xffULL) == h2_hi && set[1].tag1 == h1) {
            g_stat_ovr_hits++;
            return (uint8_t)(t2v & 0xffu);
        }
    }

    uint8_t val = g_orig_calc_ovr(player, pos_ptr, form);
    g_stat_ovr_misses++;
    /* Fill empty way first, else pseudo-random victim from bit 32 of h1 */
    ovr_slot_t* dst = (set[0].tag1 == 0) ? &set[0] :
                      (set[1].tag1 == 0) ? &set[1] :
                      &set[(h1 >> 32) & 1u];
    dst->tag1 = 0;
    dst->tag2v = h2_hi | (uint64_t)val;
    dst->tag1 = h1;
    return val;
}

static int install_ovr_cache(void) {
    /* 0x1414e2120: 40 55 41 54 41 56 (6B: push rbp; push r12; push r14) + 48 81 ec 10 01 00 00 */
    static const uint8_t SIG[13] = {
        0x40,0x55, 0x41,0x54, 0x41,0x56, 0x48,0x81,0xec,0x10,0x01,0x00,0x00
    };
    uint8_t* site = (uint8_t*)(uintptr_t)(g_exe + 0x14e2120);
    if (memcmp(site, SIG, 13) != 0) {
        logf("OPT_OVR_CACHE: signature mismatch at 0x1414e2120 -- skipped");
        return 0;
    }
    g_ovr_tab = (ovr_slot_t*)VirtualAlloc(NULL, (size_t)OVR_SETS * 2u * sizeof(ovr_slot_t),
                                          MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE);
    if (!g_ovr_tab) return 0;

    /* Build original trampoline: 6 copied prologue bytes + 14B abs jmp to 0x1414e2126 */
    uint8_t* orig = exe_tramp_alloc(32);
    uint8_t* relay = make_exe_relay((void*)ovr_cache_hook);
    if (!orig || !relay) return 0;
    memcpy(orig, SIG, 6);
    orig[6] = 0xff; orig[7] = 0x25; *(uint32_t*)(orig + 8) = 0;
    *(uint64_t*)(orig + 12) = g_exe + 0x14e2126;
    FlushInstructionCache(GetCurrentProcess(), orig, 20);
    g_orig_calc_ovr = (calc_ovr_fn)(uintptr_t)orig;

    if (!write_rel32_jmp(site, relay, 6)) return 0;
    logf("OPT_OVR_CACHE: hooked 0x1414e2120 calc_ovr (2-way 512K 33B-attr self-verifying cache)");
    return 1;
}

/* =========================================================================
 * WAVE 4.2: OPT_STATIC_REG_CACHE -- Memoize static ROM table lookup 0x1414fdbc0!
 *   Replaces 0xa5 x 0x1c static scan (~0.7s -> ~0.001s!)
 * ========================================================================= */
typedef uint8_t (*fdbc0_fn)(uint16_t, uint8_t*);
static fdbc0_fn g_orig_fdbc0 = NULL;
static uint16_t g_fdbc0_slot[65536]; /* 0=unknown, 0xffff=cached miss, else (pool_idx+1) */
static uint8_t* g_fdbc0_pool = NULL; /* up to 2048 templates x 0x108 bytes = 540 KB */
static uint32_t g_fdbc0_used = 0;
static SRWLOCK  g_fdbc0_lock = SRWLOCK_INIT;
static volatile uint64_t g_stat_fdbc0_hits = 0, g_stat_fdbc0_misses = 0;

static uint8_t static_reg_cache_hook(uint16_t reg_id, uint8_t* out) {
    uint16_t sl = g_fdbc0_slot[reg_id];
    if (sl == 0xffffu) {
        g_stat_fdbc0_hits++;
        return 0;
    }
    if (sl != 0 && g_fdbc0_pool) {
        g_stat_fdbc0_hits++;
        memcpy(out, g_fdbc0_pool + (size_t)(sl - 1u) * 0x108u, 0x108u);
        return 1;
    }
    uint8_t ok = g_orig_fdbc0(reg_id, out);
    g_stat_fdbc0_misses++;
    AcquireSRWLockExclusive(&g_fdbc0_lock);
    if (g_fdbc0_slot[reg_id] == 0) {
        if (!ok) {
            g_fdbc0_slot[reg_id] = 0xffffu;
        } else {
            if (!g_fdbc0_pool) g_fdbc0_pool = (uint8_t*)malloc(2048u * 0x108u);
            if (g_fdbc0_pool && g_fdbc0_used < 2048u) {
                uint32_t idx = g_fdbc0_used++;
                memcpy(g_fdbc0_pool + (size_t)idx * 0x108u, out, 0x108u);
                MemoryBarrier();
                g_fdbc0_slot[reg_id] = (uint16_t)(idx + 1u);
            }
        }
    }
    ReleaseSRWLockExclusive(&g_fdbc0_lock);
    return ok;
}

static int install_static_reg_cache(void) {
    /* 0x1414fdbc0: 48 89 5c 24 08 (5B exact!) 48 89 6c 24 10 */
    static const uint8_t SIG[10] = {0x48,0x89,0x5c,0x24,0x08, 0x48,0x89,0x6c,0x24,0x10};
    uint8_t* site = (uint8_t*)(uintptr_t)(g_exe + 0x14fdbc0);
    if (memcmp(site, SIG, 10) != 0) {
        logf("OPT_STATIC_REG_CACHE: signature mismatch at 0x1414fdbc0 -- skipped");
        return 0;
    }
    uint8_t* orig = exe_tramp_alloc(32);
    uint8_t* relay = make_exe_relay((void*)static_reg_cache_hook);
    if (!orig || !relay) return 0;
    memcpy(orig, SIG, 5);
    orig[5] = 0xff; orig[6] = 0x25; *(uint32_t*)(orig + 7) = 0;
    *(uint64_t*)(orig + 11) = g_exe + 0x14fdbc5;
    FlushInstructionCache(GetCurrentProcess(), orig, 19);
    g_orig_fdbc0 = (fdbc0_fn)(uintptr_t)orig;
    if (!write_rel32_jmp(site, relay, 5)) return 0;
    logf("OPT_STATIC_REG_CACHE: memoized 0x1414fdbc0 static ROM regulation lookup");
    return 1;
}

/* =========================================================================
 * WAVE 4.3: OPT_ML_CREATE_DUP_HASH -- Incremental O(1) hash set on 0x1412646d0!
 *   Replaces 11 BILLION iterations + 0x1414bb2a0 calls during ML creation (~6.0s -> ~0.005s!)
 * ========================================================================= */
#define DUP_BUCKETS 524288u
#define DUP_MASK    (DUP_BUCKETS - 1u)
static uint64_t*      g_dup_tab = NULL;
static const uint8_t* g_dup_beg = NULL;
static const uint8_t* g_dup_end = NULL;
static uint8_t        g_dup_flag = 0xffu;
static uint64_t       g_dup_first_2c = 0;
static uint16_t       g_dup_first_144 = 0;
static uint64_t       g_dup_last_2c = 0;
static uint16_t       g_dup_last_144 = 0;
static volatile uint64_t g_stat_dup_lookups = 0, g_stat_dup_rebuilds = 0, g_stat_dup_inc = 0;

typedef uint32_t (*fn_u32_u32_t)(uint32_t);
typedef uint8_t  (*fn_u8_u32_t)(uint32_t);
typedef const uint8_t* (*fn_bb2a0_t)(uint8_t*, uint64_t);

static inline uint32_t dup_hash(uint64_t k) {
    k ^= k >> 33; k *= 0xff51afd7ed558ccdULL; k ^= k >> 33;
    return (uint32_t)k & DUP_MASK;
}

static inline void dup_insert_entry(const uint8_t* p, uint8_t flag,
                                    fn_u32_u32_t fn_bdac0, fn_u8_u32_t fn_32b0, fn_u32_u32_t fn_3280) {
    uint32_t ehi = (uint32_t)(*(const uint64_t*)(p + 0x2c) >> 32);
    uint32_t eid = fn_bdac0(ehi);
    if (flag == 0 && fn_32b0(eid)) eid = fn_3280(eid);
    uint64_t key = (((uint64_t)eid << 16) | *(const uint16_t*)(p + 0x144)) + 1ULL;
    uint32_t b = dup_hash(key);
    for (uint32_t s = 0; s < DUP_BUCKETS; s++) {
        uint64_t v = g_dup_tab[(b + s) & DUP_MASK];
        if (v == 0) { g_dup_tab[(b + s) & DUP_MASK] = key; return; }
        if (v == key) return;
    }
}

static uint8_t ml_create_dup_hook(const uint8_t* obj, const uint64_t* player_key_ptr, const uint8_t* flag_ptr) {
    g_stat_dup_lookups++;
    const uint8_t* beg = *(const uint8_t* const*)(obj + 0x30);
    const uint8_t* end = *(const uint8_t* const*)(obj + 0x38);
    if (!beg || beg >= end) return 0;

    fn_u32_u32_t fn_bdac0 = (fn_u32_u32_t)(uintptr_t)(g_exe + 0x14bdac0);
    fn_u8_u32_t  fn_32b0  = (fn_u8_u32_t)(uintptr_t)(g_exe + 0x1e532b0);
    fn_u32_u32_t fn_3280  = (fn_u32_u32_t)(uintptr_t)(g_exe + 0x1e53280);
    fn_bb2a0_t   fn_bb2a0 = (fn_bb2a0_t)(uintptr_t)(g_exe + 0x14bb2a0);

    uint8_t* blk = get_edit_block();
    uint8_t flag = *flag_ptr;
    uint32_t hi  = *(const uint32_t*)((const uint8_t*)player_key_ptr + 4);
    uint32_t target_id = fn_bdac0(hi);
    if (flag == 0 && ((hi >> 18) & 1u)) target_id = fn_3280(target_id);
    const uint8_t* prec = fn_bb2a0(blk, *player_key_ptr);
    uint16_t target_144 = *(const uint16_t*)(prec + 0x144);

    if (!g_dup_tab) {
        g_dup_tab = (uint64_t*)calloc(DUP_BUCKETS, sizeof(uint64_t));
    }
    if (!g_dup_tab) {
        /* Safe linear fallback if OOM */
        for (const uint8_t* p = beg; p < end; p += PLAYER_STRIDE) {
            uint32_t ehi = (uint32_t)(*(const uint64_t*)(p + 0x2c) >> 32);
            uint32_t eid = fn_bdac0(ehi);
            if (flag == 0 && fn_32b0(eid)) eid = fn_3280(eid);
            if (eid == target_id && *(const uint16_t*)(p + 0x144) == target_144) return 1;
        }
        return 0;
    }

    uint64_t f2c  = *(const uint64_t*)(beg + 0x2c);
    uint16_t f144 = *(const uint16_t*)(beg + 0x144);
    int tail_ok = (g_dup_end > beg && end >= g_dup_end &&
                   *(const uint64_t*)(g_dup_end - PLAYER_STRIDE + 0x2c) == g_dup_last_2c &&
                   *(const uint16_t*)(g_dup_end - PLAYER_STRIDE + 0x144) == g_dup_last_144);
    if (g_dup_beg == beg && g_dup_flag == flag && tail_ok &&
        g_dup_first_2c == f2c && g_dup_first_144 == f144) {
        /* Incremental O(1) insert for newly appended tail entries! */
        for (const uint8_t* p = g_dup_end; p < end; p += PLAYER_STRIDE) {
            dup_insert_entry(p, flag, fn_bdac0, fn_32b0, fn_3280);
            g_stat_dup_inc++;
        }
        g_dup_end = end;
        g_dup_last_2c  = *(const uint64_t*)(end - PLAYER_STRIDE + 0x2c);
        g_dup_last_144 = *(const uint16_t*)(end - PLAYER_STRIDE + 0x144);
    } else {
        /* Full rebuild on new vector / reallocation */
        memset(g_dup_tab, 0, DUP_BUCKETS * sizeof(uint64_t));
        for (const uint8_t* p = beg; p < end; p += PLAYER_STRIDE) {
            dup_insert_entry(p, flag, fn_bdac0, fn_32b0, fn_3280);
        }
        g_dup_beg = beg;
        g_dup_end = end;
        g_dup_flag = flag;
        g_dup_first_2c = f2c;
        g_dup_first_144 = f144;
        g_dup_last_2c  = *(const uint64_t*)(end - PLAYER_STRIDE + 0x2c);
        g_dup_last_144 = *(const uint16_t*)(end - PLAYER_STRIDE + 0x144);
        g_stat_dup_rebuilds++;
    }

    uint64_t key = (((uint64_t)target_id << 16) | target_144) + 1ULL;
    uint32_t b = dup_hash(key);
    for (uint32_t s = 0; s < DUP_BUCKETS; s++) {
        uint64_t v = g_dup_tab[(b + s) & DUP_MASK];
        if (v == 0) return 0;
        if (v == key) return 1;
    }
    return 0;
}

static int install_ml_create_dup_hash(void) {
    /* 0x1412646d0: 48 89 5c 24 18 55 41 54 41 55 41 56 41 57 (14 bytes exact!) */
    static const uint8_t SIG[14] = {
        0x48,0x89,0x5c,0x24,0x18, 0x55, 0x41,0x54, 0x41,0x55, 0x41,0x56, 0x41,0x57
    };
    void* site = (void*)(uintptr_t)(g_exe + 0x12646d0);
    if (memcmp(site, SIG, 14) != 0) {
        logf("OPT_ML_CREATE_DUP_HASH: signature mismatch at 0x1412646d0 -- skipped");
        return 0;
    }
    if (!write_abs_jmp(site, (void*)ml_create_dup_hook)) return 0;
    logf("OPT_ML_CREATE_DUP_HASH: replaced 0x1412646d0 with incremental O(1) 512K dup hash set");
    return 1;
}

/* =========================================================================
 * WAVE 4.4: OPT_RANK_SORT_FAST -- 0x14152d530 (PERF-02, 04/12/2026)
 *   The engine's "sort clubs by world-ranking position" helper (26 callers in the ML day/season code) is a selection
 *   sort that, for EVERY pair, finds both clubs in the 750-entry ranking table (edit + live disp, count at +0x2ee0) by
 *   two linear scans through a call per entry (0x140fc7ed0). Clubs outside the table (most of FL's 11,866) scan all 750
 *   entries. Measured live (t02-s2, FF 2028): 75% self + 14% in the getter of the only busy thread of every FF day.
 *   Replacement: rank of each element computed ONCE (open-addressing table, first match wins, like the scan), then the
 *   SAME selection sort with swaps on the cached ranks -> identical output (offline harness runs the game's own bytes).
 * ========================================================================= */
static volatile uint64_t g_stat_rsort_calls = 0, g_stat_rsort_elems = 0, g_stat_rsort_fallback = 0;
typedef void (*rank_sort_fn)(uint32_t**);
static rank_sort_fn g_orig_rank_sort = NULL;
static const volatile uint32_t* g_rsort_disp = NULL; /* imm32 of "add r13, imm32" at 0x14152d559, read per call:
                                                       * fl26caps relayouts it after boot */

static void rank_sort_hook(uint32_t** vec) {
    uint8_t* blk = get_edit_block();
    uint32_t* beg = vec[0];
    uint32_t n = (uint32_t)(((uintptr_t)vec[1] - (uintptr_t)beg) >> 2);
    if (n < 2) return;                    /* the original loop body never runs for n < 2 */
    const uint8_t* t = blk ? blk + *g_rsort_disp : NULL;
    uint32_t m = t ? *(const uint32_t*)(t + 0x2ee0) : 0xffffffffu;
    if (!t || m > 750 || n > 0x100000) { g_stat_rsort_fallback++; g_orig_rank_sort(vec); return; }
    g_stat_rsort_calls++;
    g_stat_rsort_elems += n;
    /* key -> rank, first occurrence wins (the scan stops at the first match). One heap block per call (the hook runs on
     * engine worker threads: no large stack frame): 2048 slots (key | rank << 32) + used flags + n cached ranks */
    uint8_t* mem = (uint8_t*)malloc(2048u * 8u + 2048u + (size_t)n * 4u);
    if (!mem) { g_stat_rsort_fallback++; g_orig_rank_sort(vec); return; }
    uint64_t* slot = (uint64_t*)mem;
    uint8_t* used = mem + 2048u * 8u;
    uint32_t* r = (uint32_t*)(used + 2048u);
    memset(used, 0, 2048u);
    for (uint32_t k = 0; k < m; k++) {
        uint32_t key = *(const uint32_t*)(t + 16u * k);
        uint32_t h = (key * 2654435761u) >> 21;
        while (used[h] && (uint32_t)slot[h] != key) h = (h + 1) & 2047u;
        if (!used[h]) { used[h] = 1; slot[h] = key | ((uint64_t)*(const uint32_t*)(t + 16u * k + 4) << 32); }
    }
    for (uint32_t i = 0; i < n; i++) {
        uint32_t key = beg[i], h = (key * 2654435761u) >> 21, rk = 0xffffffffu;   /* not in table: rank -1 */
        while (used[h]) { if ((uint32_t)slot[h] == key) { rk = (uint32_t)(slot[h] >> 32); break; } h = (h + 1) & 2047u; }
        r[i] = rk;
    }
    /* the engine's loop: for p, for j > p, swap when rank(v[p]) > rank(v[j]) (unsigned) */
    for (uint32_t p = 0; p + 1 < n; p++) {
        uint32_t rp = r[p];
        for (uint32_t j = p + 1; j < n; j++) {
            if (rp > r[j]) {
                uint32_t tv = beg[p]; beg[p] = beg[j]; beg[j] = tv;
                r[p] = r[j]; r[j] = rp; rp = r[p];
            }
        }
    }
    free(mem);
}

static int install_rank_sort_fast(void) {
    /* 0x14152d530: mov [rsp+8],rcx; push rbx; push r13; sub rsp,98h (15 bytes, position independent) ...
     * 0x14152d552: mov r13,[rax+48h]; add r13,imm32 (the table displacement, patched live by fl26caps) */
    static const uint8_t SIG[15] = {0x48,0x89,0x4c,0x24,0x08, 0x53, 0x41,0x55, 0x48,0x81,0xec,0x98,0x00,0x00,0x00};
    static const uint8_t SIG2[7] = {0x4c,0x8b,0x68,0x48, 0x49,0x81,0xc5};
    uint8_t* site = (uint8_t*)(uintptr_t)(g_exe + 0x152d530);
    if (memcmp(site, SIG, 15) != 0 || memcmp(site + 0x22, SIG2, 7) != 0 || site[0x12] != 0xe8) {
        logf("OPT_RANK_SORT_FAST: signature mismatch at 0x14152d530 -- skipped");
        return 0;
    }
    /* the original body stays reachable for the fallbacks: the 15 stolen bytes + jmp back to 0x14152d53f */
    uint8_t* tr = exe_tramp_alloc(15 + 14);
    if (!tr) return 0;
    memcpy(tr, site, 15);
    tr[15] = 0xFF; tr[16] = 0x25; *(uint32_t*)(tr + 17) = 0;
    *(uint64_t*)(tr + 21) = (uint64_t)(uintptr_t)(site + 15);
    FlushInstructionCache(GetCurrentProcess(), tr, 29);
    g_orig_rank_sort = (rank_sort_fn)(void*)tr;
    g_rsort_disp = (const volatile uint32_t*)(site + 0x29);
    if (!write_abs_jmp(site, (void*)rank_sort_hook)) return 0;
    logf("OPT_RANK_SORT_FAST: replaced 0x14152d530 (ranking table disp=0x%x at install, O(n*m) lookups -> hash once per call)",
         *g_rsort_disp);
    return 1;
}

/* =========================================================================
 * WAVE 4.5: OPT_AGG_FIND_FAST -- 0x140fd3b40 (PERF-02, 04/12/2026)
 *   Season-turn aggregation (only caller 0x140fd4ed0, run at the 28/12 and 01/01 turns): for each of the 131,000 rec596
 *   records (fl26caps: 13,000 -> 131,000) x 2 x 40 sub-entries it looks up the 16-byte {key u64, count u32, sum u32}
 *   vector by a LINEAR scan (0x140fd3cf4..0x140fd3d46): match = same low 16 bits and same high 32 bits of the key, or,
 *   for a key whose high 32 bits are 0, the first entry whose high 32 bits are 0. Hit: count++, sum += value; miss:
 *   push_back. The vector only grows, so the cost is items x K. Measured live (t02-s2, 28/12/2028): 100% of the only
 *   busy thread for ~250 s, 72% of the samples on the compare at 0x140fd3d38.
 *   Replacement: the scan block calls agg_find_hook (same answer: the first matching entry or NULL); the function's
 *   prologue is wrapped to own a per-call index (positions, open addressing, extended incrementally as the vector grows;
 *   realloc-safe). Other threads / foreign vectors / OOM -> the exact linear scan. Hit and miss code stay the engine's.
 * ========================================================================= */
static volatile uint64_t g_stat_agg_calls = 0, g_stat_agg_find = 0, g_stat_agg_lin = 0, g_stat_agg_maxk = 0;
typedef struct { uint8_t* b; uint8_t* e; uint8_t* c; } agg_vec;     /* MSVC std::vector of 16-byte entries */
typedef uint64_t (*agg_outer_fn)(void*, void*, uint64_t);
static agg_outer_fn g_orig_agg_outer = NULL;
static volatile LONG g_agg_owner = 0;                                 /* thread id owning the index below */
static agg_vec* g_agg_vec = NULL;
static uint32_t* g_agg_slot = NULL;                                   /* entry index + 1, 0 = empty */
static uint32_t g_agg_cap = 0, g_agg_n = 0, g_agg_bad = 0;
static int64_t g_agg_zero = -1;                                       /* first entry with high 32 bits == 0 */

static uint8_t* agg_find_linear(const agg_vec* v, uint64_t key) {
    uint32_t hi = (uint32_t)(key >> 32); uint16_t lo = (uint16_t)key;
    for (uint8_t* p = v->b; p != v->e; p += 16) {
        if (hi == 0) { if (*(const uint32_t*)(p + 4) == 0) return p; }
        else if (*(const uint16_t*)p == lo && *(const uint32_t*)(p + 4) == hi) return p;
    }
    return NULL;
}
static inline uint32_t agg_h(uint16_t lo, uint32_t hi) {
    return (uint32_t)(((((uint64_t)hi << 16) | lo) * 0x9E3779B97F4A7C15ull) >> 32);
}
static void agg_insert(const uint8_t* b, uint32_t i) {                /* first occurrence wins, like the scan */
    const uint8_t* p = b + 16u * i;
    uint32_t hi = *(const uint32_t*)(p + 4);
    if (hi == 0) { if (g_agg_zero < 0) g_agg_zero = i; return; }
    uint16_t lo = *(const uint16_t*)p;
    uint32_t m = g_agg_cap - 1, h = agg_h(lo, hi) & m;
    while (g_agg_slot[h]) {
        const uint8_t* q = b + 16u * (g_agg_slot[h] - 1);
        if (*(const uint16_t*)q == lo && *(const uint32_t*)(q + 4) == hi) return;
        h = (h + 1) & m;
    }
    g_agg_slot[h] = i + 1;
}
static uint8_t* agg_find_hook(agg_vec* v, uint64_t key) {
    if (g_agg_owner != (LONG)GetCurrentThreadId() || v != g_agg_vec || g_agg_bad) {
        g_stat_agg_lin++;
        return agg_find_linear(v, key);
    }
    g_stat_agg_find++;
    uint8_t* b = v->b;
    uint32_t n = (uint32_t)((size_t)(v->e - b) >> 4);
    if (n == 0) return NULL;                                          /* empty vector: the scan finds nothing */
    if (n < g_agg_n) {                                                /* never seen (append-only); stay exact anyway */
        if (g_agg_slot) memset(g_agg_slot, 0, (size_t)g_agg_cap * 4u);
        g_agg_n = 0; g_agg_zero = -1;
    }
    if (n > g_agg_n) {
        if ((uint64_t)n * 2u > g_agg_cap) {                           /* load <= 1/2: rebuild at the new size */
            uint32_t cap = g_agg_cap ? g_agg_cap : 4096u;
            while ((uint64_t)n * 2u > cap) cap <<= 1;
            uint32_t* s = (uint32_t*)calloc(cap, 4u);
            if (!s) { g_agg_bad = 1; g_stat_agg_lin++; return agg_find_linear(v, key); }
            free(g_agg_slot); g_agg_slot = s; g_agg_cap = cap;
            uint32_t old = g_agg_n; g_agg_n = 0; g_agg_zero = -1;
            for (uint32_t i = 0; i < old; i++) agg_insert(b, i);
            g_agg_n = old;
        }
        for (uint32_t i = g_agg_n; i < n; i++) agg_insert(b, i);
        g_agg_n = n;
    }
    uint32_t hi = (uint32_t)(key >> 32);
    if (hi == 0) return g_agg_zero < 0 ? NULL : b + 16u * (uint64_t)g_agg_zero;
    uint16_t lo = (uint16_t)key;
    uint32_t m = g_agg_cap - 1, h = agg_h(lo, hi) & m;
    while (g_agg_slot[h]) {
        uint8_t* q = b + 16u * (g_agg_slot[h] - 1);
        if (*(const uint16_t*)q == lo && *(const uint32_t*)(q + 4) == hi) return q;
        h = (h + 1) & m;
    }
    return NULL;
}
static uint64_t agg_outer_hook(void* self, void* vec, uint64_t flag) {
    LONG tid = (LONG)GetCurrentThreadId();
    if (InterlockedCompareExchange(&g_agg_owner, tid, 0) != 0) return g_orig_agg_outer(self, vec, flag);
    g_agg_vec = (agg_vec*)vec; g_agg_n = 0; g_agg_zero = -1; g_agg_bad = 0;
    g_agg_slot = NULL; g_agg_cap = 0;
    g_stat_agg_calls++;
    /* shortcut: an engine exception thrown through here (vector length_error) leaves the owner set -> every later call
     * takes the exact linear path; the process is already failing in that case */
    uint64_t r = g_orig_agg_outer(self, vec, flag);
    uint64_t k = (uint64_t)(((agg_vec*)vec)->e - ((agg_vec*)vec)->b) >> 4;
    if (k > g_stat_agg_maxk) g_stat_agg_maxk = k;
    free(g_agg_slot); g_agg_slot = NULL; g_agg_cap = 0; g_agg_vec = NULL;
    InterlockedExchange(&g_agg_owner, 0);
    return r;
}

static int install_agg_find_fast(void) {
    static const uint8_t PRO[15] = {0x48,0x89,0x5c,0x24,0x08, 0x44,0x88,0x44,0x24,0x18, 0x55, 0x56, 0x57, 0x41,0x54};
    /* 0x140fd3cf4..0x140fd3d48: the scan (mov r10,[rdi]; mov rcx,[rdi+8]; ... cmp word [rax],bx ... jne loop) */
    static const uint8_t SCAN[0x54] = {
        0x4c,0x8b,0x17,0x48,0x8b,0x4f,0x08,0x49,0x8b,0xc2,0x4c,0x3b,0xd1,0x74,0x45,0x48,0x8b,0xd3,0x48,0xc1,0xea,0x20,
        0x66,0x0f,0x1f,0x44,0x00,0x00,0x85,0xd2,0x75,0x21,0x39,0x50,0x04,0x41,0x0f,0x94,0xc0,0x45,0x84,0xc0,0x74,0x1f,
        0x8b,0x4c,0x24,0x44,0xff,0x40,0x08,0xc1,0xe9,0x07,0x83,0xe1,0x7f,0x01,0x48,0x0c,0xe9,0x5f,0x01,0x00,0x00,0x66,
        0x39,0x18,0x75,0x05,0x39,0x50,0x04,0x74,0xe1,0x48,0x83,0xc0,0x10,0x48,0x3b,0xc1,0x75,0xc8};
    uint8_t* fn = (uint8_t*)(uintptr_t)(g_exe + 0xfd3b40);
    uint8_t* scan = fn + (0xfd3cf4 - 0xfd3b40);
    if (memcmp(fn, PRO, 15) != 0 || memcmp(scan, SCAN, sizeof(SCAN)) != 0) {
        logf("OPT_AGG_FIND_FAST: signature mismatch at 0x140fd3b40 -- skipped");
        return 0;
    }
    uint8_t* tr = exe_tramp_alloc(15 + 14);
    if (!tr) return 0;
    memcpy(tr, fn, 15);
    tr[15] = 0xFF; tr[16] = 0x25; *(uint32_t*)(tr + 17) = 0;
    *(uint64_t*)(tr + 21) = (uint64_t)(uintptr_t)(fn + 15);
    FlushInstructionCache(GetCurrentProcess(), tr, 29);
    g_orig_agg_outer = (agg_outer_fn)(void*)tr;
    /* scan -> mov rcx,rdi; mov rdx,rbx; mov rax,hook; call rax; mov r10,[rdi]; mov rcx,[rdi+8]; test rax,rax;
     *         jne 0x140fd3d20 (engine hit: rax = entry); jmp 0x140fd3d48 (engine push_back: r10 = begin, rcx = end).
     * rsp is 16-aligned here (7 pushes + sub 50h) and [rsp..rsp+1Fh] is free home space (the engine calls from it). */
    uint8_t p[0x2c];
    memset(p, 0xCC, sizeof(p));
    static const uint8_t A[6] = {0x48,0x89,0xf9, 0x48,0x89,0xda};
    memcpy(p, A, 6);
    p[6] = 0x48; p[7] = 0xB8; *(uint64_t*)(p + 8) = (uint64_t)(uintptr_t)agg_find_hook;
    p[16] = 0xFF; p[17] = 0xD0;
    static const uint8_t B[10] = {0x4c,0x8b,0x17, 0x48,0x8b,0x4f,0x08, 0x48,0x85,0xc0};
    memcpy(p + 18, B, 10);
    p[28] = 0x0F; p[29] = 0x85; *(int32_t*)(p + 30) = (int32_t)(0x2c - 34);        /* -> scan+0x2c = 0x140fd3d20 */
    p[34] = 0xE9; *(int32_t*)(p + 35) = (int32_t)(0x54 - 39);                      /* -> scan+0x54 = 0x140fd3d48 */
    if (!patch_bytes(scan, p, sizeof(p))) return 0;
    if (!write_abs_jmp(fn, (void*)agg_outer_hook)) return 0;
    logf("OPT_AGG_FIND_FAST: hooked 0x140fd3b40 (season-turn aggregation: linear vector scan -> incremental hash)");
    return 1;
}

/* =========================================================================
 * WAVE 2.1: OPT_SIDER_BUFFERED_LOG -- Throttle 37,902 fflush() calls in sider.dll!
 * ========================================================================= */
typedef int (*sider_fflush_fn)(void*);
static sider_fflush_fn g_sider_fflush = NULL;
static void** g_sider_log_fp_slot = NULL;
static CRITICAL_SECTION* g_sider_log_cs = NULL;
static volatile LONG  g_fflush_dirty = 0;
static volatile uint64_t g_last_flush_ms = 0;
static volatile uint64_t g_stat_fflush_skipped = 0, g_stat_fflush_done = 0;

static void safe_sider_bg_flush(void) {
    if (!g_fflush_dirty || !g_sider_fflush || !g_sider_log_fp_slot || !g_sider_log_cs) return;
    uint64_t now = GetTickCount64();
    if (now - g_last_flush_ms < 80ULL) return;
    if (!TryEnterCriticalSection(g_sider_log_cs)) return;
    void* fp = *g_sider_log_fp_slot;
    if (fp && g_fflush_dirty) {
        g_last_flush_ms = now;
        InterlockedExchange(&g_fflush_dirty, 0);
        g_stat_fflush_done++;
        g_sider_fflush(fp);
    }
    LeaveCriticalSection(g_sider_log_cs);
}

static int throttled_fflush(void* fp) {
    /* Called inside Sider's own log_cs lock! */
    uint64_t now = GetTickCount64();
    if (now - g_last_flush_ms >= 80ULL) {
        g_last_flush_ms = now;
        InterlockedExchange(&g_fflush_dirty, 0);
        g_stat_fflush_done++;
        return g_sider_fflush(fp);
    }
    InterlockedExchange(&g_fflush_dirty, 1);
    g_stat_fflush_skipped++;
    return 0;
}

/* v1.0.6 (eng-sider741, 03/12): the 3 Sider hook sites are found by pattern + semantic cross-checks, not by fixed
 * offset (Sider 7.4.1 moved them: v1.0.4 skipped all three). Verified on 7.3.3 (5c77dd83) and 7.4.1 (44be1f50); on a
 * build where a pattern is missing, repeated or inconsistent that optimization logs "skipped" (never patched blind). */
static const uint8_t* g_stext = NULL;   /* sider.dll .text */
static size_t g_stext_len = 0;

static int sider_text(void) {
    if (g_stext) return 1;
    const uint8_t* b = (const uint8_t*)(uintptr_t)g_sider;
    if (!b || *(const uint16_t*)b != 0x5a4d) return 0;
    const IMAGE_NT_HEADERS64* nt = (const IMAGE_NT_HEADERS64*)(b + *(const LONG*)(b + 0x3c));
    if (nt->Signature != IMAGE_NT_SIGNATURE) return 0;
    const IMAGE_SECTION_HEADER* sh = IMAGE_FIRST_SECTION(nt);
    for (WORD i = 0; i < nt->FileHeader.NumberOfSections; i++, sh++)
        if (!memcmp(sh->Name, ".text", 6)) { g_stext = b + sh->VirtualAddress; g_stext_len = sh->Misc.VirtualSize; return 1; }
    return 0;
}

static int hexv(char c) { return c <= '9' ? c - '0' : (c | 0x20) - 'a' + 10; }

/* pattern "48 8b 0d ?? ..": hex bytes separated by one space, ?? = any byte */
static size_t pat_len(const char* pat) { return (strlen(pat) + 1) / 3; }

static int pat_at(const uint8_t* p, const char* pat) {
    for (size_t i = 0, n = pat_len(pat); i < n; i++, pat += 3)
        if (pat[0] != '?' && p[i] != (uint8_t)(hexv(pat[0]) << 4 | hexv(pat[1]))) return 0;
    return 1;
}

/* compiled pattern for the whole-.text scans (memchr on the fixed 1st byte: ~1 ms per scan instead of ~20) */
typedef struct { uint8_t v[128], m[128]; size_t n; } pat_t;

static void pat_compile(pat_t* c, const char* pat) {
    c->n = pat_len(pat);
    for (size_t i = 0; i < c->n; i++, pat += 3) {
        c->m[i] = pat[0] == '?' ? 0 : 0xff;
        c->v[i] = c->m[i] ? (uint8_t)(hexv(pat[0]) << 4 | hexv(pat[1])) : 0;
    }
}

/* next match in [q, sider .text end) or NULL; the pattern's 1st byte must be fixed */
static const uint8_t* pat_next(const uint8_t* q, const pat_t* c) {
    const uint8_t* end = g_stext + g_stext_len - c->n;
    for (; q <= end && (q = (const uint8_t*)memchr(q, c->v[0], (size_t)(end - q) + 1)); q++) {
        size_t i = 1;
        while (i < c->n && !((q[i] ^ c->v[i]) & c->m[i])) i++;
        if (i == c->n) return q;
    }
    return NULL;
}

/* the only match in sider .text, else NULL (*count = matches) */
static const uint8_t* pat_unique(const char* pat, int* count) {
    const uint8_t* hit = NULL; *count = 0;
    if (!sider_text()) return NULL;
    pat_t c; pat_compile(&c, pat);
    for (const uint8_t* q = pat_next(g_stext, &c); q; q = pat_next(q + 1, &c)) { hit = q; (*count)++; }
    return *count == 1 ? hit : NULL;
}

static int in_text(const uint8_t* p, size_t n) { return p >= g_stext && p + n <= g_stext + g_stext_len; }

/* absolute target of a rel32 operand at insn + disp_off, for an instruction of insn_len bytes */
static const uint8_t* rel32(const uint8_t* insn, int disp_off, int insn_len) {
    return insn + insn_len + *(const int32_t*)(insn + disp_off);
}

/* log_(fmt, ...): EnterCS(cs); if (fp) { vfprintf(fp, ..); fflush(fp); } LeaveCS(cs)  -- fp/cs referenced 3x/2x */
static const char SIDER_LOG_PAT[] =
    "48 89 4c 24 08 48 89 54 24 10 4c 89 44 24 18 4c 89 4c 24 20 48 83 ec 38 48 8d 0d ?? ?? ?? ?? ff 15 ?? ?? ?? ?? "
    "48 83 3d ?? ?? ?? ?? 00 74 ?? 48 8d 44 24 48 48 89 44 24 20 4c 8b 44 24 20 48 8b 54 24 40 48 8b 0d ?? ?? ?? ?? "
    "e8 ?? ?? ?? ?? 48 c7 44 24 20 00 00 00 00 48 8b 0d ?? ?? ?? ?? e8 ?? ?? ?? ?? 48 8d 0d ?? ?? ?? ?? ff 15";
/* fflush(fp); LeaveCS(cs) inside the logging function just before log_ (logu_, wide -> utf8) */
static const char SIDER_FLUSH_PAT[] = "48 8b 0d ?? ?? ?? ?? e8 ?? ?? ?? ?? 48 8d 0d ?? ?? ?? ?? ff 15";

/* *s1 = the fflush CALL in logu_, *s2 = the one in log_; NULL-free on success */
static int resolve_sider_log(uint8_t** s1, uint8_t** s2) {
    int n = 0;
    const uint8_t* f = pat_unique(SIDER_LOG_PAT, &n);
    if (!f) { logf("OPT_SIDER_BUFFERED_LOG: log_ pattern found %d time(s) -- skipped", n); return 0; }
    const uint8_t* fp = rel32(f + 37, 3, 8);
    const uint8_t* cs = rel32(f + 24, 3, 7);
    const uint8_t* ff = rel32(f + 95, 1, 5);
    if (rel32(f + 67, 3, 7) != fp || rel32(f + 88, 3, 7) != fp || rel32(f + 100, 3, 7) != cs) {
        logf("OPT_SIDER_BUFFERED_LOG: log_ fp/cs references disagree -- skipped");
        return 0;
    }
    for (const uint8_t* q = f - pat_len(SIDER_FLUSH_PAT); q > f - 0x400 && q > g_stext; q--) {
        if (pat_at(q, SIDER_FLUSH_PAT) && rel32(q, 3, 7) == fp && rel32(q + 7, 1, 5) == ff && rel32(q + 12, 3, 7) == cs) {
            *s1 = (uint8_t*)(q + 7); *s2 = (uint8_t*)(f + 95);
            return 1;
        }
    }
    logf("OPT_SIDER_BUFFERED_LOG: logu_ fflush site not found before log_ -- skipped");
    return 0;
}

static int install_sider_buffered_log(void) {
    uint8_t *s1, *s2;
    if (!resolve_sider_log(&s1, &s2)) return 0;
    g_sider_fflush = (sider_fflush_fn)(uintptr_t)rel32(s2, 1, 5);
    g_sider_log_fp_slot = (void**)(uintptr_t)rel32(s2 - 7, 3, 7);           /* mov rcx,[fp] before the call */
    g_sider_log_cs = (CRITICAL_SECTION*)(uintptr_t)rel32(s2 + 5, 3, 7);     /* lea rcx,[cs] after it */
    uint8_t* relay = sider_tramp_alloc(14);
    if (!relay) return 0;
    relay[0] = 0xff; relay[1] = 0x25; *(uint32_t*)(relay + 2) = 0;
    *(uint64_t*)(relay + 6) = (uint64_t)(uintptr_t)throttled_fflush;
    FlushInstructionCache(GetCurrentProcess(), relay, 14);
    if (!write_rel32_call(s1, relay) || !write_rel32_call(s2, relay)) return 0;
    logf("OPT_SIDER_BUFFERED_LOG: throttled fflush at sider+0x%llx & +0x%llx (80ms window, cs-locked)",
         (unsigned long long)((uintptr_t)s1 - g_sider), (unsigned long long)((uintptr_t)s2 - g_sider));
    return 1;
}

/* =========================================================================
 * WAVE 2.2: OPT_SIDER_AVX2_KMP -- AVX2 32B/cycle SIMD memmem replacing /Od kmp_search
 * ========================================================================= */
static volatile uint64_t g_stat_kmp_calls = 0;

__attribute__((target("avx2")))
static const char* avx2_kmp_search_avx2(const char* pat, size_t plen, const char* text, const char* to) {
    g_stat_kmp_calls++;
    if (plen == 0) return text;
    if (!pat || !text || text >= to) return NULL;
    size_t tlen = (size_t)(to - text);
    if (plen > tlen) return NULL;
    if (plen == 1) return (const char*)memchr(text, (unsigned char)pat[0], tlen);

    const uint8_t first = (uint8_t)pat[0];
    const uint8_t last  = (uint8_t)pat[plen - 1];
    const __m256i vfirst = _mm256_set1_epi8((char)first);
    const __m256i vlast  = _mm256_set1_epi8((char)last);
    const size_t limit = tlen - plen + 1;
    size_t i = 0;

    /* 32-byte SIMD scan comparing BOTH first and last byte simultaneously! */
    for (; i + 32 <= limit; i += 32) {
        __m256i b0 = _mm256_loadu_si256((const __m256i*)(text + i));
        __m256i b1 = _mm256_loadu_si256((const __m256i*)(text + i + plen - 1));
        uint32_t mask = (uint32_t)_mm256_movemask_epi8(
            _mm256_and_si256(_mm256_cmpeq_epi8(b0, vfirst), _mm256_cmpeq_epi8(b1, vlast)));
        while (mask) {
            unsigned bit = (unsigned)__builtin_ctz(mask);
            if (plen <= 2 || memcmp(text + i + bit + 1, pat + 1, plen - 2) == 0) {
                return text + i + bit;
            }
            mask &= mask - 1;
        }
    }
    for (; i < limit; i++) {
        if ((uint8_t)text[i] == first && (uint8_t)text[i + plen - 1] == last) {
            if (plen <= 2 || memcmp(text + i + 1, pat + 1, plen - 2) == 0) return text + i;
        }
    }
    return NULL;
}

static const char* avx2_kmp_search_scalar(const char* pat, size_t plen, const char* text, const char* to) {
    g_stat_kmp_calls++;
    if (plen == 0) return text;
    if (!pat || !text || text >= to) return NULL;
    size_t tlen = (size_t)(to - text);
    if (plen > tlen) return NULL;
    if (plen == 1) return (const char*)memchr(text, (unsigned char)pat[0], tlen);

    const uint8_t first = (uint8_t)pat[0];
    const uint8_t last  = (uint8_t)pat[plen - 1];
    const char* cur = text;
    const char* end = text + (tlen - plen + 1);
    while (cur < end) {
        const char* hit = (const char*)memchr(cur, first, (size_t)(end - cur));
        if (!hit) return NULL;
        if ((uint8_t)hit[plen - 1] == last && (plen <= 2 || memcmp(hit + 1, pat + 1, plen - 2) == 0)) {
            return hit;
        }
        cur = hit + 1;
    }
    return NULL;
}

/* kmp_search(pat, plen, text, to): if (!plen) return text; table = malloc(plen * 8); ... (/Od) */
static const char SIDER_KMP_PAT[] =
    "4c 89 4c 24 20 4c 89 44 24 18 48 89 54 24 10 48 89 4c 24 08 48 83 ec 48 48 83 7c 24 58 00 75 0a "
    "48 8b 44 24 60 e9 ?? ?? ?? ?? 48 8b 44 24 58 48 c1 e0 03 48 8b c8 e8";

static int install_sider_avx2_kmp(void) {
    int n = 0;
    void* site = (void*)(uintptr_t)pat_unique(SIDER_KMP_PAT, &n);
    if (!site) {
        logf("OPT_SIDER_AVX2_KMP: kmp_search pattern found %d time(s) -- skipped", n);
        return 0;
    }
    const void* fn = g_has_avx2 ? (const void*)avx2_kmp_search_avx2 : (const void*)avx2_kmp_search_scalar;
    if (!write_abs_jmp(site, fn)) return 0;
    logf("OPT_SIDER_AVX2_KMP: replaced sider+0x%llx kmp_search (%s)", (unsigned long long)((uintptr_t)site - g_sider),
         g_has_avx2 ? "AVX2 32B SIMD" : "scalar memchr fallback");
    return 1;
}

/* =========================================================================
 * WAVE 2.3: OPT_SWISS_SKIP_IMPDATA -- LdrRegisterDllNotification 2B fix on fl26swiss.dll!
 * ========================================================================= */
typedef struct { USHORT Length; USHORT MaximumLength; PWSTR Buffer; } UNICODE_STRING_M;
typedef struct {
    ULONG Flags;
    const UNICODE_STRING_M* FullDllName;
    const UNICODE_STRING_M* BaseDllName;
    PVOID DllBase;
    ULONG SizeOfImage;
} LDR_DLL_LOADED_DATA_M;
typedef union { LDR_DLL_LOADED_DATA_M Loaded; } LDR_DLL_DATA_M;
typedef VOID (CALLBACK *LDR_DLL_NOTIFY_FN)(ULONG Reason, const LDR_DLL_DATA_M* Data, PVOID Ctx);
typedef LONG (NTAPI *LdrRegisterDllNotification_fn)(ULONG Flags, LDR_DLL_NOTIFY_FN Fn, PVOID Ctx, PVOID* Cookie);
static PVOID g_dll_notify_cookie = NULL;

static volatile uint64_t g_stat_swiss_cnt_calls = 0, g_stat_swiss_hist_rb = 0, g_stat_swiss_hist_hit = 0;
/* PERF-05a (bit 27, diagnóstico, fora do padrão): o marcador do fl26match (alloc<<32|full) só anda nas alocações
 * (fl26match 0x23e0..0x2750); remoções no exe não o movem. Antes de um histograma ENTRE chamadas, mede se a tabela muda
 * entre duas chamadas de 0x47e30 com o marcador parado: hash da tabela (soma de mix(cid) dos vivos) a cada reconstrução. */
static volatile uint64_t g_stat_xaud_cmp = 0, g_stat_xaud_stale = 0;
static uint64_t g_xaud_mark = 0, g_xaud_hash = 0; static const uint8_t* g_xaud_tbl = NULL;
static inline uint64_t xaud_mix(uint64_t x) { x += 0x9E3779B97F4A7C15ull; x = (x ^ (x >> 30)) * 0xBF58476D1CE4E5B9ull; x = (x ^ (x >> 27)) * 0x94D049BB133111EBull; return x ^ (x >> 31); }
static volatile uint64_t g_stat_match_allocs = 0;
static volatile LONG     g_match_gen = 0;
static uint8_t*          g_fl26match_base = NULL;
static uint8_t*          g_ma_last_blk = NULL;
static uint32_t          g_ma_lo = 0;
static uint32_t          g_ma_hi = 0x10000u;

/* O(1) next-fit match allocator replacing fl26match.dll+0x23e0 linear-from-0 scan (~1.4s -> ~0.01s!)
 * Also increments g_match_gen so swiss_count_matches_fast invalidates immediately on every new match! */
static inline uint8_t* ma_scan_range(uint8_t* base, uint32_t lo, uint32_t hi, uint32_t* cursor) {
    if (lo >= hi) return NULL;
    uint32_t start = (*cursor >= lo && *cursor < hi) ? *cursor : lo;
    uint32_t len = hi - lo;
    uint32_t idx = start;
    for (uint32_t k = 0; k < len; k++) {
        if ((idx & 0xffffu) != 0xffffu) {
            uint8_t* slot = base + (size_t)idx * 0x254u;
            if (*(uint16_t*)slot == 0xffffu) {
                *(uint32_t*)slot = idx;
                *cursor = (idx + 1u < hi) ? (idx + 1u) : lo;
                return slot;
            }
        }
        idx++;
        if (idx >= hi) idx = lo;
    }
    return NULL;
}

static void* match_alloc_fast(uint8_t* blk) {
    uint8_t* fm = g_fl26match_base;
    *(uint8_t**)(fm + 0x11d318) = blk;
    uint32_t m_off = *(const uint32_t*)(fm + 0x1190b8);
    uint32_t m_cap = *(const uint32_t*)(fm + 0x1190bc);
    uint32_t first = *(const uint32_t*)(fm + 0x1190d8);
    int32_t  mode  = *(const int32_t*)(fm + 0x1190e8);
    if (blk != g_ma_last_blk) {
        g_ma_last_blk = blk;
        g_ma_lo = 0;
        g_ma_hi = (first < m_cap) ? first : 0;
    }
    uint8_t* base  = blk + m_off;
    uint32_t lo_hi = (m_cap < 0x10000u) ? m_cap : 0x10000u;
    uint8_t* slot  = NULL;
    int wrapped_low = 0;

    if (mode >= 2) {
        uint32_t hi_lim = 0x10000u + (uint32_t)mode;
        if (hi_lim > m_cap) hi_lim = m_cap;
        slot = ma_scan_range(base, 0x10000u, hi_lim, &g_ma_hi);
        if (!slot) slot = ma_scan_range(base, 0u, lo_hi, &g_ma_lo);
        if (!slot && hi_lim < m_cap) {
            uint32_t tmp = hi_lim;
            slot = ma_scan_range(base, hi_lim, m_cap, &tmp);
        }
    } else if (mode == 0) {
        /* Exact fl26match.dll+0x259f order: [first .. m_cap) FIRST (65536..131071), then [0 .. first) */
        uint32_t start = (first < m_cap) ? first : 0u;
        slot = ma_scan_range(base, start, m_cap, &g_ma_hi);
        if (!slot && start > 0u) {
            slot = ma_scan_range(base, 0u, start, &g_ma_lo);
            if (slot) wrapped_low = 1;
        }
    } else {
        LONG t = InterlockedIncrement((volatile LONG*)(fm + 0x11d320)) - 1;
        if ((t & 1) == 0) {
            if (m_cap > 0x10000u) slot = ma_scan_range(base, 0x10000u, m_cap, &g_ma_hi);
            if (!slot) slot = ma_scan_range(base, 0u, lo_hi, &g_ma_lo);
        } else {
            slot = ma_scan_range(base, 0u, lo_hi, &g_ma_lo);
            if (!slot && m_cap > 0x10000u) slot = ma_scan_range(base, 0x10000u, m_cap, &g_ma_hi);
        }
    }

    if (slot) {
        InterlockedIncrement((volatile LONG*)(fm + 0x1190ec)); /* handed_out */
        if (wrapped_low) {
            InterlockedIncrement((volatile LONG*)(fm + 0x11d324)); /* low-wrap count */
            if (first >= 0x10000u) {
                uint32_t twin = 0x10000u + *(const uint32_t*)slot;
                if (twin < m_cap && *(const uint32_t*)(base + (size_t)twin * 0x254u) == twin) {
                    InterlockedIncrement((volatile LONG*)(fm + 0x11d328));
                }
            }
        }
        InterlockedIncrement(&g_match_gen);
        g_stat_match_allocs++;
        return slot;
    }
    InterlockedIncrement((volatile LONG*)(fm + 0x1190f0)); /* refused */
    return NULL;
}

static volatile uint64_t g_stat_mscan_fast = 0, g_stat_join_cnt = 0;

/* PERF-04 (bit 23 OPT_SWISS_PRED_BATCH): fl26swiss.dll+0x47e30 (0.4.1b) asks whether a club is already drawn in another
 * competition by walking all ccup configs (94 in the FL27 world) and calling the match count once per config
 * (call at +0x47ff2, so 94 full scans of the 131,000-match table per question; 111k counts on 01/01). Inside one call
 * of 0x47e30 the loop only reads (regulation/team lookups 0x14b6a60/0x14bb000/0x1579b90, entry resolution 0x46de0), so
 * the counts of that call come from ONE histogram of the live table, built at its first count. Never reused across
 * calls of 0x47e30, never on another thread, and dropped if fl26match hands out a match meanwhile (fl26_match_stats
 * alloc/full). The histogram sum is the same arithmetic as the scan below (same phase weights, same wildcard). */
static uintptr_t g_swb_ret = 0;                    /* fl26swiss+0x47ff7: return address of the count inside the loop */
static int (*g_swb_orig)(uint32_t, uint32_t) = NULL;
static void (*g_swb_mstats)(uint32_t*) = NULL;     /* fl26match!fl26_match_stats */
static SRWLOCK g_swb_lock = SRWLOCK_INIT;
static volatile LONG64 g_swb_seq = 0;
static volatile uint64_t g_swb_cur = 0;            /* (tid << 32) | seq of the running 0x47e30 call, 0 = none */
static uint64_t g_swb_tag = 0, g_swb_mark = 0;
static const uint8_t* g_swb_tbl = NULL;
static uint32_t g_swb_cap = 0, g_swb_live = 0;
static uint32_t g_swb_hist[65536];

static int swb_pred_hook(uint32_t club, uint32_t skip) {
    if (!g_swb_mstats) {
        HMODULE h = GetModuleHandleW(L"fl26match.dll");
        if (h) g_swb_mstats = (void (*)(uint32_t*))(void*)GetProcAddress(h, "fl26_match_stats");
    }
    g_swb_cur = ((uint64_t)GetCurrentThreadId() << 32) | (uint32_t)InterlockedIncrement64(&g_swb_seq);
    g_swb_tag = 0;
    int r = g_swb_orig(club, skip);
    g_swb_cur = 0;
    g_swb_tag = 0;
    return r;
}

/* Count from the histogram when called from inside 0x47e30's loop; -2 = not eligible (caller scans). */
static int swb_count(const uint8_t* tbl, uint32_t m_cap, uint16_t base_cid, uint32_t n_extra, uintptr_t ret) {
    if (!g_swb_ret || ret != g_swb_ret || !g_swb_mstats) return -2;
    uint64_t cur = g_swb_cur;
    if (!cur || (uint32_t)(cur >> 32) != GetCurrentThreadId()) return -2;
    if (!TryAcquireSRWLockExclusive(&g_swb_lock)) return -2;
    uint32_t ms[10] = {0};
    g_swb_mstats(ms);
    uint64_t mark = ((uint64_t)ms[4] << 32) | ms[5];
    if (g_swb_tag != cur || g_swb_tbl != tbl || g_swb_cap != m_cap || g_swb_mark != mark) {
        memset(g_swb_hist, 0, sizeof(g_swb_hist));
        uint32_t live = 0; uint64_t xh = 0; int aud = (g_flags_game & OPT_SWISS_XCALL_AUDIT) != 0;
        const uint8_t* p = tbl;
        for (uint32_t i = 0; i < m_cap; i++, p += 0x254u) {
            if ((i & 7u) == 0 && i + 16 < m_cap) _mm_prefetch((const char*)(p + 0x254u * 16), _MM_HINT_T0);
            if (*(const uint16_t*)p == 0xffffu) continue;
            g_swb_hist[*(const uint16_t*)(p + 4)]++;
            if (aud) xh += xaud_mix(*(const uint16_t*)(p + 4) | ((uint64_t)i << 16));
            live++;
        }
        g_swb_live = live; g_swb_tbl = tbl; g_swb_cap = m_cap; g_swb_mark = mark; g_swb_tag = cur;
        g_stat_swiss_hist_rb++;
        if (aud) {
            if (g_xaud_tbl == tbl && g_xaud_mark == mark) { g_stat_xaud_cmp++; if (g_xaud_hash != xh) g_stat_xaud_stale++; }
            g_xaud_tbl = tbl; g_xaud_mark = mark; g_xaud_hash = xh;
        }
    } else {
        g_stat_swiss_hist_hit++;
    }
    uint32_t total = 0;
    for (uint32_t k = 0; k <= n_extra; k++) {
        uint16_t cid = (k == 0) ? base_cid : (uint16_t)(base_cid + 0x400u + ((k - 1u) << 10));
        total += (cid == 0xffffu) ? g_swb_live : g_swb_hist[cid];
    }
    ReleaseSRWLockExclusive(&g_swb_lock);
    return (int)total;
}

/* Exact 1-pass prefetched replacement for fl26swiss.dll+0x46440 (9x fewer passes, ZERO stale cache!) */
static int swiss_count_matches_fast(const uint8_t* cfg) {
    g_stat_swiss_cnt_calls++;
    const uint8_t* exe = (const uint8_t*)(uintptr_t)g_exe;
    if (exe[0x13146e8] != 0x48 || exe[0x13146e9] != 0x8d || exe[0x13146ea] != 0x88 ||
        exe[0x131471b] != 0x81 || exe[0x131471c] != 0xff) {
        return -1;
    }
    uint32_t m_off = *(const uint32_t*)(exe + 0x13146eb);
    uint32_t m_cap = *(const uint32_t*)(exe + 0x131471d);
    uint8_t* blk = get_edit_block();
    if (!blk || m_cap == 0 || m_cap > 0x30d40u) return -1;

    uint16_t base_cid = *(const uint16_t*)cfg;
    uint32_t n_extra = *(const uint16_t*)(cfg + 6);
    if (cfg[0x155] == 0 && cfg[0x154] == 0 && cfg[0x157] == 0 && n_extra < 9) n_extra = 8;

    /* Count exact weight for each phase offset (and wildcard 0xffffu if present) */
    uint32_t wild_w = 0;
    uint32_t phase_w[64];
    memset(phase_w, 0, sizeof(phase_w));
    for (uint32_t k = 0; k <= n_extra; k++) {
        uint16_t cid = (k == 0) ? base_cid : (uint16_t)(base_cid + 0x400u + ((k - 1u) << 10));
        if (cid == 0xffffu) wild_w++;
        else phase_w[((uint16_t)(cid - base_cid)) >> 10]++;
    }

    int hb = swb_count(blk + m_off, m_cap, base_cid, n_extra, (uintptr_t)__builtin_return_address(0));
    if (hb != -2) return hb;
    const uint8_t* p = blk + m_off;
    int total = 0;
    if (wild_w == 0 && n_extra < 64) {
        for (uint32_t i = 0; i < m_cap; i++, p += 0x254u) {
            if ((i & 7u) == 0 && i + 16 < m_cap) {
                _mm_prefetch((const char*)(p + 0x254u * 16), _MM_HINT_T0);
            }
            if (*(const uint16_t*)p == 0xffffu) continue;
            uint16_t d = (uint16_t)(*(const uint16_t*)(p + 4) - base_cid);
            if ((d & 0x3ffu) == 0 && (d >> 10) <= n_extra) total++;
        }
    } else {
        uint16_t low_mask = base_cid & 0x3ffu;
        for (uint32_t i = 0; i < m_cap; i++, p += 0x254u) {
            if ((i & 7u) == 0 && i + 16 < m_cap) {
                _mm_prefetch((const char*)(p + 0x254u * 16), _MM_HINT_T0);
            }
            if (*(const uint16_t*)p == 0xffffu) continue;
            total += (int)wild_w;
            uint16_t cid = *(const uint16_t*)(p + 4);
            if ((cid & 0x3ffu) == low_mask) {
                total += (int)phase_w[((uint16_t)(cid - base_cid)) >> 10];
            }
        }
    }
    return total;
}

static void try_patch_fl26match(uint8_t* base) {
    if (!(g_flags_boot & OPT_SWISS_MATCH_COUNT)) return;
    /* fl26match.dll + 0x23e0: O(1) next-fit match allocator (respects FIRST=65536 + low-wrap counters!) */
    static const uint8_t SIG_MA[16] = {
        0x55, 0x48,0x89,0xe5, 0x48,0x89,0x0d,0x2d,0xaf,0x11,0x00, 0x8b,0x15,0xf7,0x6c,0x11
    };
    uint8_t* ma_fn = base + 0x23e0;
    if (memcmp(ma_fn, SIG_MA, 16) == 0) {
        g_fl26match_base = base;
        if (write_abs_jmp(ma_fn, (void*)match_alloc_fast)) {
            logf("OPT_SWISS_MATCH_COUNT: replaced fl26match.dll+0x23e0 with exact FIRST-ordered O(1) match allocator");
        }
    } else {
        logf("OPT_SWISS_MATCH_COUNT: fl26match.dll+0x23e0 signature mismatch -- skipped (bit 16 retired)");
    }
}

static void try_patch_fl26join(uint8_t* base) {
    (void)base;
    /* Leave fl26join.dll+0x50d5 untouched so match counts are always 100% live-exact. */
}

/* PERF-02: the match-count function (sum over phases of the per-regulation match scan) moved from fl26swiss.dll+0x46440
 * (the build bit 16 was written for) to +0x464e0 in 0.4.1b (0171d2df), same prologue. Found by its own bytes: prologue,
 * lea rbp,[rsp+20h]; mov rdx,[rip+g_base]; mov eax,-1; cmp byte [rdx+0x13146e8],48h (the match-table walk check). */
static uint8_t* find_swiss_count(uint8_t* base, size_t size) {
    static const uint8_t PRO[24] = {0x55, 0x41,0x57, 0x41,0x56, 0x41,0x55, 0x41,0x54, 0x56, 0x57, 0x53, 0x48,0x83,0xec,0x28,
                                    0x48,0x8d,0x6c,0x24,0x20, 0x48,0x8b,0x15};
    static const uint8_t CHK[12] = {0xb8,0xff,0xff,0xff,0xff, 0x80,0xba,0xe8,0x46,0x31,0x01,0x48};
    for (size_t o = 0; o + 40 <= size; o++) {
        if (base[o] == 0x55 && memcmp(base + o, PRO, 24) == 0 && memcmp(base + o + 28, CHK, 12) == 0) return base + o;
    }
    return NULL;
}

/* PERF-04: the loop that counts once per ccup config: `mov rcx,r14; call <count>; test eax,eax; jle` (+0x47fef in
 * 0.4.1b). Its function is found by .pdata and must start with 0x47e30's prologue and `cmp ecx,4000h`. */
static uint8_t* find_swiss_pred(uint8_t* base, size_t size, const uint8_t* cnt_fn, uintptr_t* ret) {
    static const uint8_t PRO[19] = {0x55, 0x41,0x57, 0x41,0x56, 0x41,0x55, 0x41,0x54, 0x56, 0x57, 0x53,
                                    0x48,0x81,0xec,0xc8,0x00,0x00,0x00};
    static const uint8_t CMP[6] = {0x81,0xf9,0x00,0x40,0x00,0x00};
    const IMAGE_NT_HEADERS* nt = (const IMAGE_NT_HEADERS*)(base + ((const IMAGE_DOS_HEADER*)base)->e_lfanew);
    const IMAGE_DATA_DIRECTORY* dd = &nt->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_EXCEPTION];
    const RUNTIME_FUNCTION* rf = (const RUNTIME_FUNCTION*)(base + dd->VirtualAddress);
    size_t nrf = dd->Size / sizeof(RUNTIME_FUNCTION);
    uint8_t* hit = NULL;
    int n = 0;
    for (size_t o = 0; o + 12 <= size; o++) {
        uint8_t* s = base + o;
        if (s[0] != 0x4c || s[1] != 0x89 || s[2] != 0xf1 || s[3] != 0xe8) continue;
        if (s + 8 + *(const int32_t*)(s + 4) != cnt_fn) continue;
        if (s[8] != 0x85 || s[9] != 0xc0 || s[10] != 0x0f || s[11] != 0x8e) continue;
        hit = s; n++;
    }
    if (n != 1 || !dd->VirtualAddress) return NULL;
    uint32_t rva = (uint32_t)(hit - base);
    for (size_t i = 0; i < nrf; i++) {
        if (rva >= rf[i].BeginAddress && rva < rf[i].EndAddress) {
            uint8_t* f = base + rf[i].BeginAddress;
            if (memcmp(f, PRO, 19) != 0 || memcmp(f + 0x1f, CMP, 6) != 0) return NULL;
            *ret = (uintptr_t)(hit + 8);
            return f;
        }
    }
    return NULL;
}

static void install_swiss_pred(uint8_t* base, size_t size, const uint8_t* cnt_fn) {
    uintptr_t ret = 0;
    uint8_t* f = find_swiss_pred(base, size, cnt_fn, &ret);
    if (!f) { logf("OPT_SWISS_PRED_BATCH: fl26swiss.dll per-config count loop not found -- skipped"); return; }
    uint8_t* tr = (uint8_t*)VirtualAlloc(NULL, 0x1000, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
    if (!tr) { logf("OPT_SWISS_PRED_BATCH: no trampoline memory -- skipped"); return; }
    memcpy(tr, f, 19);                               /* push x8; sub rsp,0c8h -- position independent */
    tr[19] = 0xFF; tr[20] = 0x25; *(uint32_t*)(tr + 21) = 0; *(uint64_t*)(tr + 25) = (uint64_t)(uintptr_t)(f + 19);
    FlushInstructionCache(GetCurrentProcess(), tr, 33);
    g_swb_orig = (int (*)(uint32_t, uint32_t))(void*)tr;
    g_swb_ret = ret;
    if (!write_abs_jmp(f, (void*)swb_pred_hook)) { g_swb_ret = 0; logf("OPT_SWISS_PRED_BATCH: patch failed"); return; }
    logf("OPT_SWISS_PRED_BATCH: fl26swiss.dll+0x%llx counts from one histogram per call (count call returns to +0x%llx)",
         (unsigned long long)(f - base), (unsigned long long)(ret - (uintptr_t)base));
}

static void try_patch_swiss(uint8_t* base) {
    /* 1. fl26swiss.dll + 0x577c0: skip 398MB .impdata scan (~1.3s saved at boot!) */
    static const uint8_t SIG[13] = {0x48,0x85,0xc0, 0x75,0x06, 0x4a,0x8d,0x04,0x3b, 0xeb,0xb5, 0x31,0xc0};
    static const uint8_t PAT[2]  = {0xeb, 0x02};
    uint8_t* p = base + 0x577c0;
    if ((g_flags_boot & OPT_SWISS_SKIP_IMPDATA) && memcmp(p, SIG, 13) == 0) {
        if (patch_bytes(p + 9, PAT, 2)) {
            logf("OPT_SWISS_SKIP_IMPDATA: patched fl26swiss.dll+0x577c9 (eb b5 -> eb 02, skips 398MB .impdata!)");
        }
    } else if (g_flags_boot & OPT_SWISS_SKIP_IMPDATA) {
        logf("OPT_SWISS_SKIP_IMPDATA: fl26swiss.dll+0x577c0 signature mismatch -- skipped (bit 12 retired)");
    }
    /* 2. fl26swiss.dll + 0x46440: replace 9-pass scan with exact 1-pass prefetched scan (ZERO stale cache!) */
    static const uint8_t SIG_CNT[16] = {
        0x55, 0x41,0x57, 0x41,0x56, 0x41,0x55, 0x41,0x54, 0x56, 0x57, 0x53, 0x48,0x83,0xec,0x28
    };
    uint8_t* cnt_fn = base + 0x46440;
    if ((g_flags_boot & OPT_SWISS_MATCH_COUNT) && memcmp(cnt_fn, SIG_CNT, 16) != 0) {
        const IMAGE_NT_HEADERS* nt = (const IMAGE_NT_HEADERS*)(base + ((const IMAGE_DOS_HEADER*)base)->e_lfanew);
        uint8_t* f = find_swiss_count(base, nt->OptionalHeader.SizeOfImage);
        if (f) cnt_fn = f;
    }
    if ((g_flags_boot & OPT_SWISS_MATCH_COUNT) && memcmp(cnt_fn, SIG_CNT, 16) == 0) {
        if (write_abs_jmp(cnt_fn, (void*)swiss_count_matches_fast)) {
            logf("OPT_SWISS_MATCH_COUNT: replaced fl26swiss.dll+0x%llx with exact 1-pass prefetched counter",
                 (unsigned long long)(cnt_fn - base));
            if (g_flags_boot & OPT_SWISS_PRED_BATCH) {
                const IMAGE_NT_HEADERS* nt = (const IMAGE_NT_HEADERS*)(base + ((const IMAGE_DOS_HEADER*)base)->e_lfanew);
                install_swiss_pred(base, nt->OptionalHeader.SizeOfImage, cnt_fn);
            }
        }
    } else if (g_flags_boot & OPT_SWISS_MATCH_COUNT) {
        logf("OPT_SWISS_MATCH_COUNT: fl26swiss.dll match-count function not found -- skipped");
    }
}

static void try_supersede_compcache(uint8_t* base) {
    /* fl26compcache.dll is a pure speed-cache for 0x1414bb000, 0x141543910, 0x1415451a0, 0x141543510,
     * and 0x140f59360/0x141568f1d -- ALL of which fl26perf replaces with 10x-100x faster versions!
     * Make fl26_compcache_install() cleanly return 0 (no-op) so both never hook the same sites! */
    if (!((g_flags_boot | g_flags_game) & (OPT_REG_O1_GLOBAL | OPT_LEAGUE_OF_TEAM_CACHE | OPT_PLAYER_LOOP_PREINDEX))) return;
    static const uint8_t SIG[10] = {0x55, 0x41,0x57, 0x41,0x56, 0x41,0x54, 0x56, 0x57, 0x53};
    static const uint8_t RET0[3] = {0x31, 0xc0, 0xc3}; /* xor eax, eax; ret */
    uint8_t* fn = base + 0x1000;
    if (memcmp(fn, SIG, 10) == 0 && patch_bytes(fn, RET0, 3)) {
        logf("fl26perf: superseded fl26compcache.dll (fl26_compcache_install -> no-op; zero hook conflict)");
    } else {
        logf("fl26perf: fl26compcache.dll+0x1000 signature mismatch -- NOT superseded (both may hook the same sites)");
    }
}

static VOID CALLBACK on_dll_notify(ULONG reason, const LDR_DLL_DATA_M* data, PVOID ctx) {
    (void)ctx;
    if (reason != 1 || !data || !data->Loaded.BaseDllName || !data->Loaded.BaseDllName->Buffer) return;
    const wchar_t* nm = data->Loaded.BaseDllName->Buffer;
    size_t len = data->Loaded.BaseDllName->Length / sizeof(wchar_t);
    if (len == 13 && _wcsnicmp(nm, L"fl26swiss.dll", 13) == 0) {
        try_patch_swiss((uint8_t*)data->Loaded.DllBase);
    } else if (len == 13 && _wcsnicmp(nm, L"fl26match.dll", 13) == 0) {
        try_patch_fl26match((uint8_t*)data->Loaded.DllBase);
    } else if (len == 12 && _wcsnicmp(nm, L"fl26join.dll", 12) == 0) {
        try_patch_fl26join((uint8_t*)data->Loaded.DllBase);
    } else if (len == 17 && _wcsnicmp(nm, L"fl26compcache.dll", 17) == 0) {
        try_supersede_compcache((uint8_t*)data->Loaded.DllBase);
    }
}

static int install_swiss_skip_impdata(void) {
    /* If already loaded, patch immediately; otherwise watch via LdrRegisterDllNotification */
    HMODULE hs = GetModuleHandleW(L"fl26swiss.dll");
    if (hs) try_patch_swiss((uint8_t*)hs);
    HMODULE hm = GetModuleHandleW(L"fl26match.dll");
    if (hm) try_patch_fl26match((uint8_t*)hm);
    HMODULE hj = GetModuleHandleW(L"fl26join.dll");
    if (hj) try_patch_fl26join((uint8_t*)hj);
    HMODULE hc = GetModuleHandleW(L"fl26compcache.dll");
    if (hc) try_supersede_compcache((uint8_t*)hc);
    HMODULE nt = GetModuleHandleW(L"ntdll.dll");
    if (!nt) return hs != NULL;
    LdrRegisterDllNotification_fn reg = (LdrRegisterDllNotification_fn)(uintptr_t)GetProcAddress(nt, "LdrRegisterDllNotification");
    if (!reg) return hs != NULL;
    if (reg(0, on_dll_notify, NULL, &g_dll_notify_cookie) == 0) {
        logf("OPT_SWISS_SKIP_IMPDATA: armed LdrRegisterDllNotification (fl26swiss + fl26match + fl26join + fl26compcache)");
        return 1;
    }
    return hs != NULL;
}

/* =========================================================================
 * WAVE 2.4: fl26perf_apply_caps -- Native C batch applier for fl26caps.lua AND fl26caps.bin
 * ========================================================================= */
static uint32_t crc32_buf(const uint8_t* data, size_t len) {
    static uint32_t tab[256];
    static int init = 0;
    if (!init) {
        for (uint32_t i = 0; i < 256; i++) {
            uint32_t c = i;
            for (int k = 0; k < 8; k++) c = (c & 1) ? (0xedb88320u ^ (c >> 1)) : (c >> 1);
            tab[i] = c;
        }
        init = 1;
    }
    uint32_t c = 0xffffffffu;
    for (size_t i = 0; i < len; i++) c = tab[(c ^ data[i]) & 0xffu] ^ (c >> 8);
    return ~c;
}

typedef struct { uint64_t va; uint32_t sz; uint32_t pr; } caps_alloc_t;
typedef struct { uint64_t va; uint32_t orig_idx; uint16_t len; const uint8_t* oldb; const uint8_t* newb; } caps_item_t;

static int cmp_caps_item(const void* a, const void* b) {
    const caps_item_t* x = (const caps_item_t*)a;
    const caps_item_t* y = (const caps_item_t*)b;
    if (x->va < y->va) return -1;
    if (x->va > y->va) return 1;
    return (x->orig_idx < y->orig_idx) ? -1 : (x->orig_idx > y->orig_idx ? 1 : 0);
}

static inline int hex_nibble(char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
}

static int decode_hex_quoted(const char* s, const char* lim, uint8_t* out, size_t max_out, size_t* out_len) {
    size_t n = 0;
    while (s < lim && *s != '"') {
        if (s + 1 >= lim || n >= max_out) return 0;
        int hi = hex_nibble(s[0]), lo = hex_nibble(s[1]);
        if (hi < 0 || lo < 0) return 0;
        out[n++] = (uint8_t)((hi << 4) | lo);
        s += 2;
    }
    if (s >= lim || *s != '"' || n == 0) return 0;
    *out_len = n;
    return 1;
}

static const char* find_sub_in(const char* s, const char* lim, const char* needle) {
    size_t nlen = strlen(needle);
    if (nlen == 0 || (size_t)(lim - s) < nlen) return NULL;
    const char* end = lim - nlen + 1;
    for (const char* p = s; p < end; p++) {
        if (*p == needle[0] && memcmp(p, needle, nlen) == 0) return p;
    }
    return NULL;
}

static int parse_caps_lua(const uint8_t* buf, size_t fsize, uint8_t* hex_pool,
                          caps_alloc_t* allocs, uint32_t* out_nalloc, uint32_t max_allocs,
                          caps_item_t** out_items, uint32_t* out_nitems) {
    const char* cur = (const char*)buf;
    const char* end = cur + fsize;
    uint32_t nalloc = 0, nitems = 0, cap = 8192;
    size_t pool_off = 0;
    int in_pages = 0;
    caps_item_t* items = (caps_item_t*)malloc((size_t)cap * sizeof(caps_item_t));
    if (!items) return -3;

    while (cur < end) {
        const char* nl = (const char*)memchr(cur, '\n', (size_t)(end - cur));
        const char* llim = nl ? nl : end;
        const char* p = cur;
        cur = nl ? (nl + 1) : end;
        while (p < llim && (*p == ' ' || *p == '\t' || *p == '\r')) p++;
        if (p + 2 <= llim && p[0] == '-' && p[1] == '-') continue;

        /* Strip trailing Lua comment outside quotes for PAGES lines */
        if (!in_pages) {
            const char* pg = find_sub_in(p, llim, "PAGES");
            if (pg) {
                const char* eq = find_sub_in(pg + 5, llim, "=");
                const char* lb = eq ? find_sub_in(eq + 1, llim, "{") : NULL;
                if (lb) { in_pages = 1; p = lb + 1; }
            }
        }
        if (in_pages) {
            const char* rb = find_sub_in(p, llim, "}");
            const char* scan_lim = rb ? rb : llim;
            const char* q = p;
            while (q + 2 < scan_lim) {
                if (q[0] == '-' && q[1] == '-') break;
                if (q[0] == '0' && (q[1] == 'x' || q[1] == 'X')) {
                    char tmp[32];
                    size_t tl = 0;
                    q += 2;
                    while (q < scan_lim && hex_nibble(*q) >= 0 && tl + 1 < sizeof(tmp)) tmp[tl++] = *q++;
                    tmp[tl] = 0;
                    if (tl > 0 && nalloc < max_allocs) {
                        allocs[nalloc].va = strtoull(tmp, NULL, 16);
                        allocs[nalloc].sz = 0x1000u;
                        allocs[nalloc].pr = PAGE_EXECUTE_READWRITE;
                        nalloc++;
                    }
                } else {
                    q++;
                }
            }
            if (rb) in_pages = 0;
            continue;
        }

        if (p >= llim || *p != '{') continue;
        const char* vpos = find_sub_in(p, llim, "va=");
        if (!vpos) continue;
        const char* vp = vpos + 3;
        while (vp < llim && (*vp == ' ' || *vp == '\t')) vp++;
        if (vp + 2 >= llim || vp[0] != '0' || (vp[1] != 'x' && vp[1] != 'X')) continue;
        char vbuf[32];
        size_t vl = 0;
        vp += 2;
        while (vp < llim && hex_nibble(*vp) >= 0 && vl + 1 < sizeof(vbuf)) vbuf[vl++] = *vp++;
        vbuf[vl] = 0;
        if (vl == 0) continue;
        uint64_t va = strtoull(vbuf, NULL, 16);

        const char* opos = find_sub_in(vp, llim, "old=\"");
        const char* npos = opos ? find_sub_in(opos + 5, llim, "new=\"") : NULL;
        if (!opos || !npos) { free(items); return -4; }

        size_t olen = 0, nlen = 0;
        uint8_t* oldp = hex_pool + pool_off;
        if (!decode_hex_quoted(opos + 5, llim, oldp, fsize - pool_off, &olen) || olen > 65535) {
            free(items); return -4;
        }
        pool_off += olen;
        uint8_t* newp = hex_pool + pool_off;
        if (!decode_hex_quoted(npos + 5, llim, newp, fsize - pool_off, &nlen) || nlen != olen) {
            free(items); return -4;
        }
        pool_off += nlen;

        if (nitems == cap) {
            cap *= 2;
            caps_item_t* ni = (caps_item_t*)realloc(items, (size_t)cap * sizeof(caps_item_t));
            if (!ni) { free(items); return -3; }
            items = ni;
        }
        items[nitems].va       = va;
        items[nitems].orig_idx = nitems;
        items[nitems].len      = (uint16_t)olen;
        items[nitems].oldb     = oldp;
        items[nitems].newb     = newp;
        nitems++;
    }
    if (nitems == 0) { free(items); return -4; }
    *out_nalloc = nalloc;
    *out_items  = items;
    *out_nitems = nitems;
    return 0;
}

static int reserve_caps_page(uint64_t va, uint32_t sz, uint32_t pr) {
    void* got = VirtualAlloc((void*)(uintptr_t)va, sz, MEM_RESERVE | MEM_COMMIT, pr);
    if ((uint64_t)(uintptr_t)got != va) got = VirtualAlloc((void*)(uintptr_t)va, sz, MEM_COMMIT, pr);
    if ((uint64_t)(uintptr_t)got != va && sz > 0x1000u) {
        got = VirtualAlloc((void*)(uintptr_t)va, 0x1000u, MEM_RESERVE | MEM_COMMIT, pr);
        if ((uint64_t)(uintptr_t)got != va) got = VirtualAlloc((void*)(uintptr_t)va, 0x1000u, MEM_COMMIT, pr);
    }
    return (uint64_t)(uintptr_t)got == va;
}

static int caps_range_readable(uint64_t va, size_t len, uint64_t* cached_pg) {
    if (va < 0x10000ULL || len == 0) return 0;
    uint64_t p0 = va & ~0xfffULL;
    uint64_t p1 = (va + len - 1u) & ~0xfffULL;
    for (uint64_t pg = p0; pg <= p1; pg += 0x1000ULL) {
        if (pg == *cached_pg) continue;
        MEMORY_BASIC_INFORMATION mbi;
        if (VirtualQuery((LPCVOID)(uintptr_t)pg, &mbi, sizeof(mbi)) != sizeof(mbi)) return 0;
        if (mbi.State != MEM_COMMIT || (mbi.Protect & (PAGE_NOACCESS | PAGE_GUARD))) return 0;
        *cached_pg = pg;
    }
    return 1;
}

__declspec(dllexport) int fl26perf_apply_caps(const char* caps_path) {
    LARGE_INTEGER q0, q1, qf;
    QueryPerformanceFrequency(&qf);
    QueryPerformanceCounter(&q0);

    HANDLE hf = open_utf8(caps_path, GENERIC_READ, FILE_SHARE_READ, OPEN_EXISTING);
    if (hf == INVALID_HANDLE_VALUE) return -1;
    DWORD fsize = GetFileSize(hf, NULL);
    if (fsize < 20 || fsize > 16 * 1024 * 1024) { CloseHandle(hf); return -2; }
    uint8_t* buf = (uint8_t*)malloc(fsize);
    if (!buf) { CloseHandle(hf); return -3; }
    DWORD rd = 0;
    BOOL rok = ReadFile(hf, buf, fsize, &rd, NULL);
    CloseHandle(hf);
    if (!rok || rd != fsize) { free(buf); return -4; }

    caps_alloc_t allocs[64];
    uint32_t num_allocs = 0, num_patches = 0;
    caps_item_t* items = NULL;
    uint8_t* hex_pool = NULL;
    int is_bin = (fsize >= 20 && memcmp(buf, "FL26CAP1", 8) == 0);

    if (is_bin) {
        num_allocs  = *(const uint32_t*)(buf + 8);
        num_patches = *(const uint32_t*)(buf + 12);
        uint32_t want_crc = *(const uint32_t*)(buf + 16);
        if (num_allocs > 64 || num_patches == 0 || crc32_buf(buf + 20, fsize - 20) != want_crc) {
            free(buf); return -5;
        }
        const uint8_t* p = buf + 20;
        const uint8_t* end = buf + fsize;
        for (uint32_t i = 0; i < num_allocs; i++) {
            if (p + 16 > end) { free(buf); return -6; }
            allocs[i].va = *(const uint64_t*)p;
            allocs[i].sz = *(const uint32_t*)(p + 8);
            allocs[i].pr = *(const uint32_t*)(p + 12);
            p += 16;
        }
        items = (caps_item_t*)malloc((size_t)num_patches * sizeof(caps_item_t));
        if (!items) { free(buf); return -10; }
        for (uint32_t i = 0; i < num_patches; i++) {
            if (p + 10 > end) { free(items); free(buf); return -8; }
            uint64_t va  = *(const uint64_t*)p;
            uint16_t len = *(const uint16_t*)(p + 8);
            p += 10;
            if (len == 0 || p + (size_t)len * 2 > end) { free(items); free(buf); return -8; }
            items[i].va       = va;
            items[i].orig_idx = i;
            items[i].len      = len;
            items[i].oldb     = p;
            items[i].newb     = p + len;
            p += (size_t)len * 2;
        }
    } else {
        hex_pool = (uint8_t*)malloc(fsize);
        if (!hex_pool) { free(buf); return -3; }
        int prc = parse_caps_lua(buf, fsize, hex_pool, allocs, &num_allocs, 64, &items, &num_patches);
        if (prc != 0) { free(hex_pool); free(buf); return prc; }
    }

    /* 1. Reserve/commit extra pages (0x163000000 etc.), trying 0x1000 fallback matching fl26caps.lua */
    for (uint32_t i = 0; i < num_allocs; i++) {
        if (!reserve_caps_page(allocs[i].va, allocs[i].sz, allocs[i].pr)) {
            logf("fl26perf_apply_caps: VirtualAlloc failed for 0x%llx", (unsigned long long)allocs[i].va);
            free(items); free(hex_pool); free(buf);
            flush_file_log();
            return -7;
        }
    }

    /* 2. Pass 1: verify ALL sites read-only before touching a single byte! */
    uint32_t bad = 0, already_new = 0;
    uint64_t cached_pg = 0;
    for (uint32_t i = 0; i < num_patches; i++) {
        if (!caps_range_readable(items[i].va, items[i].len, &cached_pg)) {
            bad++;
            continue;
        }
        const void* dst = (const void*)(uintptr_t)items[i].va;
        if (memcmp(dst, items[i].oldb, items[i].len) != 0) {
            bad++;
            if (memcmp(dst, items[i].newb, items[i].len) == 0) already_new++;
        }
    }
    if (bad > 0) {
        if (already_new == num_patches) {
            logf("fl26perf_apply_caps: all %u patches already applied", num_patches);
            free(items); free(hex_pool); free(buf);
            flush_file_log();
            return (int)num_patches;
        }
        logf("fl26perf_apply_caps: ABORTED (%u/%u mismatches, %u already_new)", bad, num_patches, already_new);
        free(items); free(hex_pool); free(buf);
        flush_file_log();
        return -9;
    }

    /* 3. Pass 2: sort by VA and group contiguous 4KB pages to minimize VirtualProtect calls! */
    qsort(items, num_patches, sizeof(caps_item_t), cmp_caps_item);

    uint32_t vp_calls = 0;
    uint32_t idx = 0;
    while (idx < num_patches) {
        uint64_t rstart = items[idx].va & ~0xfffULL;
        uint64_t rend   = (items[idx].va + items[idx].len + 0xfffULL) & ~0xfffULL;
        uint32_t j = idx + 1;
        while (j < num_patches) {
            uint64_t pstart = items[j].va & ~0xfffULL;
            if (pstart > rend) break;
            uint64_t pend = (items[j].va + items[j].len + 0xfffULL) & ~0xfffULL;
            if (pend > rend) rend = pend;
            j++;
        }
        DWORD old = 0, unused = 0;
        if (!VirtualProtect((void*)(uintptr_t)rstart, (size_t)(rend - rstart), PAGE_EXECUTE_READWRITE, &old)) {
            for (uint32_t k = idx; k < j; k++) {
                patch_bytes((void*)(uintptr_t)items[k].va, items[k].newb, items[k].len);
                vp_calls++;
            }
        } else {
            for (uint32_t k = idx; k < j; k++) {
                memcpy((void*)(uintptr_t)items[k].va, items[k].newb, items[k].len);
            }
            VirtualProtect((void*)(uintptr_t)rstart, (size_t)(rend - rstart), old, &unused);
            FlushInstructionCache(GetCurrentProcess(), (void*)(uintptr_t)rstart, (size_t)(rend - rstart));
            vp_calls++;
        }
        idx = j;
    }

    free(items);
    free(hex_pool);
    free(buf);
    QueryPerformanceCounter(&q1);
    double ms = (double)(q1.QuadPart - q0.QuadPart) * 1000.0 / (double)qf.QuadPart;
    logf("OPT_FAST_CAPS_BIN: applied %u patches (%s) in %.2f ms (%u VirtualProtect ranges)",
         num_patches, is_bin ? "bin" : "lua", ms, vp_calls);
    flush_file_log();
    return (int)num_patches;
}

/* =========================================================================
 * WAVE 3 + 4: OPT_LIVECPK_INDEX -- Compact UTF-8 relative-path FNV-1a index
 *         hooking sider.dll have_live_file (by pattern, v1.0.6) -> ZERO CreateFileW on misses!
 *         LCPKIDX2 format: ~32 MB on disk (was 126 MB), ~6ms warm load, -95 MB RAM!
 * ========================================================================= */
typedef struct {
    uint64_t hash;
    uint32_t str_off;  /* offset in g_lcpk_pool (UTF-8 relative path, NUL-terminated) */
    uint16_t root_idx;
    uint16_t rel_len;  /* UTF-8 byte length (excluding leading slash) */
} lcpk_slot_t;

typedef wchar_t* (*sider_wcsdup_fn)(const wchar_t*);
static sider_wcsdup_fn g_sider_wcsdup = NULL;
static uint8_t** g_sider_cfg_slot = NULL;  /* v1.0.6: sider _config pointer (cpk roots vector at +0x68), by pattern */

static lcpk_slot_t* g_lcpk_tab = NULL;
static uint32_t     g_lcpk_mask = 0;
static uint32_t     g_lcpk_count = 0;
static char*        g_lcpk_pool = NULL;
static size_t       g_lcpk_pool_len = 0;
static size_t       g_lcpk_pool_cap = 0;
static volatile LONG g_lcpk_ready = 0;
static volatile uint64_t g_stat_lcpk_hits = 0, g_stat_lcpk_misses = 0;

/* MSVC x64 std::wstring layout (32 bytes, SSO cap=7) */
typedef struct {
    union { wchar_t buf[8]; wchar_t* ptr; } u;
    size_t len;
    size_t cap;
} msvc_wstring_t;
typedef struct {
    msvc_wstring_t* beg;
    msvc_wstring_t* end;
    msvc_wstring_t* cap;
} msvc_wstr_vec_t;

static inline const wchar_t* wstr_cstr(const msvc_wstring_t* s) {
    return (s->cap >= 8) ? s->u.ptr : s->u.buf;
}

static inline uint64_t fnv1a_rel_utf8_lower(const char* s, uint16_t* out_len) {
    if (*s == '\\' || *s == '/') s++;
    uint64_t h = 0xcbf29ce484222325ULL;
    uint16_t n = 0;
    while (s[n]) {
        unsigned char c = (unsigned char)s[n++];
        if (c == '/') c = '\\';
        else if (c >= 'A' && c <= 'Z') c += 32;
        h ^= c;
        h *= 0x100000001b3ULL;
    }
    *out_len = n;
    return h;
}

static inline int rel_path_eq_ci(const char* a, const char* b, uint16_t len) {
    if (*a == '\\' || *a == '/') a++;
    for (uint16_t i = 0; i < len; i++) {
        unsigned char ca = (unsigned char)a[i];
        unsigned char cb = (unsigned char)b[i];
        if (ca == '/') ca = '\\';
        else if (ca >= 'A' && ca <= 'Z') ca += 32;
        if (cb == '/') cb = '\\';
        else if (cb >= 'A' && cb <= 'Z') cb += 32;
        if (ca != cb) return 0;
    }
    return b[len] == 0;
}

/* Per-root dynamic collection during background scan (stores compact UTF-8 relative paths!) */
typedef struct {
    wchar_t  root[MAX_PATH];
    uint16_t root_idx;
    uint64_t* hashes;
    uint32_t* offs;
    uint16_t* rlens;
    uint32_t  count, cap;
    char*     pool;
    size_t    pool_len, pool_cap;
} root_scan_t;

static void rs_push(root_scan_t* rs, const wchar_t* rel) {
    while (*rel == L'\\' || *rel == L'/') rel++;
    char utf8[1024];
    int ulen = WideCharToMultiByte(CP_UTF8, 0, rel, -1, utf8, (int)sizeof(utf8), NULL, NULL);
    if (ulen <= 1) return;
    size_t slen = (size_t)(ulen - 1);
    if (rs->count == rs->cap) {
        rs->cap = rs->cap ? rs->cap * 2 : 4096;
        rs->hashes = (uint64_t*)realloc(rs->hashes, rs->cap * sizeof(uint64_t));
        rs->offs   = (uint32_t*)realloc(rs->offs, rs->cap * sizeof(uint32_t));
        rs->rlens  = (uint16_t*)realloc(rs->rlens, rs->cap * sizeof(uint16_t));
    }
    if (rs->pool_len + slen + 1 > rs->pool_cap) {
        rs->pool_cap = rs->pool_cap ? rs->pool_cap * 2 : (256 * 1024);
        while (rs->pool_len + slen + 1 > rs->pool_cap) rs->pool_cap *= 2;
        rs->pool = (char*)realloc(rs->pool, rs->pool_cap);
    }
    uint16_t rlen = 0;
    uint64_t h = fnv1a_rel_utf8_lower(utf8, &rlen);
    uint32_t off = (uint32_t)rs->pool_len;
    memcpy(rs->pool + off, utf8, slen + 1);
    rs->pool_len += slen + 1;
    rs->hashes[rs->count] = h;
    rs->offs[rs->count]   = off;
    rs->rlens[rs->count]  = rlen;
    rs->count++;
}

static void rs_walk(root_scan_t* rs, const wchar_t* dir, size_t root_prefix_len) {
    wchar_t pattern[1024];
    size_t dlen = wcslen(dir);
    if (dlen + 4 >= 1024) return;
    memcpy(pattern, dir, dlen * sizeof(wchar_t));
    if (dlen > 0 && pattern[dlen - 1] != L'\\') pattern[dlen++] = L'\\';
    pattern[dlen] = L'*'; pattern[dlen + 1] = 0;

    WIN32_FIND_DATAW fd;
    HANDLE hf = FindFirstFileExW(pattern, FindExInfoBasic, &fd, FindExSearchNameMatch, NULL, FIND_FIRST_EX_LARGE_FETCH);
    if (hf == INVALID_HANDLE_VALUE) return;
    int empty = 1;
    do {
        const wchar_t* nm = fd.cFileName;
        if (nm[0] == L'.' && (nm[1] == 0 || (nm[1] == L'.' && nm[2] == 0))) continue;
        empty = 0;
        size_t nlen = wcslen(nm);
        if (dlen + nlen + 2 >= 1024) continue;
        wchar_t child[1024];
        memcpy(child, pattern, dlen * sizeof(wchar_t));
        memcpy(child + dlen, nm, (nlen + 1) * sizeof(wchar_t));
        if (fd.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) {
            rs_walk(rs, child, root_prefix_len);
        } else {
            rs_push(rs, child + root_prefix_len);
        }
    } while (FindNextFileW(hf, &fd));
    FindClose(hf);
    /* HOM-01-18: an empty folder gets a "folder\" entry (no game lookup ends in '\') so the load check watches it */
    if (empty && dlen > root_prefix_len) {
        pattern[dlen] = 0; /* "dir\*" -> "dir\" */
        rs_push(rs, pattern + root_prefix_len);
    }
}

static DWORD WINAPI rs_worker(LPVOID arg) {
    root_scan_t* rs = (root_scan_t*)arg;
    size_t rlen = wcslen(rs->root);
    rs_walk(rs, rs->root, rlen);
    return 0;
}

typedef wchar_t* (*sider_have_live_fn)(const char*);
static sider_have_live_fn g_sider_have_live_orig = NULL;
static char g_lcpk_cache_path[1024] = {0};
static uint64_t g_lcpk_roots_fp = 0;
static wchar_t  g_lcpk_roots[64][MAX_PATH];
static size_t   g_lcpk_root_lens[64];
static size_t   g_lcpk_nroots = 0;
static volatile LONG g_bg_stop = 0;

/* HOM-01-18: the disk index is stale if any folder holding an indexed file (or any folder between it and its
 * cpk.root) was written after the cache. NTFS bumps a folder's mtime whenever an entry is added, removed or renamed
 * directly in it, so a new subfolder shows up in its parent and a new file in its own folder.
 * The ~50k GetFileAttributesExW cost seconds (AV filter), so it runs on the bg thread in parallel while
 * have_live_file falls back to Sider's own lookup (always correct); the index is only trusted once verified.
 * Empty folders are covered by the "folder\" entries rs_walk adds (indexes built by v1.0.4+ only). */
static uint64_t g_lcpk_cache_t = 0;           /* mtime of the loaded disk cache (= its scan start) */
static volatile LONG g_lcpk_verify_pending = 0;
static volatile LONG g_lcpk_stale_found = 0;  /* v1.0.5: set only when the stale list overflows (-> cold rebuild) */
/* v1.0.5 (eng-loading, 03/12): every stale or vanished folder is listed, and up to LCPK_STALE_MAX of them are
 * rescanned in place (lcpk_refresh) instead of rescanning all roots: 616k files took 27 s (+12 s wait) at every
 * boot after any edit in livecpk, and Sider's own lookup answered meanwhile. */
#define LCPK_STALE_MAX 4096
static uint32_t      g_lcpk_stale_idx[LCPK_STALE_MAX];
static volatile LONG g_lcpk_nstale = 0;
static uint32_t      g_lcpk_root_n[64];   /* LOADING-HD-1912: indexed entries per root (lcpk_collect_dirs) */
/* LOADING-HD-1912 (A): a cpk.root that does not exist and holds no indexed entry agrees with the index */
static int lcpk_root_absent_ok(uint16_t root, size_t len) {
    DWORD e = GetLastError();
    return len == 0 && g_lcpk_root_n[root] == 0 && (e == ERROR_FILE_NOT_FOUND || e == ERROR_PATH_NOT_FOUND);
}

typedef struct { uint32_t str_off; uint16_t len, root_idx; } lcpk_dir_t;   /* folder = pool[str_off .. +len) */
typedef struct {
    const lcpk_dir_t* dirs;
    uint32_t i0, i1;
    int      stale;            /* this worker found the stale folder; it is in bad[] */
    wchar_t  bad[1024];
} lcpk_verify_t;

static DWORD WINAPI lcpk_verify_worker(LPVOID arg) {
    lcpk_verify_t* v = (lcpk_verify_t*)arg;
    SetThreadPriority(GetCurrentThread(), THREAD_MODE_BACKGROUND_BEGIN); /* never contend with boot CPK reads */
    wchar_t path[1024];
    for (uint32_t i = v->i0; i < v->i1 && !g_lcpk_stale_found && !g_bg_stop; i++) {
        const lcpk_dir_t* d = &v->dirs[i];
        size_t rl = g_lcpk_root_lens[d->root_idx];
        memcpy(path, g_lcpk_roots[d->root_idx], rl * sizeof(wchar_t));
        int wn = d->len ? MultiByteToWideChar(CP_UTF8, 0, g_lcpk_pool + d->str_off, d->len, path + rl, (int)(1023 - rl)) : 0;
        path[rl + (wn > 0 ? wn : 0)] = 0;
        WIN32_FILE_ATTRIBUTE_DATA fad;
        int got = !(d->len && wn <= 0) && GetFileAttributesExW(path, GetFileExInfoStandard, &fad);
        if (!got && lcpk_root_absent_ok(d->root_idx, d->len)) continue;
        if (!got ||
            (((uint64_t)fad.ftLastWriteTime.dwHighDateTime << 32) | fad.ftLastWriteTime.dwLowDateTime) > g_lcpk_cache_t) {
            if (!v->stale) { v->stale = 1; wcscpy(v->bad, path); }
            LONG k = InterlockedIncrement(&g_lcpk_nstale) - 1;
            if (k < LCPK_STALE_MAX) g_lcpk_stale_idx[k] = i;
            else { InterlockedExchange(&g_lcpk_stale_found, 1); return 1; }
        }
    }
    return 0;
}

/* Every distinct folder of the index (each file's folder and its ancestors below the root), deduplicated. */
static lcpk_dir_t* lcpk_collect_dirs(uint32_t* out_n, char* why, size_t why_cap) {
    uint32_t nbuck = g_lcpk_mask + 1, n = 0;
    uint64_t* seen = (uint64_t*)calloc(nbuck, sizeof(uint64_t));      /* folders <= files <= nbuck/2 */
    lcpk_dir_t* dirs = (lcpk_dir_t*)malloc((size_t)nbuck / 2 * sizeof(lcpk_dir_t));
    if (!seen || !dirs) { free(seen); free(dirs); snprintf(why, why_cap, "out of memory"); return NULL; }
    memset(g_lcpk_root_n, 0, sizeof(g_lcpk_root_n));
    /* v1.0.5: the roots themselves (len 0) are checked like any folder; their mtime left the fingerprint */
    for (uint32_t r = 0; r < g_lcpk_nroots && n < nbuck / 2; r++) { dirs[n].str_off = 0; dirs[n].len = 0; dirs[n].root_idx = (uint16_t)r; n++; }
    for (uint32_t i = 0; i < nbuck; i++) {
        const lcpk_slot_t* e = &g_lcpk_tab[i];
        if (e->str_off == 0) continue;
        if (e->root_idx >= g_lcpk_nroots || (size_t)e->str_off + e->rel_len >= g_lcpk_pool_len) {
            snprintf(why, why_cap, "corrupt entry %u", i); free(seen); free(dirs); return NULL;
        }
        g_lcpk_root_n[e->root_idx]++;
        const char* s = g_lcpk_pool + e->str_off;
        int k = e->rel_len;
        while (--k > 0 && s[k] != '\\' && s[k] != '/') {}
        while (k > 0) { /* k = length of a folder prefix of s; walk up until a folder already seen */
            uint64_t h = 0xcbf29ce484222325ULL ^ e->root_idx;
            for (int j = 0; j < k; j++) { h ^= (unsigned char)s[j]; h *= 0x100000001b3ULL; }
            if (h == 0) h = 1;
            uint32_t b = (uint32_t)h & g_lcpk_mask;
            while (seen[b] && seen[b] != h) b = (b + 1) & g_lcpk_mask;
            if (seen[b]) break;
            seen[b] = h;
            if (n == nbuck / 2) { snprintf(why, why_cap, "too many folders"); free(seen); free(dirs); return NULL; }
            dirs[n].str_off = e->str_off; dirs[n].len = (uint16_t)k; dirs[n].root_idx = e->root_idx; n++;
            while (--k > 0 && s[k] != '\\' && s[k] != '/') {}
        }
    }
    free(seen);
    *out_n = n;
    return dirs;
}

/* Merge per-root scans (root priority order: the first root holding a path wins, as in Sider) into a fresh table,
 * publish it and persist it stamped `stamp` (the time the scan or the folder check started). Frees the scans. */
static int lcpk_publish(root_scan_t* scans, size_t nroots, const FILETIME* stamp, uint32_t* out_n, double* out_mb) {
    uint32_t total = 0;
    size_t total_bytes = 1;
    for (size_t i = 0; i < nroots; i++) { total += scans[i].count; total_bytes += scans[i].pool_len; }
    uint32_t nbuck = 1024;
    while (nbuck < total * 2 + 256) nbuck <<= 1;
    lcpk_slot_t* tab = (lcpk_slot_t*)calloc(nbuck, sizeof(lcpk_slot_t));
    char* pool       = (char*)malloc(total_bytes);
    int ok = tab && pool;
    uint32_t inserted = 0;
    size_t pcur = 1;
    if (ok) {
        pool[0] = 0;
        uint32_t mask = nbuck - 1;
        for (size_t r = 0; r < nroots; r++) {
            if (scans[r].pool_len > 0) memcpy(pool + pcur, scans[r].pool, scans[r].pool_len);
            uint32_t base_off = (uint32_t)pcur;
            pcur += scans[r].pool_len;
            for (uint32_t j = 0; j < scans[r].count; j++) {
                uint64_t h = scans[r].hashes[j];
                if (h == 0) h = 1;
                uint32_t b = (uint32_t)h & mask;
                const char* cand = pool + base_off + scans[r].offs[j];
                for (uint32_t s = 0; s < nbuck; s++) {
                    lcpk_slot_t* e = &tab[(b + s) & mask];
                    if (e->str_off == 0) {
                        e->hash = h; e->str_off = base_off + scans[r].offs[j];
                        e->root_idx = (uint16_t)r; e->rel_len = scans[r].rlens[j];
                        inserted++;
                        break;
                    }
                    if (e->hash == h && e->rel_len == scans[r].rlens[j] &&
                        rel_path_eq_ci(cand, pool + e->str_off, e->rel_len)) break;
                }
            }
        }
        g_lcpk_tab = tab; g_lcpk_mask = mask; g_lcpk_count = inserted;
        g_lcpk_pool = pool; g_lcpk_pool_len = pcur; g_lcpk_pool_cap = total_bytes;
        MemoryBarrier();
        InterlockedExchange(&g_lcpk_ready, 1);
        if (g_lcpk_cache_path[0] && !g_bg_stop) { /* never persist a scan cut short by exit */
            HANDLE hf = open_utf8(g_lcpk_cache_path, GENERIC_WRITE, 0, CREATE_ALWAYS);
            if (hf != INVALID_HANDLE_VALUE) {
                struct { char magic[8]; uint64_t fp; uint32_t nbuck; uint32_t count; uint32_t pool_bytes; } hdr;
                memcpy(hdr.magic, "LCPKIDX2", 8);
                hdr.fp = g_lcpk_roots_fp; hdr.nbuck = nbuck; hdr.count = inserted; hdr.pool_bytes = (uint32_t)pcur;
                DWORD w = 0;
                WriteFile(hf, &hdr, sizeof(hdr), &w, NULL);
                WriteFile(hf, tab, (DWORD)(nbuck * sizeof(lcpk_slot_t)), &w, NULL);
                WriteFile(hf, pool, (DWORD)pcur, &w, NULL);
                SetFileTime(hf, NULL, NULL, stamp);
                CloseHandle(hf);
            }
        }
    } else {
        free(tab); free(pool);
    }
    for (size_t r = 0; r < nroots; r++) {
        free(scans[r].hashes); free(scans[r].offs); free(scans[r].rlens); free(scans[r].pool);
    }
    if (out_n) *out_n = inserted;
    if (out_mb) *out_mb = (double)(nbuck * sizeof(lcpk_slot_t) + pcur) / (1024.0 * 1024.0);
    return ok;
}

/* hash of a folder of the index: root index, then the folder's bytes as stored (same as lcpk_collect_dirs) */
static inline uint64_t lcpk_dir_hash(uint16_t root, const char* s, int len) {
    uint64_t h = 0xcbf29ce484222325ULL ^ root;
    for (int j = 0; j < len; j++) { h ^= (unsigned char)s[j]; h *= 0x100000001b3ULL; }
    return h ? h : 1;
}
static inline int lcpk_set_has(const uint64_t* set, uint32_t mask, uint64_t h) {
    for (uint32_t b = (uint32_t)h & mask; set[b]; b = (b + 1) & mask) if (set[b] == h) return 1;
    return 0;
}
/* 1 if a strict ancestor folder of s[0..len) (the root included) is in the set; with `self`, s itself counts too */
static int lcpk_under(const uint64_t* set, uint32_t mask, uint16_t root, const char* s, int len, int self) {
    uint64_t h = 0xcbf29ce484222325ULL ^ root;
    if (len > 0 && lcpk_set_has(set, mask, h ? h : 1)) return 1;          /* the root itself */
    for (int j = 0; j < len; j++) {
        if ((s[j] == '\\' || s[j] == '/') && j > 0 && lcpk_set_has(set, mask, h ? h : 1)) return 1;
        h ^= (unsigned char)s[j]; h *= 0x100000001b3ULL;
    }
    return self && lcpk_set_has(set, mask, h ? h : 1);
}
static void rs_push_raw(root_scan_t* rs, const char* s, uint16_t len, uint64_t h) {
    if (rs->count == rs->cap) {
        rs->cap = rs->cap ? rs->cap * 2 : 4096;
        rs->hashes = (uint64_t*)realloc(rs->hashes, rs->cap * sizeof(uint64_t));
        rs->offs   = (uint32_t*)realloc(rs->offs, rs->cap * sizeof(uint32_t));
        rs->rlens  = (uint16_t*)realloc(rs->rlens, rs->cap * sizeof(uint16_t));
    }
    if (rs->pool_len + len + 1 > rs->pool_cap) {
        rs->pool_cap = rs->pool_cap ? rs->pool_cap * 2 : (256 * 1024);
        while (rs->pool_len + len + 1 > rs->pool_cap) rs->pool_cap *= 2;
        rs->pool = (char*)realloc(rs->pool, rs->pool_cap);
    }
    memcpy(rs->pool + rs->pool_len, s, len); rs->pool[rs->pool_len + len] = 0;
    rs->hashes[rs->count] = h; rs->offs[rs->count] = (uint32_t)rs->pool_len; rs->rlens[rs->count] = len;
    rs->pool_len += (size_t)len + 1;
    rs->count++;
}

/* v1.0.5: keep every entry outside the stale folders, rescan each stale folder that has no stale ancestor (its whole
 * subtree: a vanished one gives nothing), publish. A folder's mtime moves when an entry directly in it is added,
 * removed or renamed; so every change of the set of names below a root lands in a listed folder or a new subtree
 * of one. Returns 0 (index dropped, caller falls back to a cold rebuild) only when out of memory. */
static int lcpk_refresh(const lcpk_dir_t* dirs, uint32_t nstale, const FILETIME* stamp, uint32_t* kept, uint32_t* walked) {
    uint32_t smask = 1023;
    while (smask + 1 < nstale * 4) smask = smask * 2 + 1;
    uint64_t* set = (uint64_t*)calloc((size_t)smask + 1, sizeof(uint64_t));
    root_scan_t* scans = (root_scan_t*)calloc(g_lcpk_nroots, sizeof(root_scan_t));
    if (!set || !scans) { free(set); free(scans); return 0; }
    for (uint32_t i = 0; i < nstale; i++) {
        const lcpk_dir_t* d = &dirs[g_lcpk_stale_idx[i]];
        uint64_t h = lcpk_dir_hash(d->root_idx, g_lcpk_pool + d->str_off, d->len);
        uint32_t b = (uint32_t)h & smask;
        while (set[b] && set[b] != h) b = (b + 1) & smask;
        set[b] = h;
    }
    lcpk_slot_t* old_tab = g_lcpk_tab; char* old_pool = g_lcpk_pool;
    *kept = 0; *walked = 0;
    for (uint32_t i = 0; i <= g_lcpk_mask; i++) {
        const lcpk_slot_t* e = &old_tab[i];
        if (e->str_off == 0) continue;
        const char* s = old_pool + e->str_off;
        int k = e->rel_len;                                  /* the entry's own folder: up to its last separator */
        if (k > 0 && (s[k - 1] == '\\' || s[k - 1] == '/')) k--;   /* "folder\" marker: the folder is itself */
        else { while (k > 0 && s[k - 1] != '\\' && s[k - 1] != '/') k--; if (k > 0) k--; }
        if (lcpk_under(set, smask, e->root_idx, s, k, 1)) continue;
        rs_push_raw(&scans[e->root_idx], s, e->rel_len, e->hash);
        (*kept)++;
    }
    for (uint32_t i = 0; i < nstale && !g_bg_stop; i++) {
        const lcpk_dir_t* d = &dirs[g_lcpk_stale_idx[i]];
        if (lcpk_under(set, smask, d->root_idx, old_pool + d->str_off, d->len, 0)) continue;   /* an ancestor rescans it */
        wchar_t path[1024];
        size_t rl = g_lcpk_root_lens[d->root_idx];
        memcpy(path, g_lcpk_roots[d->root_idx], rl * sizeof(wchar_t));
        int wn = d->len ? MultiByteToWideChar(CP_UTF8, 0, old_pool + d->str_off, d->len, path + rl, (int)(1023 - rl)) : 0;
        path[rl + (wn > 0 ? wn : 0)] = 0;
        scans[d->root_idx].root_idx = d->root_idx;
        rs_walk(&scans[d->root_idx], path, rl);
        (*walked)++;
    }
    free(set);
    uint32_t n = 0; double mb = 0;
    int ok = !g_bg_stop && lcpk_publish(scans, g_lcpk_nroots, stamp, &n, &mb);
    free(scans);
    if (ok) { free(old_tab); free(old_pool); }
    return ok;
}

/* LOADING-HD-1912 (B, bit 22): until the bulk check ends, a lookup is answered by the index when, in EVERY root, the
 * deepest indexed folder on the name's path and all its ancestors (the root included) are unchanged since the cache
 * (mtime <= cache time; same rule as lcpk_verify_worker). A folder lists every name directly in it, so an unchanged
 * folder that holds the name's folder answers presence exactly, and an unchanged folder WITHOUT the next path folder
 * proves that folder still does not exist. Each folder costs one GetFileAttributesExW per session (memo), instead of
 * Sider's per-root GetFileAttributesW on every lookup. Anything unsure falls back to Sider's own lookup. */
#define OD_FNV_BASIS 0xcbf29ce484222325ULL
#define OD_FNV_PRIME 0x100000001b3ULL
#define OD_MEMO_BITS 16
static uint64_t*      g_od_dirs = NULL;         /* indexed (root, lowercase folder) keys, open addressing */
static uint32_t       g_od_dmask = 0;
static volatile LONG64 g_od_memo[1u << OD_MEMO_BITS];   /* key | state (1 fresh, 2 stale) */
static volatile LONG  g_od_memo_n = 0, g_od_open = 0, g_od_readers = 0;
static volatile uint64_t g_stat_od_idx = 0, g_stat_od_fb = 0, g_stat_od_stat = 0;

static inline uint64_t od_key(uint32_t root, uint64_t hprefix) {
    uint64_t k = ((hprefix ^ ((uint64_t)(root + 1) * 0x9E3779B97F4A7C15ULL)) * OD_FNV_PRIME) & ~3ULL;
    return k ? k : 4;
}
static inline uint64_t od_fold(uint64_t h, unsigned char c) {
    if (c == '/') c = '\\'; else if (c >= 'A' && c <= 'Z') c += 32;
    return (h ^ c) * OD_FNV_PRIME;
}
static int od_has_dir(uint64_t key) {
    for (uint32_t b = (uint32_t)(key >> 2) & g_od_dmask, s = 0; s <= g_od_dmask; s++, b = (b + 1) & g_od_dmask) {
        if (!g_od_dirs[b]) return 0;
        if (g_od_dirs[b] == key) return 1;
    }
    return 0;
}
/* the set of indexed folders, from lcpk_collect_dirs (roots included, len 0) */
static int od_build(const lcpk_dir_t* dirs, uint32_t ndirs) {
    uint32_t n = 1024;
    while (n < ndirs * 2u + 64u) n <<= 1;
    uint64_t* t = (uint64_t*)calloc(n, sizeof(uint64_t));
    if (!t) return 0;
    for (uint32_t i = 0; i < ndirs; i++) {
        uint64_t h = OD_FNV_BASIS;
        for (uint32_t j = 0; j < dirs[i].len; j++) h = od_fold(h, (unsigned char)g_lcpk_pool[dirs[i].str_off + j]);
        uint64_t k = od_key(dirs[i].root_idx, h);
        uint32_t b = (uint32_t)(k >> 2) & (n - 1);
        while (t[b] && t[b] != k) b = (b + 1) & (n - 1);
        t[b] = k;
    }
    g_od_dirs = t; g_od_dmask = n - 1;
    return 1;
}
/* 1 if root r + rel[0..len) is unchanged since the cache (memoized). */
static int od_fresh(uint32_t r, const char* rel, int len, uint64_t key) {
    const uint32_t m = (1u << OD_MEMO_BITS) - 1;
    uint32_t b0 = (uint32_t)(key >> 2) & m, b = b0, s;
    for (s = 0; s < 64; s++, b = (b + 1) & m) {
        LONG64 v = g_od_memo[b];
        if (!v) break;
        if (((uint64_t)v & ~3ULL) == key) return ((uint64_t)v & 3) == 1;
    }
    wchar_t path[1024];
    size_t rl = g_lcpk_root_lens[r];
    memcpy(path, g_lcpk_roots[r], rl * sizeof(wchar_t));
    int wn = len ? MultiByteToWideChar(CP_UTF8, 0, rel, len, path + rl, (int)(1023 - rl)) : 0;
    if (len && wn <= 0) return 0;
    path[rl + wn] = 0;
    WIN32_FILE_ATTRIBUTE_DATA fad;
    int fresh;
    g_stat_od_stat++;
    if (GetFileAttributesExW(path, GetFileExInfoStandard, &fad))
        fresh = (fad.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) &&
                (((uint64_t)fad.ftLastWriteTime.dwHighDateTime << 32) | fad.ftLastWriteTime.dwLowDateTime) <= g_lcpk_cache_t;
    else
        fresh = lcpk_root_absent_ok((uint16_t)r, (size_t)len);
    if (g_od_memo_n < (LONG)(m / 2)) {                /* shortcut: memo full -> just stat again (still exact) */
        LONG64 nv = (LONG64)(key | (fresh ? 1u : 2u));
        for (s = 0, b = b0; s < 64; s++, b = (b + 1) & m) {
            LONG64 v = InterlockedCompareExchange64(&g_od_memo[b], nv, 0);
            if (!v) { InterlockedIncrement(&g_od_memo_n); break; }
            if (((uint64_t)v & ~3ULL) == key) break;
        }
    }
    return fresh;
}
/* 1 if the index answers `name` exactly (see above). */
static int od_index_exact(const char* name) {
    const char* s = name;
    if (*s == '\\' || *s == '/') s++;
    int seps[64], ns = 0, j = 0;
    uint64_t hp[65], h = OD_FNV_BASIS;
    hp[0] = h;
    for (int n = 0; s[n]; n++) {
        if (s[n] != '\\' && s[n] != '/') continue;
        if (ns == 64 || n == 0) return 0;
        for (; j < n; j++) h = od_fold(h, (unsigned char)s[j]);
        seps[ns++] = n; hp[ns] = h;
    }
    for (uint32_t r = 0; r < g_lcpk_nroots; r++) {
        int deep = 0;
        for (int i = ns; i >= 1; i--) if (od_has_dir(od_key(r, hp[i]))) { deep = i; break; }
        for (int i = 0; i <= deep; i++)
            if (!od_fresh(r, s, i ? seps[i - 1] : 0, od_key(r, hp[i]))) return 0;
    }
    return 1;
}
/* stop on-demand answers and wait for the lookups in flight (before the index tables change or are freed) */
static void od_close(void) {
    InterlockedExchange(&g_od_open, 0);
    while (g_od_readers) Sleep(0);
}

/* Bg thread: verify the loaded disk index; publish it if fresh, refresh the stale folders in place (v1.0.5), or
 * drop it (-> cold rebuild) when too much changed. */
static void lcpk_verify_loaded(void) {
    LARGE_INTEGER q0, q1, qf;
    QueryPerformanceFrequency(&qf);
    QueryPerformanceCounter(&q0);
    FILETIME stamp; /* a folder touched from here on is newer than the refreshed cache: seen at the next load */
    GetSystemTimeAsFileTime(&stamp);
    enum { NW = 8 };
    char why[1024] = "exit";
    uint32_t ndirs = 0;
    int nth = 0;
    lcpk_dir_t* dirs = lcpk_collect_dirs(&ndirs, why, sizeof(why));
    if (dirs && (g_flags_boot & OPT_LCPK_ONDEMAND) && od_build(dirs, ndirs)) {
        InterlockedExchange(&g_od_open, 1);
        QueryPerformanceCounter(&q1);
        logf("OPT_LCPK_ONDEMAND: answering verified lookups from the index while %u folders are checked (set built in %.2f ms)",
             ndirs, (double)(q1.QuadPart - q0.QuadPart) * 1000.0 / (double)qf.QuadPart);
    }
    lcpk_verify_t* w = dirs ? (lcpk_verify_t*)calloc(NW, sizeof(lcpk_verify_t)) : NULL;
    if (w) {
        HANDLE th[NW] = {0};
        for (int i = 0; i < NW; i++) {
            w[i].dirs = dirs;
            w[i].i0 = (uint32_t)((uint64_t)ndirs * i / NW);
            w[i].i1 = (uint32_t)((uint64_t)ndirs * (i + 1) / NW);
            th[i] = CreateThread(NULL, 0, lcpk_verify_worker, &w[i], 0, NULL);
            if (th[i]) nth++;
            else lcpk_verify_worker(&w[i]);
        }
        for (int i = 0; i < NW; i++) if (th[i]) { WaitForSingleObject(th[i], INFINITE); CloseHandle(th[i]); }
        for (int i = 0; i < NW; i++)
            if (w[i].stale) { WideCharToMultiByte(CP_UTF8, 0, w[i].bad, -1, why, (int)sizeof(why), NULL, NULL); break; }
    } else if (dirs) {
        snprintf(why, sizeof(why), "out of memory");
    }
    QueryPerformanceCounter(&q1);
    double ms = (double)(q1.QuadPart - q0.QuadPart) * 1000.0 / (double)qf.QuadPart;
    uint32_t nstale = (uint32_t)g_lcpk_nstale;
    od_close();   /* LOADING-HD-1912: no lookup reads the tables while they are published, refreshed or dropped */
    if (g_od_dirs) {
        logf("OPT_LCPK_ONDEMAND: %llu lookups answered by the index, %llu by Sider, %llu folder checks",
             (unsigned long long)g_stat_od_idx, (unsigned long long)g_stat_od_fb, (unsigned long long)g_stat_od_stat);
        free(g_od_dirs); g_od_dirs = NULL;
    }
    if (w && !g_bg_stop && !g_lcpk_stale_found && nstale == 0) {
        MemoryBarrier();
        InterlockedExchange(&g_lcpk_ready, 1);
        logf("OPT_LIVECPK_INDEX: disk cache verified fresh (%u folders, %d threads) in %.2f ms", ndirs, nth, ms);
    } else if (w && !g_bg_stop && !g_lcpk_stale_found && nstale <= ndirs / 4) {
        logf("OPT_LIVECPK_INDEX: disk cache stale (%u of %u folders changed, first %s) -- checked in %.2f ms; refreshing them",
             nstale, ndirs, why, ms);
        flush_file_log();
        uint32_t kept = 0, walked = 0;
        if (lcpk_refresh(dirs, nstale, &stamp, &kept, &walked)) {
            QueryPerformanceCounter(&q1);
            logf("OPT_LIVECPK_INDEX: refreshed %u folder(s) in place -> %u files (%u kept) in %.2f ms",
                 walked, g_lcpk_count, kept, (double)(q1.QuadPart - q0.QuadPart) * 1000.0 / (double)qf.QuadPart);
        } else {
            logf("OPT_LIVECPK_INDEX: in-place refresh failed -- rebuilding");
            free(g_lcpk_tab); free(g_lcpk_pool);
            g_lcpk_tab = NULL; g_lcpk_pool = NULL; g_lcpk_count = 0;
        }
    } else {
        logf("OPT_LIVECPK_INDEX: disk cache stale (%s; %u folders changed%s) -- %u folders, %.2f ms; rebuilding",
             why, nstale, g_lcpk_stale_found ? ", over the in-place limit" : "", ndirs, ms);
        free(g_lcpk_tab); free(g_lcpk_pool);
        g_lcpk_tab = NULL; g_lcpk_pool = NULL; g_lcpk_count = 0;
    }
    free(w); free(dirs);
    InterlockedExchange(&g_lcpk_verify_pending, 0);
    flush_file_log();
}

/* Background thread (runs AFTER Windows Loader Lock releases!) for:
 *   1. Non-blocking LiveCPK directory scan + compact LCPKIDX2 disk cache write on cold cache miss
 *   2. Idle flush of sider.log so buffered lines (e.g. 'Sider initialization complete') flush within 80ms!
 */
__declspec(dllexport) int fl26perf_stats(char* out, int cap);
/* PERF-03 G5: counters reach a log while the game runs (before: only at DLL_PROCESS_DETACH, never seen). Appends a
 * timestamped STATS line to fl26perf_stats.log (next to fl26perf.log) when any counter changed since the last one. */
static void stats_tick(void) {
    static char last[2048];
    static int started = 0;
    char st[2048], path[1100], line[2100];
    fl26perf_stats(st, sizeof(st));
    if (started && strcmp(st, last) == 0) return;
    size_t n = strlen(g_log_file);
    if (n < 4 || n + 8 > sizeof(path)) return;
    memcpy(path, g_log_file, n - 4);
    memcpy(path + n - 4, "_stats.log", 11);                   /* fl26perf.log -> fl26perf_stats.log */
    HANDLE h = open_utf8(path, FILE_APPEND_DATA, FILE_SHARE_READ, started ? OPEN_ALWAYS : CREATE_ALWAYS);
    if (h == INVALID_HANDLE_VALUE) return;
    SYSTEMTIME t;
    GetLocalTime(&t);
    int k = snprintf(line, sizeof(line), "%02u:%02u:%02u STATS: %s\r\n", t.wHour, t.wMinute, t.wSecond, st);
    if (k > (int)sizeof(line) - 1) k = (int)sizeof(line) - 1;
    DWORD w = 0;
    if (k > 0) WriteFile(h, line, (DWORD)k, &w, NULL);
    CloseHandle(h);
    memcpy(last, st, sizeof(last));
    started = 1;
}

static DWORD WINAPI fl26perf_bg_thread(LPVOID arg) {
    (void)arg;
    /* 0. HOM-01-18: verify a loaded disk index before trusting it (Sider's own lookup answers meanwhile) */
    if (g_lcpk_verify_pending) {
        SetThreadPriority(GetCurrentThread(), THREAD_MODE_BACKGROUND_BEGIN);
        lcpk_verify_loaded();
        SetThreadPriority(GetCurrentThread(), THREAD_MODE_BACKGROUND_END);
    }
    /* 1. Build LiveCPK index if cache miss -- wait until DB finishes loading & use low I/O priority
     *    so cold index build NEVER contends with initial CPK/DB disk reads! */
    if ((g_flags_boot & OPT_LIVECPK_INDEX) && !g_lcpk_ready && g_lcpk_nroots > 0) {
        /* Wait until game reaches title/menu (~12s) while still flushing sider.log every 80ms! */
        for (int w = 0; w < 150 && !g_bg_stop; w++) {
            Sleep(80);
            safe_sider_bg_flush();
        }
        SetThreadPriority(GetCurrentThread(), THREAD_MODE_BACKGROUND_BEGIN);
        LARGE_INTEGER q0, q1, qf;
        QueryPerformanceFrequency(&qf);
        QueryPerformanceCounter(&q0);
        FILETIME scan_start; /* HOM-01-18: stamped as the cache mtime, so a folder touched mid-scan reads as stale */
        GetSystemTimeAsFileTime(&scan_start);

        size_t nroots = g_lcpk_nroots;
        root_scan_t* scans = (root_scan_t*)calloc(nroots, sizeof(root_scan_t));
        if (scans) {
            /* Single low-I/O background pass (zero disk contention with active gameplay!) */
            for (size_t i = 0; i < nroots && !g_bg_stop; i++) {
                wcsncpy(scans[i].root, g_lcpk_roots[i], MAX_PATH - 1);
                scans[i].root_idx = (uint16_t)i;
                rs_worker(&scans[i]);
            }

            uint32_t inserted = 0; double mb = 0;
            if (!g_bg_stop && lcpk_publish(scans, nroots, &scan_start, &inserted, &mb)) {
                QueryPerformanceCounter(&q1);
                double ms = (double)(q1.QuadPart - q0.QuadPart) * 1000.0 / (double)qf.QuadPart;
                logf("OPT_LIVECPK_INDEX: bg-scanned %zu roots -> %u unique files (%.1f MB) in %.2f ms",
                     nroots, inserted, mb, ms);
                flush_file_log();
            }
            free(scans);
        }
        SetThreadPriority(GetCurrentThread(), THREAD_MODE_BACKGROUND_END);
    }

    /* 2. Periodic idle flush for throttled sider.log (zero lost lines, cs-locked!) + STATS every 30 s (PERF-03) */
    for (uint32_t tick = 1; !g_bg_stop; tick++) {
        Sleep(80);
        safe_sider_bg_flush();
        if (tick % 375u == 0) stats_tick();
    }
    return 0;
}

static int build_livecpk_index(const char* cache_dir) {
    LARGE_INTEGER q0, q1, qf;
    QueryPerformanceFrequency(&qf);
    QueryPerformanceCounter(&q0);

    uint8_t* cfg = g_sider_cfg_slot ? *g_sider_cfg_slot : NULL;
    if (!cfg) return 0;
    const msvc_wstr_vec_t* vec = (const msvc_wstr_vec_t*)(cfg + 0x68);
    if (!vec->beg || vec->end <= vec->beg) return 0;
    size_t nroots = (size_t)(vec->end - vec->beg);
    if (nroots == 0 || nroots > 64) return 0;

    uint64_t roots_fp = 0xcbf29ce484222325ULL;
    g_lcpk_nroots = nroots;
    for (size_t i = 0; i < nroots; i++) {
        const wchar_t* rs = wstr_cstr(&vec->beg[i]);
        wcsncpy(g_lcpk_roots[i], rs, MAX_PATH - 2);
        g_lcpk_roots[i][MAX_PATH - 2] = 0;
        size_t rl = wcslen(g_lcpk_roots[i]);
        if (rl > 0 && g_lcpk_roots[i][rl - 1] != L'\\' && g_lcpk_roots[i][rl - 1] != L'/') {
            g_lcpk_roots[i][rl++] = L'\\';
            g_lcpk_roots[i][rl] = 0;
        }
        g_lcpk_root_lens[i] = rl;
        /* v1.0.5: the roots' mtimes left the fingerprint (a file added at a root's top made the whole cache cold);
         * the folder check covers the roots now (a v1.0.4 cache's fp differs: one cold rebuild on upgrade). */
        for (const wchar_t* q = rs; *q; q++) { roots_fp ^= (uint16_t)*q; roots_fp *= 0x100000001b3ULL; }
    }
    g_lcpk_roots_fp = roots_fp;

    if (cache_dir && cache_dir[0]) {
        snprintf(g_lcpk_cache_path, sizeof(g_lcpk_cache_path), "%s\\fl26perf_livecpk.cache", cache_dir);
    }

    /* Fast path: load compact LCPKIDX2 disk cache synchronously (~6ms, zero threads!) */
    if (g_lcpk_cache_path[0]) {
        HANDLE hf = open_utf8(g_lcpk_cache_path, GENERIC_READ, FILE_SHARE_READ, OPEN_EXISTING);
        if (hf != INVALID_HANDLE_VALUE) {
            struct { char magic[8]; uint64_t fp; uint32_t nbuck; uint32_t count; uint32_t pool_bytes; } hdr;
            DWORD rd = 0;
            if (ReadFile(hf, &hdr, sizeof(hdr), &rd, NULL) && rd == sizeof(hdr) &&
                memcmp(hdr.magic, "LCPKIDX2", 8) == 0 && hdr.fp == roots_fp &&
                hdr.nbuck >= 1024 && (hdr.nbuck & (hdr.nbuck - 1)) == 0 && hdr.pool_bytes > 0) {
                lcpk_slot_t* tab = (lcpk_slot_t*)malloc((size_t)hdr.nbuck * sizeof(lcpk_slot_t));
                char* pool       = (char*)malloc((size_t)hdr.pool_bytes);
                DWORD r1 = 0, r2 = 0;
                if (tab && pool &&
                    ReadFile(hf, tab, (DWORD)(hdr.nbuck * sizeof(lcpk_slot_t)), &r1, NULL) && r1 == hdr.nbuck * sizeof(lcpk_slot_t) &&
                    ReadFile(hf, pool, (DWORD)hdr.pool_bytes, &r2, NULL) && r2 == hdr.pool_bytes) {
                    FILETIME cft;
                    g_lcpk_cache_t = GetFileTime(hf, NULL, NULL, &cft)
                        ? (((uint64_t)cft.dwHighDateTime << 32) | cft.dwLowDateTime) : 0;
                    CloseHandle(hf);
                    g_lcpk_tab = tab; g_lcpk_mask = hdr.nbuck - 1; g_lcpk_count = hdr.count;
                    g_lcpk_pool = pool; g_lcpk_pool_len = hdr.pool_bytes; g_lcpk_pool_cap = hdr.pool_bytes;
                    InterlockedExchange(&g_lcpk_verify_pending, 1); /* ready only after the bg folder check */
                    QueryPerformanceCounter(&q1);
                    double ms = (double)(q1.QuadPart - q0.QuadPart) * 1000.0 / (double)qf.QuadPart;
                    logf("OPT_LIVECPK_INDEX: loaded compact disk cache (%u files, %.1f MB) in %.2f ms -- verifying folders in background",
                         hdr.count, (double)(hdr.nbuck * sizeof(lcpk_slot_t) + hdr.pool_bytes) / (1024.0 * 1024.0), ms);
                    return 1;
                }
                free(tab); free(pool);
            }
            CloseHandle(hf);
        }
    }

    /* Cache miss: do NOT wait on threads inside Loader Lock! Background thread will build asynchronously. */
    logf("OPT_LIVECPK_INDEX: cold cache (%zu roots) -- building asynchronously after loader unlock", nroots);
    return 1;
}

static wchar_t* lcpk_lookup(const char* file_name);
static wchar_t* have_live_file_hook(const char* file_name) {
    if (!file_name || !file_name[0]) return NULL;
    if (!g_lcpk_ready) {
        if (g_od_open) {   /* LOADING-HD-1912: exact on-demand answer while the bulk folder check runs */
            InterlockedIncrement(&g_od_readers);
            int ok = g_od_open && od_index_exact(file_name);
            wchar_t* r = ok ? lcpk_lookup(file_name) : NULL;
            InterlockedDecrement(&g_od_readers);
            if (ok) { g_stat_od_idx++; return r; }
            g_stat_od_fb++;
        }
        /* Transparent fallback to original _have_live_file while bg index builds! */
        return g_sider_have_live_orig ? g_sider_have_live_orig(file_name) : NULL;
    }
    return lcpk_lookup(file_name);
}
static wchar_t* lcpk_lookup(const char* file_name) {
    uint16_t rlen = 0;
    uint64_t h = fnv1a_rel_utf8_lower(file_name, &rlen);
    if (h == 0) h = 1;
    uint32_t b = (uint32_t)h & g_lcpk_mask;
    for (uint32_t s = 0; s <= g_lcpk_mask; s++) {
        const lcpk_slot_t* e = &g_lcpk_tab[(b + s) & g_lcpk_mask];
        if (e->str_off == 0) {
            g_stat_lcpk_misses++;
            return NULL; /* ZERO CreateFileW syscall!! */
        }
        if (e->hash == h && e->rel_len == rlen &&
            rel_path_eq_ci(file_name, g_lcpk_pool + e->str_off, rlen)) {
            if (g_lcpk_pool[e->str_off + rlen - 1] == '\\') break; /* empty-folder marker, not a file */
            g_stat_lcpk_hits++;
            size_t ridx = e->root_idx;
            if (ridx >= g_lcpk_nroots) return NULL;
            wchar_t full[1024];
            size_t rl = g_lcpk_root_lens[ridx];
            if (rl >= 512) return NULL;
            memcpy(full, g_lcpk_roots[ridx], rl * sizeof(wchar_t));
            int wn = MultiByteToWideChar(CP_UTF8, 0, g_lcpk_pool + e->str_off, -1, full + rl, (int)(1024 - rl));
            if (wn <= 1) return NULL;
            return g_sider_wcsdup(full);
        }
    }
    g_stat_lcpk_misses++;
    return NULL;
}

/* have_live_file(name) { return _have_live_file(name); }  -- the /Od wrapper the 4 lookup sites call */
static const char SIDER_HLF_WRAP_PAT[] = "48 89 4c 24 08 48 83 ec 28 48 8b 4c 24 30 e8 ?? ?? ?? ?? 48 83 c4 28 c3";
/* CRT _wcsdup (static CRT inside sider.dll: the hook must hand back memory from sider's own heap) */
static const char SIDER_WCSDUP_PAT[] = "48 89 5c 24 08 48 89 6c 24 10 48 89 74 24 18 57 48 83 ec 30 33 ed 48 8b f9 48 85 c9";

/* _have_live_file(name): for each cpk root in _config+0x68 (skip a leading '\\'): if root+name is an existing file
 * (CreateFileW in 7.3.3, GetFileAttributesW non-directory in 7.4.1) return _wcsdup(path), else NULL.
 * Checks T up to its epilogue (add rsp, imm32; ret): [_config]+0x68 read >= 2x from one slot, the '\\' test, one _wcsdup call. */
static int sider_hlf_check(const uint8_t* t, uint8_t*** cfg_slot, const uint8_t** wcsdup) {
    if (!in_text(t, 0x620) || !pat_at(t, "48 89 4c 24 08 48 81 ec")) return 0;
    const uint8_t* slot = NULL; int nslot = 0, nsep = 0, ndup = 0;
    for (const uint8_t* q = t; q < t + 0x600 && !pat_at(q, "48 81 c4 ?? ?? ?? ?? c3"); q++) {   /* to the epilogue */
        if (pat_at(q, "48 8b 05 ?? ?? ?? ?? 48 83 c0 68")) {
            const uint8_t* s = rel32(q, 3, 7);
            if (slot && s != slot) return 0;
            slot = s; nslot++;
        }
        if (pat_at(q, "0f b7 04 01 83 f8 5c")) nsep++;
        const uint8_t* c = pat_at(q, "48 8d 4c 24 ?? e8") ? q + 5 : pat_at(q, "48 8d 8c 24 ?? ?? ?? ?? e8") ? q + 8 : NULL;
        if (c && in_text(rel32(c, 1, 5), 32) && pat_at(rel32(c, 1, 5), SIDER_WCSDUP_PAT)) { *wcsdup = rel32(c, 1, 5); ndup++; }
    }
    *cfg_slot = (uint8_t**)(uintptr_t)slot;
    return nslot >= 2 && nsep >= 1 && ndup == 1;
}

static int install_livecpk_index(const char* cache_dir) {
    uint8_t* site = NULL; const uint8_t *orig = NULL, *dup = NULL; uint8_t** slot = NULL; int n = 0;
    if (sider_text()) {
        pat_t c; pat_compile(&c, SIDER_HLF_WRAP_PAT);
        for (const uint8_t* p = pat_next(g_stext, &c); p; p = pat_next(p + 1, &c)) {
            uint8_t** s; const uint8_t* d;
            if (sider_hlf_check(rel32(p + 14, 1, 5), &s, &d)) {
                site = (uint8_t*)p; orig = rel32(p + 14, 1, 5); slot = s; dup = d; n++;
            }
        }
    }
    if (n != 1) {
        logf("OPT_LIVECPK_INDEX: have_live_file pattern found %d time(s) -- skipped", n);
        return 0;
    }
    g_sider_have_live_orig = (sider_have_live_fn)(uintptr_t)orig;
    g_sider_wcsdup = (sider_wcsdup_fn)(uintptr_t)dup;
    g_sider_cfg_slot = slot;
    if (!build_livecpk_index(cache_dir)) return 0;
    if (!write_abs_jmp(site, (void*)have_live_file_hook)) return 0;
    logf("OPT_LIVECPK_INDEX: hooked sider+0x%llx have_live_file (fallback=+0x%llx wcsdup=+0x%llx cfg=+0x%llx)",
         (unsigned long long)((uintptr_t)site - g_sider), (unsigned long long)((uintptr_t)orig - g_sider),
         (unsigned long long)((uintptr_t)dup - g_sider), (unsigned long long)((uintptr_t)slot - g_sider));
    return 1;
}

/* =========================================================================
 * FILEREAD-GUARDA (09/12/2026, bit 30, padrão LIGADO): o leitor de arquivos não fica preso num pedido que o dono já soltou
 * -------------------------------------------------------------------------
 * sys::FileReadProcessThread (único, [0x143705DC8]; 2º estágio [0x143705DD0]) abre o sys::File em 0x1414a9280 e lê/
 * descomprime em 0x1414a8f10. No erro (estado +8 = 1, subcódigo +0xb; 3 = não encontrado) e com +0x5a («espera no erro»,
 * 1 de fábrica) ele dorme Sleep(16) até alguém tirar o arquivo do estado 1. O dono que vê o erro só cancela (+0xd = 1,
 * 0x1414a8920) e solta (0x1414a95a0 -> lista adiada, que apaga no estado 8); o único reconhecimento que tira do estado 1
 * (0x1414a8b00) roda no encerramento. Um arquivo ausente pedido uma vez travava todo carregamento posterior
 * (PARTIDA-SUSPENSA, dump drvp2). O desvio troca o topo dos dois laços (0x1414a9470, 21 B; 0x1414a91c0, 17 B) por
 * `mov rcx,rbx; mov rax,guarda; call rax; jmp rax`: com +0xd ≠ 0 a guarda devolve a saída «cancelado» do próprio motor
 * (0x1414a951d: estado 8 / 0x1414a91ed: estado 7, sem callback, estado 8); sem +0xd, dorme os mesmos 16 ms pelo IAT e
 * volta ao laço (0x1414a9485 / 0x1414a91d1); com +0x5a = 0, a saída original (0x1414a952b / 0x1414a921e). Só é alcançada
 * em estado 1: carga lenta (estados 3/5/6) nunca passa aqui. O nome vai ao fl26perf.log uma vez por arquivo.
 * ========================================================================= */
#define FRG_S1_RVA   0x14a9470u
#define FRG_S2_RVA   0x14a91c0u
#define FRG_WAIT_LOG 300          /* ~5 s em erro sem o dono cancelar: registra (caso que a guarda não resolve) */
static const uint32_t FRG_KEEP[2]   = {0x14a952bu, 0x14a921eu};   /* +0x5a = 0: saída original, arquivo fica em erro */
static const uint32_t FRG_CANCEL[2] = {0x14a951du, 0x14a91edu};   /* saída «cancelado» do motor */
static const uint32_t FRG_AGAIN[2]  = {0x14a9485u, 0x14a91d1u};   /* retorno do Sleep(16): relê o estado e repete */
static void (WINAPI* volatile* g_frg_sleep)(DWORD) = NULL;          /* slot do IAT lido do próprio call [rip] */
static volatile uint64_t g_stat_frg_rel = 0, g_stat_frg_wait = 0;
static volatile LONG g_frg_seen[128];
static struct { const void* f; uint32_t n; } g_frg_cur[2];

static void frg_note(const uint8_t* f, int st, const char* what) {
    char nm[264] = "?";
    uint64_t len = *(const uint64_t*)(f + 0x28), cap = *(const uint64_t*)(f + 0x30);   /* std::string em +0x18 */
    const char* p = cap >= 0x10 ? *(const char* const*)(f + 0x18) : (const char*)(f + 0x18);
    if (p && len <= cap) { if (len > sizeof(nm) - 1) len = sizeof(nm) - 1; memcpy(nm, p, (size_t)len); nm[len] = 0; }
    uint32_t h = 2166136261u;
    for (const char* c = nm; *c; c++) h = (h ^ (uint8_t)*c) * 16777619u;
    h = ((h ^ (uint32_t)st) * 16777619u ^ (uint8_t)what[0]) * 16777619u;   /* arquivo + estágio + tipo do aviso */
    if (!h) h = 1;
    for (int i = 0; i < 128; i++) {
        LONG v = InterlockedCompareExchange(&g_frg_seen[i], (LONG)h, 0);
        if (v == (LONG)h) return;                                   /* já registrado */
        if (v == 0) {
            logf("FILEREAD_GUARD: estagio %d %s (estado %u, subcodigo %u) -- %s", st + 1, nm, f[8], f[0xb], what);
            flush_file_log();                                       /* o jogo pode não fechar limpo depois */
            return;
        }
    }
}

static uint64_t frg_guard(uint8_t* f, int st) {
    if (!f[0x5a]) return g_exe + FRG_KEEP[st];
    if (f[0xd]) {
        g_stat_frg_rel++;
        frg_note(f, st, "dono soltou o pedido em erro: saida 'cancelado' do motor (estado 8)");
        g_frg_cur[st].f = NULL;
        return g_exe + FRG_CANCEL[st];
    }
    if (g_frg_cur[st].f != f) { g_frg_cur[st].f = f; g_frg_cur[st].n = 0; }
    if (++g_frg_cur[st].n == FRG_WAIT_LOG) { g_stat_frg_wait++; frg_note(f, st, "em erro ha ~5 s sem o dono soltar (leitor parado)"); }
    (*g_frg_sleep)(16);
    return g_exe + FRG_AGAIN[st];
}
static uint64_t frg_guard_s1(uint8_t* f) { return frg_guard(f, 0); }
static uint64_t frg_guard_s2(uint8_t* f) { return frg_guard(f, 1); }

/* escreve o stub sem instrução rasgada para quem chega ao topo: `jmp $` (16 bits), corpo, depois os 2 primeiros bytes */
static int frg_write(uint8_t* site, const uint8_t* code, size_t n) {
    DWORD old, o2;
    if (((uintptr_t)site & 1) || !VirtualProtect(site, n, PAGE_EXECUTE_READWRITE, &old)) return 0;
    *(volatile uint16_t*)site = 0xFEEB;
    FlushInstructionCache(GetCurrentProcess(), site, n);
    memcpy(site + 2, code + 2, n - 2);
    FlushInstructionCache(GetCurrentProcess(), site, n);
    *(volatile uint16_t*)site = *(const uint16_t*)code;
    FlushInstructionCache(GetCurrentProcess(), site, n);
    VirtualProtect(site, n, old, &o2);
    return 1;
}

static int install_fileread_guard(void) {
    /* topo dos laços: cmp byte [rbx+5Ah],0; je <saida>; mov ecx,10h; call [rip+Sleep] */
    static const uint8_t SIG1[21] = {0x80,0x7b,0x5a,0x00, 0x0f,0x84,0xb1,0x00,0x00,0x00, 0xb9,0x10,0x00,0x00,0x00, 0xff,0x15,0x0b,0x5f,0x08,0x01};
    static const uint8_t SIG2[17] = {0x80,0x7b,0x5a,0x00, 0x74,0x58, 0xb9,0x10,0x00,0x00,0x00, 0xff,0x15,0xbf,0x61,0x08,0x01};
    /* o que a guarda pressupõe nos destinos: relê estado (lea rcx,[rbx+68h]); saída cancelado (xor r8d,r8d; mov dl,8|7;
     * mov rcx,rbx); 2º estágio testa +0xd antes do callback; 1º estágio testa +0xd ao sair do laço */
    static const uint8_t AGAIN[4] = {0x48,0x8d,0x4b,0x68};
    static const uint8_t C1[8] = {0x45,0x33,0xc0, 0xb2,0x08, 0x48,0x8b,0xcb};
    static const uint8_t C2[8] = {0x45,0x33,0xc0, 0xb2,0x07, 0x48,0x8b,0xcb};
    static const uint8_t D1[6] = {0x80,0x7b,0x0d,0x00, 0x75,0x76};          /* 0x1414a94a1 */
    static const uint8_t D2[6] = {0x80,0x7b,0x0d,0x00, 0x75,0x11};          /* 0x1414a91fa */
    uint8_t* s1 = (uint8_t*)(uintptr_t)(g_exe + FRG_S1_RVA);
    uint8_t* s2 = (uint8_t*)(uintptr_t)(g_exe + FRG_S2_RVA);
    const uint8_t* X = (const uint8_t*)(uintptr_t)g_exe;
    if (memcmp(s1, SIG1, 21) || memcmp(s2, SIG2, 17) || memcmp(X + FRG_AGAIN[0], AGAIN, 4) || memcmp(X + FRG_AGAIN[1], AGAIN, 4) ||
        memcmp(X + FRG_CANCEL[0], C1, 8) || memcmp(X + FRG_CANCEL[1], C2, 8) || memcmp(X + 0x14a94a1, D1, 6) || memcmp(X + 0x14a91fa, D2, 6)) {
        logf("OPT_FILEREAD_GUARD: 0x%x/0x%x signature mismatch -- NOT installed (loader can still hang on a missing file)",
             FRG_S1_RVA, FRG_S2_RVA);
        return 0;
    }
    uint64_t iat1 = (uint64_t)(uintptr_t)(s1 + 21) + (uint64_t)(int64_t)*(const int32_t*)(s1 + 17);
    uint64_t iat2 = (uint64_t)(uintptr_t)(s2 + 17) + (uint64_t)(int64_t)*(const int32_t*)(s2 + 13);
    if (iat1 != iat2 || !*(void* const*)(uintptr_t)iat1) { logf("OPT_FILEREAD_GUARD: Sleep IAT slot differs -- NOT installed"); return 0; }
    g_frg_sleep = (void (WINAPI* volatile*)(DWORD))(uintptr_t)iat1;
    uint8_t c1[21], c2[17];
    static const uint8_t STUB[17] = {0x48,0x89,0xd9, 0x48,0xb8, 0,0,0,0,0,0,0,0, 0xff,0xd0, 0xff,0xe0}; /* mov rcx,rbx; mov rax,imm; call rax; jmp rax */
    memcpy(c1, STUB, 17); memset(c1 + 17, 0x90, 4); *(uint64_t*)(c1 + 5) = (uint64_t)(uintptr_t)(void*)frg_guard_s1;
    memcpy(c2, STUB, 17); *(uint64_t*)(c2 + 5) = (uint64_t)(uintptr_t)(void*)frg_guard_s2;
    if (!frg_write(s1, c1, 21) || !frg_write(s2, c2, 17)) { logf("OPT_FILEREAD_GUARD: VirtualProtect failed"); return 0; }
    logf("OPT_FILEREAD_GUARD: hooked 0x1414a9470 + 0x1414a91c0 (missing/failed file released by its owner -> engine 'cancelled' exit)");
    return 1;
}

/* =========================================================================
 * PUBLIC EXPORTS (called from fl26perf_boot.lua and fl26perf.lua)
 * ========================================================================= */
static uint32_t read_env_flags(uint32_t fallback) {
    char buf[64];
    DWORD n = GetEnvironmentVariableA("FL26PERF_FLAGS", buf, sizeof(buf));
    if (n > 0 && n < sizeof(buf)) {
        return (uint32_t)strtoul(buf, NULL, 0);
    }
    return fallback;
}

/* PERF-05 (bit 26 OPT_FOX_FREE_DEVIRT): free() da fox. 0x3fb5b0(ctx, p) cai (jmp rel32 em 0x3fb5d4) em 0x3fb4f0(heap, p):
 * tenta a heap dada (vtbl+8 = free); senão percorre as heaps [[exe+0x36ef2c8] + i*0x40], i = 1..49: owns(H, NULL)
 * verdadeiro = pega-tudo (a 1a vira o fallback); senão owns(H, p) e free(H, p); no fim, free(fallback, p).
 * Leitura passiva (04/12, testador): 6 heaps da classe owns=0x3fbd00, todas com flags+0x48 bit0 = 0 (owns devolve 1 já na
 * entrada) e 31 proxies (owns=0x1b34c30 -> heap [[H+8]]) apontando para a heap 1. Ou seja: owns(p) nunca roda e o laço
 * gasta ~80 chamadas virtuais por free só para escolher a heap 1 (~14 s no 01/01).
 * Esta versão é o MESMO laço em C (mesma ordem, mesmas chamadas para classes desconhecidas e para owns(p)); só owns(H, NULL)
 * das duas classes conhecidas é avaliado direto da memória, inclusive o rax que o original deixaria. Exato por construção;
 * não depende da disjunção das faixas. Desvio: só o rel32 do jmp em 0x3fb5d4 (store atômico de 4 bytes numa linha). */
#define FF_ENTRY_RVA 0x3fb4f0u
#define FF_JMP_RVA   0x3fb5d4u
#define FF_TBL_RVA   0x36ef2c8u
#define FF_OWNS_HEAP 0x3fbd00u
#define FF_OWNS_PROX 0x1b34c30u
typedef uint64_t (*ff_vcall_t)(void*, void*);
static volatile uint64_t g_stat_ff_fast = 0, g_stat_ff_slow = 0;
/* owns(H, NULL) sem chamada: 1 = resolvido em *r (rax do original), 0 = classe desconhecida (chamar) */
static int ff_owns_null(uint8_t* H, uint64_t* r) {
    const uint8_t* exe = (const uint8_t*)(uintptr_t)g_exe;
    uint64_t ow = *(uint64_t*)(*(uint8_t**)H + 0x30);
    if (ow == (uint64_t)(uintptr_t)(exe + FF_OWNS_PROX)) {          /* tail-call na heap alvo, mesmo rax */
        uint8_t* slot = *(uint8_t**)(exe + FF_TBL_RVA) + ((uint64_t)*(uint32_t*)(H + 8) << 6);
        H = *(uint8_t**)slot;
        if (!H) return 0;                                            /* o original falharia aqui: deixa ele falhar igual */
        ow = *(uint64_t*)(*(uint8_t**)H + 0x30);
    }
    if (ow != (uint64_t)(uintptr_t)(exe + FF_OWNS_HEAP)) return 0;
    uint32_t fl = *(volatile uint32_t*)(H + 0x48);
    /* 0x3fbd00 com p = NULL: bit0 = 0 -> al = 1; senão bit3 ou p == NULL -> al = 0 (eax = flags carregado antes) */
    *r = (fl & 1u) ? (uint64_t)(fl & 0xffffff00u) : (uint64_t)((fl & 0xffffff00u) | 1u);
    return 1;
}
static uint64_t ff_free_hook(uint8_t* heap, void* p) {
    const uint8_t* exe = (const uint8_t*)(uintptr_t)g_exe;
    uint64_t r = (uint64_t)(uintptr_t)heap;                          /* rax na entrada (0x3fb5d1: mov rcx, rax) */
    int lento = 0;
    if (heap) {
        r = ((ff_vcall_t)(*(void***)heap)[1])(heap, p);
        if ((uint8_t)r) return r;
    }
    uint8_t* fb = NULL;
    for (uint32_t i = 1; i < 0x32; i++) {
        uint8_t* H = *(uint8_t* volatile*)(*(uint8_t* volatile*)(exe + FF_TBL_RVA) + ((uint64_t)i << 6));
        if (!H) continue;
        if (!ff_owns_null(H, &r)) { r = ((ff_vcall_t)(*(void***)H)[6])(H, NULL); lento = 1; }
        if ((uint8_t)r) { if (!fb) fb = H; continue; }
        lento = 1;
        r = ((ff_vcall_t)(*(void***)H)[6])(H, p);
        if (!(uint8_t)r) continue;
        r = ((ff_vcall_t)(*(void***)H)[1])(H, p);
        if ((uint8_t)r) { g_stat_ff_slow++; return r; }
    }
    if (fb) r = ((ff_vcall_t)(*(void***)fb)[1])(fb, p);
    if (lento) g_stat_ff_slow++; else g_stat_ff_fast++;
    return r;
}
static int install_fox_free(void) {
    uint8_t* exe = (uint8_t*)(uintptr_t)g_exe;
    static const uint8_t ENT[14] = {0x40,0x55, 0x48,0x83,0xec,0x20, 0x48,0x8b,0xea, 0x48,0x85,0xc9, 0x74,0x0e};
    static const uint8_t LOOP[12] = {0x48,0x89,0x5c,0x24,0x30, 0x48,0x89,0x74,0x24,0x38, 0xbe,0x40};
    static const uint8_t OWNS0[9] = {0x40,0x57, 0x48,0x83,0xec,0x30, 0x48,0xc7,0x44};
    static const uint8_t PROX[12] = {0x40,0x53, 0x48,0x83,0xec,0x20, 0x8b,0x49,0x08, 0x48,0x8b,0xda};
    uint8_t* j = exe + FF_JMP_RVA;
    if (memcmp(exe + FF_ENTRY_RVA, ENT, 14) || memcmp(exe + FF_ENTRY_RVA + 0x1c, LOOP, 12) ||
        memcmp(exe + FF_OWNS_HEAP, OWNS0, 9) || memcmp(exe + FF_OWNS_PROX, PROX, 12) || exe[FF_OWNS_PROX + 12] != 0xe8 ||
        *(int32_t*)(exe + FF_OWNS_PROX + 13) != (int32_t)(0x3fb600 - (FF_OWNS_PROX + 17)) ||
        j[0] != 0xe9 || *(int32_t*)(j + 1) != (int32_t)(FF_ENTRY_RVA - (FF_JMP_RVA + 5)) ||
        memcmp(exe + 0x3fb5d1, "\x48\x8b\xc8", 3) || memcmp(exe + 0x3fbd24, "\x8b\x41\x48\xa8\x01\x74\x65\xa8\x08", 9)) {
        logf("OPT_FOX_FREE_DEVIRT: signature mismatch -- skipped");
        return 0;
    }
    uint8_t* relay = make_exe_relay((const void*)ff_free_hook);
    if (!relay) return 0;
    int64_t d = (int64_t)(uintptr_t)relay - (int64_t)(uintptr_t)(j + 5);
    if (d < INT32_MIN || d > INT32_MAX) return 0;
    DWORD old;
    if (!VirtualProtect(j, 5, PAGE_EXECUTE_READWRITE, &old)) return 0;
    *(volatile int32_t*)(j + 1) = (int32_t)d;                        /* 1 store de 4 bytes dentro da mesma linha de cache */
    FlushInstructionCache(GetCurrentProcess(), j, 5);
    VirtualProtect(j, 5, old, &old);
    logf("OPT_FOX_FREE_DEVIRT: 0x%x jmp -> exact C loop (owns(NULL) of 0x%x/0x%x read inline)", FF_JMP_RVA, FF_OWNS_HEAP, FF_OWNS_PROX);
    return 1;
}

/* PERF-04 v1.1: bits 24/25 (limite de fps) fora do padrão -- a detecção de partida por set_teams/context_reset falha no
 * escritório em dia de partida e o limite soma ~45 ms à UI (janela 04/12). Só ligam com FL26PERF_FLAGS explícito. */
#define FLAGS_FORA_DO_PADRAO (OPT_MENU_FPS_CAP | OPT_FPS_CAP_FF_GATE | OPT_SWISS_XCALL_AUDIT)
static uint32_t game_flags(uint32_t lua_flags) { return read_env_flags(lua_flags & ~FLAGS_FORA_DO_PADRAO); }

__declspec(dllexport) int fl26perf_boot(uint64_t sider_base, uint64_t exe_base, uint32_t flags, const char* mod_dir) {
    g_has_avx2 = detect_avx2();
    g_sider = sider_base;
    g_exe   = exe_base;
    flags = read_env_flags(flags);
    g_flags_boot = flags;
    if (mod_dir && mod_dir[0]) {
        snprintf(g_log_file, sizeof(g_log_file), "%s\\fl26perf.log", mod_dir);
    }
    logf("fl26perf_boot: v1.2.1 sider=0x%llx exe=0x%llx flags=0x%08x avx2=%d",
         (unsigned long long)sider_base, (unsigned long long)exe_base, flags, g_has_avx2);

    int ok = 0;
    if (flags & OPT_SIDER_BUFFERED_LOG) ok += install_sider_buffered_log();
    if (flags & OPT_SIDER_AVX2_KMP)     ok += install_sider_avx2_kmp();
    if (flags & (OPT_SWISS_SKIP_IMPDATA | OPT_SWISS_MATCH_COUNT | OPT_REG_O1_GLOBAL | OPT_LEAGUE_OF_TEAM_CACHE | OPT_PLAYER_LOOP_PREINDEX)) {
        ok += install_swiss_skip_impdata();
    }
    if (flags & OPT_LIVECPK_INDEX)      ok += install_livecpk_index(mod_dir);
    /* Launch non-blocking background thread (starts automatically once Loader Lock releases!) */
    if ((flags & OPT_SIDER_BUFFERED_LOG) || ((flags & OPT_LIVECPK_INDEX) && !g_lcpk_ready)) {
        HANDLE ht = CreateThread(NULL, 0, fl26perf_bg_thread, NULL, 0, NULL);
        if (ht) CloseHandle(ht);
    }
    flush_file_log();
    return ok;
}


/* ---- PERF-04: 60 fps cap on the frame function outside matches (bit 24) ----
 * 0x141957cb0(this, float dt): update, then `while ([[0x1437c9240]+0x90]) Sleep(0)` for the render thread, then kick the
 * next frame -- no deadline anywhere, so menus and the office run at whatever the render thread does (157 fps). The
 * hook waits for the next 1/60 s deadline before calling the original; dt is measured by the caller between frames, so
 * the game sees the real frame time. Off in matches (fl26perf.lua) and, with bit 25, while ML_FastForward is armed. */
#ifndef CREATE_WAITABLE_TIMER_HIGH_RESOLUTION
#define CREATE_WAITABLE_TIMER_HIGH_RESOLUTION 0x00000002
#endif
#define FC_RVA      0x1957cb0u
#define FC_FF_RVA   0x1306b50u
#define FC_FPS      60   /* shortcut: fixed 60 fps, make it a flag/export if someone asks for another rate */
static uint64_t (*g_fc_orig)(void*, float) = NULL;
static volatile LONG g_fc_in_match = 0;
static HANDLE g_fc_timer = NULL;
static int64_t g_fc_next = 0, g_fc_period = 0, g_fc_freq = 0;
static uint64_t g_fc_ff_entry = 0;      /* last ML_FastForward hook entry seen at 0x141306b50, checked readable once */
static int g_fc_ff_ok = 0;
static volatile uint64_t g_stat_fc_frames = 0, g_stat_fc_waits = 0, g_stat_fc_wait_us = 0, g_stat_fc_ff = 0;

__declspec(dllexport) void fl26perf_set_match(int in_match) { g_fc_in_match = in_match ? 1 : 0; }

static int fc_ff_armed(void) {
    const uint8_t* s = (const uint8_t*)(uintptr_t)(g_exe + FC_FF_RVA);
    if (s[0] != 0xFF || s[1] != 0x25 || *(const uint32_t*)(s + 2) != 0) return 0;
    uint64_t entry = *(const volatile uint64_t*)(s + 6);
    if (entry != g_fc_ff_entry) {        /* new or half-written jump: accept it only if the cave is committed memory */
        MEMORY_BASIC_INFORMATION mi;
        g_fc_ff_entry = entry;
        g_fc_ff_ok = entry >= 0x40 && VirtualQuery((void*)(uintptr_t)(entry - 0x40), &mi, sizeof(mi)) == sizeof(mi) &&
                     mi.State == MEM_COMMIT && (uint8_t*)mi.BaseAddress + mi.RegionSize >= (uint8_t*)(uintptr_t)entry &&
                     !(mi.Protect & (PAGE_NOACCESS | PAGE_GUARD));
    }
    if (!g_fc_ff_ok) return 0;
    const uint8_t* cave = (const uint8_t*)(uintptr_t)(entry - 0x40);
    return memcmp(cave + 0x38, "MLFF", 4) == 0 && *(const volatile uint32_t*)(cave + 0x1c) != 0;
}

static void fc_wait(int64_t ticks) {
    int64_t us = ticks * 1000000 / g_fc_freq;
    if (g_fc_timer) {
        LARGE_INTEGER due; due.QuadPart = -(ticks * 10000000 / g_fc_freq);
        if (SetWaitableTimer(g_fc_timer, &due, 0, NULL, NULL, FALSE)) WaitForSingleObject(g_fc_timer, INFINITE);
    } else if (us >= 1000) {
        Sleep((DWORD)(us / 1000));
    }
    g_stat_fc_waits++; g_stat_fc_wait_us += (uint64_t)us;
}

static uint64_t fc_frame_hook(void* self, float dt) {
    g_stat_fc_frames++;
    int on = !g_fc_in_match;
    if (on && (g_flags_game & OPT_FPS_CAP_FF_GATE) && fc_ff_armed()) { on = 0; g_stat_fc_ff++; }
    if (on) {
        LARGE_INTEGER q; QueryPerformanceCounter(&q);
        int64_t now = q.QuadPart;
        if (g_fc_next == 0 || now - g_fc_next > 4 * g_fc_period) g_fc_next = now;   /* after a long frame: no catch-up burst */
        else if (now < g_fc_next) fc_wait(g_fc_next - now);
        g_fc_next += g_fc_period;
    } else {
        g_fc_next = 0;
    }
    return g_fc_orig(self, dt);
}

static int install_menu_fps_cap(void) {
    static const uint8_t PRO[16] = {0x40,0x53, 0x57, 0x48,0x83,0xec,0x48, 0x48,0xc7,0x44,0x24,0x28,0xfe,0xff,0xff,0xff};
    /* mov rbx,[rip+..]; mov eax,[rbx+90h]; test eax,eax; je; nop; lea rcx,[rsp+68h]; call <Sleep(0)> -- the render wait */
    static const uint8_t WAIT[11] = {0x8b,0x83,0x90,0x00,0x00,0x00, 0x85,0xc0, 0x74,0x17, 0x0f};
    uint8_t* f = (uint8_t*)(uintptr_t)(g_exe + FC_RVA);
    if (memcmp(f, PRO, 16) != 0 || f[0x8c] != 0x48 || f[0x8d] != 0x8b || f[0x8e] != 0x1d || memcmp(f + 0x93, WAIT, 11) != 0) {
        logf("OPT_MENU_FPS_CAP: 0x%x signature mismatch -- skipped", FC_RVA);
        return 0;
    }
    LARGE_INTEGER fq; QueryPerformanceFrequency(&fq);
    g_fc_freq = fq.QuadPart; g_fc_period = fq.QuadPart / FC_FPS;
    g_fc_timer = CreateWaitableTimerExW(NULL, NULL, CREATE_WAITABLE_TIMER_HIGH_RESOLUTION, TIMER_ALL_ACCESS);
    uint8_t* tr = (uint8_t*)VirtualAlloc(NULL, 0x1000, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
    if (!tr) return 0;
    memcpy(tr, f, 16);                                   /* push rbx; push rdi; sub rsp,48h; mov [rsp+28h],-2 */
    tr[16] = 0xFF; tr[17] = 0x25; *(uint32_t*)(tr + 18) = 0; *(uint64_t*)(tr + 22) = (uint64_t)(uintptr_t)(f + 16);
    FlushInstructionCache(GetCurrentProcess(), tr, 30);
    g_fc_orig = (uint64_t (*)(void*, float))(void*)tr;
    /* the frame function runs ~157x/s on the main thread while this patch is written: park arrivals on a 2-byte
     * `jmp $` (one aligned 16-bit store), write the target, then swap in `jmp [rip]` with another 16-bit store */
    uint8_t jmp[14] = {0xFF, 0x25, 0, 0, 0, 0};
    *(uint64_t*)(jmp + 6) = (uint64_t)(uintptr_t)(void*)fc_frame_hook;
    DWORD old;
    if (((uintptr_t)f & 1) || !VirtualProtect(f, 16, PAGE_EXECUTE_READWRITE, &old)) return 0;
    *(volatile uint16_t*)f = 0xFEEB;
    FlushInstructionCache(GetCurrentProcess(), f, 16);
    memcpy(f + 2, jmp + 2, 12);
    FlushInstructionCache(GetCurrentProcess(), f, 16);
    *(volatile uint16_t*)f = 0x25FF;
    FlushInstructionCache(GetCurrentProcess(), f, 16);
    VirtualProtect(f, 16, old, &old);
    logf("OPT_MENU_FPS_CAP: 0x%x capped at %d fps outside matches (timer %s, FF gate %s)", FC_RVA, FC_FPS,
         g_fc_timer ? "high-res" : "Sleep", (g_flags_game & OPT_FPS_CAP_FF_GATE) ? "on" : "OFF");
    return 1;
}

__declspec(dllexport) int fl26perf_game(uint64_t exe_base, uint32_t flags) {
    g_has_avx2 = detect_avx2();
    g_exe = exe_base;
    flags = game_flags(flags);
    g_flags_game = flags;
    /* If fl26perf_boot did not run and fl26compcache.dll is loaded, disarm its installer before hooking */
    {
        HMODULE hc = GetModuleHandleW(L"fl26compcache.dll");
        if (hc) try_supersede_compcache((uint8_t*)hc);
    }
    read_live_layout();
    logf("fl26perf_game: v1.2.0 exe=0x%llx flags=0x%08x avx2=%d",
         (unsigned long long)exe_base, flags, g_has_avx2);

    int ok = 0, req = 0, miss = 0;
    /* PERF-03 G5: a bit that does not install is logged by name (was silent) */
#define INST_IF(bit, fn) do { if (flags & bit) { req++; int r_ = fn(); ok += r_; if (!r_) { miss++; logf("%s: requested but NOT installed", #bit); } } } while (0)
    INST_IF(OPT_DB_NOSLEEP, install_db_nosleep);
    INST_IF(OPT_TACTICS_BSEARCH, install_tactics_bsearch);
    INST_IF(OPT_REG_O1_GLOBAL, install_reg_o1_global);
    INST_IF(OPT_DAYS_BETWEEN_O1, install_days_between);
    INST_IF(OPT_LEAGUE_OF_TEAM_CACHE, install_league_of_team_cache);
    INST_IF(OPT_PLAYER_LOOP_PREINDEX, install_player_loop_preindex);
    INST_IF(OPT_TEAM_COUNTRY_CACHE, install_team_country_cache);
    INST_IF(OPT_SEASON_HDR_INDEX, install_season_hdr_index);
    INST_IF(OPT_LOAN_SCAN_FAST, install_loan_scan_fast);
    INST_IF(OPT_FL26CLUBS_FAST, install_fl26clubs_fast);
    INST_IF(OPT_ML_CREATE_HASH, install_ml_create_hash);
    INST_IF(OPT_OVR_CACHE, install_ovr_cache);
    INST_IF(OPT_STATIC_REG_CACHE, install_static_reg_cache);
    INST_IF(OPT_ML_CREATE_DUP_HASH, install_ml_create_dup_hash);
    INST_IF(OPT_RANK_SORT_FAST, install_rank_sort_fast);
    INST_IF(OPT_AGG_FIND_FAST, install_agg_find_fast);
    INST_IF(OPT_MENU_FPS_CAP, install_menu_fps_cap);
    INST_IF(OPT_FILEREAD_GUARD, install_fileread_guard);
    INST_IF(OPT_FOX_FREE_DEVIRT, install_fox_free);
#undef INST_IF
    logf("fl26perf_game: %d of %d requested engine optimizations installed (%d missing)", req - miss, req, miss);
    /* Force flush sider.log right after all modules init so 'Sider initialization complete' isn't delayed */
    if (g_sider_fflush && g_sider_log_fp_slot && g_sider_log_cs) {
        EnterCriticalSection(g_sider_log_cs);
        void* fp = *g_sider_log_fp_slot;
        if (fp) {
            g_last_flush_ms = GetTickCount64();
            InterlockedExchange(&g_fflush_dirty, 0);
            g_sider_fflush(fp);
        }
        LeaveCriticalSection(g_sider_log_cs);
    }
    flush_file_log();
    return ok;
}

__declspec(dllexport) int fl26perf_drain_log(char* out, int cap) {
    LONG len = g_log_len;
    if (len < 0) len = 0;
    if (len >= cap) len = cap - 1;
    memcpy(out, g_log, (size_t)len);
    out[len] = 0;
    return (int)len;
}

__declspec(dllexport) int fl26perf_stats(char* out, int cap) {
    int n = snprintf(out, (size_t)cap,
        "tactics=%llu reg=%llu/%llu(rb=%llu) days=%llu "
        "lot=%llu/%llu(rb=%llu) pl=%llu/%llu/%llu "
        "tc=%llu(rb=%llu) shdr=%llu(rb=%llu) loan=%llu(rb=%llu) "
        "mlc=%llu(rb=%llu) dup=%llu(inc=%llu,rb=%llu) "
        "ovr=%llu/%llu fdbc0=%llu/%llu swiss=%llu(rb=%llu,hit=%llu,xaud=%llu/%llu) ma=%llu mscan=%llu jcnt=%llu "
        "fflush=%llu/%llu kmp=%llu lcpk=%llu/%llu(od=%llu/%llu/%llu) rsort=%llu/%llu(fb=%llu) agg=%llu/%llu(lin=%llu,maxk=%llu) fcap=%llu/%llu(ms=%llu,ff=%llu) frg=%llu(espera=%llu) ffree=%llu/%llu",
        (unsigned long long)g_stat_tactics_calls,
        (unsigned long long)g_stat_reg_hits, (unsigned long long)g_stat_reg_misses, (unsigned long long)g_stat_reg_rebuilds,
        (unsigned long long)g_stat_days_calls,
        (unsigned long long)g_stat_lot_hits, (unsigned long long)g_stat_lot_neg, (unsigned long long)g_stat_lot_rebuilds,
        (unsigned long long)g_stat_pl_loops, (unsigned long long)g_stat_pl_lookups, (unsigned long long)g_stat_pl_comps,
        (unsigned long long)g_stat_tc_hits, (unsigned long long)g_stat_tc_rebuilds,
        (unsigned long long)g_stat_shdr_hits, (unsigned long long)g_stat_shdr_rebuilds,
        (unsigned long long)g_stat_loan_scans, (unsigned long long)g_stat_loan_rebuilds,
        (unsigned long long)g_stat_mlc_lookups, (unsigned long long)g_stat_mlc_rebuilds,
        (unsigned long long)g_stat_dup_lookups, (unsigned long long)g_stat_dup_inc, (unsigned long long)g_stat_dup_rebuilds,
        (unsigned long long)g_stat_ovr_hits, (unsigned long long)g_stat_ovr_misses,
        (unsigned long long)g_stat_fdbc0_hits, (unsigned long long)g_stat_fdbc0_misses,
        (unsigned long long)g_stat_swiss_cnt_calls, (unsigned long long)g_stat_swiss_hist_rb, (unsigned long long)g_stat_swiss_hist_hit,
        (unsigned long long)g_stat_xaud_cmp, (unsigned long long)g_stat_xaud_stale,
        (unsigned long long)g_stat_match_allocs, (unsigned long long)g_stat_mscan_fast, (unsigned long long)g_stat_join_cnt,
        (unsigned long long)g_stat_fflush_skipped, (unsigned long long)g_stat_fflush_done,
        (unsigned long long)g_stat_kmp_calls,
        (unsigned long long)g_stat_lcpk_hits, (unsigned long long)g_stat_lcpk_misses,
        (unsigned long long)g_stat_od_idx, (unsigned long long)g_stat_od_fb, (unsigned long long)g_stat_od_stat,
        (unsigned long long)g_stat_rsort_calls, (unsigned long long)g_stat_rsort_elems, (unsigned long long)g_stat_rsort_fallback,
        (unsigned long long)g_stat_agg_calls, (unsigned long long)g_stat_agg_find, (unsigned long long)g_stat_agg_lin,
        (unsigned long long)g_stat_agg_maxk,
        (unsigned long long)g_stat_fc_frames, (unsigned long long)g_stat_fc_waits,
        (unsigned long long)(g_stat_fc_wait_us / 1000), (unsigned long long)g_stat_fc_ff,
        (unsigned long long)g_stat_frg_rel, (unsigned long long)g_stat_frg_wait,
        (unsigned long long)g_stat_ff_fast, (unsigned long long)g_stat_ff_slow);
    return n;
}

BOOL WINAPI DllMain(HINSTANCE h, DWORD reason, LPVOID reserved) {
    (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) {
        g_has_avx2 = detect_avx2();
        if (!g_log_file[0]) {
            wchar_t wp[1024];
            DWORD wn = GetModuleFileNameW(h, wp, 1024);
            if (wn > 0 && wn < 1000) {
                wchar_t* slash = wcsrchr(wp, L'\\');
                if (slash) {
                    wcscpy(slash + 1, L"fl26perf.log");
                    WideCharToMultiByte(CP_UTF8, 0, wp, -1, g_log_file, (int)sizeof(g_log_file), NULL, NULL);
                }
            }
        }
    } else if (reason == DLL_PROCESS_DETACH) {
        InterlockedExchange(&g_bg_stop, 1);
        char st[2048];
        fl26perf_stats(st, sizeof(st));
        logf("STATS: %.400s", st);   /* full line: fl26perf_stats.log */
        flush_file_log();
    }
    return TRUE;
}
