/* ---- tcup: the knockouts and group cups on one regulation (ported from the 23/11/2026 lab) ----
 * World file lines (fl26swiss.lua's world_slines): sline fl26_swiss_tcup / _tcupy / _lhalf.
 * The display layers of the lab (tgroup, gstage, tcpg) are not ported yet. */
#define TC_TCUP_PORT 1
static int tc_cal_year(void);
static uint32_t tg_place(int id, int place, int year);
static uint32_t tg_member(int id, int seat, int year);
static uint16_t zn_host_of(uint16_t lg) { (void)lg; return 0; }
static int zn_set(uint16_t host, uint16_t* out, int cap) { (void)host; (void)out; (void)cap; return 0; }
/* the round's tie winner, as the game's own knockout gives it */
static uint32_t rc_tie_winner(const uint32_t* sl, uint16_t reg)
{
  uint32_t w = 0;
  return ko_winner(sl, &w, reg) ? w : 0;
}
#define TC_MAX 48
#define TC_MAXR 8
#define TC_MAXT 128   /* lab 21/11/2026: the Primera C interzonal, 84 matches */
#define TC_MAXK 19
#define TC_SRC_TAB 0x10000000u
#define TC_SRC_WIN 0x20000000u
#define TC_SRC_LOSE 0x30000000u
#define TC_SRC_SEED 0x08000000u
#define TC_LEG_RESEED 0x10
#define TC_F_BETTER 1
#define TC_F_HOMEBEST 2   /* lab 21/11/2026: one-match ties: the better placed (general table) at home, whichever side it is */
/* lab 23/11/2026 (Argentina's cups, GUIA-ARGENTINA-FL27.md 3.8-3.9):
   - TC_F_TRI: three one-match ties of three clubs, a table of them (the Recopa de Campeones, reg. LPF 2026 art. 31): a win
     in 90 minutes 3, on penalties 2, a defeat on penalties 1, in 90 minutes 0; level: goal difference, goals, fewer goals
     against, then the order the clubs came in [adaptacao: fair play is not counted]. Its winner is kept as a final's;
   - TC_SRC_ALT on a winner source: the tie's loser when the winner is in the round already (the Supercopa Argentina:
     the Trofeo's runner-up when its winner also won the Copa Argentina);
   - 0x90000000 | reg << 8 | n: the n-th club of the league this season, strongest squad first (the Copa Argentina's
     field, filled in January: no table yet) [adaptacao: the AFA's criterion is not published];
   - 0xA0000000 | reg << 8 | n: the n-th of the league's last final table kept (New Year), clubs still in it only (the
     Liga's champion in the Supercopa Internacional, art. 30.5: no relegated club), the round's clubs passed over;
   - 0x80000000 modes 4, 5, 6 of a group of six (Copa winner, SA winner, SA runner-up, SI winner, SI runner-up, Copa
     runner-up): the Recopa's SA side, SI side and Copa side with art. 31's replacements;
   - 0xB0000000 | reg << 8 | 0/1: the winner / runner-up of a cup's last final, kept (cupwin keys reg and 0xD000 | reg)
     up to 400 days -- the Copa Argentina's: its new edition (January) empties last year's ties before the Supercopa
     Argentina (November) and the Recopa (February) ask. */
#define TC_F_TRI 4
#define TC_SRC_ALT 0x04000000u
/* lab 21/11/2026 (the LPF 2027: Apertura = rounds 1-15, Clausura = 16-30, each with its own table and play-offs): a
   half of a league -- `sline fl26_swiss_lhalf <id> <reg> <round from> <round to> <extra reg> <extra day from> <extra
   day to>`: the table of reg's matches of those rounds (+6) and of the extra reg's (the clásicos' round) dated in those
   days; a tcup source 0x70000000 | id << 8 | pos is the pos-th of it (points, goal difference, goals) */
#define LD_MAX 4
typedef struct { uint16_t reg, n, d[64]; } ldates_t;   /* lab 21/11/2026: `sline fl26_swiss_ldates <reg> <n> <days x n>` */
static ldates_t g_ld[LD_MAX]; static int g_nld = 0;
__declspec(dllexport) int fl26_swiss_ldates(const uint32_t* v, int n)
{
  if (!v || n < 3 || g_nld >= LD_MAX || (int)v[1] != n - 2 || v[1] > 64) return g_nld;
  ldates_t* L = &g_ld[g_nld++];
  L->reg = (uint16_t)v[0]; L->n = (uint16_t)v[1];
  for (int i = 0; i < L->n; i++) L->d[i] = (uint16_t)v[2 + i];
  logf("fl26swiss: ldates -- reg %u: %u date(s) given", (unsigned)L->reg, (unsigned)L->n);
  return g_nld;
}
static const ldates_t* ld_of(uint16_t id) { for (int i = 0; i < g_nld; i++) if (g_ld[i].reg == id) return &g_ld[i]; return 0; }
#define LH_MAX 16   /* Colombia's Torneo BetPlay uses ids 7 and 8 (the lab had 4) */
typedef struct { uint16_t reg, r0, r1, xreg, xd0, xd1; } lhalf_t;
static lhalf_t g_lh[LH_MAX]; static int g_nlh = 0;
/* lab 21/11/2026: a ranked group: 0x40000000 | group << 8 | n -- the n-th best (general table) of the group's candidates
   (`table` sources: the 2nds of the zones of four ...), the clubs already in the round passed over */
#define TC_SRC_RANK 0x40000000u
#define TC_MAXG 8
#define TC_MAXGM 24
typedef struct { uint8_t round, slot; uint32_t a, b; } tc_tie_t;
typedef struct {
  uint16_t reg, fill; uint8_t tier, flags; int nr; uint8_t legs[TC_MAXR], reseed[TC_MAXR], nch[TC_MAXR], kind[TC_MAXR][4];
  uint16_t day[TC_MAXR][2];
  int nt; tc_tie_t t[TC_MAXT];
  int ng; uint8_t gn[TC_MAXG]; uint32_t gs[TC_MAXG][TC_MAXGM];   /* ranked groups of candidates (TC_SRC_RANK) */
  uint16_t until;                                                  /* the last year it is played (0: every year) */
  uint16_t from;                                                   /* the first year (0: every year): round 0's legs word >> 16 */
  int made[TC_MAXR], reg_year;
  int champ_year;                                                  /* lab 21/11/2026: its winner kept that year */
  uint16_t y1; int n1; uint32_t a1[TC_MAXT], b1[TC_MAXT];          /* lab 23/11/2026: one year's first-round sides (tcupy) */
} tcup_t;
static tcup_t g_tc[TC_MAX]; static int g_ntc = 0;
static unsigned char* find_rec(uint16_t id);
/* reserve sides: club -> its first team (`reserve <club> <first team>`, fl26_swiss_reserve) */
#define RSV_MAX 128
static uint32_t g_rsv_club[RSV_MAX], g_rsv_parent[RSV_MAX]; static int g_nrsv = 0;
/* the tier of each league of a regional pyramid (`rtier <reg> <tier>`, given with the reserves) */
#define RT_MAX 64
static uint16_t g_rt_reg[RT_MAX]; static uint8_t g_rt_tier[RT_MAX]; static int g_nrt = 0;
/* v: pairs (club, first team), then 0, then pairs (league reg, tier) */
__declspec(dllexport) int fl26_swiss_reserve(const uint32_t* v, int n)
{
  g_nrsv = g_nrt = 0;
  int i = 0;
  for (; v && i + 1 < n && v[i]; i += 2)
    if (g_nrsv < RSV_MAX) { g_rsv_club[g_nrsv] = v[i] << 14; g_rsv_parent[g_nrsv] = v[i + 1] << 14; g_nrsv++; }   /* team ids: handles */
  for (i++; v && i + 1 < n; i += 2)
    if (g_nrt < RT_MAX) { g_rt_reg[g_nrt] = (uint16_t)v[i]; g_rt_tier[g_nrt] = (uint8_t)v[i + 1]; g_nrt++; }
  logf("fl26swiss: reserve sides %d, pyramid leagues %d", g_nrsv, g_nrt);
  return g_nrsv;
}
static uint32_t rsv_parent(uint32_t c)
{
  for (int k = 0; k < g_nrsv; k++) if (same_club(g_rsv_club[k], c)) return g_rsv_parent[k];
  return 0;
}
/* the tier a club plays at now (its league's list), 0 unknown */
static int rt_tier_of(uint32_t c)
{
  for (int k = 0; k < g_nrt; k++) {
    unsigned char* rec = get_rec(g_rt_reg[k]);
    unsigned n = rec ? rec_count(rec) : 0;
    for (unsigned j = 0; j < n; j++) if (same_club(rec_clubs(rec)[j], c)) return g_rt_tier[k];
  }
  return 0;
}
/* may club c play at tier T (Kampreglement 2-7 (1) a/b) */
static int rsv_may(uint32_t c, int T)
{
  uint32_t p = rsv_parent(c);
  if (!p) return 1;
  int pt = rt_tier_of(p);
  if (!pt) return 1;
  if (T <= pt) return 0;                      /* never the first team's level or above it */
  if (pt <= 2 && T < 3) return 0;             /* a reserve of the two top levels stops at the 2. divisjon */
  return 1;
}
static uint8_t tc_kind(const void* cv, int r);
static tcup_t* tc_of(uint16_t reg);
/* v: reg fill tier|flags<<8 nr (legs|reseed d1 d2)[nr] nt (round a b)[nt] */
__declspec(dllexport) int fl26_swiss_tcup(const uint32_t* v, int n)
{
  if (!v || n < 5 || g_ntc >= TC_MAX) return g_ntc;
  tcup_t* c = &g_tc[g_ntc];
  memset(c, 0, sizeof *c);
  int p = 0;
  c->reg = (uint16_t)v[p++]; c->fill = (uint16_t)v[p++]; c->tier = (uint8_t)(v[p] & 0xff); c->flags = (uint8_t)(v[p] >> 8);
  c->until = (uint16_t)(v[p] >> 16); p++;
  c->nr = (int)v[p++];
  if (c->nr < 1 || c->nr > TC_MAXR || n < p + 3 * c->nr + 1) { logf("fl26swiss: tcup -- bad line (%d values)", n); return g_ntc; }
  for (int r = 0; r < c->nr; r++) {
    c->legs[r] = (uint8_t)(v[p] & 3); c->reseed[r] = (v[p] & TC_LEG_RESEED) != 0; if (!r) c->from = (uint16_t)(v[p] >> 16); p++;
    c->day[r][0] = (uint16_t)v[p++]; c->day[r][1] = (uint16_t)v[p++];
  }
  c->nt = (int)v[p++];
  if (c->nt < 1 || c->nt > TC_MAXT || n < p + 3 * c->nt) { logf("fl26swiss: tcup -- bad tie count (%d values)", n); return g_ntc; }
  int per[TC_MAXR] = { 0 };
  for (int k = 0; k < c->nt; k++) {
    c->t[k].round = (uint8_t)v[p++]; c->t[k].a = v[p++]; c->t[k].b = v[p++];
    if (c->t[k].round >= c->nr) { logf("fl26swiss: tcup -- reg %u tie %d: round %u of %d", (unsigned)c->reg, k, c->t[k].round, c->nr); return g_ntc; }
    c->t[k].slot = (uint8_t)per[c->t[k].round]++;
  }
  if (p < n) {                                   /* ng (count members...)[ng] */
    c->ng = (int)v[p++];
    if (c->ng > TC_MAXG) { logf("fl26swiss: tcup -- reg %u: %d groups", (unsigned)c->reg, c->ng); return g_ntc; }
    for (int g = 0; g < c->ng; g++) {
      int m = p < n ? (int)v[p++] : 0;
      if (m > TC_MAXGM || p + m > n) { logf("fl26swiss: tcup -- reg %u: bad group %d", (unsigned)c->reg, g); return g_ntc; }
      c->gn[g] = (uint8_t)m;
      for (int j = 0; j < m; j++) c->gs[g][j] = v[p++];
    }
  }
  if (p != n) { logf("fl26swiss: tcup -- reg %u: %d value(s) left over", (unsigned)c->reg, n - p); return g_ntc; }
  /* the kinds, from the last round back (Norway's cups keep theirs: 0x35, 0x34, 0x33, 0x2e, 0x30) */
  static const uint8_t TCK[TC_MAXK] = { 0x35, 0x34, 0x33, 0x2e, 0x30, 0x2d, 0x2c, 0x2b, 0x2a, 0x29, 0x28, 0x27, 0x26, 0x25,
                                         0x24, 0x23, 0x22, 0x21, 0x20 };
  int q = 0;
  for (int r = c->nr - 1; r >= 0; r--) {
    c->nch[r] = (uint8_t)(per[r] ? (per[r] + 15) / 16 : 1);
    if (c->nch[r] > 4 || q + c->nch[r] > TC_MAXK) { logf("fl26swiss: tcup -- reg %u: too many ties for its kinds", (unsigned)c->reg); return g_ntc; }
    for (int ch = 0; ch < c->nch[r]; ch++) c->kind[r][ch] = TCK[q++];
  }
  for (int r = 0; r < TC_MAXR; r++) c->made[r] = -1000;
  c->reg_year = -1000; c->champ_year = -1000;
  g_ntc++;
  logf("fl26swiss: tcup -- reg %u: %d tie(s) in %d round(s), filled from day %u, tier %u%s", (unsigned)c->reg, c->nt, c->nr,
       (unsigned)c->fill, (unsigned)c->tier, (c->flags & TC_F_BETTER) ? ", a level tie to the better placed" : "");
  return g_ntc;
}
/* lab 23/11/2026 (the user: "the 2026 cups with their real clubs; from 2027 the rules"): `sline fl26_swiss_tcupy <reg>
   <year> <n> <A B> x n` -- that year the first round's ties 0..n-1 take these sides (the real draw: Copa Argentina 2026,
   10/12/2025; the 2026 super cups' clubs); other years the cup's own sources */
static tcup_t* tc_of(uint16_t reg);
__declspec(dllexport) int fl26_swiss_tcupy(const uint32_t* v, int n)
{
  if (!v || n < 3) return 0;
  tcup_t* c = tc_of((uint16_t)v[0]);
  int k = (int)v[2];
  if (!c || k < 0 || k > TC_MAXT || n != 3 + 2 * k) { logf("fl26swiss: tcupy -- reg %u: no such cup or a bad line (%d values)", (unsigned)v[0], n); return 0; }
  c->y1 = (uint16_t)v[1]; c->n1 = k;
  for (int i = 0; i < k; i++) { c->a1[i] = v[3 + 2 * i]; c->b1[i] = v[4 + 2 * i]; }
  logf("fl26swiss: tcupy -- reg %u: %d first-round tie(s) given for %u", (unsigned)c->reg, k, (unsigned)c->y1);
  return k;
}
static uint8_t tc_kind(const void* cv, int r) { return ((const tcup_t*)cv)->kind[r][0]; }
static tcup_t* tc_of(uint16_t reg) { for (int k = 0; k < g_ntc; k++) if (g_tc[k].reg == reg) return &g_tc[k]; return 0; }
static int tc_cal_year(void)
{
  unsigned char* o_ = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  unsigned char* blk_ = o_ ? *(unsigned char**)(o_ + 0x48) : 0;
  return blk_ ? *(uint16_t*)(blk_ + TODAY_OFF + 8) : lpre_year();
}
/* a round record is that season's when its first tie's first match is dated in it (the kcup's rule) */
static int ic_fresh(uint16_t reg, unsigned char* rnd, int year)
{
  if (!rnd || ko_slots(rnd) < 1) return 0;
  unsigned char* o_ = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  unsigned char* blk_ = o_ ? *(unsigned char**)(o_ + 0x48) : 0;
  if (!blk_) return 0;
  unsigned char* m = ko_match(*(uint16_t*)(ko_slot(rnd, 0) + 2), reg);
  if (!m || *(uint16_t*)(m + 4) != reg) return 0;
  int my = *(uint16_t*)(m + 8), md = rec_day(blk_, kc_mid(m));
  return md >= 0 && kc_season_of(my, md) == kc_season_of(year, today());
}
static int tc_fresh(const tcup_t* c, int r, int year)
{
  return ic_fresh(c->reg, ko_round(c->reg, tc_kind(c, r)), year);
}
/* tie k's slot as made this year (or last: the New Year asks after the year turned) */
static int tc_tie_slot(const tcup_t* c, int k, int year, uint32_t** sl_out)
{
  const tc_tie_t* t = &c->t[k];
  unsigned char* rnd = ko_round(c->reg, c->kind[t->round][t->slot / 16]);
  if (!rnd || !(ic_fresh(c->reg, rnd, year) || ic_fresh(c->reg, rnd, year - 1))) return 0;
  int ns = ko_slots(rnd);
  for (int s = 0; s < ns && s < 16; s++) {
    uint32_t* sl = ko_slot(rnd, s);
    if ((int)((sl[3] >> 22) & 0x1f) == t->slot % 16) { *sl_out = sl; return 1; }
  }
  return 0;
}
/* TC_F_BETTER: goals over the tie (extra time counted), then the last match's shoot-out, else A -- the better placed,
   at home in the one match or in the second leg. Never away goals. 0 while a leg is to come */
static uint32_t tc_better_winner(const tcup_t* c, const tc_tie_t* t, const uint32_t* sl)
{
  const uint16_t* ids = (const uint16_t*)(sl + 2);
  unsigned char* m1 = ko_match(ids[0], c->reg);
  unsigned char* m2 = ids[1] == 0xffff ? 0 : ko_match(ids[1], c->reg);
  if (!m1 || !(m1[7] & 0x40) || (ids[1] != 0xffff && (!m2 || !(m2[7] & 0x40)))) return 0;
  int two = c->legs[t->round] == 2 && m2;
  uint32_t A = canon_club(two ? sl[1] : sl[0]), B = canon_club(two ? sl[0] : sl[1]);
  int gA, gB;
  if (two) { gB = ko_goals(m1, 0) + ko_goals(m2, 1); gA = ko_goals(m1, 1) + ko_goals(m2, 0); }
  else { gA = ko_goals(m1, 0); gB = ko_goals(m1, 1); }
  if (gA != gB) return gA > gB ? A : B;
  const unsigned char* last = two ? m2 : m1;          /* A at home there */
  if (last[0x1e] != last[0x21]) return last[0x1e] > last[0x21] ? A : B;
  return A;
}
static int tc_result(const tcup_t* c, int k, int year, uint32_t* win, uint32_t* lose)
{
  uint32_t* sl;
  if (!tc_tie_slot(c, k, year, &sl)) return 0;
  uint32_t w = (c->flags & TC_F_BETTER) ? tc_better_winner(c, &c->t[k], sl) : rc_tie_winner(sl, c->reg);
  if (!w) return 0;
  uint32_t h = canon_club(sl[0]), a = canon_club(sl[1]);
  *win = w; *lose = same_club(w, h) ? a : h;
  return 1;
}
/* lab 22/11/2026: the result of a tie of season `year` exactly -- fl26join's New Year asks for the season just closed.
   tcup_result takes this year's or last year's: at the 2028 New Year the calendar still read 2027, and a regional final
   not made in 2027 answered with 2026's (two Interior clubs went 'up' again, the Interior began 2028 two short) */
__declspec(dllexport) int fl26_swiss_tcup_result_y(uint32_t reg, uint32_t tie, uint32_t year, uint32_t* win, uint32_t* lose)
{
  tcup_t* c = tc_of((uint16_t)reg);
  if (!c || (int)tie >= c->nt || !win || !lose) return 0;
  const tc_tie_t* t = &c->t[tie];
  unsigned char* rnd = ko_round(c->reg, c->kind[t->round][t->slot / 16]);
  if (!rnd || !ic_fresh(c->reg, rnd, (int)year)) return 0;
  return tc_result(c, (int)tie, (int)year, win, lose);
}
__declspec(dllexport) int fl26_swiss_tcup_result(uint32_t reg, uint32_t tie, uint32_t* win, uint32_t* lose)
{
  tcup_t* c = tc_of((uint16_t)reg);
  if (!c || (int)tie >= c->nt || !win || !lose) return 0;
  return tc_result(c, (int)tie, tc_cal_year(), win, lose);
}
/* a w / l source's tie decided: this cup's or another's */
static int tc_src_result(const tcup_t* c, uint32_t s, int year, uint32_t* w, uint32_t* l)
{
  uint16_t r2 = (uint16_t)((s >> 8) & 0xffff);
  const tcup_t* cc = r2 ? tc_of(r2) : c;
  int k = (int)(s & 0xff);
  if (!cc || k >= cc->nt) return 0;
  return tc_result(cc, k, year, w, l);
}
typedef struct { int pos, pts, gd, gf; } tc_key_t;
static int tc_gen_key(const tcup_t* c, uint32_t club, tc_key_t* k);
static uint32_t tc_fil_source(const tcup_t* c, uint32_t s);
static int lh_table(int hid, uint32_t* cl, tc_key_t* ky, int cap);
static int tc_key_better(const tc_key_t* x, const tc_key_t* y);
static uint16_t zn_host_of(uint16_t lg);
static int zn_set(uint16_t host, uint16_t* out, int cap);
/* a source on the round's making: 0 not ready / none */
static uint32_t tc_source(const tcup_t* c, uint32_t s, int year, const uint32_t* used, int nused)
{
  uint32_t w, l;
  if ((s & 0xf0000000u) == TC_SRC_WIN || (s & 0xf0000000u) == TC_SRC_LOSE) {
    if (!tc_src_result(c, s, year, &w, &l)) return 0;
    if ((s & TC_SRC_ALT) && (s & 0xf0000000u) == TC_SRC_WIN && has_club(used, (size_t)nused, w)) return l;
    return (s & 0xf0000000u) == TC_SRC_WIN ? w : l;
  }
  if ((s & 0xf0000000u) == 0x90000000u) {        /* lab 23/11/2026: this season's clubs, strongest squad first */
    uint16_t lg = (uint16_t)((s >> 8) & 0xffff); int want = (int)(s & 0xff);
    int y0 = abs_day() - today();
    for (int i = 0; i < g_nseed; i++) if (g_seed[i].reg == lg && g_seed[i].day < y0) g_seed[i].day = -1000000;   /* last year's order: anew */
    final_t* f = seed_of(lg); unsigned char* rec = get_rec(lg);
    unsigned n = f ? f->n : (rec ? rec_count(rec) : 0);
    const uint32_t* cl = f ? f->club : (rec ? rec_clubs(rec) : 0);
    if (!cl || !n || want < 1) return 0;
    for (unsigned k = 0, i = (unsigned)(want - 1) % n; k < n; k++, i = (i + 1) % n) {
      uint32_t x = canon_club(cl[i]);
      if ((x >> 14) && rsv_may(x, c->tier) && !has_club(used, (size_t)nused, x)) return x;
    }
    return 0;
  }
  if ((s & 0xf0000000u) == 0xB0000000u) {        /* lab 23/11/2026: a cup's last winner / runner-up, kept */
    uint16_t r2 = (uint16_t)((s >> 8) & 0xffff);
    cupwin_t* w = cupwin_of((s & 1) ? (uint16_t)(0xD000u | r2) : r2);
    int d = abs_day();
    if (!w || !w->club || d < w->day || d - w->day > 400) return 0;
    uint32_t x = canon_club(w->club);
    return (x >> 14) ? x : 0;
  }
  if ((s & 0xf0000000u) == 0xA0000000u) {        /* lab 23/11/2026: last season's final table, clubs still in the league */
    uint16_t lg = (uint16_t)((s >> 8) & 0xffff); int want = (int)(s & 0xff);
    final_t* f = final_of(lg); unsigned char* rec = get_rec(lg);
    int d = abs_day();
    if (!f || !rec || want < 1 || want > f->n || d < f->day || d - f->day > 365) return 0;
    for (int k = want - 1; k < f->n; k++) {
      uint32_t x = canon_club(f->club[k]);
      if (!(x >> 14) || has_club(used, (size_t)nused, x) || !has_club(rec_clubs(rec), rec_count(rec), x)) continue;
      return x;
    }
    return 0;
  }
  if ((s & 0xf0000000u) == 0x80000000u) {        /* lab 21/11/2026: the Trofeo de Campeones' sides (reg. LPF 2026 art. 20-23) */
    int mode = (int)((s >> 16) & 0xff), g = (int)((s >> 8) & 0xff);
    if (mode >= 4) {                               /* lab 23/11/2026: the Recopa's sides (art. 31) */
      if (g >= c->ng || c->gn[g] < 6) return 0;
      uint32_t v6[6];
      for (int j = 0; j < 6; j++) { v6[j] = tc_source(c, c->gs[g][j], year, 0, 0); if (!v6[j]) return 0; }
      uint32_t copa = v6[0], sa = same_club(v6[1], copa) ? v6[2] : v6[1], si = v6[3];
      if (same_club(si, copa) || same_club(si, sa)) si = v6[4];
      if (same_club(si, copa) || same_club(si, sa)) si = v6[5];
      return mode == 4 ? sa : mode == 5 ? si : mode == 6 ? copa : 0;
    }
    if (g >= c->ng || c->gn[g] < 5) return 0;
    uint32_t v5[5];
    for (int j = 0; j < 4; j++) { v5[j] = tc_source(c, c->gs[g][j], year, 0, 0); if (!v5[j]) return 0; }
    int same = same_club(v5[0], v5[1]), vsame = same_club(v5[2], v5[3]);
    if (mode == 1) return same && !vsame && !has_club(used, (size_t)nused, v5[2]) ? v5[2] : 0;   /* the tie-break: the Apertura's runner-up */
    if (mode == 2) return same && !vsame && !has_club(used, (size_t)nused, v5[3]) ? v5[3] : 0;   /* ... v the Clausura's */
    if (mode == 3) {                                 /* the Trofeo's second side */
      if (!same) return v5[1];
      if (vsame) return v5[2];
      return tc_source(c, c->gs[g][4], year, used, nused);
    }
    return 0;
  }
  if ((s & 0xf0000000u) == 0x60000000u) return tc_fil_source(c, s);   /* lab 21/11/2026: by filiation, from the bottom */
  if ((s & 0xf0000000u) == 0x70000000u) {        /* lab 21/11/2026: a half's table (the LPF's Apertura / Clausura) */
    uint32_t cl[48]; tc_key_t ky[48];
    int m = lh_table((int)((s >> 8) & 0xff), cl, ky, 48), want = (int)(s & 0xff), seen = 0;
    for (int k = 0; k < m; k++) if (!has_club(used, (size_t)nused, cl[k]) && ++seen == want) return cl[k];
    return 0;
  }
  if ((s & 0xf0000000u) == 0x50000000u) {        /* lab 21/11/2026: a fixed club (team id): the interzonal pairs */
    uint32_t x = canon_club((s & 0xffffffu) << 14);
    return (x >> 14) && !has_club(used, (size_t)nused, x) ? x : 0;
  }
  if ((s & 0xf0000000u) == TC_SRC_RANK) {     /* the n-th best of a group, the round's clubs passed over */
    int g = (int)((s >> 8) & 0xff), want = (int)(s & 0xff);
    if (g >= c->ng || want < 1) return 0;
    uint32_t cl[TC_MAXGM]; tc_key_t ky[TC_MAXGM]; int m = 0;
    for (int j = 0; j < c->gn[g]; j++) {
      uint32_t x = tc_source(c, c->gs[g][j], year, 0, 0);
      if (!x) continue;
      cl[m] = x; tc_gen_key(c, x, &ky[m]); m++;
    }
    if (m < want) {   /* lab 23/11/2026: the zones are split again every New Year (fl26join rzones): the 3rds the builder saw
                         (198-200 of the Regional's region 197) may be gone -- the same place of every zone of the set, then
                         the next place, until the group has its clubs. 2027's 312 was never made for want of one */
      uint16_t zs[96]; int nz = 0, base = 99;
      for (int j = 0; j < c->gn[g]; j++) {
        uint32_t q = c->gs[g][j];
        if ((q & 0xf0000000u) != TC_SRC_TAB || (q & 0x80)) continue;
        uint16_t lg = (uint16_t)((q >> 8) & 0xffff), host = lg;
        host = zn_host_of(lg);
        uint16_t set[72]; int ns = zn_set(host, set, 72);
        for (int i = 0; i < ns; i++) { int dup = 0; for (int y = 0; y < nz; y++) dup |= zs[y] == set[i]; if (!dup && nz < 96) zs[nz++] = set[i]; }
        if ((int)(q & 0x7f) < base) base = (int)(q & 0x7f);
      }
      for (int pl = base; pl < base + 4 && m < want && nz; pl++)
        for (int i = 0; i < nz && m < TC_MAXGM; i++) {
          uint32_t x = tc_source(c, TC_SRC_TAB | ((uint32_t)zs[i] << 8) | (uint32_t)pl, year, 0, 0);
          if (!x) continue;
          int dup = 0; for (int y = 0; y < m; y++) dup |= same_club(cl[y], x);
          if (dup) continue;
          cl[m] = x; tc_gen_key(c, x, &ky[m]); m++;
        }
      static int said = 0;
      if (said++ < 8) logf("fl26swiss: tcup -- reg %u: ranked group %d short, widened to the %d zone(s) of its set: %d candidate(s)", (unsigned)c->reg, g, nz, m);
    }
    for (int i = 1; i < m; i++)
      for (int j = i; j > 0 && tc_key_better(&ky[j], &ky[j - 1]); j--) {
        tc_key_t t2 = ky[j]; ky[j] = ky[j - 1]; ky[j - 1] = t2; uint32_t u = cl[j]; cl[j] = cl[j - 1]; cl[j - 1] = u;
      }
    return want <= m ? cl[want - 1] : 0;
  }
  if ((s & 0xf0000000u) == 0xD0000000u) {        /* a group's place (the cuadrangulares' final) */
    int id = (int)((s >> 8) & 0xff), place = (int)(s & 0xff);
    uint32_t x = tg_place(id, place, year);
    return x && !has_club(used, (size_t)nused, x) ? x : 0;
  }
  if ((s & 0xf0000000u) == 0xE0000000u) {        /* a group's member by seat (the Copa's groups) */
    int id = (int)((s >> 8) & 0xff), seat = (int)(s & 0xff);
    uint32_t x = tg_member(id, seat, year);
    return x && !has_club(used, (size_t)nused, x) ? x : 0;
  }
  if ((s & 0xf0000000u) != TC_SRC_TAB) return 0;
  uint16_t lg = (uint16_t)((s >> 8) & 0xffff); int pos = (int)(s & 0xff), seen = 0;
  if (pos & 0x80) {   /* lab 21/11/2026: from the bottom (the last of a zone whose size changes: the desafiliacion) */
    int rows = 0;
    for (int rank = 1; rank <= 48; rank++) { const char* h = ""; if (!cwc_club(lg, rank, &h)) break; rows = rank; }
    pos = rows - (pos & 0x7f) + 1;
    if (pos < 1) return 0;
    const char* h = "";
    uint32_t x = cwc_club(lg, pos, &h);
    return x && !has_club(used, (size_t)nused, canon_club(x)) ? canon_club(x) : 0;
  }
  {   /* lab 21/11/2026: the place itself first -- the Reválida's field (the 2nd phase's 5th-9th) asked the 5th, then the
         6th ... and got the 5th, the 7th, the 9th, then nobody ("a club of the field missing"); the n-th not yet in the
         round only when that club is in already */
    const char* how = "";
    uint32_t x = pos >= 1 ? cwc_club(lg, pos, &how) : 0;
    if (x) { x = canon_club(x); if (rsv_may(x, c->tier) && !has_club(used, (size_t)nused, x)) return x; }
  }
  for (int rank = 1; rank <= 48; rank++) {
    const char* how = "";
    uint32_t x = cwc_club(lg, rank, &how);
    if (!x) return 0;
    x = canon_club(x);
    if (!rsv_may(x, c->tier) || has_club(used, (size_t)nused, x)) continue;
    if (++seen == pos) return x;
  }
  return 0;
}
/* the general table's key of a club among the cup's leagues (its place in its own, then points, goal difference,
   goals scored); 0 when it is in none of them */
static int tc_gen_key(const tcup_t* c, uint32_t club, tc_key_t* k)
{
  for (int i = 0; i < c->nt + c->ng; i++) {
    uint32_t s2[TC_MAXGM]; int ns2 = 0;
    if (i < c->nt) { s2[0] = c->t[i].a; s2[1] = c->t[i].b; ns2 = 2; }
    else for (int j = 0; j < c->gn[i - c->nt]; j++) s2[ns2++] = c->gs[i - c->nt][j];
    for (int z = 0; z < ns2; z++) {
      if ((s2[z] & 0xf0000000u) != TC_SRC_TAB) continue;
      uint16_t lg = (uint16_t)((s2[z] >> 8) & 0xffff);
      unsigned char* t = ((table_fn)(uintptr_t)(g_base + TABLE_RVA))(lg);
      uint32_t rows = t ? *(uint32_t*)(t + 0x3c0) : 0;
      if (rows > 48) continue;
      for (uint32_t j = 0; j < rows; j++) {
        const unsigned char* r = t + j * 20;
        if (!same_club(*(const uint32_t*)r, club)) continue;
        uint64_t v = 0;
        for (int b = 0; b < 6; b++) v |= (uint64_t)r[9 + b] << (8 * b);
        int f = (int)(((v >> 24) & 63) | (((v >> 30) & 63) << 6)), a = (int)(((v >> 36) & 63) | (((v >> 42) & 63) << 6));
        k->pos = (int)j + 1; k->pts = r[8]; k->gd = f - a; k->gf = f;
        return 1;
      }
    }
  }
  for (int i = 0; i < c->nt; i++) {                       /* lab 21/11/2026: a half's place (the LPF's play-offs) */
    uint32_t s2[2] = { c->t[i].a & ~TC_SRC_SEED, c->t[i].b & ~TC_SRC_SEED };
    for (int z = 0; z < 2; z++) {
      if ((s2[z] & 0xf0000000u) != 0x70000000u) continue;
      uint32_t cl[48]; tc_key_t ky[48];
      int m = lh_table((int)((s2[z] >> 8) & 0xff), cl, ky, 48);
      for (int q = 0; q < m; q++) if (same_club(cl[q], club)) { *k = ky[q]; return 1; }
    }
  }
  k->pos = 99; k->pts = k->gd = k->gf = -999;
  return 0;
}
static int tc_key_better(const tc_key_t* x, const tc_key_t* y)
{
  if (x->pos != y->pos) return x->pos < y->pos;
  if (x->pts != y->pts) return x->pts > y->pts;
  if (x->gd != y->gd) return x->gd > y->gd;
  return x->gf > y->gf;
}
static void tc_make(tcup_t* c, int r, int year)
{
  uint32_t A_[TC_MAXT], B_[TC_MAXT]; int slots[TC_MAXT], ns = 0;
  uint32_t used[2 * TC_MAXT]; int nu = 0;
  if (c->reseed[r]) {   /* the field, then 1 v N, 2 v N-1 ... by the general table, the forced seeds first */
    uint32_t field[2 * TC_MAXT]; int forced[2 * TC_MAXT]; int nf = 0, nties = 0, tie_ix[TC_MAXT];
    for (int k = 0; k < c->nt; k++) {
      if (c->t[k].round != r) continue;
      tie_ix[nties++] = k;
      uint32_t s2[2] = { c->t[k].a, c->t[k].b };
      for (int z = 0; z < 2; z++) {
        uint32_t x = tc_source(c, s2[z] & ~TC_SRC_SEED, year, used, nu);
        if (!x) { logf("fl26swiss: tcup -- reg %u round %d: a club of the field missing (tie %d, source %08x); not made", (unsigned)c->reg, r + 1, k, s2[z]); return; }
        used[nu++] = x; field[nf] = x; forced[nf] = (s2[z] & TC_SRC_SEED) != 0; nf++;
      }
    }
    uint32_t seed[2 * TC_MAXT]; int nsd = 0;
    for (int i = 0; i < nf; i++) if (forced[i]) seed[nsd++] = field[i];
    int nfree = 0; uint32_t rest[2 * TC_MAXT]; tc_key_t key[2 * TC_MAXT];
    for (int i = 0; i < nf; i++) if (!forced[i]) { rest[nfree] = field[i]; tc_gen_key(c, field[i], &key[nfree]); nfree++; }
    for (int i = 1; i < nfree; i++)            /* insertion sort, best first */
      for (int j = i; j > 0 && tc_key_better(&key[j], &key[j - 1]); j--) {
        tc_key_t tk = key[j]; key[j] = key[j - 1]; key[j - 1] = tk;
        uint32_t tc2 = rest[j]; rest[j] = rest[j - 1]; rest[j - 1] = tc2;
      }
    for (int i = 0; i < nfree; i++) seed[nsd++] = rest[i];
    for (int i = 0; i < nties; i++) {
      A_[ns] = seed[i]; B_[ns] = seed[nsd - 1 - i]; slots[ns] = c->t[tie_ix[i]].slot; ns++;
      logf("fl26swiss:   tcup reg %u round %d seeded: %d v %d -- %08x v %08x", (unsigned)c->reg, r + 1, i + 1, nsd - i, seed[i],
           seed[nsd - 1 - i]);
    }
  } else {
    for (int k = 0; k < c->nt; k++) {
      if (c->t[k].round != r) continue;
      int given = r == 0 && c->y1 == year && k < c->n1;           /* lab 23/11/2026: that year's real draw */
      uint32_t A = tc_source(c, (given ? c->a1[k] : c->t[k].a) & ~TC_SRC_SEED, year, used, nu);
      if (A) used[nu++] = A;
      uint32_t B = tc_source(c, (given ? c->b1[k] : c->t[k].b) & ~TC_SRC_SEED, year, used, nu);
      if (B) used[nu++] = B;
      if (!A || !B) { logf("fl26swiss: tcup -- reg %u tie %d: a club missing (%08x / %08x); left out", (unsigned)c->reg, k, A, B); continue; }
      if ((c->flags & TC_F_HOMEBEST) && c->legs[r] != 2) {      /* lab 21/11/2026: the better placed at home */
        tc_key_t ka, kb; tc_gen_key(c, A, &ka); tc_gen_key(c, B, &kb);
        if (tc_key_better(&kb, &ka)) { uint32_t t2 = A; A = B; B = t2; }
      }
      A_[ns] = A; B_[ns] = B; slots[ns] = c->t[k].slot; ns++;
    }
  }
  if (!ns) { c->made[r] = year; return; }
  kc_create_fn mk = (kc_create_fn)(uintptr_t)(g_base + CREATE_RVA);
  static unsigned char ctx[256];
  int made = 0;
  for (int ch = 0; ch < c->nch[r]; ch++) {
    uint8_t kind = c->kind[r][ch];
    /* the maker reads tie t's clubs at 2t, 2t+1 of the vector: the full vector by slot within this kind */
    uint32_t full[32]; unsigned nf = 0;
    int maxslot = -1, any = -1;
    for (int i = 0; i < ns; i++) if (slots[i] / 16 == ch) { if (slots[i] % 16 > maxslot) maxslot = slots[i] % 16; any = i; }
    if (any < 0) continue;
    for (int t = 0; t <= maxslot; t++) {
      int i = any;
      for (int j = 0; j < ns; j++) if (slots[j] / 16 == ch && slots[j] % 16 == t) i = j;
      if (c->legs[r] == 2) { full[nf++] = B_[i]; full[nf++] = A_[i]; } else { full[nf++] = A_[i]; full[nf++] = B_[i]; }
    }
    struct { uint32_t* b; uint32_t* e; uint32_t* c; } vec = { full, full + nf, full + nf };
    for (int i = 0; i < ns; i++) {
      if (slots[i] / 16 != ch) continue;
      unsigned t = (unsigned)(slots[i] % 16);
      if (c->legs[r] == 2) { made += mk(0, &vec, c->reg, kind, 0, t) != 0; made += mk(0, &vec, c->reg, kind, 1, t) != 0; }
      else made += mk(0, &vec, c->reg, kind, 2, t) != 0;
    }
    unsigned char* rnd = ko_round(c->reg, kind);
    int k = ko_slots(rnd);
    for (int s = 0; s < k && s < 16; s++) {
      uint32_t* sl = ko_slot(rnd, s);
      unsigned t = (sl[3] >> 22) & 0x1f;
      if (2 * t + 1 >= nf) continue;
      uint32_t h = full[2 * t], a = full[2 * t + 1];
      uint16_t* ids = (uint16_t*)(sl + 2);
      sl[0] = h; sl[1] = a;
      unsigned char* m1 = ko_match(ids[0], c->reg);
      unsigned char* m2 = ids[1] == 0xffff ? 0 : ko_match(ids[1], c->reg);
      if (m1) { *(uint32_t*)(m1 + 0x14) = h; *(uint32_t*)(m1 + 0x18) = a; }
      if (m2) { *(uint32_t*)(m2 + 0x14) = a; *(uint32_t*)(m2 + 0x18) = h; }
      if (m1) ((kc_sched_fn)(uintptr_t)(g_base + KC_SCHED_RVA))(ctx, c->day[r][0], *(uint32_t*)m1);
      if (m2) ((kc_sched_fn)(uintptr_t)(g_base + KC_SCHED_RVA))(ctx, c->day[r][1], *(uint32_t*)m2);
      logf("fl26swiss:   tcup reg %u round %d kind %#x tie slot %u: %08x v %08x, match %u/%u", (unsigned)c->reg, r + 1, kind, t,
           h, a, (unsigned)ids[0], (unsigned)ids[1]);
    }
  }
  c->made[r] = year;
  {
    uint32_t lst[48]; unsigned nl = 0;
    for (int rr = 0; rr <= r; rr++)        /* every club of the edition so far: the reg's list */
      for (int ch = 0; ch < c->nch[rr]; ch++) {
        unsigned char* q = ko_round(c->reg, c->kind[rr][ch]);
        int m = ko_slots(q);
        for (int s = 0; s < m && s < 16; s++) {
          uint32_t* sl = ko_slot(q, s);
          for (int z = 0; z < 2; z++) if ((sl[z] >> 14) && nl < 48 && !has_club(lst, nl, canon_club(sl[z]))) lst[nl++] = canon_club(sl[z]);
        }
      }
  }
  logf("fl26swiss: tcup -- day %d: reg %u round %d of %d made, %d tie(s) (%s), %d match(es)", today(), (unsigned)c->reg, r + 1,
       c->nr, ns, c->legs[r] == 2 ? "two legs" : "one match", made);
  sched_rebuild("tcup round made");
}
/* lab 21/11/2026: the clubs of cup `reg` this year by campaign -- the round each reached (its last tie's round + 1 when
   it won that tie), then the general table; then the clubs of the cup's leagues that reached no round, by the general
   table. For the New Year mover (the Interior's invitations: the best of each region in the Regional not promoted) */
__declspec(dllexport) int fl26_swiss_tcup_rank(uint32_t reg, uint32_t* out, int cap)
{
  tcup_t* c = tc_of((uint16_t)reg);
  if (!c || !out || cap < 1) return 0;
  int year = tc_cal_year();
  uint32_t cl[256]; int deep[256]; tc_key_t ky[256]; int m = 0;
  for (int k = 0; k < c->nt; k++) {
    uint32_t* sl;
    if (!tc_tie_slot(c, k, year, &sl)) continue;
    uint32_t w = 0, l = 0;
    int dec = tc_result(c, k, year, &w, &l);
    for (int z = 0; z < 2; z++) {
      uint32_t x = canon_club(sl[z]);
      if (!(x >> 14)) continue;
      int d = c->t[k].round + 1 + (dec && same_club(x, w) ? 1 : 0), i = 0;
      while (i < m && !same_club(cl[i], x)) i++;
      if (i == m && m < 256) { cl[m] = x; deep[m] = d; tc_gen_key(c, x, &ky[m]); m++; }
      else if (i < m && d > deep[i]) deep[i] = d;
    }
  }
  for (int i = 0; i < c->nt + c->ng; i++) {               /* the leagues' clubs that reached no round */
    uint32_t s2[TC_MAXGM]; int ns2 = 0;
    if (i < c->nt) { s2[0] = c->t[i].a; s2[1] = c->t[i].b; ns2 = 2; }
    else for (int j = 0; j < c->gn[i - c->nt]; j++) s2[ns2++] = c->gs[i - c->nt][j];
    for (int z = 0; z < ns2; z++) {
      if ((s2[z] & 0xf0000000u) != TC_SRC_TAB) continue;
      unsigned char* rec = find_rec((uint16_t)((s2[z] >> 8) & 0xffff));
      unsigned nl = rec ? rec_count(rec) : 0;
      for (unsigned j = 0; j < nl && m < 256; j++) {
        uint32_t x = canon_club(rec_clubs(rec)[j]);
        int q = 0;
        while (q < m && !same_club(cl[q], x)) q++;
        if (q == m) { cl[m] = x; deep[m] = 0; tc_gen_key(c, x, &ky[m]); m++; }
      }
    }
  }
  for (int i = 1; i < m; i++)
    for (int j = i; j > 0 && (deep[j] > deep[j - 1] || (deep[j] == deep[j - 1] && tc_key_better(&ky[j], &ky[j - 1]))); j--) {
      tc_key_t t2 = ky[j]; ky[j] = ky[j - 1]; ky[j - 1] = t2;
      uint32_t u = cl[j]; cl[j] = cl[j - 1]; cl[j - 1] = u;
      int dd = deep[j]; deep[j] = deep[j - 1]; deep[j - 1] = dd;
    }
  int n = m < cap ? m : cap;
  memcpy(out, cl, sizeof(uint32_t) * (size_t)n);
  return n;
}
static void tcup_tick(void)
{
  if (!g_ntc || today() < 1) return;
  {   /* lab 18/11/2026: once a session, each pyramid league's list v its table rows (a district that changed size) */
    static int said = 0;
    if (!said && g_nrt) {
      said = 1;
      char line[1200]; int q = 0;
      for (int k = 0; k < g_nrt && q < 1150; k++) {
        unsigned char* rec = find_rec(g_rt_reg[k]);
        unsigned char* t = ((table_fn)(uintptr_t)(g_base + TABLE_RVA))(g_rt_reg[k]);
        q += snprintf(line + q, sizeof line - (size_t)q, " %u:%u/%u", (unsigned)g_rt_reg[k], rec ? rec_count(rec) : 0u,
                      t ? *(uint32_t*)(t + 0x3c0) : 0u);
      }
      logf("fl26swiss: pyramid -- list/table rows (day %d):%s", today(), line);
    }
  }
  int d = today(), year = tc_cal_year();
  if (year < 0) return;
  for (int k = 0; k < g_ntc; k++) {
    tcup_t* c = &g_tc[k];
    for (int r = 0; r < c->nr; r++) {
      if (c->made[r] == year) continue;
      if (c->until && year > c->until) continue;   /* lab 21/11/2026: a stage of one season (the Regional's final stage) */
      if (c->from && year < c->from) continue;     /* ... or from one season on (the Interior's play-offs, 2027) */
      int from = r == 0 ? c->fill : c->day[r - 1][c->legs[r - 1] == 2] + 1;
      if (d < from || d >= c->day[r][0]) continue;
      if (tc_fresh(c, r, year)) { c->made[r] = year; continue; }          /* made already (a save loaded) */
      if (r > 0 && c->made[r - 1] != year && !tc_fresh(c, r - 1, year)) {   /* lab 23/11/2026: never from last year's */
        int had = 0; for (int t = 0; t < c->nt; t++) had |= c->t[t].round == r - 1;   /* (round r-1 has ties of its own) */
        if (had) continue;
      }
      int ready = 1; uint32_t w, l;                                      /* every source of the round decided */
      for (int t = 0; t < c->nt && ready; t++) {
        if (c->t[t].round != r) continue;
        if (r == 0 && c->y1 == year && t < c->n1) continue;             /* lab 23/11/2026: given clubs */
        uint32_t s2[2] = { c->t[t].a, c->t[t].b };
        for (int z = 0; z < 2; z++)
          if (((s2[z] & 0xf0000000u) == TC_SRC_WIN || (s2[z] & 0xf0000000u) == TC_SRC_LOSE)
              && !tc_src_result(c, s2[z] & ~TC_SRC_SEED, year, &w, &l)) ready = 0;
          else if ((s2[z] & 0xf0000000u) == 0x80000000u) {   /* lab 21/11/2026: the finals decided (and the tie-break, if any) */
            int g = (int)((s2[z] >> 8) & 0xff), md = (int)((s2[z] >> 16) & 0xff);
            if (g >= c->ng || c->gn[g] < (md >= 4 ? 6 : 5)) { ready = 0; continue; }
            for (int j = 0; j < (md >= 4 ? 6 : 4) && ready; j++)
              if (md >= 4 ? !tc_source(c, c->gs[g][j], year, 0, 0) : !tc_src_result(c, c->gs[g][j], year, &w, &l)) ready = 0;
            if (ready && ((s2[z] >> 16) & 0xff) == 3) {
              uint32_t a = tc_source(c, c->gs[g][0], year, 0, 0), b = tc_source(c, c->gs[g][1], year, 0, 0);
              uint32_t va = tc_source(c, c->gs[g][2], year, 0, 0), vb = tc_source(c, c->gs[g][3], year, 0, 0);
              if (same_club(a, b) && !same_club(va, vb) && !tc_src_result(c, c->gs[g][4], year, &w, &l)) ready = 0;
            }
          }
      }
      if (!ready) continue;
      tc_make(c, r, year);
    }
    if (c->champ_year != year && (c->flags & TC_F_TRI) && c->nt == 3 && tc_fresh(c, c->nr - 1, year)) {   /* lab 23/11/2026 */
      uint32_t cl[3] = { 0, 0, 0 }; int pts[3] = { 0 }, gf[3] = { 0 }, ga[3] = { 0 }, nc = 0, ok = 1;
      for (int k = 0; k < 3 && ok; k++) {
        uint32_t* sl;
        if (!tc_tie_slot(c, k, year, &sl)) { ok = 0; break; }
        const uint16_t* ids = (const uint16_t*)(sl + 2);
        unsigned char* m = ko_match(ids[0], c->reg);
        if (!m || !(m[7] & 0x40)) { ok = 0; break; }
        uint32_t A = canon_club(sl[0]), B = canon_club(sl[1]);
        int a = ko_goals(m, 0), b = ko_goals(m, 1), ia = -1, ib = -1;
        for (int q = 0; q < nc; q++) { if (same_club(cl[q], A)) ia = q; if (same_club(cl[q], B)) ib = q; }
        if (ia < 0 && nc < 3) { ia = nc; cl[nc++] = A; }
        if (ib < 0 && nc < 3) { ib = nc; cl[nc++] = B; }
        if (ia < 0 || ib < 0) { ok = 0; break; }
        gf[ia] += a; ga[ia] += b; gf[ib] += b; ga[ib] += a;
        if (a != b) pts[a > b ? ia : ib] += 3;
        else { int pa = m[0x1e] > m[0x21]; pts[pa ? ia : ib] += 2; pts[pa ? ib : ia] += 1; }
      }
      if (ok && nc == 3) {
        int best = 0;
        for (int q = 1; q < 3; q++) {
          int dq = gf[q] - ga[q], db = gf[best] - ga[best];
          if (pts[q] != pts[best] ? pts[q] > pts[best] : dq != db ? dq > db : gf[q] != gf[best] ? gf[q] > gf[best] : ga[q] < ga[best]) best = q;
        }
        c->champ_year = year;
        cupwin_t* cw = cupwin_of(c->reg);
        if (!cw && g_ncupwin < CUPWIN_N) { cw = &g_cupwin[g_ncupwin++]; cw->reg = c->reg; }
        if (cw) { cw->day = abs_day(); cw->club = cl[best]; state_store(); }
        logf("fl26swiss: tcup -- day %d: reg %u (a triangular) won by %08x -- %08x %d pts %d:%d, %08x %d pts %d:%d, %08x %d pts %d:%d",
             d, (unsigned)c->reg, cl[best], cl[0], pts[0], gf[0], ga[0], cl[1], pts[1], gf[1], ga[1], cl[2], pts[2], gf[2], ga[2]);
      }
    }
    if (c->champ_year != year && c->nt > 0 && !(c->flags & TC_F_TRI)) {   /* lab 21/11/2026: the last tie decided -> the cup's winner kept (the LPF's places) */
      uint32_t w = 0, l = 0;
      if (c->t[c->nt - 1].round == c->nr - 1 && tc_fresh(c, c->nr - 1, year) && tc_result(c, c->nt - 1, year, &w, &l) && w) {
        c->champ_year = year;
        cupwin_t* cw = cupwin_of(c->reg);
        if (!cw && g_ncupwin < CUPWIN_N) { cw = &g_cupwin[g_ncupwin++]; cw->reg = c->reg; }
        if (cw) { cw->day = abs_day(); cw->club = w; state_store(); }
        cupwin_t* cr = cupwin_of((uint16_t)(0xD000u | c->reg));   /* lab 23/11/2026: the runner-up too (0xB0000000 sources) */
        if (!cr && g_ncupwin < CUPWIN_N) { cr = &g_cupwin[g_ncupwin++]; cr->reg = (uint16_t)(0xD000u | c->reg); }
        if (cr) { cr->day = abs_day(); cr->club = l; state_store(); }
        logf("fl26swiss: tcup -- day %d: reg %u's winner %08x kept (runner-up %08x)", d, (unsigned)c->reg, w, l);
      }
    }
  }
}
static int tc_dates(uint64_t reg, void* vec, uint64_t* rv)
{
  tcup_t* c = tc_of((uint16_t)reg);
  if (!c) return 0;
  *rv = ((date_fn)(uintptr_t)g_tramp_date)((reg & ~(uint64_t)0xffff) | 17, vec);
  vec_t* v = (vec_t*)vec;
  size_t have = (v->b && v->e >= v->b) ? (size_t)(v->e - v->b) / sizeof(date_t) : 0;
  date_t* dd = (date_t*)v->b;
  size_t k = 0;
  for (int r = 0; r < c->nr; r++)
    for (int ch = 0; ch < c->nch[r]; ch++) {
      uint8_t kd = c->kind[r][ch];
      if (c->legs[r] == 2) {
        if (k < have) { dd[k].day = c->day[r][0]; dd[k].round = kd; dd[k].kind = 0; k++; }
        if (k < have) { dd[k].day = c->day[r][1]; dd[k].round = kd; dd[k].kind = 1; k++; }
      } else if (k < have) { dd[k].day = c->day[r][0]; dd[k].round = kd; dd[k].kind = 2; k++; }
    }
  v->e = v->b + k * sizeof(date_t);
  return 1;
}



/* icup's super cup reads our 0.3.0 lab's split phases and its group-screen swap; neither is in 0.4.0: no split
   behind an icup league here (Iceland stays on the 0.3.0 lab), nothing to swap back */
static int split_ids(uint16_t total, uint16_t* regular, uint16_t* group0) { (void)total; *regular = 0; *group0 = 0; return 0; }
static void lph_unswap_day(void) {}
/* ==== end of the lab knockouts ==== */
/* ==== lab 21/11/2026: a tcup as items of its league's Competition Info menu (from the 0.3.0 lab's kcpg, tcup only) ====
 * The world file's `lphase <host league> <tcup reg> 1` puts the knockout behind an item of the host's menu (the user's
 * rule: a play-off is an item of its league's popup, never a competition of its own -- the tcup's competition is left out
 * of the list as the zones are). The item opens the native play-off page (flow "playoff"): the page asks for the
 * competition's grouped phase (phkind, PAGE_GRP_RA) and gets the tcup's regulation; its tie list (libq_tlist_handler)
 * gets that regulation once per kind holding this edition's ties; the round record each entry reads (the thunk
 * 0x141579da0, called from 0x140af8acd with kind 0x35) is the entry's own kind (tcpg_fix_handler); a page starts where
 * a round starts (libq_page_break); a round's title is `lpname <0xC000 + reg*8 + round> <text>` (tcpg_title). */
#define KP_MAX 64
typedef struct { uint16_t host, reg; uint8_t type; } kp_t;   /* type 1 knockout, 2 a phase league's table */
static kp_t g_kp[KP_MAX]; static int g_nkp = 0;
#define TCPG_FIX_THUNK 0x1579da0     /* jmp 0x141579ee0, then 11 int3: room for an absolute jmp */
#define TCPG_FIX_RA    0xaf8acd      /* the page builder's call */
#define TCPG_GROW_RVA  0x0ba63c0     /* vector<uint16_t> grow by n (the tie list's own) */
#define TCPG_MAX       32
typedef void (*tcpg_grow_fn)(void* vec, uint64_t n);
static struct { int on, n, next; uint8_t kind[TCPG_MAX], round[TCPG_MAX], slots[TCPG_MAX]; uint16_t reg, regs[TCPG_MAX];
                const unsigned char* start; } g_tcpg;
static int g_tpg = -1;                  /* the tcup whose pages are being laid out (index in g_tc) */
static int g_km_pick = -1;              /* the tcup of the item just chosen */
static uint16_t g_km_phase = 0;         /* the phase league of the item just chosen (its table) */
static uint16_t g_km_phase_host = 0;    /* ... in the menu of that league */
static int g_km_half = -1;              /* the half of the item just chosen (lhview) */
static uint32_t g_km_comp = 0xffffffffu;
static int tcpg_build(void* out)
{
  struct { uint16_t *b, *e, *c; }* v = out;
  g_tcpg.on = 0; g_tcpg.n = 0; g_tcpg.next = 0; g_tcpg.start = 0;
  if (g_tpg < 0 || g_tpg >= g_ntc) return 0;
  const tcup_t* c = &g_tc[g_tpg];
  int y = tc_cal_year();
  g_tcpg.reg = c->reg;
  /* lab 21/11/2026: a final on a regulation of its own (`lphase <knockout> <final> 5`, the Federal A's Final do acesso
     after the Zona Campeonato) is the last page(s) of its knockout's item, not an item of its own (the user's ask) */
  const tcup_t* part[4]; int np = 0; part[np++] = c;
  for (int i = 0; i < g_nkp && np < 4; i++)
    if (g_kp[i].type == 5 && g_kp[i].host == c->reg && tc_of(g_kp[i].reg)) part[np++] = tc_of(g_kp[i].reg);
  for (int p = 0; p < np; p++) {
    const tcup_t* cc = part[p];
    for (int r = 0; r < cc->nr; r++)
      for (int ch = 0; ch < cc->nch[r] && g_tcpg.n < TCPG_MAX; ch++) {
        unsigned char* rnd = ko_round(cc->reg, cc->kind[r][ch]);
        if (ko_slots(rnd) < 1 || !(ic_fresh(cc->reg, rnd, y) || ic_fresh(cc->reg, rnd, y - 1))) continue;
        g_tcpg.kind[g_tcpg.n] = cc->kind[r][ch]; g_tcpg.round[g_tcpg.n] = (uint8_t)(p * 32 + r); g_tcpg.slots[g_tcpg.n] = (uint8_t)ko_slots(rnd);
        g_tcpg.regs[g_tcpg.n] = cc->reg;
        g_tcpg.n++;
        if (v->e == v->c) ((tcpg_grow_fn)(uintptr_t)(g_base + TCPG_GROW_RVA))(v, 1);
        if (v->e) *v->e = cc->reg;
        v->e++;
      }
  }
  g_tcpg.on = g_tcpg.n > 0;
  static int said = 0;
  if (said++ < 12) {
    char line[160]; int o = 0;
    for (int k = 0; k < g_tcpg.n && o < 140; k++) o += snprintf(line + o, sizeof line - o, " %02x/%u", g_tcpg.kind[k], g_tcpg.slots[k]);
    logf("fl26swiss: knockout pages -- reg %u: %d round record(s) (kind/ties):%s", (unsigned)c->reg, g_tcpg.n, line);
  }
  return g_tcpg.n;
}
unsigned char* tcpg_fix_handler(const uint16_t* reg, const uint32_t* kind)
{
  if ((uintptr_t)__builtin_return_address(0) == g_base + TCPG_FIX_RA && g_tcpg.on && reg && g_tcpg.next < g_tcpg.n
      && *reg == g_tcpg.regs[g_tcpg.next]) {
    uint16_t rr = g_tcpg.regs[g_tcpg.next];
    uint32_t k = g_tcpg.kind[g_tcpg.next++];
    return ((fixfind_fn)(uintptr_t)(g_base + FIXFIND_RVA))(&rr, &k);
  }
  return ((fixfind_fn)(uintptr_t)(g_base + FIXFIND_RVA))(reg, kind);
}
/* cur = the item just laid out, the next one at cur + 8: 1 when the next one opens another round, -1 not ours */
static int tcpg_break(const unsigned char* cur, const unsigned char* end)
{
  if (!g_tcpg.on || !cur || cur + 16 > end) return -1;
  if (!g_tcpg.start) g_tcpg.start = cur;
  if (cur < g_tcpg.start) return -1;
  long i = (long)((cur - g_tcpg.start) / 8), acc = 0;
  int ra = -1, rb = -1;
  for (int k = 0; k < g_tcpg.n; k++) {
    if (ra < 0 && i < acc + g_tcpg.slots[k]) ra = g_tcpg.round[k];
    if (rb < 0 && i + 1 < acc + g_tcpg.slots[k]) rb = g_tcpg.round[k];
    acc += g_tcpg.slots[k];
  }
  if (ra < 0 || rb < 0) return -1;
  return ra != rb;
}
static int tcpg_install(uint64_t exe_base)
{
  unsigned char* t = (unsigned char*)(uintptr_t)(exe_base + TCPG_FIX_THUNK);
  static const unsigned char SIG[16] = { 0xe9, 0x3b, 0x01, 0x00, 0x00, 0xcc, 0xcc, 0xcc, 0xcc, 0xcc, 0xcc, 0xcc, 0xcc, 0xcc, 0xcc, 0xcc };
  if (memcmp(t, SIG, 16)) return 2;
  DWORD old;
  if (!VirtualProtect(t, 16, PAGE_EXECUTE_READWRITE, &old)) return 4;
  t[0] = 0xff; t[1] = 0x25; *(uint32_t*)(t + 2) = 0; *(uint64_t*)(t + 6) = (uint64_t)(uintptr_t)tcpg_fix_handler;
  VirtualProtect(t, 16, old, &old);
  FlushInstructionCache(GetCurrentProcess(), t, 16);
  return 0;
}
/* ==== end of the knockout pages (part 1) ==== */
/* ==== lab 21/11/2026: a league phase that starts in the middle of the season (mphase) -- the Federal A's 2nd phase and
 * the Reválida's 1st stage (GUIA-ARGENTINA-FL27.md 3.4), the way the Serie C's quadrangulares were proven (19/11/2026,
 * brasil_engine.h cqleague): the phase is a real league of the world, asleep on placeholder clubs (fl26join `rlate`:
 * its door refuses it and writes the placeholders back) until its fill day; then its list is written from the sources
 * (as a tcup's: <reg>.<pos>, ranked groups), fl26join is told to let it in (fl26_join_late_open) and the game registers
 * its season there and then (register_all 0x141343bf0): its rounds on its own calendar (rcal), its table, its scorers.
 *   sline fl26_swiss_mphase <reg> <fill> <after> <n> <sources x n> [<ng> (<count> <members>)[ng]]
 * after: a league whose last round must be played first (the 1st phase's zone the fill waits for), 0 none. */
#define MP_MAX 8
#define MP_MAXS 24
#define REGALL_RVA 0x1343bf0   /* register_all(ctx, vec_u16* ids) */
typedef void (*regall_fn)(void* ctx, void* ids);
typedef struct { tcup_t ctx; uint16_t reg, fill, after; int n; uint32_t src[MP_MAXS]; int made; } mphase_t;
static mphase_t g_mp[MP_MAX]; static int g_nmp = 0;
__declspec(dllexport) int fl26_swiss_mphase(const uint32_t* v, int n)
{
  if (!v || n < 4 || g_nmp >= MP_MAX) return g_nmp;
  mphase_t* m = &g_mp[g_nmp];
  memset(m, 0, sizeof *m);
  int p = 0;
  m->reg = (uint16_t)v[p++]; m->fill = (uint16_t)v[p++]; m->after = (uint16_t)v[p++]; m->n = (int)v[p++];
  if (m->n < 2 || m->n > MP_MAXS || p + m->n > n) { logf("fl26swiss: mphase -- bad line (%d values)", n); return g_nmp; }
  for (int i = 0; i < m->n; i++) m->src[i] = v[p++];
  m->ctx.reg = m->reg; m->ctx.tier = 0; m->ctx.nr = 0; m->ctx.nt = 0;
  if (p < n) {
    m->ctx.ng = (int)v[p++];
    if (m->ctx.ng > TC_MAXG) { logf("fl26swiss: mphase -- reg %u: %d groups", (unsigned)m->reg, m->ctx.ng); return g_nmp; }
    for (int g = 0; g < m->ctx.ng; g++) {
      int k = p < n ? (int)v[p++] : 0;
      if (k > TC_MAXGM || p + k > n) { logf("fl26swiss: mphase -- reg %u: bad group", (unsigned)m->reg); return g_nmp; }
      m->ctx.gn[g] = (uint8_t)k;
      for (int j = 0; j < k; j++) m->ctx.gs[g][j] = v[p++];
    }
  }
  /* the general key reads the leagues of the sources: they are given as one tie each */
  for (int i = 0; i + 1 < m->n && m->ctx.nt < TC_MAXT; i += 2) { m->ctx.t[m->ctx.nt].a = m->src[i]; m->ctx.t[m->ctx.nt].b = m->src[i + 1]; m->ctx.nt++; }
  m->made = -1000;
  g_nmp++;
  logf("fl26swiss: mphase -- reg %u: %d club(s) from the tables, filled from day %u", (unsigned)m->reg, m->n, (unsigned)m->fill);
  return g_nmp;
}
/* every club of league reg has played all its matches (the table's rows: played = legs x (clubs - 1)) */
static int mp_league_over(uint16_t reg)
{
  unsigned char* rec = find_rec(reg);
  unsigned char* t = rec ? ((table_fn)(uintptr_t)(g_base + TABLE_RVA))(reg) : 0;
  uint32_t rows = t ? *(uint32_t*)(t + 0x3c0) : 0;
  if (!rows || rows > 48) return 0;
  unsigned legs = (*(uint32_t*)(rec + 0x308) >> 29) & 7;
  unsigned want = (legs ? legs : 2) * (rows - 1);
  for (uint32_t j = 0; j < rows; j++) if (t[j * 20 + 0x0f] < want) return 0;
  return 1;
}
/* lab 21/11/2026 (the 2027 promotions, La Gaceta 22/10/2026): "el antepenúltimo entre los equipos directamente
   afiliados" -- the clubs of direct filiation (`sline fl26_swiss_filiation <team ids>`), and a tcup source
   0x60000000 | dir << 7 | n: among the clubs of the leagues the cup's group 0 names (its members' leagues), of direct
   (dir 1) or indirect (dir 0) filiation, the n-th from the bottom of the general table */
#define FIL_MAX 128
static uint32_t g_fil[FIL_MAX]; static int g_nfil = 0;
__declspec(dllexport) int fl26_swiss_filiation(const uint32_t* v, int n)
{
  g_nfil = 0;
  for (int i = 0; v && i < n && g_nfil < FIL_MAX; i++) g_fil[g_nfil++] = v[i] << 14;
  logf("fl26swiss: filiation -- %d club(s) of direct filiation", g_nfil);
  return g_nfil;
}
static int fil_direct(uint32_t c) { for (int i = 0; i < g_nfil; i++) if ((g_fil[i] >> 14) == (c >> 14)) return 1; return 0; }
static uint32_t tc_fil_source(const tcup_t* c, uint32_t s)
{
  int dir = (s >> 7) & 1, want = (int)(s & 0x7f);
  if (!c->ng || want < 1) return 0;
  uint32_t cl[96]; tc_key_t ky[96]; int m = 0;
  for (int j = 0; j < c->gn[0]; j++) {
    if ((c->gs[0][j] & 0xf0000000u) != TC_SRC_TAB) continue;
    unsigned char* rec = find_rec((uint16_t)((c->gs[0][j] >> 8) & 0xffff));
    unsigned nl = rec ? rec_count(rec) : 0;
    for (unsigned q = 0; q < nl && m < 96; q++) {
      uint32_t x = canon_club(rec_clubs(rec)[q]);
      if (!(x >> 14) || fil_direct(x) != dir) continue;
      cl[m] = x; tc_gen_key(c, x, &ky[m]); m++;
    }
  }
  for (int i = 1; i < m; i++)
    for (int j = i; j > 0 && tc_key_better(&ky[j], &ky[j - 1]); j--) {
      tc_key_t t2 = ky[j]; ky[j] = ky[j - 1]; ky[j - 1] = t2; uint32_t u = cl[j]; cl[j] = cl[j - 1]; cl[j - 1] = u;
    }
  return want <= m ? cl[m - want] : 0;
}
__declspec(dllexport) int fl26_swiss_lhalf(const uint32_t* v, int n)
{
  if (!v || n != 7 || v[0] >= LH_MAX) return g_nlh;
  lhalf_t* h = &g_lh[v[0]];
  h->reg = (uint16_t)v[1]; h->r0 = (uint16_t)v[2]; h->r1 = (uint16_t)v[3]; h->xreg = (uint16_t)v[4]; h->xd0 = (uint16_t)v[5]; h->xd1 = (uint16_t)v[6];
  if ((int)v[0] >= g_nlh) g_nlh = (int)v[0] + 1;
  logf("fl26swiss: lhalf %u -- reg %u rounds %u..%u (+ reg %u on days %u..%u)", v[0], v[1], v[2], v[3], v[4], v[5], v[6]);
  return g_nlh;
}
/* half h's table this season: clubs and keys, best first */
static int lh_table(int hid, uint32_t* cl, tc_key_t* ky, int cap)
{
  if (hid < 0 || hid >= g_nlh || !g_lh[hid].reg) return 0;
  const lhalf_t* h = &g_lh[hid];
  const unsigned char* bs = (const unsigned char*)(g_base + MATCH_BASE_SITE);
  const unsigned char* cs = (const unsigned char*)(g_base + MATCH_CAP_SITE);
  if (bs[0] != 0x48 || bs[1] != 0x8d || bs[2] != 0x88 || cs[0] != 0x81 || cs[1] != 0xff) return 0;
  uint32_t base = *(const uint32_t*)(bs + 3), cap2 = *(const uint32_t*)(cs + 2);
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  unsigned char* blk = o ? *(unsigned char**)(o + 0x48) : 0;
  unsigned char* rec = find_rec(h->reg);
  if (!blk || !cap2 || cap2 > 200000 || !rec) return 0;
  int year = *(uint16_t*)(rec + 0x2fc), m = 0;
  for (unsigned j = 0; j < rec_count(rec) && m < cap; j++) {      /* every club of the league, from 0 */
    cl[m] = canon_club(rec_clubs(rec)[j]); ky[m].pos = 0; ky[m].pts = ky[m].gd = ky[m].gf = 0; m++;
  }
  for (uint32_t i = 0; i < cap2; i++) {
    const unsigned char* mt = blk + base + (size_t)i * MATCH_STRIDE;
    if (*(const uint16_t*)mt == 0xffff || !(mt[7] & 0x40)) continue;
    uint16_t rg = *(const uint16_t*)(mt + 4);
    if (*(const uint16_t*)(mt + 8) != year && rg == h->reg) continue;
    if (rg == h->reg) { if (mt[6] < h->r0 || mt[6] > h->r1) continue; }
    else if (h->xreg && rg == h->xreg) {
      int mo = mt[10], dd = mt[11];
      if (mo < 1 || mo > 12 || *(const uint16_t*)(mt + 8) != year) continue;
      int doy = MONTH0[mo - 1] + dd - 1;
      if (doy < h->xd0 || doy > h->xd1) continue;
    } else continue;
    uint32_t side[2] = { *(const uint32_t*)(mt + 0x14), *(const uint32_t*)(mt + 0x18) };
    int g[2] = { mt[0x1c], mt[0x1f] };
    for (int z = 0; z < 2; z++)
      for (int k = 0; k < m; k++)
        if (same_club(cl[k], side[z])) {
          ky[k].pts += g[z] > g[1 - z] ? 3 : g[z] == g[1 - z] ? 1 : 0; ky[k].gd += g[z] - g[1 - z]; ky[k].gf += g[z]; break;
        }
  }
  for (int i = 1; i < m; i++)
    for (int j = i; j > 0; j--) {
      tc_key_t* a = &ky[j - 1]; tc_key_t* b = &ky[j];
      if (b->pts < a->pts || (b->pts == a->pts && (b->gd < a->gd || (b->gd == a->gd && b->gf <= a->gf)))) break;
      tc_key_t t2 = *a; *a = *b; *b = t2; uint32_t u = cl[j]; cl[j] = cl[j - 1]; cl[j - 1] = u;
    }
  for (int i = 0; i < m; i++) ky[i].pos = i + 1;
  return m;
}

/* ---- tgroup: a group's table, its members and the group's places (fl26_swiss_tgroup) ----
 * World file: sline fl26_swiss_tgroup <id> <tcup reg> <mode> <k> <cups x k> <n> <tie indexes x n>
 * The table is the group's ties' matches added up (points, difference, goals); a place of it
 * is the source 0xD0000000 | id << 8 | place, a member by seat 0xE0000000 | id << 8 | seat. */
#define TG_MAX 256
#define TG_TIES 160
#define TG_ROWS 64
typedef struct { uint32_t club; int pts, gf, ga, pl, w, d, l; } tgrow_t;
typedef struct { uint16_t reg, n; uint8_t mode; uint16_t tie[TG_TIES]; } tg_t;
static tg_t g_tg[TG_MAX]; static int g_ntg = 0;

__declspec(dllexport) int fl26_swiss_tgroup(const uint32_t* v, int n)
{
  if (!v || n < 6 || v[0] >= TG_MAX) return g_ntg;
  tg_t* g = &g_tg[v[0]];
  memset(g, 0, sizeof *g);
  g->reg = (uint16_t)v[1]; g->mode = (uint8_t)v[2];
  int k = (int)v[3], p = 4 + k;                 /* the k cups that use it as their general table */
  if (k < 0 || p >= n) { logf("fl26swiss: tgroup %u -- bad line (%d values)", v[0], n); return g_ntg; }
  int cnt = (int)v[p++];
  if (cnt < 1 || cnt > TG_TIES || p + cnt > n) { logf("fl26swiss: tgroup %u -- %d tie(s)", v[0], cnt); return g_ntg; }
  g->n = (uint16_t)cnt;
  for (int i = 0; i < cnt; i++) g->tie[i] = (uint16_t)v[p + i];
  if ((int)v[0] >= g_ntg) g_ntg = (int)v[0] + 1;
  logf("fl26swiss: tgroup %u -- cup %u: %d tie(s)", v[0], (unsigned)g->reg, cnt);
  return g_ntg;
}

static int tg_row_of(const tgrow_t* r, int n, uint32_t x)
{
  for (int i = 0; i < n; i++) if (same_club(r[i].club, x)) return i;
  return -1;
}

static int tg_rows(int id, int year, tgrow_t* r, int cap)
{
  if (id < 0 || id >= g_ntg || !g_tg[id].reg) return 0;
  const tg_t* g = &g_tg[id];
  const tcup_t* c = tc_of(g->reg);
  if (!c) return 0;
  struct { uint32_t h, a; int gh, ga, done; } mt[TG_TIES];
  int nr = 0;
  for (int i = 0; i < g->n && i < TG_TIES; i++) {
    int k = g->tie[i];
    uint32_t* sl = 0;
    mt[i].h = mt[i].a = 0; mt[i].done = 0; mt[i].gh = mt[i].ga = 0;
    if (k < 0 || k >= c->nt) continue;
    if (tc_tie_slot(c, k, year, &sl)) {
      mt[i].h = canon_club(sl[0]); mt[i].a = canon_club(sl[1]);
      const uint16_t* ids = (const uint16_t*)(sl + 2);
      unsigned char* m = ko_match(ids[0], c->reg);
      if (m && (m[7] & 0x40)) { mt[i].done = 1; mt[i].gh = ko_goals(m, 0); mt[i].ga = ko_goals(m, 1); }
    } else {
      mt[i].h = tc_source(c, c->t[k].a & ~TC_SRC_SEED, year, 0, 0);
      mt[i].a = tc_source(c, c->t[k].b & ~TC_SRC_SEED, year, 0, 0);
    }
    for (int z = 0; z < 2; z++) {
      uint32_t x = z ? mt[i].a : mt[i].h;
      if ((x >> 14) && tg_row_of(r, nr, x) < 0 && nr < cap) { memset(&r[nr], 0, sizeof r[nr]); r[nr].club = x; nr++; }
    }
  }
  for (int i = 0; i < g->n && i < TG_TIES; i++) {
    if (!mt[i].done) continue;
    int a = tg_row_of(r, nr, mt[i].h), b = tg_row_of(r, nr, mt[i].a);
    if (a < 0 || b < 0) continue;
    int pa = mt[i].gh > mt[i].ga ? 3 : mt[i].gh == mt[i].ga ? 1 : 0;
    int pb = mt[i].ga > mt[i].gh ? 3 : mt[i].gh == mt[i].ga ? 1 : 0;
    r[a].pl++; r[b].pl++; r[a].gf += mt[i].gh; r[a].ga += mt[i].ga; r[b].gf += mt[i].ga; r[b].ga += mt[i].gh;
    r[a].pts += pa; r[b].pts += pb;
    if (pa == 3) { r[a].w++; r[b].l++; } else if (pb == 3) { r[b].w++; r[a].l++; } else { r[a].d++; r[b].d++; }
  }
  for (int i = 1; i < nr; i++)                  /* stable: points, difference, goals, then the order the ties came in */
    for (int j = i; j > 0; j--) {
      const tgrow_t* x = &r[j - 1]; const tgrow_t* y = &r[j];
      int c2 = 0;
      if (y->pts != x->pts) c2 = y->pts > x->pts ? 1 : -1;
      else if (y->gf - y->ga != x->gf - x->ga) c2 = y->gf - y->ga > x->gf - x->ga ? 1 : -1;
      else if (y->gf != x->gf) c2 = y->gf > x->gf ? 1 : -1;
      if (c2 <= 0) break;
      tgrow_t t2 = r[j - 1]; r[j - 1] = r[j]; r[j] = t2;
    }
  return nr;
}

static uint32_t tg_place(int id, int place, int year)
{
  tgrow_t r[TG_ROWS];
  int n = tg_rows(id, year, r, TG_ROWS);
  return place >= 1 && place <= n ? r[place - 1].club : 0;
}

/* a member by seat: the clubs of the group's ties in the order the ties came in */
static uint32_t tg_member(int id, int seat, int year)
{
  if (id < 0 || id >= g_ntg || !g_tg[id].reg) return 0;
  const tg_t* g = &g_tg[id];
  const tcup_t* c = tc_of(g->reg);
  if (!c) return 0;
  uint32_t seen[TG_ROWS]; int n = 0;
  for (int i = 0; i < g->n && i < TG_TIES; i++) {
    int k = g->tie[i];
    if (k < 0 || k >= c->nt) continue;
    uint32_t* sl = 0;
    uint32_t two[2] = { 0, 0 };
    if (tc_tie_slot(c, k, year, &sl)) { two[0] = canon_club(sl[0]); two[1] = canon_club(sl[1]); }
    else { two[0] = tc_source(c, c->t[k].a & ~TC_SRC_SEED, year, 0, 0); two[1] = tc_source(c, c->t[k].b & ~TC_SRC_SEED, year, 0, 0); }
    for (int z = 0; z < 2; z++) {
      if (!(two[z] >> 14)) continue;
      int dup = 0;
      for (int q = 0; q < n; q++) dup |= same_club(seen[q], two[z]);
      if (!dup && n < TG_ROWS) seen[n++] = two[z];
    }
  }
  return seat >= 1 && seat <= n ? seen[seat - 1] : 0;
}
