/* test_rzgeo (lab 02/12/2026): the New Year's even zones (fl26join's rz_balance, its zones by distance rz_geo) on the
   real fl26join.c, given a world file's lines (fl26_join_regional's homes, fl26_join_rzones, fl26_join_rzgeo).

     zig cc -O2 -fno-sanitize=undefined -w test_rzgeo.c -o test_rzgeo.exe -lkernel32
     test_rzgeo.exe <fl26world.txt> replay <clubs.txt>      the clubs as a New Year pass leaves them before the zones are
                                                           evened: lines "<team id> <league now> <league next> <place>";
                                                           prints "<team id> <league next>" after, and fl26join's log
     test_rzgeo.exe <fl26world.txt> stress [rounds] [seed]  random clubs of the world's homes in each set with distances:
                                                           the zones even, nobody lost, and (up to 9 clubs) no split of the
                                                           same sizes cheaper than rz_geo's (tried one by one)
     test_rzgeo.exe <fl26world.txt> fit [rounds] [seed]     lab 03/12/2026 (the user, item 5: "zonas de 4 a 6"): the sets of
                                                           jline fl26_join_rzfit at the New Year into 2027 (rz_fit) --
                                                           K = ceil(N/6) zones (fewer when one would have under 4), the
                                                           first K in use, 4-6 clubs each, even; the others empty; nobody
                                                           lost or added; no two clubs crossed (by their zones' order);
                                                           the fewest moves off the zones' runs any
                                                           even split gives; a club off the set kept off; before 2027 the old even
                                                           split. Then the 2027 New Year with the real 2026 zones (the
                                                           league lines' sizes) and the counts the plan gives
   Exit code 1 on any failure. */
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
static HMODULE sim_gmh(LPCSTR name) { (void)name; return 0; }
static FARPROC sim_gpa(HMODULE h, LPCSTR name) { (void)h; (void)name; return 0; }
#define GetModuleHandleA sim_gmh
#define GetProcAddress sim_gpa
#define DllMain DllMain_fl26join
#include "fl26join.c"
#include <stdlib.h>
#include <string.h>
/* 08/12/2026 (the CONMEBOL world, nissin's #178 + the lab's Argentina): the ids of the world file under test, by name from the
   environment (FL_IDS="key=id key=id ..."), else the 1.0 world's */
static int fl_id(const char* key, int dflt)
{
  const char* p = getenv("FL_IDS"); size_t n = strlen(key);
  while (p && *p) {
    while (*p == ' ' || *p == ',') p++;
    if (!strncmp(p, key, n) && p[n] == '=') return atoi(p + n + 1);
    while (*p && *p != ' ' && *p != ',') p++;
  }
  return dflt;
}
#undef GetModuleHandleA
#undef GetProcAddress

static uint32_t W_REG[8192], W_RZ[4096], W_RG[8192], W_FT[64]; static int N_REG, N_RZ, N_RG, N_FT;
static int CLUBS[2048];   /* the league lines' clubs= */
static int read_world(const char* path)
{
  FILE* f = fopen(path, "r");
  if (!f) return 0;
  static char line[65536];
  while (fgets(line, sizeof line, f)) {
    char name[64]; int off = 0; uint32_t* dst = 0; int* nd = 0; int cap = 0;
    unsigned lreg; char* cp;
    if (sscanf(line, "league %u", &lreg) == 1 && lreg < 2048 && (cp = strstr(line, " clubs=")) != 0) { CLUBS[lreg] = atoi(cp + 7); continue; }
    if (sscanf(line, "jline %63s %n", name, &off) != 1) continue;
    if (!strcmp(name, "fl26_join_regional")) { dst = W_REG; nd = &N_REG; cap = 8192; }
    else if (!strcmp(name, "fl26_join_rzones")) { dst = W_RZ; nd = &N_RZ; cap = 4096; }
    else if (!strcmp(name, "fl26_join_rzgeo")) { dst = W_RG; nd = &N_RG; cap = 8192; }
    else if (!strcmp(name, "fl26_join_rzfit")) { dst = W_FT; nd = &N_FT; cap = 64; }
    if (!dst) continue;
    char* p = line + off; *nd = 0;
    while (*p && *nd < cap) { char* e; unsigned long v = strtoul(p, &e, 10); if (e == p) break; dst[(*nd)++] = (uint32_t)v; p = e; }
  }
  fclose(f);
  return N_REG > 0 && N_RZ > 0;
}
static int fails = 0;
#define FAIL(...) do { printf("FAIL: " __VA_ARGS__); printf("\n"); fails++; } while (0)
static uint32_t rnd_s = 1;
static uint32_t rnd(void) { rnd_s = rnd_s * 1103515245u + 12345u; return rnd_s >> 8; }

static rcl_t C[RCL_MAX];
static int replay(const char* path)
{
  FILE* f = fopen(path, "r");
  if (!f) { FAIL("no file %s", path); return 0; }
  int n = 0; unsigned t, g, to; int rank;
  while (n < RCL_MAX && fscanf(f, "%u %u %u %d", &t, &g, &to, &rank) == 4) {
    int gi = rg_of((uint16_t)g), ti = rg_of((uint16_t)to);
    if (gi < 0 || ti < 0) { FAIL("league %u or %u is not in the pyramid", g, to); continue; }
    C[n].club = t << 14; C[n].g = gi; C[n].to = ti; C[n].rank = rank; C[n].tier = g_rg[ti].tier; C[n].fresh = 0; n++;
  }
  fclose(f);
  rz_balance(C, n, 0);
  fwrite(g_log, 1, (size_t)g_log_len, stdout); g_log_len = 0;
  printf("---- after\n");
  for (int i = 0; i < n; i++) printf("%u %u\n", C[i].club >> 14, g_rg[C[i].to].reg);
  return n;
}

/* the cost rz_geo gives a club in zone j of set k (the same rule, written again) */
static int my_cost(int k, const rcl_t* c, int j, int ownj)
{
  int dj = rzg_dist(k, c->club, j);
  return (dj == 0 ? 0 : dj == 1 ? 10 : dj == 2 ? 25 : 60 + 35 * (dj - 3)) + (ownj >= 0 && j != ownj ? 10 : 0);
}
static void stress(int rounds)
{
  /* the clubs with a home, the pool */
  int p = 0, ng = (int)W_REG[p++]; p += 6 * ng;
  int nh = (int)W_REG[p++];
  uint32_t* hc = &W_REG[p];
  for (int s = 0; s < g_nrzset; s++) {
    int gi[64], z = 0;
    for (int k = 0; k < g_nrz && z < 64; k++) if (g_rz_set[k] == s) { int g = rg_of(g_rz_reg[k]); if (g >= 0) gi[z++] = g; }
    if (z < 2) continue;
    int geo = -1;
    for (int k = 0; k < g_nrzg; k++) if (g_rzg_zone[k][0] == g_rg[gi[0]].reg) geo = k;
    int worse = 0, checked = 0, moves = 0;
    for (int r = 0; r < rounds; r++) {
      int n = geo >= 0 && r % 2 ? 4 + (int)(rnd() % 6) : 8 + (int)(rnd() % 40);
      if (n > RZG_N) n = RZG_N;
      uint32_t used[RZG_N]; int nu = 0;
      for (int i = 0; i < n; i++) {
        uint32_t t;
        for (;;) { t = hc[2 * (rnd() % (uint32_t)nh)]; int dup = 0; for (int q = 0; q < nu; q++) dup |= used[q] == t; if (!dup) break; }
        used[nu++] = t;
        C[i].club = t << 14; C[i].rank = 1 + (int)(rnd() % 12); C[i].fresh = 0;
        C[i].to = gi[rnd() % (uint32_t)z];
        int arrival = rnd() % 3 == 0;
        C[i].g = arrival ? rg_of(30) : C[i].to;                 /* an arrival: from the LPF (any league off the set) */
        if (!arrival && rnd() % 5 == 0) C[i].to = gi[rnd() % (uint32_t)z];   /* placed elsewhere by the pass */
        if (C[i].g < 0) C[i].g = gi[0];
      }
      rcl_t before[RZG_N]; memcpy(before, C, sizeof(rcl_t) * (size_t)n);
      rz_balance(C, n, 0);
      g_log_len = 0;
      int cnt[64] = { 0 };
      for (int i = 0; i < n; i++) {
        int j = -1; for (int q = 0; q < z; q++) if (C[i].to == gi[q]) j = q;
        if (j < 0) { FAIL("set %u..: a club left the set", g_rg[gi[0]].reg); break; }
        cnt[j]++;
        moves += C[i].to != before[i].to;
      }
      int hi = 0, lo = 0;
      for (int q = 1; q < z; q++) { if (cnt[q] > cnt[hi]) hi = q; if (cnt[q] < cnt[lo]) lo = q; }
      if (cnt[hi] - cnt[lo] > 1) FAIL("set %u..: zones %d and %d clubs after (%d clubs)", g_rg[gi[0]].reg, cnt[hi], cnt[lo], n);
      if (geo < 0 || n > 9) continue;
      /* every split of the same even sizes: none cheaper */
      int col[8], own[RZG_N];
      for (int q = 0; q < z; q++) { col[q] = -1; for (int y = 0; y < g_rzg_nz[geo]; y++) if (g_rzg_zone[geo][y] == g_rg[gi[q]].reg) col[q] = y; }
      for (int i = 0; i < n; i++) { own[i] = -1; for (int q = 0; q < z; q++) if (before[i].g == gi[q]) own[i] = q; }
      int got = 0;
      for (int i = 0; i < n; i++) for (int q = 0; q < z; q++) if (C[i].to == gi[q]) got += my_cost(geo, &before[i], col[q], own[i] < 0 ? -1 : col[own[i]]);
      int best = 1 << 30, a[RZG_N] = { 0 };
      long total = 1; for (int i = 0; i < n; i++) total *= z;
      for (long x = 0; x < total; x++) {
        long y = x; int cc[8] = { 0 };
        for (int i = 0; i < n; i++) { a[i] = (int)(y % z); y /= z; cc[a[i]]++; }
        int h2 = 0, l2 = 0; for (int q = 1; q < z; q++) { if (cc[q] > cc[h2]) h2 = q; if (cc[q] < cc[l2]) l2 = q; }
        if (cc[h2] - cc[l2] > 1) continue;
        int cost = 0; for (int i = 0; i < n; i++) cost += my_cost(geo, &before[i], col[a[i]], own[i] < 0 ? -1 : col[own[i]]);
        if (cost < best) best = cost;
      }
      checked++;
      if (got > best) { worse++; if (worse <= 5) FAIL("set %u.. (%d clubs): rz_geo's split costs %d, one costs %d", g_rg[gi[0]].reg, n, got, best); }
    }
    printf("set %u.. (%d zones%s): %d round(s), %d move(s)%s", g_rg[gi[0]].reg, z, geo >= 0 ? ", by distance" : "", rounds, moves,
           geo >= 0 ? "" : "\n");
    if (geo >= 0) printf(", %d checked against every split, %d dearer\n", checked, worse);
  }
}

/* ---- lab 03/12/2026: rz_fit ---- */
static int fit_K(int N)
{
  int K = (N + g_rzf_max - 1) / g_rzf_max;
  if (K * g_rzf_min > N) K = N / g_rzf_min;
  return K < 1 ? 1 : K;
}
static uint32_t g_tid = 90000;
/* a New Year's clubs of set gi[0..z): per zone, its stayers (st[j]) and arrivals (ar[j]: from off the set, or fresh);
   plus some clubs off the set (to the Interior) that must stay where the pass put them */
static int fit_make(const int* gi, int z, const int* st, const int* ar, int gout, int nout)
{
  int n = 0;
  for (int j = 0; j < z; j++) {
    for (int i = 0; i < st[j] && n < RCL_MAX; i++, n++) {
      C[n].club = (g_tid++) << 14; C[n].g = gi[j]; C[n].to = gi[j]; C[n].rank = 1 + i; C[n].tier = g_rg[gi[j]].tier; C[n].fresh = 0;
    }
    for (int i = 0; i < ar[j] && n < RCL_MAX; i++, n++) {
      C[n].club = (g_tid++) << 14; C[n].g = gout >= 0 && rnd() % 2 ? gout : gi[j]; C[n].to = gi[j]; C[n].rank = 1 + (int)(rnd() % 12);
      C[n].tier = g_rg[gi[j]].tier; C[n].fresh = C[n].g == gi[j];
    }
  }
  for (int i = 0; i < nout && n < RCL_MAX && gout >= 0; i++, n++) {   /* leaving the set: placed elsewhere by the pass */
    int j = (int)(rnd() % (uint32_t)z);
    C[n].club = (g_tid++) << 14; C[n].g = gi[j]; C[n].to = gout; C[n].rank = 1 + i; C[n].tier = g_rg[gout].tier; C[n].fresh = 0;
  }
  return n;
}
/* checks one fitted New Year; quiet: no per-set line. Returns K (g_worst: the most zones a club was moved off its run) */
static int g_worst = 0;
static int fit_check(const int* gi, int z, const rcl_t* before, int n, int season, const char* what, int* moved_out)
{
  int N = 0, cnt[64] = { 0 }, stay[64] = { 0 };
  for (int i = 0; i < n; i++) {
    int jt = -1, jb = -1, jg = -1;
    for (int q = 0; q < z; q++) { if (C[i].to == gi[q]) jt = q; if (before[i].to == gi[q]) jb = q; if (before[i].g == gi[q]) jg = q; }
    if (C[i].club != before[i].club || C[i].g != before[i].g) FAIL("%s: a club's record changed", what);
    if (jb < 0) { if (jt >= 0) FAIL("%s: %08x, off the set, put in it", what, C[i].club); continue; }
    if (jt < 0) { FAIL("%s: %08x left the set", what, C[i].club); continue; }
    N++; cnt[jt]++;
    if (jg >= 0 && !before[i].fresh) stay[jg]++;
  }
  if (season + 1 < g_rzf_from) {                       /* the old even split, every zone */
    int hi = 0, lo = 0;
    for (int q = 1; q < z; q++) { if (cnt[q] > cnt[hi]) hi = q; if (cnt[q] < cnt[lo]) lo = q; }
    if (cnt[hi] - cnt[lo] > 1) FAIL("%s (before %d): zones %d and %d", what, g_rzf_from, cnt[hi], cnt[lo]);
    return z;
  }
  int K = fit_K(N); if (K > z) K = z;
  int hi = -1, lo = -1;
  for (int q = 0; q < z; q++) {
    if (q >= K) { if (cnt[q]) FAIL("%s: zone %d of %d has %d club(s), %d zones in use", what, q + 1, z, cnt[q], K); continue; }
    if (!cnt[q]) FAIL("%s: zone %d of the %d in use is empty", what, q + 1, K);
    if (hi < 0 || cnt[q] > cnt[hi]) hi = q;
    if (lo < 0 || cnt[q] < cnt[lo]) lo = q;
  }
  if (hi >= 0 && cnt[hi] - cnt[lo] > 1) FAIL("%s: %d clubs in %d zones, %d and %d", what, N, K, cnt[hi], cnt[lo]);
  if ((N >= 8 && N <= 6 * z) || (N >= g_rzf_min && N <= g_rzf_max))
    for (int q = 0; q < K; q++) if (cnt[q] < g_rzf_min || cnt[q] > g_rzf_max) FAIL("%s: %d clubs, zone %d has %d", what, N, q + 1, cnt[q]);
  /* the runs (the stayers' zones grouped in K consecutive runs; another zone, the nearest's), written again */
  int S[64], ns = 0, run_of[64], org[RCL_MAX], zz[RCL_MAX], idx[RCL_MAX], m = 0;
  for (int q = 0; q < z; q++) if (stay[q]) S[ns++] = q;
  if (!ns) for (int q = 0; q < z; q++) S[ns++] = q;
  for (int q = 0; q < z; q++) {
    int best = 0;
    for (int y = 1; y < ns; y++) if (abs(S[y] - q) < abs(S[best] - q)) best = y;
    run_of[q] = best * K / ns;
  }
  for (int i = 0; i < n; i++) {
    int jg = -1, jb = -1, jt = -1;
    for (int q = 0; q < z; q++) { if (before[i].g == gi[q]) jg = q; if (before[i].to == gi[q]) jb = q; if (C[i].to == gi[q]) jt = q; }
    if (jb < 0 || jt < 0) continue;
    org[m] = jg >= 0 && !before[i].fresh ? jg : jb; zz[m] = jt; idx[m] = i; m++;
  }
  /* no two cross: by their zone, the new zones never go back */
  for (int x = 0; x < m; x++)
    for (int y = 0; y < m; y++)
      if (org[x] < org[y] && zz[x] > zz[y]) { FAIL("%s: %08x of zone %d to %d, %08x of zone %d to %d (crossed)", what, C[idx[x]].club, org[x] + 1, zz[x] + 1, C[idx[y]].club, org[y] + 1, zz[y] + 1); x = m; break; }
  /* the clubs moved off their run: the fewest any even split in that order gives (every choice of the bigger zones) */
  int got = 0, worst = 0;
  for (int x = 0; x < m; x++) { int d = abs(zz[x] - run_of[org[x]]); got += d; if (d > worst) worst = d; }
  if (K <= 16) {
    int so[RCL_MAX]; for (int x = 0; x < m; x++) so[x] = org[x];
    for (int x = 1; x < m; x++) for (int y = x; y > 0 && so[y] < so[y - 1]; y--) { int t = so[y]; so[y] = so[y - 1]; so[y - 1] = t; }
    int best = -1, e = m % K;
    for (int mask = 0; mask < (1 << K); mask++) {
      int bits = 0; for (int q = 0; q < K; q++) bits += (mask >> q) & 1;
      if (bits != e) continue;
      int cost = 0, q = 0, in = 0;
      for (int x = 0; x < m; x++) {
        while (q + 1 < K && in >= m / K + ((mask >> q) & 1)) { q++; in = 0; }
        in++; cost += abs(q - run_of[so[x]]);
      }
      if (best < 0 || cost < best) best = cost;
    }
    if (got != best) FAIL("%s: the clubs are %d zone(s) off their runs in all, the least is %d", what, got, best);
  }
  *moved_out += got;
  g_worst = worst;
  return K;
}
static void fit_stress(int rounds)
{
  int gout = rg_of((uint16_t)fl_id("int", 100));        /* the Interior: where the pass sends some */
  for (int s = 0; s < g_nrzset; s++) {
    int gi[64], z = 0;
    for (int k = 0; k < g_nrz && z < 64; k++) if (g_rz_set[k] == s) { int g = rg_of(g_rz_reg[k]); if (g >= 0) gi[z++] = g; }
    if (z < 2 || rzf_set_of(g_rg[gi[0]].reg) != s) continue;
    int Ks[16] = { 0 }, moved = 0, olds = 0;
    for (int r = 0; r < rounds; r++) {
      int st[64] = { 0 }, ar[64] = { 0 };
      int kind = r % 4;                                 /* 0: a 2026 layout (2-5 a zone); 1: a fitted one (first K0 zones);
                                                           2: a fitted one, arrivals anywhere; 3: few clubs */
      if (kind == 0) for (int j = 0; j < z; j++) st[j] = 1 + (int)(rnd() % 5);
      else if (kind == 3) { int N = 1 + (int)(rnd() % 14); for (int i = 0; i < N; i++) st[rnd() % (uint32_t)z]++; }
      else { int K0 = 1 + (int)(rnd() % (uint32_t)z); for (int j = 0; j < K0; j++) st[j] = 3 + (int)(rnd() % 4); }
      int na = kind == 0 ? 0 : (int)(rnd() % 6);
      for (int i = 0; i < na; i++) ar[kind == 1 ? rnd() % (uint32_t)z : rnd() % (uint32_t)z]++;
      int n = fit_make(gi, z, st, ar, gout, (int)(rnd() % 8));
      rcl_t before[RCL_MAX]; memcpy(before, C, sizeof(rcl_t) * (size_t)n);
      int season = r % 9 == 8 ? 2025 : 2026 + (int)(rnd() % 3);
      rz_balance(C, n, season);
      g_log_len = 0;
      char what[64]; snprintf(what, sizeof what, "set %u.. round %d (%d)", g_rg[gi[0]].reg, r, season + 1);
      int K = fit_check(gi, z, before, n, season, what, &moved);
      if (season + 1 < g_rzf_from) olds++;
      else if (K < 16) Ks[K]++;
    }
    printf("set %u.. (%d zones, fitted): %d round(s), %d before %d; zones in use:", g_rg[gi[0]].reg, z, rounds, olds, g_rzf_from);
    for (int k = 1; k < 16; k++) if (Ks[k]) printf(" %dx%d", Ks[k], k);
    printf("; %d zone step(s) off the runs in all\n", moved);
  }
}
/* the New Year into 2027 with the real 2026 zones: each region's clubs down to the count the plan gives (64 out to the
   Federal A and the Interior), nobody in */
static void fit_2027(void)
{
  static const struct { uint16_t host; int n; const char* name; } P[8] = {
    { 112, 23, "Norte" }, { 144, 19, "Litoral Norte" }, { 182, 16, "Litoral Sur" }, { 203, 29, "Centro" },
    { 214, 14, "Cuyo" }, { 220, 32, "Pampeana Norte" }, { 231, 15, "Pampeana Sur" }, { 238, 33, "Patagonica" } };
  int gout = rg_of((uint16_t)fl_id("int", 100));
  for (int p = 0; p < 8; p++) {
    char hk[4] = { 'h', (char)('0' + p), 0 };
    uint16_t host = (uint16_t)fl_id(hk, P[p].host);
    int s = rzf_set_of(host);
    if (s < 0) { FAIL("2027: %s (%u) is not a fitted set", P[p].name, host); continue; }
    int gi[64], z = 0, st[64] = { 0 }, ar[64] = { 0 }, tot = 0;
    for (int k = 0; k < g_nrz && z < 64; k++) if (g_rz_set[k] == s) { int g = rg_of(g_rz_reg[k]); if (g >= 0) gi[z++] = g; }
    for (int j = 0; j < z; j++) { st[j] = CLUBS[g_rg[gi[j]].reg]; tot += st[j]; }
    int out = tot - P[p].n;
    for (int i = 0; i < out; ) { int j = (int)(rnd() % (uint32_t)z); if (st[j]) { st[j]--; i++; } }
    int n = fit_make(gi, z, st, ar, gout, out);
    rcl_t before[RCL_MAX]; memcpy(before, C, sizeof(rcl_t) * (size_t)n);
    rz_balance(C, n, 2026);
    char what[64]; snprintf(what, sizeof what, "2027 %s", P[p].name);
    int moved = 0, K = fit_check(gi, z, before, n, 2026, what, &moved);
    if (g_worst > 1) FAIL("%s: a club %d zones off its run", what, g_worst);
    int cnt[64] = { 0 };
    for (int i = 0; i < n; i++) for (int q = 0; q < z; q++) if (C[i].to == gi[q] && before[i].to != gout) cnt[q]++;
    printf("2027 %-15s %2d clubs of %2d in %2d zones (2026:", P[p].name, P[p].n, tot, z);
    for (int j = 0; j < z; j++) printf(" %d", CLUBS[g_rg[gi[j]].reg]);
    printf(") -> %d zones:", K);
    for (int q = 0; q < K; q++) printf(" %d", cnt[q]);
    printf("; %d step(s) off the runs, at most %d zone a club\n", moved, g_worst);
    if (p == 1) { fwrite(g_log, 1, (size_t)g_log_len, stdout); }
    g_log_len = 0;
  }
}

int main(int argc, char** argv)
{
  if (argc < 3 || !read_world(argv[1])) { printf("usage: test_rzgeo <fl26world.txt> replay <clubs.txt> | stress [rounds] [seed]\n"); return 2; }
  fl26_join_regional(W_REG, N_REG);
  fl26_join_rzones(W_RZ, N_RZ);
  if (N_RG) fl26_join_rzgeo(W_RG, N_RG);
  if (N_FT) fl26_join_rzfit(W_FT, N_FT);
  fwrite(g_log, 1, (size_t)g_log_len, stdout); g_log_len = 0;
  if (!strcmp(argv[2], "replay") && argc > 3) replay(argv[3]);
  else if (!strcmp(argv[2], "stress")) { rnd_s = argc > 4 ? (uint32_t)atoi(argv[4]) : 1; stress(argc > 3 ? atoi(argv[3]) : 200); }
  else if (!strcmp(argv[2], "fit")) {
    rnd_s = argc > 4 ? (uint32_t)atoi(argv[4]) : 1;
    if (!N_FT || !g_nrzf) FAIL("the world has no jline fl26_join_rzfit");
    else { fit_stress(argc > 3 ? atoi(argv[3]) : 200); fit_2027(); }
  }
  printf(fails ? "%d FAILURE(S)\n" : "all checks passed\n", fails);
  return fails ? 1 : 0;
}
