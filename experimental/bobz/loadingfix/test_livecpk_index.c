/* LOADING-HD-1912 harness. harness_hd build <cache_dir> <root>...   -> cold scan, cache written, exit
 *                          harness_hd check <cache_dir> <root>... -q <name>...
 * check: loads the cache (verify pending), then, BEFORE the bulk folder check, answers each name like the hook would
 * (on-demand when compiled with OPT_LCPK_ONDEMAND) and compares with a Sider 7.4.1-like lookup (per-root
 * GetFileAttributesW, non-directory). Then runs the bulk check and prints the log. */
#include "fl26perf.c"
static uint8_t g_cfg[0x100];
static uint8_t* g_cfgp = g_cfg;
static msvc_wstring_t g_vec[64];
static wchar_t* native_lookup(const char* name) {
    if (*name == '\\' || *name == '/') name++;
    for (size_t r = 0; r < g_lcpk_nroots; r++) {
        wchar_t p[1024]; size_t rl = g_lcpk_root_lens[r];
        memcpy(p, g_lcpk_roots[r], rl * sizeof(wchar_t));
        MultiByteToWideChar(CP_UTF8, 0, name, -1, p + rl, (int)(1024 - rl));
        DWORD a = GetFileAttributesW(p);
        if (a != INVALID_FILE_ATTRIBUTES && !(a & FILE_ATTRIBUTE_DIRECTORY)) return _wcsdup(p);
    }
    return NULL;
}
static int same_path(const wchar_t* a, const wchar_t* b) {   /* '/' == '\\', case-insensitive (NTFS) */
    for (;; a++, b++) {
        wchar_t x = *a == L'/' ? L'\\' : towlower(*a), y = *b == L'/' ? L'\\' : towlower(*b);
        if (x != y) return 0;
        if (!x) return 1;
    }
}
int main(int argc, char** argv) {
    int a = 1, check = !strcmp(argv[a++], "check");
    const char* cache_dir = argv[a++];
    size_t n = 0;
    while (a < argc && strcmp(argv[a], "-q")) {
        wchar_t* w = (wchar_t*)calloc(MAX_PATH, sizeof(wchar_t));
        MultiByteToWideChar(CP_UTF8, 0, argv[a++], -1, w, MAX_PATH);
        g_vec[n].u.ptr = w; g_vec[n].len = wcslen(w); g_vec[n].cap = 300; n++;
    }
    msvc_wstr_vec_t* v = (msvc_wstr_vec_t*)(g_cfg + 0x68);
    v->beg = g_vec; v->end = g_vec + n; v->cap = g_vec + n;
    g_sider = (uintptr_t)&g_cfgp - 0x1a6238;
    g_sider_cfg_slot = &g_cfgp;
    g_sider_wcsdup = (sider_wcsdup_fn)_wcsdup;
    g_sider_have_live_orig = (sider_have_live_fn)native_lookup;
    g_flags_boot = 0xffffffffu;
    if (!build_livecpk_index(cache_dir)) { printf("HARNESS: roots not read\n"); return 2; }
    if (!check) {
        if (g_lcpk_ready || g_lcpk_verify_pending) { printf("HARNESS: build expected a cold cache\n"); return 3; }
        HANDLE th = CreateThread(NULL, 0, fl26perf_bg_thread, NULL, 0, NULL);
        DWORD t0 = GetTickCount();
        while (!strstr(g_log, "bg-scanned")) { Sleep(20); if (GetTickCount() - t0 > 60000) { printf("HARNESS: no scan\n"); return 4; } }
        InterlockedExchange(&g_bg_stop, 1); WaitForSingleObject(th, 5000);
        fwrite(g_log, 1, (size_t)g_log_len, stdout);
        return 0;
    }
    if (!g_lcpk_verify_pending) { printf("HARNESS: check expected a loaded cache\n"); return 5; }
    int idx = 0, fb = 0, bad = 0;
#ifdef OPT_LCPK_ONDEMAND
    { char why[256]; uint32_t nd = 0; lcpk_dir_t* d = lcpk_collect_dirs(&nd, why, sizeof why);
      if (d && od_build(d, nd)) InterlockedExchange(&g_od_open, 1); free(d); }
#endif
    for (a++; a < argc; a++) {
        const char* q = argv[a];
        wchar_t* ref = native_lookup(q);
        wchar_t* got = NULL; int answered = 0;
#ifdef OPT_LCPK_ONDEMAND
        if (g_od_open && od_index_exact(q)) { got = lcpk_lookup(q); answered = 1; }
#endif
        int same = !answered || ((!got && !ref) || (got && ref && same_path(got, ref)));
        idx += answered; fb += !answered; bad += !same;
        printf("query %-24s native=%-5s %s%s\n", q, ref ? "HIT" : "MISS", answered ? (got ? "index=HIT" : "index=MISS") : "fallback",
               same ? "" : "  <-- DIFERENTE");
    }
#ifdef OPT_LCPK_ONDEMAND
    od_close(); free(g_od_dirs); g_od_dirs = NULL;
#endif
    lcpk_verify_loaded();
    fwrite(g_log, 1, (size_t)g_log_len, stdout);
    printf("RESUMO index=%d fallback=%d diferentes=%d\n", idx, fb, bad);
    return 0;
}
