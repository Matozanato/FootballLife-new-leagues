/* test_rg27 (lab 03/12/2026): fl26swiss's side -- the real fl26swiss.c and the calls the test makes into it. Built with
   test_rg27.c (see there). */
#define FL26_RCAL_TEST
#include "fl26swiss.c"

int rg_sim_day(void);
int rcal_test_today(void) { return rg_sim_day(); }
int rcal_test_invites(int k, uint16_t id) { (void)k; (void)id; return 0; }
int rcal_test_recday(uint16_t id) { (void)id; return -1; }
int rcal_test_dayload(int d) { (void)d; return 0; }
int rcal_test_round(uint16_t id) { (void)id; return 0; }

void sw_init(uint64_t base) { g_base = base; }
void sw_log(FILE* f, int echo)
{
  if (echo && g_log_len) fwrite(g_log, 1, (size_t)g_log_len, f);
  g_log_len = 0;
}
int sw_log_has(const char* what) { g_log[g_log_len < (int)sizeof g_log ? g_log_len : (int)sizeof g_log - 1] = 0; return strstr(g_log, what) != 0; }
/* the cup's first round played that year (tcupl), its number of rounds and ties */
int sw_first(uint16_t reg, int year) { tcup_t* c = tc_of(reg); return c ? tc_first(c, year) : -1; }
int sw_shape(uint16_t reg, int* nr, int* nt) { tcup_t* c = tc_of(reg); if (!c) return 0; *nr = c->nr; *nt = c->nt; return 1; }
/* tie k: its round and its two sources that year */
int sw_tie(uint16_t reg, int k, int year, uint32_t* a, uint32_t* b)
{
  tcup_t* c = tc_of(reg);
  if (!c || k < 0 || k >= c->nt) return -1;
  *a = tc_tie_src(c, k, 0, year); *b = tc_tie_src(c, k, 1, year);
  return c->t[k].round;
}
/* round r's clubs as tc_make picks them that year (tc_pick, with tc_make's g_tc_late around it) */
int sw_pick(uint16_t reg, int r, int year, uint32_t* A, uint32_t* B, int* slots)
{
  tcup_t* c = tc_of(reg);
  if (!c) return -2;
  g_tc_late = tc_late(c, year);
  int n = tc_pick(c, r, year, A, B, slots);
  g_tc_late = 0;
  return n;
}
int sw_late_flag(void) { return g_tc_late; }
/* the host's zones as its pages (L1/R1) go */
int sw_zones(uint16_t host, uint16_t* out, int cap) { return zn_set(host, out, cap); }
int sw_zn_used(uint16_t reg) { return zn_used(reg); }
