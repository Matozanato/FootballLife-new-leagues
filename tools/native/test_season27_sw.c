/* test_season27 (lab 02/12/2026): fl26swiss's side -- the real fl26swiss.c, its harness switches, and the calls the
   season simulation makes into it. Built with test_season27.c and test_season27_jn.c (see there). */
#define FL26_RCAL_TEST
#include "fl26swiss.c"

int sim_day_of_year(void);
int rcal_test_today(void) { return sim_day_of_year(); }
int rcal_test_invites(int k, uint16_t id) { (void)k; (void)id; return 0; }
int rcal_test_recday(uint16_t id) { (void)id; return -1; }
int rcal_test_dayload(int d) { (void)d; return 0; }
int rcal_test_round(uint16_t id) { (void)id; return 0; }

void sw_init(uint64_t base) { g_base = base; }
int sw_absday(void) { return abs_day(); }
int sw_l27_build(void* ctx, uint16_t id) { return l27_build(ctx, id); }
/* daychk_handler's two lines before the game's day */
void sw_game_day(void) { lhv_restore("a game day"); lh_guard("before the game's day"); }
int sw_view_on(void) { return g_lhv_on; }
int sw_view_hid(void) { return g_lhv_on ? g_lhv_hid : -1; }
int sw_current(uint16_t reg) { return lh_current(reg); }
/* the table screen being set up (the hub's / post-match table, or the menu's) */
void sw_screen(void* self) { ltab_setup_handler(self); }
/* tcpg_choice: an item of a league's menu chosen -- half >= 0 a half item of host, -1 another item (comp: the league's) */
void sw_menu_choice(int half, uint16_t host, uint32_t comp)
{
  g_km_phase = 0; g_km_half = half; g_km_phase_host = half >= 0 ? host : 0; g_km_comp = comp;
  g_km_choice_day = abs_day(); g_km_choice_played = lh_played_today(); g_km_choice_comp = g_km_comp;
}
/* the penalties on the results screens */
void sw_restype_setup(void* tramp, uint16_t cupreg)
{
  g_tramp_restype = (unsigned char*)tramp;
  g_ntc = 1; memset(&g_tc[0], 0, sizeof g_tc[0]); g_tc[0].reg = cupreg;
}
uint32_t sw_restype(uint32_t id) { return restype_handler(id); }
/* the log since the last call */
void sw_log(FILE* f, int echo)
{
  if (echo && g_log_len) fwrite(g_log, 1, (size_t)g_log_len, f);
  g_log_len = 0;
}
int sw_log_has(const char* what) { g_log[g_log_len < (int)sizeof g_log ? g_log_len : (int)sizeof g_log - 1] = 0; return strstr(g_log, what) != 0; }
/* games_tick's first lines (lpre_fill_days, every day from the 1st): the view put back on a new day, fl26join's copy */
void sw_lhv_check(void) { lhv_check(); }
/* lab 03/12/2026: a tcup round as the world file's line gives it (its window's first day, its days, legs, kind) */
int sw_tc_round(uint16_t reg, int r, int* from, int* d0, int* d1, int* legs, uint32_t* kind)
{
  const tcup_t* c = tc_of(reg);
  if (!c || r < 0 || r >= c->nr) return 0;
  *from = r == 0 ? c->fill : c->day[r - 1][c->legs[r - 1] == 2] + 1;
  *d0 = c->day[r][0]; *d1 = c->day[r][c->legs[r] == 2]; *legs = c->legs[r]; *kind = c->kind[r][0];
  return 1;
}
/* lab 03/12/2026 (prueba14: the Apertura 2027's play-offs drew the 17th for the 16th, Boca's 12th left out): a tcup's
   first round, the clubs as tc_make picks them on its non-reseeded path (tie after tie, every club found passed to the
   next sources as `used`) -- tc_source itself; the game's maker is not asked. The ties' sources too. */
int sw_tc_draw(uint16_t reg, int year, uint32_t* A, uint32_t* B, uint32_t* sa, uint32_t* sb, int cap)
{
  tcup_t* c = tc_of(reg);
  if (!c) return -1;
  uint32_t used[2 * TC_MAXT]; int nu = 0, n = 0;
  for (int k = 0; k < c->nt && n < cap; k++) {
    if (c->t[k].round != 0) continue;
    uint32_t a = tc_source(c, c->t[k].a & ~TC_SRC_SEED, year, used, nu);
    if (a) used[nu++] = a;
    uint32_t b = tc_source(c, c->t[k].b & ~TC_SRC_SEED, year, used, nu);
    if (b) used[nu++] = b;
    A[n] = a; B[n] = b; sa[n] = c->t[k].a; sb[n] = c->t[k].b; n++;
  }
  return n;
}
#ifdef FL26_DIAG_CAL
/* lab 03/12/2026: DIAG cal (the play-offs missing from the Calendario) in the season -- the daily call (daychk_handler,
   after the game's day) and the Calendario's two checks as the game answers them: a club of the user's in the match
   (team record +0x41d), the record's year this season's */
void sw_cal_diag(void) { cal_diag(); }
const char* sw_log_text(void) { g_log[g_log_len < (int)sizeof g_log ? g_log_len : (int)sizeof g_log - 1] = 0; return g_log; }
int rcal_test_cdcheck(int which, uint32_t id)
{
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  unsigned char* blk = o ? *(unsigned char**)(o + 0x48) : 0;
  if (!blk) return 0;
  uint32_t user = *(uint32_t*)(blk + USER_CLUB_OFF);
  if (which == 2) return same_club(id, user) ? 0 : 0xff;
  unsigned char* m = cd_rec(blk, id);
  if (!m) return 0;
  if (which == 0) return same_club(*(uint32_t*)(m + 0x14), user) || same_club(*(uint32_t*)(m + 0x18), user);
  return *(uint16_t*)(m + 8) == *(uint16_t*)(blk + TODAY_OFF + 8);
}
#endif
/* lab 03/12/2026 (the user: the promedios page) -- games_tick's daily pair as it is now: the view's time, then fl26join's
   snapshot with the year's rows in the table (lhv_snap); the page's own state (prom_overlay); its seasons from the
   fl26join.c linked here (the real module finds it with GetProcAddress) */
void fl26_join_ext_snap(void);
int fl26_join_prom_rows(uint32_t* out, int cap);
void sw_tick(void) { lhv_check(); lhv_snap(fl26_join_ext_snap); }
void sw_prom_init(void) { g_prom_rows_fn = fl26_join_prom_rows; g_prom_looked = 1; }
int sw_prom_hid(void) { return PROM_HID; }
int sw_prom_red(void) { return g_prom_red; }
const char* sw_prom_txt(int k, int c) { return g_prom_txt[k][c]; }
const unsigned char* sw_view_save(void) { return g_lhv_on ? g_lhv_save : 0; }
