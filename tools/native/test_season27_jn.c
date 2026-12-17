/* test_season27 (lab 02/12/2026): fl26join's side -- the real fl26join.c (not its FL26_JOIN_TEST cut: the New Year
   pass regional_exchange itself), its module lookups pointed at the simulation: "fl26swiss.dll" is the fl26swiss.c
   linked into the same program (its fl26_swiss_season_year), the cups' results are the simulation's. */
#include <windows.h>
#include <stdio.h>
HMODULE sim_gmh(LPCSTR name);
FARPROC sim_gpa(HMODULE h, LPCSTR name);
#define GetModuleHandleA sim_gmh
#define GetProcAddress sim_gpa
#define DllMain DllMain_fl26join
#define g_tramp_set jn_g_tramp_set
#define teardown_pre jn_teardown_pre
#define teardown_handler jn_teardown_handler
#define g_tramp_teardown jn_g_tramp_teardown
#include "fl26join.c"

void jn_init(uint64_t base) { g_base = base; }
void jn_exchange(const uint16_t* closed, int n, unsigned char* blk) { regional_exchange(closed, n, blk, 0); }
/* lab 02/12/2026 (in-game log of test 10): the New Year as the game runs it -- the teardown of the New Year list (fl26join's
   teardown_pre, which runs the regional pass), then the season end's split (mover_pre: what goes to the game's mover,
   what down the no-movement path), then the door of a league of ours (rg_reapply, door_pre's first step) */
void jn_teardown(const uint16_t* ids, int n)
{
  static uint16_t l[64]; memcpy(l, ids, sizeof(uint16_t) * (size_t)n);
  vec16_t v = { l, l + n, l + 64 };
  teardown_pre(0, &v);
}
int jn_mover(const uint16_t* ids, int n, uint16_t* out)
{
  static uint16_t l[64]; memcpy(l, ids, sizeof(uint16_t) * (size_t)n);
  vec16_t v = { l, l + n, l + 64 };
  vec16_t* r = mover_pre(0, &v);
  int k = (int)(r->e - r->b);
  memcpy(out, r->b, sizeof(uint16_t) * (size_t)k);
  return k;
}
void jn_door(uint16_t id) { rg_reapply(id); }
/* the door itself (door_pre, as the builder calls it before enter_season) -- for a league of the game's, not ours */
void jn_door_pre(uint16_t id) { door_pre(id, 0); }
/* a club's league slot byte (+0x41c), read and written the way fl26join does it */
static unsigned char* jn_club(uint32_t h)
{
  void** ow = *(void***)(uintptr_t)(g_base + OWNER_RVA);
  unsigned char* blk = ow ? (unsigned char*)ow[0x48 / 8] : 0;
  return blk ? ((clubrec_fn)(uintptr_t)(g_base + CLUBREC_RVA))(blk, h) : 0;
}
int jn_slot(uint32_t h) { unsigned char* rc = jn_club(h); return rc ? (int)lay_slot(rc) : -1; }
void jn_set_slot(uint32_t h, int s) { unsigned char* rc = jn_club(h); if (rc) lay_set_slot(rc, (uint32_t)s); }
void jn_log(FILE* f, int echo)
{
  if (echo && g_log_len) fwrite(g_log, 1, (size_t)g_log_len, f);
  g_log_len = 0;
}
int jn_log_has(const char* what) { g_log[g_log_len < (int)sizeof g_log ? g_log_len : (int)sizeof g_log - 1] = 0; return strstr(g_log, what) != 0; }
