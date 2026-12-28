/* test_primer_anio (25/12/2026, the user: "clasificados reales 2027 en la primera temporada"): the real fl26swiss.c over the world
   file's own lines and leagues, the squads' strength and the game's own Libertadores lists made up at random.

     python test_primer_anio.py <world folder> primer.txt
     zig cc -O2 -fno-sanitize=undefined -w test_primer_anio.c -o test_primer_anio.exe
     test_primer_anio.exe <fl26world.txt> primer.txt [careers]

   A career of 2026: day 0 the Libertadores' groups (set_clubs of reg 9: lib9_clean, cont_swap, lib9_holders) and reg 8, day 14 its
   phase 2, day 49 the Copa Sudamericana; the Argentine clubs of each are the world's forder / fholder ones, no more, no fewer.
   2027: the given order and holders no longer count, a holder kept in the career does. Exit code 1 on any failure. */
#define FL26_RCAL_TEST
#define FL26_STATE_TEST
#include "fl26swiss.c"
#include <stdio.h>
#include <stdlib.h>
#include <setjmp.h>
static int g_day = 0, g_yr = 2026;
int rcal_test_today(void) { return g_day; }
int rcal_test_invites(int k, uint16_t id) { (void)k; (void)id; return 0; }
int rcal_test_recday(uint16_t id) { (void)id; return -1; }
int rcal_test_dayload(int d) { (void)d; return 0; }
int rcal_test_round(uint16_t id) { (void)id; return 0; }
int state_test_date(void) { return g_yr * 365 + g_day; }
uint32_t state_test_user(void) { return 0; }
const char* state_test_path(void) { return "test_primer_anio.bin"; }
static int fails = 0;
#define FAIL(...) do { if (++fails <= 20) { printf("FAIL: "); printf(__VA_ARGS__); printf("\n"); } } while (0)
static uint64_t g_rs = 88172645463325252ull;
static uint32_t rnd(uint32_t n) { g_rs ^= g_rs << 13; g_rs ^= g_rs >> 7; g_rs ^= g_rs << 17; return (uint32_t)(g_rs % n); }
#define NT 512
static unsigned char OWN[0x100], *BLKT, TEAM[NT * TEAM_STRIDE], *REC[65536], PL[0x100]; static char NAME[NT][72];
static int nt = 0, lgn[16], nl = 0, CUPREG[1024]; static uint16_t lgr[16]; static uint32_t lgc[16][48];
static jmp_buf out;
static unsigned char* rec_new(uint16_t id) { if (!REC[id]) { REC[id] = calloc(1, 0x800); *(uint16_t*)REC[id] = id; } return REC[id]; }
static void rec_set(uint16_t id, const uint32_t* c, int n)
{
  unsigned char* r = rec_new(id);
  for (int k = 0; k < 48; k++) ((uint32_t*)(r + 0x170))[k] = k < n ? c[k] : 0xffffffffu;
  *(uint32_t*)(r + 0x308) = (uint32_t)n << 16; *(uint32_t*)(r + 0x30c) = (uint32_t)n; *(uint16_t*)(r + 0x2fc) = n ? 2026 : 0xffff;
}
static void* f_owner(void) { return OWN; }
static unsigned char* f_rec(void* b, uint64_t id) { (void)b; return id < 65536 ? REC[id] : 0; }
static unsigned char* f_team(void* b, uint64_t h) { (void)b; uint32_t i = (uint32_t)h & 0x3fff; return i < (uint32_t)nt ? TEAM + i * TEAM_STRIDE : 0; }
static int STR[NT];
static unsigned char* f_player(void* b, uint64_t h)      /* hi: the team's row << 1 | goalkeeper */
{
  (void)b; uint32_t hi = (uint32_t)(h >> 32);
  memset(PL, STR[hi >> 1], sizeof PL); PL[7] = hi & 1 ? 0 : 0x10; *(uint32_t*)(PL + 0x30) = hi; return PL;
}
static unsigned char* f_none(uint64_t id) { (void)id; return 0; }
static void f_user(void* b, uint32_t* t, const char* s, int* m) { (void)b; (void)s; (void)m; *t = 0; }
static uint32_t* f_right(uint32_t* o, uint16_t s, uint32_t r) { (void)s; (void)r; *o = 0; return o; }
static void f_winner(uint32_t* o, uint16_t id) { unsigned char* r = REC[id]; *o = r && rec_count(r) == 2 ? rec_clubs(r)[id >> 10 & 1] : 0; }
static void f_free(void* t, uint16_t id) { (void)t; (void)id; }
static char f_set(uint64_t id, u32vec* l, uint64_t f) { (void)id; (void)l; (void)f; longjmp(out, 1); }
static void stub(uint32_t rva, void* fn) { unsigned char* p = (unsigned char*)g_base + rva; p[0] = 0xFF; p[1] = 0x25; *(uint32_t*)(p + 2) = 0; *(uint64_t*)(p + 6) = (uint64_t)(uintptr_t)fn; }
static uint16_t SREG, SKO;    /* the Copa Sudamericana of the world under test and its knockout */
static int lgi(uint16_t r) { for (int i = 0; i < nl; i++) if (lgr[i] == r) return i; return -1; }
static int in_lg(uint16_t r, uint32_t c) { int i = lgi(r); return i >= 0 && has_club(lgc[i], (unsigned)lgn[i], c); }
static const char* nm(uint32_t c) { return (c & 0x3fff) < (uint32_t)nt ? NAME[c & 0x3fff] : "?"; }
static uint32_t cl(uint32_t id) { for (int i = 0; i < nt; i++) if (*(uint32_t*)(TEAM + i * TEAM_STRIDE) >> 14 == id) return *(uint32_t*)(TEAM + i * TEAM_STRIDE); return 0; }
static void args(const char* p, uint16_t* v, int* n, const char* key, int ncol)
{
  const char* q = strstr(p, key); if (!q) return; q += strlen(key);
  for (;;) { for (int i = 0; i < ncol; i++) { char* e; v[(*n)++] = (uint16_t)strtoul(q, &e, 10); q = e; if (i < ncol - 1) q++; } if (*q != ',') break; q++; }
}
static void expect(const char* what, const uint32_t* have, int n, const uint32_t* want, int m, int t)
{
  int miss = 0, extra = 0; char b[600]; b[0] = 0;
  for (int i = 0; i < m; i++) if (!has_club(have, (unsigned)n, want[i])) { miss++; snprintf(b + strlen(b), sizeof b - strlen(b), " -%s", nm(want[i])); }
  for (int i = 0; i < n; i++) if (!has_club(want, (unsigned)m, have[i])) { extra++; snprintf(b + strlen(b), sizeof b - strlen(b), " +%s", nm(have[i])); }
  if (miss || extra || n != m) FAIL("career %d, %s: %d Argentine club(s), %d wanted:%s", t, what, n, m, b);
}
static int argent(const uint32_t* c, int n, uint32_t* o) { int k = 0; for (int i = 0; i < n; i++) if (in_lg(30, c[i])) o[k++] = c[i]; return k; }
static LONG WINAPI crash(EXCEPTION_POINTERS* e)
{
  uintptr_t ip = (uintptr_t)e->ContextRecord->Rip, sp = *(uintptr_t*)e->ContextRecord->Rsp;
  printf("FAIL: crash at %llx (the game's +0x%llx), called from +0x%llx\n", (unsigned long long)ip, (unsigned long long)(ip - g_base), (unsigned long long)(sp - (uintptr_t)GetModuleHandleA(0)));
  fflush(stdout); ExitProcess(3);
}
static void clear(void)
{
  g_nseed = g_ncupwin = 0; memset(g_nmap, 0, sizeof g_nmap); memset(g_ccup_nf, 0, sizeof g_ccup_nf); g_nlibq_sanitize = 0; g_libq_sanitize_day = -999; g_nlibdup = 0;
  for (int i = 0; i < g_nlpre; i++) { g_lpre[i].filled_year = -1; g_lpre[i].nclub = 0; }
  for (int i = 0; i < g_nccup; i++) { g_ccup[i].filled_year = -1; g_ccup_anew_year[i] = -1; }
  for (int i = 0; i < 65536; i++) if (REC[i] && lgi((uint16_t)i) < 0) rec_set((uint16_t)i, 0, 0);
  for (int i = 0; i < 8; i++) *(uint16_t*)(BLKT + 0x7000000 + i * MATCH_STRIDE) = 0xffff;
  g_last_day = -1; g_year_off = 0; g_st_day = -1;
}
int main(int argc, char** argv)
{
  SetUnhandledExceptionFilter(crash);
  if (argc < 3) { printf("test_primer_anio.exe <fl26world.txt> primer.txt [careers]\n"); return 2; }
  int rounds = argc > 3 ? atoi(argv[3]) : 300;
  g_base = (uintptr_t)VirtualAlloc(0, 0x3600000, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
  memset((void*)(g_base + 0x1000000), 0xCC, 0x1000000);        /* the game's code: what is not stubbed stops the test and names itself */
  BLKT = (unsigned char*)VirtualAlloc(0, 0x8000000, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
  *(void**)(OWN + 0x48) = BLKT; *(void**)(OWN + 0x78) = BLKT;
  stub(OWNER_RVA, f_owner); stub(GETREC_RVA, f_rec); stub(FINDREC_RVA, f_rec); stub(TABLE_RVA, f_none); stub(TEAMGET_RVA, f_team);
  stub(PLAYERGET_RVA, f_player); stub(USERCLUB_RVA, f_user); stub(RIGHT_RVA, f_right); stub(FREETAB_RVA, f_free); stub(SETCL_RVA, f_set); stub(FIXFIND_RVA, f_none); stub(WINNER_RVA, f_winner);
  g_tramp_setcl = (unsigned char*)f_set;
  { unsigned char* b = (unsigned char*)g_base + MATCH_BASE_SITE; b[0] = 0x48; b[1] = 0x8d; b[2] = 0x88; *(uint32_t*)(b + 3) = 0x7000000;
    b = (unsigned char*)g_base + MATCH_CAP_SITE; b[0] = 0x81; b[1] = 0xff; *(uint32_t*)(b + 2) = 8; for (int i = 0; i < 8; i++) *(uint16_t*)(BLKT + 0x7000000 + i * MATCH_STRIDE) = 0xffff; }
  static char line[1 << 20]; static uint32_t v[1 << 14]; static uint16_t w[1 << 14];
  FILE* f = fopen(argv[2], "rb"); if (!f) return 2;
  uint32_t nat[32]; int nnat = 0;
  while (fgets(line, sizeof line, f)) {
    char* e = line + 1;
    if (line[0] == 'L') {
      int g = strtoul(e, &e, 10), slot = strtoul(e, &e, 10), co = strtoul(e, &e, 10); lgr[nl] = (uint16_t)g;
      for (;;) { char* q; uint32_t id = strtoul(e, &q, 10); if (q == e || !id) break; e = q;
        unsigned char* t = TEAM + nt * TEAM_STRIDE; uint32_t c = id << 14 | (uint32_t)nt;
        *(uint32_t*)t = c; t[0x41c] = (unsigned char)slot; *(uint16_t*)(t + 0x418) = (uint16_t)co; t[0x426] = 11;
        for (int k = 0; k < 11; k++) *(uint64_t*)(t + 0x14c + 8 * k) = (uint64_t)((uint32_t)nt << 1 | (k == 0)) << 32;
        lgc[nl][lgn[nl]++] = c; nt++; }
      rec_set((uint16_t)g, lgc[nl], lgn[nl]); nl++;
    } else if (line[0] == 'F') { for (;;) { char* q; uint32_t id = strtoul(e, &q, 10); if (q == e) break; e = q; uint32_t c = cl(id); if (c && nnat < 32) nat[nnat++] = c; } }
    else if (line[0] == 'T') { uint32_t id = strtoul(e, &e, 10), c = cl(id); if (c) { snprintf(NAME[c & 0x3fff], 72, "%s", e + 1); NAME[c & 0x3fff][strcspn(NAME[c & 0x3fff], "\r\n")] = 0; } }
  }
  fclose(f); g_test_teams = TEAM; g_test_nteams = (uint32_t)nt;
  for (int i = 1; i <= 10; i++) { v[0] = 0; w[2 * i - 2] = (uint16_t)i; w[2 * i - 1] = 4; } fl26_swiss_confed(w, 10);
  f = fopen(argv[1], "rb"); if (!f) return 2;
  static uint16_t acc[4096], lp[4096], fl[64], al[256], cc[4096], sg[32]; int nsg = 0, na = 0, nlp = 0, clp = 0, nfl = 0, nal = 0, ncc = 0, ccc = 0;
  while (fgets(line, sizeof line, f)) {
    unsigned a, b, c, d;
    if (sscanf(line, "uefa %u %u %u %u", &a, &b, &c, &d) == 4) { acc[na++] = a; acc[na++] = b; acc[na++] = c; acc[na++] = d; }
    else if (!strncmp(line, "lpre ", 5)) {
      int n0 = nlp; char* q; unsigned r = atoi(line + 5); lp[nlp++] = r; q = strstr(line, "cup="); lp[nlp++] = atoi(q + 4); q = strstr(line, "fill="); lp[nlp++] = atoi(q + 5);
      q = strstr(line, "days="); lp[nlp++] = atoi(q + 5); lp[nlp++] = atoi(strchr(q, ',') + 1); int at = nlp++, m = 0; args(line, lp + nlp, &m, "entry=", 2); lp[at] = m / 2; nlp += m; clp++; (void)n0;
      int g = (strstr(line, " po=1") ? 1 : 0) + (strstr(line, " feed=8") ? 2 : 0) + (strstr(line, " poko=1") ? 4 : 0); if (g) { fl[nfl++] = r; fl[nfl++] = g; }
      if (strstr(line, " single=1")) sg[nsg++] = r;
      uint16_t x[64]; int y = 0; args(line, x, &y, " alt=", 3); for (int i = 0; i < y; i += 3) { al[nal++] = r; al[nal++] = x[i]; al[nal++] = x[i + 1]; al[nal++] = x[i + 2]; }
    } else if (!strncmp(line, "ccup ", 5) && strstr(line, " groups=8 ") && strstr(line, "8:255")) {
      SREG = (uint16_t)atoi(line + 5); SKO = (uint16_t)atoi(strstr(line, " ko=") + 4); cc[ncc++] = SREG; cc[ncc++] = SKO; cc[ncc++] = 8; int at = ncc++, m = 0; args(line, cc + ncc, &m, "entry=", 2); cc[at] = m / 2; ncc += m; ccc++;
    } else if (!strncmp(line, "sline fl26_swiss_forder ", 24)) { int m = 0; for (char* q = line + 24, *e;; q = e) { uint32_t x = strtoul(q, &e, 10); if (e == q) break; v[m++] = x; } fl26_swiss_forder(v, m); }
    else if (!strncmp(line, "sline fl26_swiss_fholder ", 25)) { int m = 0; for (char* q = line + 25, *e;; q = e) { uint32_t x = strtoul(q, &e, 10); if (e == q) break; v[m++] = x; } fl26_swiss_fholder(v, m); }
  }
  fclose(f);
  fl26_swiss_access(acc, na / 4); fl26_swiss_ccup(cc, ccc); fl26_swiss_lpre(lp, clp); fl26_swiss_lpre_single(sg, nsg); fl26_swiss_lpre_flags(fl, nfl / 2); fl26_swiss_lpre_alt(al, nal / 4);
  for (int i = 0; i < g_nlpre; i++) { rec_new(g_lpre[i].reg); for (int k = 0; k < 19; k++) rec_new((uint16_t)(g_lpre[i].reg + 1024 * (k + 1))); }
  rec_new(SKO); rec_new(SREG); for (int g = 0; g < 8; g++) rec_new((uint16_t)(SREG + 1024 * (g + 1))); rec_new(9); rec_new(8);
  if (!g_nforder || !g_nfholder || g_nccup != 1 || !modern_conmebol() || modern_suda_ccup() != 0) { FAIL("the world: %d order(s), %d holder(s), %d Sudamericana", g_nforder, g_nfholder, g_nccup); return 1; }
  int p2 = -1; for (int i = 0; i < g_nlpre; i++) if (g_lpre[i].feed8) p2 = i;
  uint32_t G[8], S[8], H = 0, P2, x[64]; int ng = 0, ns = 0;
  for (int i = 0; i < g_nfholder; i++) if (in_lg(30, cl(g_fholder[i].id[0]))) G[ng++] = H = cl(g_fholder[i].id[0]);
  for (int i = 0; i < 5; i++) G[ng++] = cl(g_forder[0].id[i]);
  P2 = cl(g_forder[0].id[5]); for (int i = 6; i < 12; i++) S[ns++] = cl(g_forder[0].id[i]);
  *(uint16_t*)(BLKT + TODAY_OFF + 8) = 2026;
  int spare[2] = { 0, 0 };
  for (int t = 0; t < rounds; t++) {
    if (argc > 4 && t == atoi(argv[4]) + 1) { FILE* o = fopen("primer.log", "w"); if (o) { fwrite(g_log, 1, (size_t)g_log_len, o); fclose(o); } }
    g_log_len = 0; clear(); g_day = 0; g_yr = 2026; *(uint16_t*)(BLKT + TODAY_OFF + 8) = 2026;
    for (int i = 0; i < nt; i++) STR[i] = 60 + (int)rnd(40);
    uint32_t L[32], Q[8]; int n = 0, nq = 0;                       /* the game's own lists: its shipped clubs, the rest at random */
    for (int i = 0; i < nnat && n < 17; i++) if (rnd(4)) L[n++] = nat[i];
    while (n < 28) { uint32_t c = *(uint32_t*)(TEAM + rnd((uint32_t)nt) * TEAM_STRIDE); if (!has_club(L, (unsigned)n, c)) L[n++] = c; }
    while (nq < 8) { uint32_t c = *(uint32_t*)(TEAM + rnd((uint32_t)nt) * TEAM_STRIDE); if (!has_club(L, (unsigned)n, c) && !has_club(Q, (unsigned)nq, c)) Q[nq++] = c; }
    u32vec a = { L, L + 28, L + 28 }, q = { Q, Q + 8, Q + 8 };
    lib9_clean(&a); cont_swap(9, &a, "set_clubs"); lib9_holders(&a); rec_set(9, L, 28);
    cont_swap(8, &q, "set_clubs"); rec_set(8, Q, 8);
    int m = argent(L, 28, x); expect("Libertadores groups", x, m, G, ng, t); if (m > ng) spare[0]++;
    uint32_t w0[2]; lib9_titleholders(w0); if (!H || !same_club(w0[1], H)) FAIL("career %d: the Sudamericana's champion is %s", t, nm(w0[1]));
    if (argc > 4 && t == 0) { printf("groups:"); for (int i = 0; i < 28; i++) printf(" %s,", nm(L[i])); printf("\n"); }
    for (int d = 1; d < 49; d++) for (int i = 0; i < g_nlpre; i++) if (!g_lpre[i].poko && g_lpre[i].fill == d) { g_day = d; if (!setjmp(out)) lpre_fill(i); lpre_t* l = &g_lpre[i];                 /* lpre_commit, whose set_clubs is the game's */
      l->nclub = 2u * l->ties; rec_set(l->reg, l->club, (int)l->nclub); for (int k = 0; k < l->ties; k++) rec_set((uint16_t)(l->reg + 1024 * (k + 1)), l->club + 2 * k, 2);
      unsigned char* mt = BLKT + 0x7000000 + (i & 7) * MATCH_STRIDE; *(uint16_t*)mt = (uint16_t)(i & 7); *(uint16_t*)(mt + 4) = lpre_tie(l, 0); }    /* one of its match records is enough for lpre_clubs */
    uint32_t* pc = g_lpre[p2].club; m = argent(pc, 16, x); expect("Libertadores phase 2", x, m, &P2, 1, t);
    for (int k = 0; k < 8; k++) Q[k] = pc[2 * k + rnd(2)];                                  /* its winners in phase 3, four of them in the groups */
    rec_set(8, Q, 8); n = 28; for (int k = 0; k < 4; k++) L[n++] = Q[2 * k + rnd(2)]; rec_set(9, L, 32);
    g_day = 49; if (!setjmp(out)) ccup_fill_one(0, 0);
    if (g_ccup_nf[0] < 12) FAIL("career %d: the Sudamericana has %u club(s)", t, g_ccup_nf[0]);
    m = argent(g_ccup_field[0], (int)g_ccup_nf[0], x);
    int down = has_club(x, (unsigned)m, P2); uint32_t want[8]; memcpy(want, S, sizeof S); if (down) want[6] = P2;
    expect("Copa Sudamericana", x, m, want, 6 + down, t);
    for (unsigned i = 0; i < g_ccup_nf[0]; i++) if (has_club(L, 32, g_ccup_field[0][i])) FAIL("career %d: %s in both cups", t, nm(g_ccup_field[0][i]));
    if (argc > 4 && t == 0) { printf("phase 2: %s\nSudamericana:", nm(P2)); for (int i = 0; i < m; i++) printf(" %s,", nm(x[i])); printf("\n"); }
    /* the season after: by the league's own order, no given holder */
    clear(); g_day = 0; g_yr = 2027; *(uint16_t*)(BLKT + TODAY_OFF + 8) = 2027;
    lib9_titleholders(w0); if (w0[0] || w0[1]) FAIL("career %d: a given champion in 2027", t);
    final_t* s = seed_of(30); int bad = 0; for (unsigned i = 1; s && i < s->n; i++) bad += club_strength(BLKT, s->club[i - 1]) < club_strength(BLKT, s->club[i]);
    if (!s || bad) FAIL("career %d: 2027's order is not the squads'", t);
    clear(); *(uint16_t*)(BLKT + TODAY_OFF + 8) = 2026;                                    /* a champion the career has kept goes before the given one */
    uint32_t kept = lgc[lgi(30)][rnd(30)]; cupwin_t* cw = &g_cupwin[g_ncupwin++]; cw->reg = SKO; cw->day = abs_day(); cw->club = kept;
    lib9_titleholders(w0); if (!same_club(w0[1], kept)) FAIL("career %d: the kept champion does not count", t);
  }
  printf("%d careers, %d clubs; %d with one more Argentine club in the groups\n", rounds, nt, spare[0]);
  printf(fails ? "FAIL: %d\n" : "all checks passed\n", fails);
  return fails != 0;
}
