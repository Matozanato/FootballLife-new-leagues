/* test_p7copa (prueba 7, 10/12/2026, the user: "implementá la Copa Argentina como en el plan, y comprobá lo de la hipótesis
   (que las tablas guardadas sigan estando al cargar la partida del 31/12 después de reiniciar el juego)"): the Copa
   Argentina's 64 from 2027 by last season (AFA, Boletín Especial 6812), through the real fl26swiss.c over the world file's
   own lines (sline fl26_swiss_tcup of the Copa and the cups it names, fl26_swiss_tcbest), with the save's state file
   (FL26_STATE_TEST: the game's date, the user's club and the file are the test's).

     zig cc -O2 -fno-sanitize=undefined -w test_p7copa.c -o test_p7copa.exe
     test_p7copa.exe <fl26world.txt> <state file> [careers]

   Each career: every league the Copa's first round names gets a final table of 2026 (clubs of its own); the kept cups it
   names (the B Metro's Reducido, the Primera C's final and Reducido) a winner -- often a club one of those leagues' tables
   has at a top place, as the real ones are; the tcbest table's leagues (the Primera Nacional's zones) their 8ths' points,
   goal difference and goals, ties often. On 27/12/2026 (day 360, as the New Year keep of prueba 6's log) the tables and
   winners are kept and the 8ths ranked (tcb_order / tcb_keep: tcb_make's own steps, the game's rows aside) and written to
   the state file; the game is quit and the save of 31/12/2026 loaded after the restart; on 04/01/2027 (the Copa's fill)
   the first round's sources are taken as tc_make_ takes them: the seed-marked first, then tie by tie, A then B, each
   passing over the clubs taken before it. Checks:
     - 64 clubs, none missing, none twice; the LPF's 30 the LPF table's 30 first;
     - exactly the clubs of the rule, worked out here apart: the kept winners; each league's places from the first one
       named, passing over the kept winners; the best 8th of the zones by points, goal difference, goals, then the lot;
     - the tables are read back from the file after the restart (the user's hypothesis), not before: a save of 21/12/2026
       (before the keep) loaded after a restart has none (the New Year keep comes again on its day 360, from the game);
       another club's career reads none.
   Exit code 1 on any failure. */
#define FL26_RCAL_TEST
#define FL26_STATE_TEST
#define FL26_TEST_CSEED
#include "fl26swiss.c"
#include <stdio.h>
#include <stdlib.h>

static int g_today_test = 0, g_year_now = 2026;
static uint32_t g_user_test = 0;
static char g_path_test[MAX_PATH + 64];
int rcal_test_today(void) { return g_today_test; }
int rcal_test_invites(int k, uint16_t id) { (void)k; (void)id; return 0; }
int rcal_test_recday(uint16_t id) { (void)id; return -1; }
int rcal_test_dayload(int d) { (void)d; return 0; }
int rcal_test_round(uint16_t id) { (void)id; return 0; }
int state_test_date(void) { return g_year_now * 365 + g_today_test; }
uint32_t state_test_user(void) { return g_user_test; }
const char* state_test_path(void) { return g_path_test; }
static uint32_t t_cseed(int year) { return 0x1234567u ^ (uint32_t)year; }

static int fails = 0;
#define FAIL(...) do { fails++; if (fails <= 25) { printf("FAIL: "); printf(__VA_ARGS__); printf("\n"); } } while (0)
#define CLUB(i) ((uint32_t)(i) << 14 | 0x1000)

static void go(int year, int day) { g_year_now = year; g_today_test = day; abs_day(); }
static void restart(void)            /* the game quit and started again: what the DLL holds in memory is gone */
{
  memset(g_final, 0, sizeof g_final); g_nfinal = 0;
  memset(g_cupwin, 0, sizeof g_cupwin); g_ncupwin = 0;
  memset(g_seed, 0, sizeof g_seed); g_nseed = 0;
  g_year_off = 0; g_last_day = -1; g_timeline = 0;
  g_new_career = 0; g_day_ticked = 0; g_first_day = -1;
  g_built_gdate = -1; g_built_stored = 0;
  g_st_off = g_st_day = -0x7fffffff; g_st_user = 0; g_st_busy = 0; g_st_read_back = 0;
}
static void keep_table(uint16_t reg, const uint32_t* club, int n)
{
  final_t* f = 0;
  for (int i = 0; i < g_nfinal; i++) if (g_final[i].reg == reg) f = &g_final[i];
  if (!f) f = &g_final[g_nfinal++];
  f->reg = reg; f->n = (uint16_t)n; f->day = abs_day();
  for (int k = 0; k < n; k++) f->club[k] = club[k];
}
static void keep_winner(uint16_t reg, uint32_t c)
{
  cupwin_t* w = 0;
  for (int i = 0; i < g_ncupwin; i++) if (g_cupwin[i].reg == reg) w = &g_cupwin[i];
  if (!w) w = &g_cupwin[g_ncupwin++];
  w->reg = reg; w->day = abs_day(); w->club = c;
}
static uint64_t g_rs = 88172645463325252ull;
static uint32_t rnd(uint32_t n) { g_rs ^= g_rs << 13; g_rs ^= g_rs >> 7; g_rs ^= g_rs << 17; return n ? (uint32_t)(g_rs % n) : 0; }
static int read_vals(const char* p, uint32_t* v, int cap)
{
  int n = 0;
  for (char* e; n < cap; p = e) { unsigned long x = strtoul(p, &e, 10); if (e == p) break; v[n++] = (uint32_t)x; }
  return n;
}

/* the leagues the Copa's first round names */
#define NL 32
static struct { uint16_t reg; int maxpos, minpos, cnt, seed, n, tcb; uint32_t club[FINAL_MAX]; } L[NL]; static int nl = 0;
static uint16_t kept_reg[8]; static int nkept = 0;
static int lg_ix(uint16_t reg) { for (int i = 0; i < nl; i++) if (L[i].reg == reg) return i; return -1; }

int main(int argc, char** argv)
{
  if (argc < 3) { printf("test_p7copa.exe <fl26world.txt> <state file> [careers]\n"); return 2; }
  int careers = argc > 3 ? atoi(argv[3]) : 300;
  snprintf(g_path_test, sizeof g_path_test, "%s", argv[2]);
  g_cseed_hook = t_cseed;
  FILE* f = fopen(argv[1], "rb");
  if (!f) { printf("no %s\n", argv[1]); return 2; }
  static char line[1 << 16]; static uint32_t v[1 << 14];
  int ntc = 0, ntb = 0;
  while (fgets(line, sizeof line, f)) {
    if (!strncmp(line, "sline fl26_swiss_tcup ", 22)) { int n = read_vals(line + 22, v, 1 << 14); if (fl26_swiss_tcup(v, n) > 0) ntc++; }
    else if (!strncmp(line, "sline fl26_swiss_tcbest ", 24)) { int n = read_vals(line + 24, v, 1 << 14); if (fl26_swiss_tcbest(v, n) > 0) ntb++; }
  }
  fclose(f);
  const tcup_t* c = tc_of(59);
  if (!c) { printf("FAIL: no tcup 59 (the Copa Argentina) in the world\n"); return 1; }
  if (g_ntcb != 1) { printf("FAIL: %d tcbest line(s), the world should have 1 (the Primera Nacional's 8ths)\n", g_ntcb); return 1; }
  const uint16_t TB = (uint16_t)(TCB_REG | g_tcb[0].id);
  const int P8 = g_tcb[0].place;
  /* the first round's sources */
  int ties[64], nt0 = 0;
  for (int k = 0; k < c->nt; k++) if (c->t[k].round == 0 && nt0 < 64) ties[nt0++] = k;
  if (nt0 != 32) FAIL("the Copa's first round has %d ties, not 32", nt0);
  int nseedtab = 0, nbest = 0;
  for (int i = 0; i < nt0; i++)
    for (int z = 0; z < 2; z++) {
      uint32_t s = z ? c->t[ties[i]].b : c->t[ties[i]].a, p = (s & ~TC_SRC_SEED) & 0xf0000000u;
      uint16_t r = (uint16_t)((s >> 8) & 0xffff); int pos = (int)(s & 0xff);
      if (p == 0xA0000000u && !(s & TC_SRC_ANY)) FAIL("tie %d side %d: a last-table source without TC_SRC_ANY (%08x)", i, z, s);
      if (p == 0xA0000000u && r == TB) { nbest++; if (pos != 1) FAIL("the best 8th's source asks place %d", pos); continue; }
      if (p == 0xA0000000u) {
        int j = lg_ix(r);
        if (j < 0) { j = nl++; L[j].reg = r; L[j].minpos = 99; }
        if (pos > L[j].maxpos) L[j].maxpos = pos;
        if (pos < L[j].minpos) L[j].minpos = pos;
        L[j].cnt++;
        if (s & TC_SRC_SEED) { L[j].seed = 1; nseedtab++; }
      } else if (p == 0xB0000000u) {
        if (!(s & TC_SRC_SEED)) FAIL("tie %d side %d: a kept winner not taken first (no seed mark: %08x)", i, z, s);
        if (s & 3) FAIL("tie %d side %d: a kept runner-up / last year's (%08x)", i, z, s);
        kept_reg[nkept++] = r;
      } else FAIL("tie %d side %d: a source of another kind (%08x)", i, z, s);
    }
  for (int t = 0; t < g_tcb[0].n; t++) {               /* the tcbest leagues: tables to their 8th at least */
    int j = lg_ix(g_tcb[0].lg[t]);
    if (j < 0) { FAIL("the tcbest league %u is not one the Copa names", g_tcb[0].lg[t]); continue; }
    L[j].tcb = 1;
    if (L[j].maxpos >= P8) FAIL("league %u: the Copa names its place %d, the tcbest place is %d", L[j].reg, L[j].maxpos, P8);
  }
  int lpf = -1, tot = 0;
  for (int j = 0; j < nl; j++) {
    if (L[j].cnt != L[j].maxpos - L[j].minpos + 1 || L[j].minpos != 1)
      FAIL("league %u: places %d-%d named %d time(s): not its first places once each", L[j].reg, L[j].minpos, L[j].maxpos, L[j].cnt);
    if (L[j].seed) lpf = j;
    tot += L[j].cnt;
  }
  printf("world: %d tcup line(s); the Copa names %d league table(s) (%d places), %d kept winner(s), the best %d%s of %d zones (table %#x)\n",
         ntc, nl, tot, nkept, P8, "th", g_tcb[0].n, TB);
  if (lpf < 0 || L[lpf].maxpos != 30 || nseedtab != 16) FAIL("the LPF: %s, %d seed(s)", lpf < 0 ? "none" : "not its 30", nseedtab);
  if (tot + nkept + nbest != 64 || nkept != 3 || nbest != 1) FAIL("%d table places + %d kept + %d best 8th: not 64 (30 + 15 + 5 + 4 + 10)", tot, nkept, nbest);

  int next = 1000, nok = 0;
  for (int car = 0; car < careers; car++) {
    DeleteFileA(g_path_test);
    restart();
    const uint32_t user = CLUB(900000 + car);
    g_user_test = user;
    go(2025, 216); go(2026, 0); go(2026, 200);
    /* 2026's tables */
    for (int j = 0; j < nl; j++) {
      L[j].n = (L[j].tcb ? P8 : L[j].maxpos) + 4;
      for (int k = 0; k < L[j].n; k++) L[j].club[k] = CLUB(next++);
    }
    /* the kept winners: a club of a league table (not the LPF's, nor the Primera Nacional's: as the real ones, a club of
       the B Metro or the C), often at a top place; now and then a club of no table */
    uint32_t K[8]; int nk = 0;
    for (int i = 0; i < nkept; i++) {
      uint32_t x = 0;
      for (int tries = 0; tries < 50 && !x; tries++) {
        int j = (int)rnd((uint32_t)nl);
        if (j == lpf || L[j].tcb) continue;
        x = rnd(6) ? L[j].club[rnd((uint32_t)(L[j].maxpos + 2))] : CLUB(next++);
        for (int q = 0; q < nk; q++) if (K[q] == x) x = 0;
      }
      if (!x) x = CLUB(next++);
      K[nk++] = x;
    }
    /* the 8ths: points, goal difference and goals near each other; the lot */
    tcb_row_t rows[8]; int nr = 0;
    for (int t = 0; t < g_tcb[0].n; t++) {
      int j = lg_ix(g_tcb[0].lg[t]);
      rows[nr].club = L[j].club[P8 - 1]; rows[nr].pts = 40 + (int)rnd(2); rows[nr].gd = (int)rnd(3) - 1; rows[nr].gf = 30 + (int)rnd(2);
      rows[nr].lot = (uint32_t)rnd(0x7fffffff); nr++;
    }
    tcb_row_t want8[8]; memcpy(want8, rows, sizeof rows);
    for (int i = 0; i < nr; i++)                       /* worked out here: points, goal difference, goals, lot */
      for (int q = i + 1; q < nr; q++) {
        tcb_row_t* a = &want8[i]; tcb_row_t* b = &want8[q];
        int swap = b->pts != a->pts ? b->pts > a->pts : b->gd != a->gd ? b->gd > a->gd : b->gf != a->gf ? b->gf > a->gf : b->lot > a->lot;
        if (swap) { tcb_row_t x = *a; *a = *b; *b = x; }
      }
    /* 27/12/2026: the New Year keep */
    go(2026, 360);
    for (int j = 0; j < nl; j++) keep_table(L[j].reg, L[j].club, L[j].n);
    for (int i = 0; i < nkept; i++) keep_winner(kept_reg[i], K[i]);
    tcb_order(rows, nr);
    if (!tcb_keep(TB, rows, nr, abs_day())) FAIL("career %d: tcb_keep kept nothing", car);
    if (tcb_keep(TB, rows, nr, abs_day())) FAIL("career %d: tcb_keep kept twice on one New Year", car);
    for (int i = 0; i < nr; i++) if (rows[i].club != want8[i].club) { FAIL("career %d: the 8ths' order: %d is %08x, not %08x", car, i + 1, rows[i].club, want8[i].club); break; }
    state_store();
    if (car == 0) {                                    /* a save of 21/12/2026 (before the keep) loaded after a restart */
      restart(); g_user_test = user; go(2026, 355);
      if (final_of(L[lpf].reg) || final_of(TB)) FAIL("a save of 21/12 loaded after a restart has the tables of 27/12");
      restart(); g_user_test = CLUB(999999); go(2026, 364);       /* another club's career */
      if (final_of(L[lpf].reg)) FAIL("another club's career read this career's tables");
    }
    /* the game quit, the save of 31/12/2026 loaded */
    restart(); g_user_test = user; go(2026, 364);
    int back = 1;
    for (int j = 0; j < nl; j++) { final_t* ff = final_of(L[j].reg); if (!ff || ff->n != L[j].n || ff->club[0] != L[j].club[0]) back = 0; }
    if (!final_of(TB) || !cupwin_of(kept_reg[0])) back = 0;
    if (!back) { FAIL("career %d: the tables / winners kept on 27/12 are not read back from the file after the restart (31/12)", car); continue; }
    /* 04/01/2027: the Copa's fill */
    go(2027, 3);
    uint32_t used[128], got[64][2]; int nu = 0; uint8_t pre[64][2]; memset(pre, 0, sizeof pre); memset(got, 0, sizeof got);
    for (int i = 0; i < nt0; i++)
      for (int z = 0; z < 2; z++) {
        uint32_t s = z ? c->t[ties[i]].b : c->t[ties[i]].a;
        if (!(s & TC_SRC_SEED)) continue;
        uint32_t x = tc_source(c, s & ~TC_SRC_SEED, 2027, used, nu);
        got[i][z] = x; pre[i][z] = 1;
        if (x) used[nu++] = x;
      }
    for (int i = 0; i < nt0; i++)
      for (int z = 0; z < 2; z++) {
        if (pre[i][z]) continue;
        uint32_t s = z ? c->t[ties[i]].b : c->t[ties[i]].a;
        uint32_t x = tc_source(c, s & ~TC_SRC_SEED, 2027, used, nu);
        got[i][z] = x;
        if (x) used[nu++] = x;
      }
    /* the rule, worked out apart */
    uint32_t want[96]; int nw = 0;
    for (int i = 0; i < nk; i++) want[nw++] = K[i];
    for (int j = 0; j < nl; j++) {
      int need = L[j].cnt;
      for (int k = L[j].minpos - 1; k < L[j].n && need; k++) {
        int taken = 0;
        for (int q = 0; q < nk; q++) taken |= K[q] == L[j].club[k];
        if (!taken) { want[nw++] = L[j].club[k]; need--; }
      }
    }
    for (int i = 0; i < nr; i++) {
      int taken = 0;
      for (int q = 0; q < nw; q++) taken |= want[q] == want8[i].club;
      if (!taken) { want[nw++] = want8[i].club; break; }
    }
    int bad = 0;
    if (nu != 64 || nw != 64) { FAIL("career %d: %d club(s) taken, the rule has %d", car, nu, nw); bad = 1; }
    for (int i = 0; i < nt0; i++) for (int z = 0; z < 2; z++) if (!got[i][z]) { FAIL("career %d: tie %d side %d has no club", car, i, z); bad = 1; }
    for (int a = 0; a < nu; a++) for (int b = a + 1; b < nu; b++) if (used[a] == used[b]) { FAIL("career %d: club %08x twice", car, used[a]); bad = 1; }
    for (int a = 0; a < nw && !bad; a++) {
      int in = 0;
      for (int b = 0; b < nu; b++) in |= used[b] == want[a];
      if (!in) { FAIL("career %d: club %08x of the rule not in the Copa", car, want[a]); bad = 1; }
    }
    for (int k = 0; k < 30 && !bad; k++) {             /* the LPF's 30 */
      int in = 0;
      for (int b = 0; b < nu; b++) in |= used[b] == L[lpf].club[k];
      if (!in) { FAIL("career %d: the LPF's %d not in the Copa", car, k + 1); bad = 1; }
    }
    if (!bad) nok++;
    if (car == 0) {
      int k8 = 0; for (int b = 0; b < nu; b++) for (int i = 0; i < nr; i++) if (used[b] == want8[i].club) k8 = i + 1;
      printf("career 1: kept winners %08x %08x %08x; the 8ths (pts, gd, gf): ", K[0], K[1], K[2]);
      for (int i = 0; i < nr; i++) printf("%08x %d %+d %d%s", want8[i].club, want8[i].pts, want8[i].gd, want8[i].gf, i + 1 < nr ? " / " : "");
      printf(" -> the best 8th taken: %d of the ranking\n", k8);
    }
  }
  DeleteFileA(g_path_test);
  printf("%d of %d career(s): the Copa 2027's 64 exactly the rule's, from the tables read back after a restart (31/12)\n", nok, careers);
  if (fails) { printf("%d FAILURE(S)\n", fails); return 1; }
  printf("all checks passed\n");
  return 0;
}
