#define BR_ROUNDS 7
#ifndef CP_BR_BASE
#define CP_BR_BASE 250
#endif
static const uint8_t BR_KIND[BR_ROUNDS][2] = { { 0x20, 0x21 }, { 0x30, 0 }, { 0x2e, 0 }, { 0x33, 0 }, { 0x31, 0 }, { 0x34, 0 }, { 0x35, 0 } };
static const char* const BR_NAME[BR_ROUNDS] = { "second phase", "third phase", "round of 16", "quarter-finals",
                                                "repescagem", "semi-finals", "final" };
#define BR_MAXG 20
typedef struct {
  int on; uint16_t reg; int ng; uint16_t g[BR_MAXG]; uint16_t fill[BR_ROUNDS], day[BR_ROUNDS][2];
  int made[BR_ROUNDS], champ_year;
} sdko_t;
static sdko_t g_sd;
#define CQ_MAXS 4
static const uint8_t CQ_KIND[3] = { 0x21, 0x22, 0x23 };
typedef struct {
  int on; uint16_t reg, freg; int ns; uint16_t src[CQ_MAXS]; uint16_t fill, day[6], fday[2];
  int made, fmade;
} cquad_t;
static cquad_t g_cq;
typedef struct {
  uint16_t d_fill[BR_ROUNDS], d_day[BR_ROUNDS][2];
  uint16_t c_fill, c_day[6], c_final[2];
} br_phase_calendar_t;
static br_phase_calendar_t br_phase_default, br_phase_2026;
static int br_phase_has_2026, br_phase_selected;

__declspec(dllexport) int fl26_swiss_br_phase_2026(const uint32_t* values, int count)
{
  if (!values || count != 3 * BR_ROUNDS + 9 || !g_sd.on || !g_cq.on) return 0;
  for (int i = 0; i < count; i++) if (!values[i] || values[i] >= 365) return 0;
  memcpy(br_phase_default.d_fill, g_sd.fill, sizeof g_sd.fill);
  memcpy(br_phase_default.d_day, g_sd.day, sizeof g_sd.day);
  br_phase_default.c_fill = g_cq.fill;
  memcpy(br_phase_default.c_day, g_cq.day, sizeof g_cq.day);
  memcpy(br_phase_default.c_final, g_cq.fday, sizeof g_cq.fday);
  int at = 0;
  for (int i = 0; i < BR_ROUNDS; i++) br_phase_2026.d_fill[i] = (uint16_t)values[at++];
  for (int i = 0; i < BR_ROUNDS; i++) {
    br_phase_2026.d_day[i][0] = (uint16_t)values[at++];
    br_phase_2026.d_day[i][1] = (uint16_t)values[at++];
  }
  br_phase_2026.c_fill = (uint16_t)values[at++];
  for (int i = 0; i < 6; i++) br_phase_2026.c_day[i] = (uint16_t)values[at++];
  for (int i = 0; i < 2; i++) br_phase_2026.c_final[i] = (uint16_t)values[at++];
  br_phase_has_2026 = 1;
  return at;
}

static void br_select_phase_calendar(void)
{
  if (!br_phase_has_2026 || !g_base) return;
  int year = orc_cal_year();
  if (year < 2026 || year == br_phase_selected) return;
  const br_phase_calendar_t* cal = year == 2026 ? &br_phase_2026 : &br_phase_default;
  memcpy(g_sd.fill, cal->d_fill, sizeof g_sd.fill);
  memcpy(g_sd.day, cal->d_day, sizeof g_sd.day);
  g_cq.fill = cal->c_fill;
  memcpy(g_cq.day, cal->c_day, sizeof g_cq.day);
  memcpy(g_cq.fday, cal->c_final, sizeof g_cq.fday);
  br_phase_selected = year;
}

static uint16_t g_cql[2]; static int g_cql_on = 0;

typedef struct { uint32_t club; int pts, w, gd, gf, pos, played; } br_row_t;

static void* br_blk(void) { return orc_blk(); }

static unsigned char* br_matches(uint32_t* cap)
{
  const unsigned char* bs = (const unsigned char*)(g_base + MATCH_BASE_SITE);
  const unsigned char* cs = (const unsigned char*)(g_base + MATCH_CAP_SITE);
  if (bs[0] != 0 /* offline */ || bs[1] != 0 /* offline */ || bs[2] != 0 /* offline */ || cs[0] != 0 /* offline */ || cs[1] != 0 /* offline */) return 0;
  uint32_t base = *(const uint32_t*)(bs + 3);
  *cap = *(const uint32_t*)(cs + 2);
  unsigned char* blk = (unsigned char*)br_blk();
  if (!blk || !*cap || *cap > 200000) return 0;
  return blk + base;
}

static void br_count_em(br_row_t* rows, int n, const uint16_t* regs, int nr, int year, uint16_t kreg,
                     const uint8_t* kinds, int nk, int normal_only,const unsigned char* mt,uint32_t cap)
{
  for (int i = 0; i < n; i++) rows[i].pts = rows[i].w = rows[i].gd = rows[i].gf = rows[i].played = 0;
  if (!mt) return;
  for (uint32_t i = 0; i < cap; i++) {
    const unsigned char* m = mt + (size_t)i * MATCH_STRIDE;
    if (*(const uint16_t*)m == 0xffff || !(m[7] & 0x40) || *(const uint16_t*)(m + 8) != year) continue;
    uint16_t r = *(const uint16_t*)(m + 4);
    int mine = 0;
    for (int k = 0; k < nr; k++) mine |= regs[k] == r;
    if (!mine) continue;
    if (nk && r == kreg) {

      int in = 0;
      for (int q = 0; q < nk && !in; q++) {
        unsigned char* rnd = ko_round(kreg, kinds[q]);
        int ns = ko_slots(rnd);
        for (int s = 0; s < ns && s < 16 && !in; s++) {
          const uint16_t* ids = (const uint16_t*)(ko_slot(rnd, s) + 2);
          in = ids[0] == *(const uint16_t*)m || ids[1] == *(const uint16_t*)m;
        }
      }
      if (!in) continue;
    }
    uint32_t side[2] = { *(const uint32_t*)(m + 0x14), *(const uint32_t*)(m + 0x18) };
    int g[2] = { m[0x1c] + (normal_only ? 0 : m[0x1d]), m[0x1f] + (normal_only ? 0 : m[0x20]) };
    for (int j = 0; j < 2; j++)
      for (int k = 0; k < n; k++)
        if (same_club(rows[k].club, side[j])) {
          int me = g[j], them = g[1 - j];
          rows[k].pts += me > them ? 3 : me == them ? 1 : 0;
          rows[k].w += me > them;
          rows[k].played++;
          rows[k].gd += me - them; rows[k].gf += me;
        }
  }
}
static void br_count(br_row_t* rows,int n,const uint16_t* regs,int nr,int year,uint16_t kreg,
                     const uint8_t* kinds,int nk,int normal_only)
{
  uint32_t cap=0;const unsigned char* mt=br_matches(&cap);
  br_count_em(rows,n,regs,nr,year,kreg,kinds,nk,normal_only,mt,cap);
}
static int br_better(const br_row_t* a, const br_row_t* b)
{
  if (a->pts != b->pts) return a->pts > b->pts;
  if (a->w != b->w) return a->w > b->w;
  if (a->gd != b->gd) return a->gd > b->gd;
  if (a->gf != b->gf) return a->gf > b->gf;
  return a->pos < b->pos;
}
static void br_sort(br_row_t* r, int n)
{
  for (int a = 1; a < n; a++)
    for (int b = a; b > 0 && br_better(&r[b], &r[b - 1]); b--) { br_row_t t = r[b]; r[b] = r[b - 1]; r[b - 1] = t; }
}

static unsigned pe2_sorteio(uint32_t club,int ano);
static void desempate_sorteio(void* v,unsigned n,size_t sz,int (*cmp)(const void*,const void*),int ano)
{
  unsigned char* b=v; unsigned char t[512];
  if (sz>sizeof t) return;
  for (unsigned i=1;i<n;i++)
    for (unsigned j=i;j>0 && !cmp(b+(j-1)*sz,b+j*sz);j--) {
      uint32_t x=*(const uint32_t*)(b+j*sz),y=*(const uint32_t*)(b+(j-1)*sz);
      x=x<0x40000u?x<<14:x; y=y<0x40000u?y<<14:y;
      if (pe2_sorteio(x,ano)>=pe2_sorteio(y,ano)) break;
      memcpy(t,b+j*sz,sz);memcpy(b+j*sz,b+(j-1)*sz,sz);memcpy(b+(j-1)*sz,t,sz);
    }
}
static int pc_compara(const br_row_t*,const br_row_t*);
static int pc_q(const void* a,const void* b){return pc_compara(a,b);}
static int br_q(const void* a,const void* b){return br_better(a,b)?-1:br_better(b,a)?1:0;}

typedef struct {
  uint16_t reg, year;
  int n, games;
  uint32_t order[32];
} br_closed_table_t;

#define BR_CLOSED_NATIONAL (2 + CQ_MAXS + BR_MAXG)
static br_closed_table_t br_closed[BR_CLOSED_NATIONAL + BRGRID_REGS];
static void* br_closed_owner;
static int br_closed_timeline = -1, br_closed_day = -1;

static int br_closed_copy(const br_closed_table_t* saved, uint32_t reg, uint32_t year,
                          const uint32_t* listed, int n, int games, uint32_t* ordered)
{
  if (saved->reg != reg || saved->year != year || saved->n != n || saved->games != games) return 0;
  uint32_t result[32], used = 0;
  for (int k = 0; k < n; k++) {
    int j = 0;
    while (j < n && !same_club(listed[j], saved->order[k])) j++;
    if (j == n || (used & (1u << j))) return 0;
    used |= 1u << j;
    result[k] = listed[j];
  }
  memcpy(ordered, result, (size_t)n * sizeof *ordered);
  return n;
}

static uint8_t br_state_wins_first[1024];

static int br_direct_from_matches(const unsigned char* base,uint32_t capacity,uint16_t reg,
                                  uint16_t year,uint32_t a,uint32_t b,int* outcome)
{
  int result = 0, games = 0;
  if (!base) return 0;
  for (uint32_t i = 0; i < capacity; i++) {
    const unsigned char* m = base + (size_t)i * MATCH_STRIDE;
    if (*(const uint16_t*)m == 0xffff || !(m[7] & 0x40) ||
        *(const uint16_t*)(m + 4) != reg || *(const uint16_t*)(m + 8) != year) continue;
    uint32_t home = *(const uint32_t*)(m + 0x14), away = *(const uint32_t*)(m + 0x18);
    int side = same_club(a, home) && same_club(b, away) ? 1 :
               same_club(b, home) && same_club(a, away) ? -1 : 0;
    if (!side) continue;
    games++;
    result += side * ((m[0x1c] > m[0x1f]) - (m[0x1c] < m[0x1f]));
  }

  if (games != 1) return 0;
  *outcome = result;
  return 1;
}

static int br_direct_result(uint16_t reg,uint16_t year,uint32_t a,uint32_t b,int* outcome)
{
  uint32_t capacity=0;
  const unsigned char* matches=br_matches(&capacity);
  return br_direct_from_matches(matches,capacity,reg,year,a,b,outcome);
}

static int br_direct_sum(const unsigned char* base,uint32_t capacity,uint16_t reg,uint16_t year,uint32_t a,uint32_t b,int* outcome,
                         int* goals)
{
  int result = 0, games = 0, diff = 0;
  if (!base) return 0;
  for (uint32_t i = 0; i < capacity; i++) {
    const unsigned char* m = base + (size_t)i * MATCH_STRIDE;
    if (*(const uint16_t*)m == 0xffff || !(m[7] & 0x40) ||
        *(const uint16_t*)(m + 4) != reg || *(const uint16_t*)(m + 8) != year) continue;
    uint32_t home = *(const uint32_t*)(m + 0x14), away = *(const uint32_t*)(m + 0x18);
    int side = same_club(a, home) && same_club(b, away) ? 1 :
               same_club(b, home) && same_club(a, away) ? -1 : 0;
    if (!side) continue;
    games++;
    result += side * ((m[0x1c] > m[0x1f]) - (m[0x1c] < m[0x1f]));
    diff += side * (m[0x1c] - m[0x1f]);
  }
  *outcome = result;
  *goals = diff;
  return games;
}

static void br_cd_runs(br_row_t* r, unsigned n, unsigned mode, uint16_t reg, uint16_t year,
                       const unsigned char* matches, uint32_t capacity)
{
  for (unsigned start = 0, end; start < n; start = end) {
    end = start + 1;
    while (end < n && r[end].pts == r[start].pts && r[end].w == r[start].w &&
           (mode == 5 || (r[end].gd == r[start].gd && r[end].gf == r[start].gf))) end++;
    if (end != start + 2 || r[start].played != r[start + 1].played) continue;
    int result, goals, games = br_direct_sum(matches, capacity, reg, year, r[start].club, r[start + 1].club, &result, &goals);
    if (mode == 6 && !result) result = goals;
    if (games < 1 || (mode == 4 && games != 1) || result >= 0) continue;
    br_row_t tmp = r[start]; r[start] = r[start + 1]; r[start + 1] = tmp;
  }
}

static void br_state_tiebreaks_from_matches(br_row_t* ranked, unsigned n, uint16_t reg,
                  uint16_t year, const unsigned char* matches, uint32_t capacity)
{
  unsigned state_rule = reg < 1024 ? br_state_wins_first[reg] : 0;
  if (state_rule >= 5) { br_cd_runs(ranked, n, state_rule - 1, reg, year, matches, capacity); return; }
  if (state_rule >= 2) {
    for (unsigned start = 0, end; start < n; start = end) {
      end = start + 1;
      while (end < n && ranked[end].pts == ranked[start].pts &&
             (state_rule == 3 || (ranked[end].w == ranked[start].w &&
              ranked[end].gd == ranked[start].gd && ranked[end].gf == ranked[start].gf))) end++;
      if (end != start+2 || ranked[start].played != n-1 || ranked[start+1].played != n-1) continue;
      br_row_t* a = &ranked[start]; br_row_t* b = &ranked[start+1];
      int result;
      if (!br_direct_from_matches(matches,capacity,reg,year,a->club,b->club,&result)) continue;
      if (!result && state_rule == 3) {
        result = a->w - b->w;
        if (!result) result = (b->gf - b->gd) - (a->gf - a->gd);
        if (!result) result = a->gf - b->gf;
      }
      if (result < 0) {
        br_row_t tmp = ranked[start]; ranked[start] = ranked[start+1]; ranked[start+1] = tmp;
      }
    }
  }
}

static void br_state_tiebreaks(br_row_t* ranked, unsigned n, uint16_t reg, uint16_t year)
{
  if (reg >= 1024 || br_state_wins_first[reg] < 2 || !g_base) return;
  uint32_t capacity = 0;
  const unsigned char* matches = br_matches(&capacity);
  if (matches) br_state_tiebreaks_from_matches(ranked,n,reg,year,matches,capacity);
}

static void br_state_group_cd(br_row_t* r, unsigned n, uint16_t reg, uint16_t year)
{
  unsigned rule = reg < 1024 ? br_state_wins_first[reg] : 0;
  if (rule < 5 || !g_base) return;
  uint32_t capacity = 0;
  const unsigned char* matches = br_matches(&capacity);
  if (matches) br_cd_runs(r, n, rule - 1, reg, year, matches, capacity);
}

static int br_order_table_rules(unsigned char* table, const uint32_t* listed, unsigned n,
                                uint16_t reg, uint16_t year)
{
  br_row_t ranked[32];
  unsigned char original[32][20];
  if (n < 2 || n > 32 || *(const uint32_t*)(table + 0x3c0) != n) return 0;
  uint32_t seen = 0;
  for (unsigned i = 0; i < n; i++) {
    const unsigned char* row = table + i * 20;
    uint32_t club;
    memcpy(&club, row, sizeof club);
    unsigned j = 0;
    while (j < n && !same_club(club, listed[j])) j++;
    if (j == n || seen & (1u << j) || !(club >> 14) || club >> 14 == 0x3ffffu) return 0;
    seen |= 1u << j;
    uint64_t bits = 0;
    memcpy(&bits, row + 9, 6);
    int wins = bits & 63, gf = (bits >> 24) & 4095, ga = (bits >> 36) & 4095;
    if (wins + ((bits >> 6) & 63) + ((bits >> 12) & 63) != row[15]) return 0;
    ranked[i] = (br_row_t){.club = club, .pos = (int)i, .pts = row[8], .w = wins, .gd = gf - ga, .gf = gf, .played = row[15]};
    memcpy(original[i], row, 20);
  }
  br_sort(ranked, n);
  br_state_tiebreaks(ranked,n,reg,year);
  int changed = 0;
  for (unsigned i = 0; i < n; i++) {
    unsigned source = (unsigned)ranked[i].pos;
    if (source == i) continue;
    unsigned char* row = table + i * 20;
    memcpy(row, original[source], 20);
    uint32_t place = i + 1;
    memcpy(row + 4, &place, sizeof place);
    changed++;
  }
  return changed;
}

static int br_order_table(unsigned char* table, const uint32_t* listed, unsigned n)
{
  return br_order_table_rules(table, listed, n, 0, 0);
}

__declspec(dllexport) int fl26_swiss_brstate_wins_first(const uint32_t* regs, int count)
{
  if (!regs || count < 1 || count > 1023) return 0;

  for (int i = 0; i < count; i++)
    if (!(regs[i] & 1023) || (regs[i] & ~0x703ffu) || (regs[i] >> 16) == 3 || (regs[i] >> 16) > 6) return 0;
  memset(br_state_wins_first, 0, sizeof br_state_wins_first);
  for (int i = 0; i < count; i++) br_state_wins_first[regs[i] & 1023] = 1 + (regs[i] >> 16);
  return count;
}

__declspec(dllexport) void fl26_swiss_brstate_sort_live(uint32_t reg, unsigned char* table,
                                                       const uint32_t* listed, int count)
{
  if (reg < 1024 && br_state_wins_first[reg] && table && listed && count >= 2 && count <= 32) {
    if (br_state_wins_first[reg] == 1) br_order_table(table, listed, (unsigned)count);
    else {
      unsigned char* rec = g_base ? get_rec((uint16_t)reg) : 0;
      if (rec) br_order_table_rules(table, listed, (unsigned)count, (uint16_t)reg, *(uint16_t*)(rec+0x2fc));
    }
  }
}

static void br_keep_closed(int slot, uint16_t reg, int year, int legs, const brgrid_t* grid)
{
  unsigned char* rec = get_rec(reg);
  if (!rec || *(const uint16_t*)(rec + 0x2fc) != year) return;
  unsigned n = rec_count(rec);
  const uint32_t* listed = rec_clubs(rec);
  if (n == 7 && (listed[6] >> 14) == 0x3ffffu) n--;
  if (n < 2 || n > 32 || (grid && grid->clubs != n)) return;
  const int games = grid ? 2 * grid->count / (int)n : ((int)n - 1) * legs;
  unsigned char* table = ((table_fn)(uintptr_t)(g_base + TABLE_RVA))(reg);
  if (!table || *(const uint32_t*)(table + 0x3c0) != n) return;
  if (!grid || (reg < 1024 && br_state_wins_first[reg])) br_order_table_rules(table, listed, n, reg, (uint16_t)year);
  br_closed_table_t entry = {reg, (uint16_t)year, (int)n, games, {0}};
  for (unsigned k = 0; k < n; k++) {
    if (table[k * 20 + 0x0f] != games) return;
    entry.order[k] = *(const uint32_t*)(table + k * 20);
    if (!(entry.order[k] >> 14) || (entry.order[k] >> 14) == 0x3ffffu) return;
  }
  uint32_t ordered[32];
  if (br_closed_copy(&entry, reg, year, listed, n, games, ordered) && memcmp(&br_closed[slot], &entry, sizeof entry)) {
    br_closed[slot] = entry;
    logf("Brazil: completed table retained reg %u season %d, %u clubs, %d games each", reg, year, n, games);
  }
}

static void br_keep_closed_tables(void)
{
  if (!g_base || !g_sd.on || !g_cq.on) return;
  void* owner = br_blk();
  int day = abs_day(), year = orc_cal_year();
  if (!owner || day < 0 || year < 2026 || year > 2999) return;
  if (owner != br_closed_owner || g_timeline != br_closed_timeline || day < br_closed_day) {
    memset(br_closed, 0, sizeof br_closed);
    br_closed_owner = owner;
    br_closed_timeline = g_timeline;
    br_closed_day = -1;
  }
  if (day == br_closed_day) return;
  br_closed_day = day;
  br_keep_closed(0, 29, year, 2, 0);
  br_keep_closed(1, 163, year, 2, 0);
  for (int k = 0; k < g_cq.ns; k++) {
    unsigned char* rec = get_rec(g_cq.src[k]);
    if (rec) br_keep_closed(2 + k, g_cq.src[k], year, rec_count(rec) == 14 ? 2 : 1, 0);
  }
  for (int k = 0; k < g_sd.ng; k++) br_keep_closed(2 + CQ_MAXS + k, g_sd.g[k], year, 2, 0);
  for (int k = 0; k < 2 && g_cql_on; k++) {
    unsigned char* rec = get_rec(g_cql[k]);
    if (!rec || *(const uint16_t*)(rec + 0x2fc) != year || rec_count(rec) != 4) continue;
    unsigned char* table = ((table_fn)(uintptr_t)(g_base + TABLE_RVA))(g_cql[k]);
    if (table) br_order_table_rules(table, rec_clubs(rec), 4, g_cql[k], (uint16_t)year);
  }
  for (int k = 0; k < brgrid_count; k++) {
    const brgrid_t* grid = &brgrid[k];
    if (grid->clubs && (2 * grid->count) % grid->clubs == 0)
      br_keep_closed(BR_CLOSED_NATIONAL + k, grid->reg, year, 0, grid);
  }
}

__declspec(dllexport) int fl26_swiss_brstate_closed_table(uint32_t reg, uint32_t year,
                            const uint32_t* listed, int n, int games, uint32_t* ordered)
{
  if (!g_base || !listed || !ordered || n < 2 || n > 32 || br_closed_owner != br_blk() ||
      br_closed_timeline != g_timeline) return 0;
  for (int k = 0; k < brgrid_count; k++)
    if (br_closed_copy(&br_closed[BR_CLOSED_NATIONAL + k], reg, year, listed, n, games, ordered)) return n;
  return 0;
}

__declspec(dllexport) int fl26_swiss_br_closed_order(uint32_t reg, uint32_t year,
                                                   const uint32_t* clubs, int n,
                                                   int games, uint32_t* order)
{
  if (!clubs || !order || !reg || reg > 1022 || year < 2026 || year > 2999 ||
      n < 2 || n > 32 || games < 1 || games > 62) return 0;
  if (!g_base) return 0;
  if (br_closed_owner == br_blk() && br_closed_timeline == g_timeline) {
    for (size_t k = 0; k < sizeof br_closed / sizeof *br_closed; k++)
      if (br_closed_copy(&br_closed[k], reg, year, clubs, n, games, order)) return n;
  }
  uint32_t cap = 0;
  unsigned char* table = br_matches(&cap);
  if (!table) return 0;
  br_row_t rows[32] = {0};
  uint8_t played[32] = {0};
  uint8_t meetings[32][32] = {{0}};
  int16_t h2h[32][32] = {{0}};
  int total = 0;
  for (int k = 0; k < n; k++) {
    if (!(clubs[k] >> 14) || (clubs[k] >> 14) == 0x3ffffu) return 0;
    for (int j = 0; j < k; j++) if (same_club(clubs[k], clubs[j])) return 0;
    rows[k].club = clubs[k];
    rows[k].pos = k;
  }
  for (uint32_t i = 0; i < cap; i++) {
    const unsigned char* match = table + (size_t)i * MATCH_STRIDE;
    if (*(const uint16_t*)match == 0xffff || *(const uint16_t*)(match + 4) != reg ||
        *(const uint16_t*)(match + 8) != year) continue;
    if (!(match[7] & 0x40)) return 0;
    int side[2] = {-1, -1};
    for (int k = 0; k < n; k++) {
      if (same_club(clubs[k], *(const uint32_t*)(match + 0x14))) side[0] = k;
      if (same_club(clubs[k], *(const uint32_t*)(match + 0x18))) side[1] = k;
    }
    if (side[0] < 0 || side[1] < 0 || side[0] == side[1]) return 0;
    if (++meetings[side[0]][side[1]] > 1) return 0;
    int goals[2] = {match[0x1c], match[0x1f]};
    for (int which = 0; which < 2; which++) {
      int index = side[which], other = side[1 - which], diff = goals[which] - goals[1 - which];
      if (++played[index] > games) return 0;
      rows[index].pts += diff > 0 ? 3 : diff == 0 ? 1 : 0;
      rows[index].w += diff > 0;
      rows[index].gd += diff;
      rows[index].gf += goals[which];
      h2h[index][other] += diff;
    }
    total++;
  }
  if (total * 2 != n * games) return 0;
  br_sort(rows, n);
  for (int first = 0; first < n;) {
    const br_row_t* a = &rows[first];
    int last = first + 1;
    while (last < n && rows[last].pts == a->pts && rows[last].w == a->w &&
           rows[last].gd == a->gd && rows[last].gf == a->gf) last++;

    if (last > first + 2 || (last == first + 2 && !h2h[a->pos][rows[first + 1].pos])) return 0;
    if (last == first + 2 && h2h[a->pos][rows[first + 1].pos] < 0) {
      br_row_t temp = rows[first];
      rows[first] = rows[first + 1];
      rows[first + 1] = temp;
    }
    first = last;
  }
  for (int k = 0; k < n; k++) order[k] = rows[k].club;
  return n;
}
static int br_round_legs(uint16_t reg, uint8_t kind, int year, unsigned ties, uint32_t present[2])
{
  unsigned char* round = ko_round(reg, kind);
  int slots = ko_slots(round);
  present[0] = present[1] = 0;
  if (!ties || ties > 16 || slots > 16) return 0;
  for (int s = 0; s < slots; s++) {
    uint32_t* slot = ko_slot(round, s);
    unsigned seed = (slot[3] >> 22) & 31;
    const uint16_t* ids = (const uint16_t*)(slot + 2);
    for (int leg = 0; leg < 2; leg++) {
      if (ids[leg] == 0xffff) continue;
      const unsigned char* m = ko_slot_match(round, s, leg);

      if (!m || *(const uint16_t*)(m + 4) != reg || m[6] != kind || *(const uint16_t*)(m + 8) != year) continue;
      if (seed >= ties || (present[leg] & (1u << seed))) return 0;
      present[leg] |= 1u << seed;
    }
  }
  return 1;
}
static int br_all_legs(const uint32_t present[2], unsigned ties, int two_legs)
{
  if (!ties || ties > 16) return 0;
  uint32_t expected = (1u << ties) - 1u;
  return present[0] == expected && present[1] == (two_legs ? expected : 0u);
}
static int br_round_complete(uint16_t reg, uint8_t kind, int year, unsigned ties, int two_legs)
{
  uint32_t present[2];
  return br_round_legs(reg, kind, year, ties, present) && br_all_legs(present, ties, two_legs);
}

static unsigned br_use_managed(uint32_t* field, unsigned count, uint32_t manager)
{
  uint32_t id = manager >> 14;
  if (!id || id == 0x3ffffu) return 0;
  unsigned changed = 0;
  for (unsigned i = 0; i < count; i++) {
    if ((field[i] >> 14) == id && field[i] != manager) {
      field[i] = manager;
      changed++;
    }
  }
  return changed;
}
static void br_managed_field(uint16_t reg, uint32_t* clubs, unsigned n)
{
  if (!g_sd.on || !g_cq.on) return;
  unsigned char* block = orc_blk();
  if (!block) return;
  uint32_t manager = *(const uint32_t*)(block + USER_CLUB_OFF);
  uint32_t count = 0;
  unsigned char* teams = team_array(&count);
  unsigned row = manager & 0x3fff;
  if (!teams || row >= count || team_at(teams, row) != manager) return;
  unsigned changed = br_use_managed(clubs, n, manager);
  unsigned char* rec = get_rec(reg);
  if (rec) {
    unsigned size = rec_count(rec);
    if (size <= 48) changed += br_use_managed(rec_clubs(rec), size, manager);
  }
  if (changed) logf("Brazil reg %u: %u managed-club registration(s) aligned for club %u",
                    (unsigned)reg, changed, manager >> 14);
}

static void br_sched_match(void* ctx, uint16_t day, uint16_t id, unsigned char* m)
{

  ((kc_sched_fn)(uintptr_t)(g_base + KC_SCHED_RVA))(ctx, day, m ? *(const uint32_t*)m : id);
  unsigned char* blk = orc_blk();
  if (!blk || !m || m[6] != 0x36 || day >= 365) return;
  unsigned char* bucket = blk + KC_CAL_BASE + (size_t)day * KC_CAL_STRIDE;
  uint16_t* count = (uint16_t*)(bucket + g_live_count);
  uint32_t full = g_live_id_width == 4 ? *(const uint32_t*)m : id, vazio = 0xffffu;
  unsigned i = 0;
  for (; i < KC_CAL_IDCAP; i++) {
    uint32_t v = g_live_id_width == 4 ? ((uint32_t*)bucket)[i] : ((uint16_t*)bucket)[i];
    if (v == full) return;
    if (v == vazio) break;
  }
  if (i == KC_CAL_IDCAP) { logf("fl26swiss: day %u full, kind 0x36 match %u not listed", (unsigned)day, (unsigned)id); return; }
  if (g_live_id_width == 4) ((uint32_t*)bucket)[i] = full; else ((uint16_t*)bucket)[i] = (uint16_t)full;
  (*count)++;
  logf("fl26swiss: kind 0x36 match %u (reg %u) listed on day %u", (unsigned)id, (unsigned)*(uint16_t*)(m + 4), (unsigned)day);
}

#define BR_SEM_DATA_RVA 0x37f47f8
static void g30_libera(unsigned char* m);
static unsigned char* g_cria_fora[256]; static unsigned g_cria_nfora;
static int br_cria(kc_create_fn mk, void* vec, uint16_t reg, uint8_t kind, unsigned leg, unsigned t)
{
  uint32_t cap = 0;
  unsigned char* mt = br_matches(&cap);
  for (int tent = 0; ; tent++) {
    const unsigned char* antes[64]; unsigned na = 0;
    unsigned char* rnd = ko_round(reg, kind);
    int k = ko_slots(rnd);
    for (int s = 0; mt && s < k && s < 16; s++)
      for (int l = 0; l < 2; l++) {
        uint32_t w = ((const uint16_t*)(ko_slot(rnd, s) + 2))[l];
        for (uint32_t i = w; w != 0xffff && i < cap; i += 0x10000u) {
          const unsigned char* m = mt + (size_t)i * MATCH_STRIDE;
          if (*(const uint16_t*)m == w && *(const uint16_t*)(m + 4) == reg) antes[na++] = m;
        }
      }
    if (!mk(0, vec, reg, kind, leg, t)) return 0;
    rnd = ko_round(reg, kind); k = ko_slots(rnd);
    uint32_t w = 0xffff;
    for (int s = 0; s < k && s < 16; s++) {
      const uint32_t* sl = ko_slot(rnd, s);
      if (((sl[3] >> 22) & 0x1f) == t) { w = ((const uint16_t*)(sl + 2))[leg == 1]; break; }
    }
    if (!mt || w == 0xffff || w + 0x10000u >= cap) return 1;
    unsigned char* par[2] = { mt + (size_t)w * MATCH_STRIDE, mt + (size_t)(w + 0x10000u) * MATCH_STRIDE };
    unsigned char* nova = 0;
    for (int h = 1; h >= 0; h--) {
      const unsigned char* m = par[h];
      if (*(const uint16_t*)m != w || *(const uint16_t*)(m + 4) != reg) return 1;
      int velha = (m[7] & 0x40) || *(const uint32_t*)(m + 8) != *(const uint32_t*)(g_base + BR_SEM_DATA_RVA) || m[6] != kind;
      for (unsigned i = 0; i < na && !velha; i++) velha = antes[i] == m;
      if (!velha && !nova) nova = par[h];
    }
    if (!nova || tent == 63 || g_cria_nfora == sizeof g_cria_fora / sizeof *g_cria_fora) {
      logf("fl26swiss: C-06 -- reg %u kind %u tie %u leg %u: rows %u and %u are twins in one regulation and no other "
           "row was to be had (try %d); left as made", (unsigned)reg, (unsigned)kind, t, leg, (unsigned)w,
           (unsigned)w + 0x10000u, tent);
      return 1;
    }
    *(uint16_t*)(nova + 4) = 0xffff;
    g_cria_fora[g_cria_nfora++] = nova;
  }
}
static void br_cria_solta(uint16_t reg, uint8_t kind)
{
  if (!g_cria_nfora) return;
  for (unsigned i = 0; i < g_cria_nfora; i++) g30_libera(g_cria_fora[i]);
  logf("fl26swiss: C-06 -- reg %u kind %u: %u new row(s) whose twin lives in the regulation not used (set free again)",
       (unsigned)reg, (unsigned)kind, g_cria_nfora);
  g_cria_nfora = 0;
}

static int br_make_kind_dates(uint16_t reg, uint8_t kind, uint32_t* cl, unsigned n, uint16_t d1, uint16_t d2,
                              const uint16_t dates[][2], const char* what)
{
  kc_create_fn mk = (kc_create_fn)(uintptr_t)(g_base + CREATE_RVA);
  struct { uint32_t* b; uint32_t* e; uint32_t* c; } vec = { cl, cl + n, cl + n };
  int made = 0;
  uint32_t present[2];
  if (!br_round_legs(reg, kind, orc_cal_year(), n / 2, present)) return 0;

  for (unsigned i = 0; i < n; i++)
    if ((cl[i] >> 14) && (cl[i] >> 14) != 0x3ffffu) cl[i] = canon_club(cl[i]);
  br_managed_field(reg, cl, n);
  for (unsigned t = 0; t < n / 2 && t < 16; t++) {
    if (!(present[0] & (1u << t))) made += br_cria(mk, &vec, reg, kind, d2 ? 0 : 2, t);
    if (d2 && !(present[1] & (1u << t))) made += br_cria(mk, &vec, reg, kind, 1, t);
  }
  br_cria_solta(reg, kind);
  unsigned char* rnd = ko_round(reg, kind);
  int k = ko_slots(rnd);
  static unsigned char ctx[256];
  for (int s = 0; s < k && s < 16; s++) {
    uint32_t* sl = ko_slot(rnd, s);
    unsigned t = (sl[3] >> 22) & 0x1f;
    if (2 * t + 1 >= n) continue;
    uint32_t h = cl[2 * t], a = cl[2 * t + 1];
    uint16_t* ids = (uint16_t*)(sl + 2);
    sl[0] = h; sl[1] = a;
    unsigned char* m1 = ko_slot_match(rnd, s, 0);
    unsigned char* m2 = ids[1] == 0xffff ? 0 : ko_slot_match(rnd, s, 1);
    if (present[0] & (1u << t)) m1 = 0;
    if (present[1] & (1u << t)) m2 = 0;
    if (m1) { *(uint32_t*)(m1 + 0x14) = h; *(uint32_t*)(m1 + 0x18) = a; }
    if (m2) { *(uint32_t*)(m2 + 0x14) = a; *(uint32_t*)(m2 + 0x18) = h; }
    if (m1) br_sched_match(ctx, dates ? dates[t][0] : d1, ids[0], m1);
    if (m2) br_sched_match(ctx, dates ? dates[t][1] : d2, ids[1], m2);
    if (s < 2 || n <= 8)
      logf("fl26swiss:   %s reg %u kind %#x tie %2u: %08x v %08x, matches %u/%u", what, (unsigned)reg, kind, t, h, a,
           (unsigned)ids[0], (unsigned)ids[1]);
  }
  return made;
}
static int br_make_kind(uint16_t reg, uint8_t kind, uint32_t* cl, unsigned n, uint16_t d1, uint16_t d2, const char* what)
{
  return br_make_kind_dates(reg, kind, cl, n, d1, d2, 0, what);
}

static void br_new_edition(uint16_t reg, const uint8_t* kinds, int nk, int year, const char* what)
{
  int emptied = 0;
  for (int i = 0; i < nk; i++) {
    if (!kinds[i]) continue;
    unsigned char* rnd = ko_round(reg, kinds[i]);
    int k = ko_slots(rnd);
    const unsigned char* m0 = k > 0 ? ko_slot_match(rnd, 0, 0) : 0;

    if (k < 1 || (orc_fresh(reg, rnd, year) && m0 && m0[6] == kinds[i])) continue;
    for (int s = 0; s < k && s < 16; s++) memset(ko_slot(rnd, s), 0xff, 32);
    *(uint32_t*)(rnd + 0x204) &= ~0x3ffffffu;
    emptied++;
  }
  if (emptied) logf("fl26swiss: %s -- a new edition: %d round record(s) of reg %u emptied", what, emptied, (unsigned)reg);
}

static void br_list(uint16_t reg, const uint32_t* cl, unsigned n) { orc_list(reg, cl, n); }
static int br_reg_matches(uint16_t reg, int year, int* played);
#ifndef BR_KIND_KO
#define BR_KIND_KO 46u
#endif

static int br_totais_clube_zera(uint16_t reg, int year, const char* what);
static void br_rodadas_nova_edicao(uint16_t reg, int year, const char* what)
{
  int emptied = 0;
  for (uint32_t k = 0; k < BR_KIND_KO; k++) {
    unsigned char* rnd = ko_round(reg, k);
    int n = ko_slots(rnd);
    if (n < 1 || *(const uint16_t*)rnd != reg) continue;
    const unsigned char* m0 = ko_slot_match(rnd, 0, 0);
    if (orc_fresh(reg, rnd, year) && m0 && m0[6] == k) continue;
    for (int s = 0; s < n && s < 16; s++) memset(ko_slot(rnd, s), 0xff, 32);
    *(uint32_t*)(rnd + 0x204) &= ~0x3ffffffu;
    emptied++;
  }
  if (emptied) logf("fl26swiss: %s -- reg %u, %d: %d group round(s) of an earlier edition emptied",
                    what, (unsigned)reg, year, emptied);

  br_totais_clube_zera(reg, year, what);
}

#define BR_CLUBREC_RVA 0x14bca80
static int br_totais_clube_zera(uint16_t reg, int year, const char* what)
{
  int played = 0;
  unsigned char* r = get_rec(reg);
  unsigned char* blk = (unsigned char*)br_blk();
  if (!r || !blk || (br_reg_matches(reg, year, &played), played)) return 0;
  const uint32_t* cl = rec_clubs(r);
  unsigned n = rec_count(r), z = 0;
  for (unsigned i = 0; i < n && i < 64; i++) {
    if (!(cl[i] >> 14) || (cl[i] >> 14) == 0x3ffffu) continue;
    unsigned char* t = ((unsigned char* (*)(unsigned char*, uint64_t))(uintptr_t)(g_base + BR_CLUBREC_RVA))(blk, cl[i]);
    for (int k = 0; t && k < 15; k++) {
      unsigned char* e = t + 0x2ec + 0x14 * k;
      if (*(const uint16_t*)e != reg) continue;
      memset(e, 0, 0x14);
      *(uint16_t*)e = 0xffff;
      z++;
    }
  }
  if (z) logf("fl26swiss: %s -- reg %u, %d: %u club total(s) of an earlier edition freed (HOM-01-69e)",
              what, (unsigned)reg, year, z);
  return (int)z;
}
static int br_temporada_anterior_sai(uint16_t reg, int year, const char* what)
{
  unsigned char* r = get_rec(reg);
  uint16_t y = r ? *(const uint16_t*)(r + 0x2fc) : 0xffff;
  if (y == 0xffff || (int)y >= year) return 0;
  *(uint16_t*)(r + 0x2fc) = 0xffff;
  logf("fl26swiss: %s -- reg %u still in season %u at its %d edition: +0x2fc back to 0xffff, so it enters %d",
       what, (unsigned)reg, (unsigned)y, year, year);
  br_totais_clube_zera(reg, year, what);
  return 1;
}
static int br_league_over(uint16_t reg)
{
  int played;
  int total = br_reg_matches(reg, orc_cal_year(), &played);
  return total > 0 && total == played;
}

__declspec(dllexport) int fl26_swiss_sdko(const uint32_t* v, int n)
{
  g_sd.on = 0;
  if (!v || n < 2) return 0;
  int p = 0;
  g_sd.reg = (uint16_t)v[p++]; g_sd.ng = (int)v[p++];
  if (g_sd.ng < 2 || g_sd.ng > BR_MAXG || g_sd.ng % 2 || n != 2 + g_sd.ng + BR_ROUNDS + 2 * BR_ROUNDS) {
    logf("fl26swiss: sdko -- bad line (%d values, %d groups)", n, g_sd.ng); return 0;
  }
  for (int g = 0; g < g_sd.ng; g++) g_sd.g[g] = (uint16_t)v[p++];
  for (int r = 0; r < BR_ROUNDS; r++) g_sd.fill[r] = (uint16_t)v[p++];
  for (int r = 0; r < BR_ROUNDS; r++) { g_sd.day[r][0] = (uint16_t)v[p++]; g_sd.day[r][1] = (uint16_t)v[p++]; }
  for (int r = 0; r < BR_ROUNDS; r++) g_sd.made[r] = -1000;
  g_sd.champ_year = -1000;
  g_sd.on = 1;
  logf("fl26swiss: sdko -- the Serie D's knockout on reg %u: %d groups (%u..%u), 7 two-legged rounds with the repescagem, "
       "days %u..%u", (unsigned)g_sd.reg, g_sd.ng, (unsigned)g_sd.g[0], (unsigned)g_sd.g[g_sd.ng - 1],
       (unsigned)g_sd.day[0][0], (unsigned)g_sd.day[BR_ROUNDS - 1][1]);
  return 1;
}
static int sd_round_fresh(int r, int year)
{
  static const unsigned ties[BR_ROUNDS] = {32, 16, 8, 4, 2, 2, 1};
  unsigned remaining = ties[r];
  for (int c = 0; c < 2 && BR_KIND[r][c]; c++) {
    unsigned chunk = remaining > 16 ? 16 : remaining;
    if (!br_round_complete(g_sd.reg, BR_KIND[r][c], year, chunk, 1)) return 0;
    remaining -= chunk;
  }
  return remaining == 0;
}

static int sd_playoff_home_advances(int gh1, int ga1, int gh2, int ga2)
{
  int home_wins = (gh1 > ga1) + (ga2 > gh2);
  int away_wins = (ga1 > gh1) + (gh2 > ga2);
  if (home_wins != away_wins) return home_wins > away_wins;
  return gh1 + ga2 > ga1 + gh2;
}

static uint32_t sd_tie_winner(const uint32_t* sl, int by_campaign)
{
  const uint16_t* ids = (const uint16_t*)(sl + 2);
  unsigned char* m1 = ko_sl_match(sl, 0);
  unsigned char* m2 = ids[1] == 0xffff ? 0 : ko_sl_match(sl, 1);
  if (!m1 || !(m1[7] & 0x40) || (ids[1] != 0xffff && (!m2 || !(m2[7] & 0x40)))) return 0;
  if (!by_campaign) return orc_tie_winner(sl);
  uint32_t h = *(uint32_t*)(m1 + 0x14), a = *(uint32_t*)(m1 + 0x18);
  if (!m2) return 0;

  uint32_t w;
  if ((m1[0x1c] > m1[0x1f]) + (m2[0x1f] > m2[0x1c]) == (m1[0x1f] > m1[0x1c]) + (m2[0x1c] > m2[0x1f]) &&
      m1[0x1c] + m2[0x1f] == m1[0x1f] + m2[0x1c] && (m2[0x1d] | m2[0x20] | m2[0x1e] | m2[0x21]) &&
      ko_winner(sl, &w) && (w >> 14)) return canon_club(w);
  return canon_club(sd_playoff_home_advances(m1[0x1c], m1[0x1f], m2[0x1c], m2[0x1f]) ? h : a);
}

static uint16_t g_b_access_cups[2];
static uint16_t g_b_access_calendar[2] = {326, 330};

__declspec(dllexport) int fl26_swiss_b_access_calendar(const uint32_t* v, int n)
{
  if (!v || n != 2 || v[0] < 300 || v[1] <= v[0] || v[1] > 350) return 0;
  for (int i = 0; i < n; i++) g_b_access_calendar[i] = (uint16_t)v[i];
  return n;
}

__declspec(dllexport) int fl26_swiss_b_access_cups(const uint32_t* v, int n)
{
  if (!v || n != 2 || !v[0] || v[0] > 1022 || !v[1] || v[1] > 1022 || v[0] == v[1])
    return 0;
  g_b_access_cups[0] = (uint16_t)v[0];
  g_b_access_cups[1] = (uint16_t)v[1];
  return 2;
}

static int b_access_winner_year(uint16_t reg, int year, uint32_t* winner)
{
  if (!reg || (reg != g_b_access_cups[0] && reg != g_b_access_cups[1])) return 0;
  *winner = 0;
  if (year < 1900) return 1;
  static const uint8_t final_round[] = {0x36, 0x35};
  for (unsigned i = 0; i < sizeof(final_round); i++) {
    unsigned char* round = ko_round(reg, final_round[i]);
    if (ko_slots(round) != 1 || !br_round_complete(reg, final_round[i], year, 1, 1)) continue;
    *winner = sd_tie_winner(ko_slot(round, 0), 1);
    return 1;
  }
  return 1;
}

static int b_access_winner(uint16_t reg, uint32_t* winner)
{
  int year = g_base ? orc_cal_year() : -1;
  int configured = b_access_winner_year(reg, year, winner);
  if (configured && !*winner && g_base && today() < 60)
    b_access_winner_year(reg, year - 1, winner);
  return configured;
}

__declspec(dllexport) int fl26_swiss_br_b_winners(uint32_t year, uint32_t* out, int cap)
{
  if (!g_base || !out || cap < 2 || year < 1900 || year > 2999) return 0;
  uint32_t result[2];
  for (unsigned i = 0; i < 2; i++)
    if (!b_access_winner_year(g_b_access_cups[i], (int)year, &result[i]) || !(result[i] >> 14)) return 0;
  if (same_club(result[0], result[1])) return 0;
  memcpy(out, result, sizeof result);
  return 2;
}

static int sd_need(int r) { static const int N[BR_ROUNDS] = { 32, 16, 8, 4, 2, 2, 1 }; return N[r]; }
static int sd_round(int r, int year, uint32_t (*t)[3])
{
  int n = 0;
  unsigned slots = 0;
  for (int c = 0; c < 2 && BR_KIND[r][c]; c++) {
    unsigned char* rnd = ko_round(g_sd.reg, BR_KIND[r][c]);
    if (!orc_fresh(g_sd.reg, rnd, year)) continue;
    int k = ko_slots(rnd);
    for (int s = 0; s < k && s < 16; s++) {
      uint32_t* sl = ko_slot(rnd, s);
      int i = 16 * c + (int)((sl[3] >> 22) & 0x1f);
      if (i >= sd_need(r) || (slots & (1u << i))) return -1;
      slots |= 1u << i;
      t[i][0] = canon_club(sl[0]); t[i][1] = canon_club(sl[1]);
      uint32_t w = sd_tie_winner(sl, r == 4);
      if (!(w >> 14)) return -1;
      t[i][2] = canon_club(w);
      n++;
    }
  }
  return n;
}

__declspec(dllexport) int fl26_swiss_sdko_last32(uint32_t year, uint32_t* out, int cap)
{
  if (!g_base || !g_sd.on || !out || cap < 32 || year < 1900 || year > 2999) return 0;
  uint32_t ties[32][3];
  if (sd_round(0, (int)year, ties) != 32) return 0;
  for (int i = 0; i < 32; i++) out[i] = ties[i][2] >> 14;
  return 32;
}

static unsigned sd_cross(unsigned first)
{
  static const unsigned second[4] = { 5, 4, 7, 6 };
  return second[first];
}

static void sd_by_campaign(uint32_t* cl, int n, int year)
{
  br_row_t rows[16];
  uint16_t regs[BR_MAXG + 1]; int nr = 0;
  for (int g = 0; g < g_sd.ng; g++) regs[nr++] = g_sd.g[g];
  regs[nr++] = g_sd.reg;
  for (int i = 0; i < n && i < 16; i++) { rows[i].club = cl[i]; rows[i].pos = i; }
  br_count(rows, n, regs, nr, year, 0, 0, 0, 0);
  br_sort(rows, n);
  for (int i = 0; i < n; i++) cl[i] = rows[i].club;
}

static void sd_pair(uint32_t* out, uint32_t a, uint32_t b, int year)
{
  uint32_t x[2] = { a, b };
  sd_by_campaign(x, 2, year);
  out[0] = x[1]; out[1] = x[0];
}
static uint32_t sd_place(int g, int pos)
{
  const char* how = "";
  uint32_t c = cwc_club(g_sd.g[g], pos + 1, &how);
  return c ? canon_club(c) : 0;
}
static int brreg_schedule(uint16_t reg, uint8_t kind, uint32_t* field, unsigned ties,
                          int year, int today_idx, int first, int second, int latest, const char* label);

static int sd_round_last_day(int round)
{
  const int second = g_sd.day[round][1];

  if (round <= 3 || round == 5) {
    const int next = round == 3 && g_sd.fill[5] < g_sd.fill[4]
                     ? g_sd.fill[5] : g_sd.fill[round + 1];
    if (next > second) return next - 1;
  }
  return second + 2;
}

static void sd_make(int r, uint32_t* cl, unsigned n, int year)
{
  if (r == 0) {
    static const uint8_t ALL[] = { 0x20, 0x21, 0x30, 0x2e, 0x33, 0x31, 0x34, 0x35 };
    br_new_edition(g_sd.reg, ALL, sizeof ALL, year, "sdko");
    if (!br_reg_matches(g_sd.reg, year, 0)) orc_register(g_sd.reg, year, "sdko");
  }
  int made = 0, kinds = 0;
  for (unsigned off = 0; off < n; off += 32) {
    if (kinds >= 2 || !BR_KIND[r][kinds]) break;
    unsigned remaining = n - off < 32 ? n - off : 32;
    int first = g_sd.day[r][0], second = g_sd.day[r][1];
    made += brreg_schedule(g_sd.reg, BR_KIND[r][kinds++], cl + off, remaining / 2,
                           year, today(), first, second, sd_round_last_day(r), "sdko");
  }
  if (!sd_round_fresh(r, year)) {
    logf("fl26swiss: sdko -- day %d: %s has missing legs, registration pending", today(), BR_NAME[r]);
    return;
  }
  g_sd.made[r] = year;
  br_list(g_sd.reg, cl, n);
  logf("fl26swiss: sdko -- day %d: %s made, %u ties, %d match(es)", today(), BR_NAME[r], n / 2, made);
  sched_rebuild("sdko round made");
}
static void sdko_tick(void)
{
  if (!g_sd.on || !g_base) return;
  int d = today(), year = orc_cal_year();
  if (d < 1 || year < 0) return;
  static int tried = -100000, tl = -1;

  if (tl != (abs_day(), g_timeline)) { tl = g_timeline; for (int r = 0; r < BR_ROUNDS; r++) g_sd.made[r] = -1000; g_sd.champ_year = -1000; }
  if (tried == abs_day()) return;
  tried = abs_day();
  for (int r = 0; r < BR_ROUNDS; r++) {
    if (g_sd.made[r] == year || d < g_sd.fill[r] || d >= g_sd.day[r][0]) continue;
    if (sd_round_fresh(r, year)) { g_sd.made[r] = year; continue; }
    uint32_t cl[64]; unsigned n = 0;
    uint32_t t[32][3];
    if (r == 0) {
      int over = 1;
      for (int g = 0; g < g_sd.ng; g++) over &= br_league_over(g_sd.g[g]);
      if (!over) continue;
      int missing = 0;
      for (int g0 = 0; g0 + 1 < g_sd.ng && !missing; g0 += 2) {
        int a = g0, b = g0 + 1;
        const int pick[4][4] = { { b, 3, a, 0 }, { a, 2, b, 1 }, { a, 3, b, 0 }, { b, 2, a, 1 } };
        for (int q = 0; q < 4 && !missing; q++)
          for (int s = 0; s < 2 && !missing; s++) {
            uint32_t c = sd_place(pick[q][2 * s], pick[q][2 * s + 1]);
            if (!c) missing = 1; else cl[n++] = c;
          }
      }
      if (missing) { logf("fl26swiss: sdko -- a group's table has no club at a place; second phase pending"); continue; }
    } else if (r == 1 || r == 2) {
      int nt = sd_round(r - 1, year, t);
      if (nt != sd_need(r - 1)) continue;
      for (int i = 0; i < nt; i += 8)
        for (unsigned q = 0; q < 4; q++) {
          sd_pair(cl + n, t[i + q][2], t[i + sd_cross(q)][2], year);
          n += 2;
        }
    } else if (r == 3) {
      int nt = sd_round(2, year, t);
      if (nt != 8) continue;
      uint32_t w[8]; for (int i = 0; i < 8; i++) w[i] = t[i][2];
      sd_by_campaign(w, 8, year);
      static const int P[4][2] = { { 0, 7 }, { 3, 4 }, { 1, 6 }, { 2, 5 } };
      for (int q = 0; q < 4; q++) { cl[n++] = w[P[q][1]]; cl[n++] = w[P[q][0]]; }
    } else if (r == 4 || r == 5) {
      int nt = sd_round(3, year, t);
      if (nt != 4) continue;
      if (r == 4) {
        uint32_t l[4];
        for (int i = 0; i < 4; i++) l[i] = same_club(t[i][2], t[i][0]) ? t[i][1] : t[i][0];
        sd_by_campaign(l, 4, year);
        cl[n++] = l[3]; cl[n++] = l[0]; cl[n++] = l[2]; cl[n++] = l[1];
      } else {
        sd_pair(cl + n, t[0][2], t[1][2], year); n += 2;
        sd_pair(cl + n, t[2][2], t[3][2], year); n += 2;
      }
    } else {
      int nt = sd_round(5, year, t);
      if (nt != 2) continue;
      sd_pair(cl, t[0][2], t[1][2], year); n = 2;
    }
    if (n != 2u * (unsigned)sd_need(r)) { logf("fl26swiss: sdko -- %s has %u clubs; not made", BR_NAME[r], n); continue; }
    sd_make(r, cl, n, year);
  }
  if (g_sd.champ_year != year) {
    uint32_t t[32][3];
    if (sd_round(6, year, t) == 1) { g_sd.champ_year = year; logf("fl26swiss: sdko -- day %d: the Serie D's champion is %08x", d, t[0][2]); }
  }
}

static int sd_promoted(int year, uint32_t* out)
{
  uint32_t t[32][3];
  int n = 0;
  unsigned char* rnd = ko_round(g_sd.reg, 0x34);
  if (!orc_fresh(g_sd.reg, rnd, year) || ko_slots(rnd) != 2) return 0;
  for (int s = 0; s < 2; s++) { uint32_t* sl = ko_slot(rnd, s); out[n++] = canon_club(sl[0]); out[n++] = canon_club(sl[1]); }
  if (sd_round(4, year, t) != 2) return 0;
  out[n++] = t[0][2]; out[n++] = t[1][2];
  return n;
}
static int sd_dates(uint64_t reg, void* vec, uint64_t* rv)
{
  if (!g_sd.on || (uint16_t)reg != g_sd.reg) return 0;
  *rv = ((date_fn)(uintptr_t)g_tramp_date)((reg & ~(uint64_t)0xffff) | 17, vec);
  vec_t* v = (vec_t*)vec;
  size_t have = (v->b && v->e >= v->b) ? (size_t)(v->e - v->b) / sizeof(date_t) : 0;
  date_t* dd = (date_t*)v->b;
  size_t k = 0;
  for (int r = 0; r < BR_ROUNDS; r++)
    for (int c = 0; c < 2 && BR_KIND[r][c]; c++)
      for (int leg = 0; leg < 2 && k < have; leg++, k++) { dd[k].day = g_sd.day[r][leg]; dd[k].round = BR_KIND[r][c]; dd[k].kind = (uint32_t)leg; }
  v->e = v->b + k * sizeof(date_t);
  static int said;
  if (said++ < 2) logf("fl26swiss: sdko -- reg %u dated: %u record(s) (of %u borrowed)", (unsigned)g_sd.reg, (unsigned)k, (unsigned)have);
  return 1;
}

__declspec(dllexport) int fl26_swiss_cquad(const uint32_t* v, int n)
{
  g_cq.on = 0;
  if (!v || n < 2) return 0;
  int p = 0;
  g_cq.reg = (uint16_t)v[p++]; g_cq.freg = (uint16_t)v[p++]; g_cq.ns = (int)v[p++];
  if (g_cq.ns < 1 || g_cq.ns > CQ_MAXS || n != 3 + g_cq.ns + 1 + 6 + 2) { logf("fl26swiss: cquad -- bad line (%d values)", n); return 0; }
  for (int s = 0; s < g_cq.ns; s++) g_cq.src[s] = (uint16_t)v[p++];
  g_cq.fill = (uint16_t)v[p++];
  for (int i = 0; i < 6; i++) g_cq.day[i] = (uint16_t)v[p++];
  g_cq.fday[0] = (uint16_t)v[p++]; g_cq.fday[1] = (uint16_t)v[p++];
  g_cq.made = g_cq.fmade = -1000;
  g_cq.on = 1;
  logf("fl26swiss: cquad -- the Serie C's quadrangulares on reg %u from %d table(s) (%u...), filled from day %u, "
       "rounds %u..%u, final %u/%u", (unsigned)g_cq.reg, g_cq.ns, (unsigned)g_cq.src[0], (unsigned)g_cq.fill,
       (unsigned)g_cq.day[0], (unsigned)g_cq.day[5], (unsigned)g_cq.fday[0], (unsigned)g_cq.fday[1]);
  return 1;
}
__declspec(dllexport) int fl26_swiss_cqleague(const uint32_t* v, int n)
{
  g_cql_on = 0;
  if (!v || n != 2) { logf("fl26swiss: cqleague -- bad line (%d values)", n); return 0; }
  g_cql[0] = (uint16_t)v[0]; g_cql[1] = (uint16_t)v[1]; g_cql_on = 1;
  logf("fl26swiss: cqleague -- the quadrangulares are leagues %u and %u (filled and registered when the first phase ends)",
       (unsigned)g_cql[0], (unsigned)g_cql[1]);
  return 1;
}

static int br_reg_matches(uint16_t reg, int year, int* played)
{
  int tot = 0, pl = 0;
  uint32_t cap = 0; unsigned char* mt = br_matches(&cap);
  if (!mt) { if (played) *played = 0; return 0; }
  for (uint32_t i = 0; i < cap; i++) {
    const unsigned char* m = mt + (size_t)i * MATCH_STRIDE;
    if (*(const uint16_t*)m == 0xffff || *(const uint16_t*)(m + 4) != reg || *(const uint16_t*)(m + 8) != year) continue;
    tot++; pl += (m[7] & 0x40) != 0;
  }
  if (played) *played = pl;
  return tot;
}

static void b_access_tick(void)
{
  const uint16_t league = 163;
  const int day = today(), year = orc_cal_year();
  if (!g_b_access_cups[0] || !g_b_access_cups[1] || year < 2026 || day < 320 || day > 350) return;
  static int checked = -100000;
  const int today_absolute = abs_day();
  if (checked == today_absolute) return;
  checked = today_absolute;
  int played;
  if (br_reg_matches(league, year, &played) != 380 || played != 380) return;
  static const uint8_t kind = 0x35;
  static const unsigned seeds[2][2] = {{6, 3}, {5, 4}};
  unsigned char* record = get_rec(league);
  uint32_t order[20];
  if (!record || rec_count(record) != 20 ||
      fl26_swiss_br_closed_order(league, year, rec_clubs(record), 20, 38, order) != 20) return;
  const uint16_t first = day < g_b_access_calendar[0] ? g_b_access_calendar[0] : (uint16_t)(day + 1);
  const uint16_t second = (uint16_t)(first + g_b_access_calendar[1] - g_b_access_calendar[0]);
  for (int tie = 0; tie < 2; tie++) {
    uint16_t cup = g_b_access_cups[tie];
    if (!get_rec(cup) || br_round_complete(cup, kind, year, 1, 1)) continue;
    int existing = br_reg_matches(cup, year, 0);
    uint32_t present[2];
    if (!br_round_legs(cup, kind, year, 1, present) ||
        existing != (int)(present[0] + present[1])) continue;
    uint32_t teams[2] = {canon_club(order[seeds[tie][0]-1]),
                         canon_club(order[seeds[tie][1]-1])};
    if (!(teams[0] >> 14) || !(teams[1] >> 14) || same_club(teams[0], teams[1])) continue;
    br_new_edition(cup, &kind, 1, year, "Série B playoff");
    if (!existing) orc_register(cup, year, "Série B playoff");
    int made = br_make_kind(cup, kind, teams, 2, first, second, "Série B playoff");
    if (!made || !br_round_complete(cup, kind, year, 1, 1)) continue;
    br_list(cup, teams, 2);
    logf("Brazil B: playoff %u, %d matches created on days %u and %u", cup, made, first, second);
    sched_rebuild("Série B playoff");
  }
}

static void br_set_list(uint16_t reg, const uint32_t* cl, unsigned n)
{
  uint32_t lst[8]; unsigned k = n > 8 ? 8 : n;
  memcpy(lst, cl, sizeof(uint32_t) * k);
  u32vec va = { lst, lst + k, lst + k };
  ((setclr_fn)(uintptr_t)g_tramp_setcl)(reg, &va, 1);
  run_flush();
}

static int br_late_open(uint16_t reg)
{
  HMODULE j = GetModuleHandleA("fl26join.dll");
  typedef int (*open_fn)(uint32_t);
  open_fn f = j ? (open_fn)(void*)GetProcAddress(j, "fl26_join_late_open") : 0;
  return f ? f(reg) : 0;
}

static int cq_sources(uint16_t* out)
{
  int k = 0;
  for (int s = 0; s < g_cq.ns; s++) { unsigned char* rec = get_rec(g_cq.src[s]); if (rec && rec_count(rec) >= 8) out[k++] = g_cq.src[s]; }
  return k;
}

static int cq_members(int year, uint32_t q[2][4])
{
  if (g_cql_on) {
    for (int g = 0; g < 2; g++) {
      unsigned char* rec = get_rec(g_cql[g]);
      if (!rec || rec_count(rec) != 4 || br_reg_matches(g_cql[g], year, 0) < 1) return 0;
      for (int i = 0; i < 4; i++) q[g][i] = canon_club(rec_clubs(rec)[i]);
    }
    return 1;
  }
  unsigned char* rnd = ko_round(g_cq.reg, CQ_KIND[0]);
  if (!orc_fresh(g_cq.reg, rnd, year) || ko_slots(rnd) != 4) return 0;
  for (int s = 0; s < 4; s++) {
    uint32_t* sl = ko_slot(rnd, s);
    unsigned t = (sl[3] >> 22) & 0x1f;
    if (t > 3) return 0;

    q[t / 2][2 * (t % 2)] = canon_club(sl[0]); q[t / 2][2 * (t % 2) + 1] = canon_club(sl[1]);
  }
  return 1;
}

static int cq_table(int year, int g, const uint32_t* mem, br_row_t* rows)
{
  for (int i = 0; i < 4; i++) { rows[i].club = mem[i]; rows[i].pos = i; }
  uint16_t regs[1] = { g_cql_on ? g_cql[g] : g_cq.reg };
  if (g_cql_on) br_count(rows, 4, regs, 1, year, 0xffff, 0, 0, 1);
  else br_count(rows, 4, regs, 1, year, g_cq.reg, CQ_KIND, 3, 1);
  br_sort(rows, 4);
  if (g_cql_on) br_state_group_cd(rows, 4, regs[0], (uint16_t)year);
  return 1;
}
static int cq_over(int year)
{
  if (g_cql_on) {
    for (int g = 0; g < 2; g++) { int pl, t = br_reg_matches(g_cql[g], year, &pl); if (t < 12 || pl < t) return 0; }
    return 1;
  }
  for (int k = 0; k < 3; k++) {
    unsigned char* rnd = ko_round(g_cq.reg, CQ_KIND[k]);
    if (!orc_fresh(g_cq.reg, rnd, year)) return 0;
    for (int s = 0; s < ko_slots(rnd) && s < 16; s++) {
      const uint16_t* ids = (const uint16_t*)(ko_slot(rnd, s) + 2);
      for (int j = 0; j < 2; j++) { unsigned char* m = ids[j] == 0xffff ? 0 : ko_slot_match(rnd, s, j); if (!m || !(m[7] & 0x40)) return 0; }
    }
  }
  return 1;
}
static void cquad_tick(void)
{
  if (!g_cq.on || !g_base) return;
  int d = today(), year = orc_cal_year();
  if (d < 1 || year < 0) return;
  static int tried = -100000, tl = -1;

  if (tl != (abs_day(), g_timeline)) { tl = g_timeline; g_cq.made = g_cq.fmade = -1000; }
  if (tried == abs_day()) return;
  tried = abs_day();
  if (g_cq.made != year && d >= g_cq.fill && d < g_cq.day[0]) {
    uint32_t q[2][4];
    if (cq_members(year, q)) g_cq.made = year;
    else {
      uint16_t src[CQ_MAXS]; int ns = cq_sources(src), over = ns > 0;
      for (int s = 0; s < ns; s++) over &= br_league_over(src[s]);
      if (over) {
        const char* how = ""; int ok = 1;
        if (ns == 1) {
          static const int P[2][4] = { { 1, 4, 5, 8 }, { 2, 3, 6, 7 } };
          for (int g = 0; g < 2; g++) for (int i = 0; i < 4; i++) { uint32_t c = cwc_club(src[0], P[g][i], &how); ok &= c != 0; q[g][i] = c ? canon_club(c) : 0; }
        } else {
          static const int P[2][4][2] = { { { 0, 1 }, { 1, 2 }, { 0, 3 }, { 1, 4 } }, { { 1, 1 }, { 0, 2 }, { 1, 3 }, { 0, 4 } } };
          for (int g = 0; g < 2; g++) for (int i = 0; i < 4; i++) { uint32_t c = cwc_club(src[P[g][i][0]], P[g][i][1], &how); ok &= c != 0; q[g][i] = c ? canon_club(c) : 0; }
        }
        if (!ok) { logf("fl26swiss: cquad -- a place of the first phase has no club; not made"); g_cq.made = year; }
        else if (g_cql_on) {
          int op = 0;
          for (int g = 0; g < 2; g++) { br_set_list(g_cql[g], q[g], 4); op += br_late_open(g_cql[g]); }
          if (op < 2) logf("fl26swiss: cqleague -- fl26join did not open %d of the two leagues (no rlate line?)", 2 - op);
          uint16_t ids[2] = { g_cql[0], g_cql[1] };
          struct { uint16_t* b; uint16_t* e; uint16_t* c; } rv = { ids, ids + 2, ids + 2 };
          ((regall_fn)(uintptr_t)(g_base + REGALL_RVA))(0, &rv);
          run_flush();
          int ma = br_reg_matches(g_cql[0], year, 0), mb = br_reg_matches(g_cql[1], year, 0);
          g_cq.made = year;
          logf("fl26swiss: cqleague -- day %d: quadrangulares filled from %d table(s) and registered: A (%u) %08x %08x %08x %08x, "
               "B (%u) %08x %08x %08x %08x; match records %d + %d", d, ns, (unsigned)g_cql[0], q[0][0], q[0][1], q[0][2], q[0][3],
               (unsigned)g_cql[1], q[1][0], q[1][1], q[1][2], q[1][3], ma, mb);
          sched_rebuild("cqleague registered");
        }
        else {
          static const uint8_t ALL[] = { 0x21, 0x22, 0x23 };
          br_new_edition(g_cq.reg, ALL, sizeof ALL, year, "cquad");
          orc_register(g_cq.reg, year, "cquad");
          static const int PR[3][2][2] = { { { 0, 1 }, { 2, 3 } }, { { 0, 2 }, { 1, 3 } }, { { 0, 3 }, { 1, 2 } } };
          int made = 0;
          for (int k = 0; k < 3; k++) {
            uint32_t cl[8]; unsigned n = 0;
            for (int g = 0; g < 2; g++) for (int pr = 0; pr < 2; pr++) { cl[n++] = q[g][PR[k][pr][0]]; cl[n++] = q[g][PR[k][pr][1]]; }
            made += br_make_kind(g_cq.reg, CQ_KIND[k], cl, n, g_cq.day[k], g_cq.day[k + 3], "cquad");
          }
          uint32_t all[8]; for (int i = 0; i < 8; i++) all[i] = q[i / 4][i % 4];
          br_list(g_cq.reg, all, 8);
          g_cq.made = year;
          logf("fl26swiss: cquad -- day %d: quadrangulares made from %d table(s): A %08x %08x %08x %08x, B %08x %08x %08x %08x; %d match(es)",
               d, ns, q[0][0], q[0][1], q[0][2], q[0][3], q[1][0], q[1][1], q[1][2], q[1][3], made);
          sched_rebuild("cquad made");
        }
      }
    }
  }
  if (g_cq.fmade != year && d >= g_cq.day[5] && d < g_cq.fday[0]) {
    unsigned char* rnd = ko_round(g_cq.freg, 0x35);
    if (br_round_complete(g_cq.freg, 0x35, year, 1, 1)) g_cq.fmade = year;
    else if (cq_over(year)) {
      uint32_t q[2][4]; br_row_t a[4], b[4];
      if (cq_members(year, q)) {
        cq_table(year, 0, q[0], a); cq_table(year, 1, q[1], b);

        uint16_t src[CQ_MAXS]; int ns = cq_sources(src);
        uint16_t regs[CQ_MAXS + 2]; int nr = 0;
        for (int s = 0; s < ns; s++) regs[nr++] = src[s];
        if (g_cql_on) { regs[nr++] = g_cql[0]; regs[nr++] = g_cql[1]; } else regs[nr++] = g_cq.reg;
        br_row_t f[2] = { { a[0].club, 0, 0, 0, 0, 0 }, { b[0].club, 0, 0, 0, 0, 1 } };
        if (g_cql_on) br_count(f, 2, regs, nr, year, 0xffff, 0, 0, 1);
        else br_count(f, 2, regs, nr, year, g_cq.reg, CQ_KIND, 3, 1);
        br_sort(f, 2);
        uint32_t cl[2] = { f[1].club, f[0].club };
        static const uint8_t FK[] = { 0x35 };
        br_new_edition(g_cq.freg, FK, 1, year, "cquad final");
        if (!orc_fresh(g_cq.freg, rnd, year)) orc_register(g_cq.freg, year, "cquad final");
        int made = br_make_kind(g_cq.freg, 0x35, cl, 2, g_cq.fday[0], g_cq.fday[1], "cquad final");
        br_list(g_cq.freg, cl, 2);
        if (!br_round_complete(g_cq.freg, 0x35, year, 1, 1)) return;
        g_cq.fmade = year;
        logf("fl26swiss: cquad -- day %d: final %08x v %08x (%d match(es)); up: %08x %08x %08x %08x", d, cl[0], cl[1], made,
             a[0].club, a[1].club, b[0].club, b[1].club);
        sched_rebuild("cquad final made");
      }
    }
  }
}
static int cq_promoted(int year, uint32_t* out)
{
  uint32_t q[2][4]; br_row_t a[4], b[4];
  if (!cq_members(year, q) || !cq_over(year)) return 0;
  cq_table(year, 0, q[0], a); cq_table(year, 1, q[1], b);
  out[0] = a[0].club; out[1] = a[1].club; out[2] = b[0].club; out[3] = b[1].club;
  return 4;
}
static int cq_dates(uint64_t reg, void* vec, uint64_t* rv)
{
  if (!g_cq.on || (((uint16_t)reg != g_cq.reg || g_cql_on) && (uint16_t)reg != g_cq.freg)) return 0;
  *rv = ((date_fn)(uintptr_t)g_tramp_date)((reg & ~(uint64_t)0xffff) | 17, vec);
  vec_t* v = (vec_t*)vec;
  size_t have = (v->b && v->e >= v->b) ? (size_t)(v->e - v->b) / sizeof(date_t) : 0;
  date_t* dd = (date_t*)v->b;
  size_t k = 0;
  if ((uint16_t)reg == g_cq.reg && !g_cql_on)
    for (int r = 0; r < 3; r++)
      for (int leg = 0; leg < 2 && k < have; leg++, k++) { dd[k].day = g_cq.day[r + 3 * leg]; dd[k].round = CQ_KIND[r]; dd[k].kind = (uint32_t)leg; }
  else
    for (int leg = 0; leg < 2 && k < have; leg++, k++) { dd[k].day = g_cq.fday[leg]; dd[k].round = 0x35; dd[k].kind = (uint32_t)leg; }
  v->e = v->b + k * sizeof(date_t);
  return 1;
}

__declspec(dllexport) int fl26_swiss_promoted_year(uint32_t reg, uint32_t year, uint32_t* out, int cap)
{
  if (!out || cap < 6 || year < 1900 || year > 2999 || !g_base) return 0;
  int isd = g_sd.on && reg == g_sd.reg, isc = 0;
  for (int g = 0; g < g_sd.ng && g_sd.on; g++) isd |= reg == g_sd.g[g];
  for (int s = 0; s < g_cq.ns && g_cq.on; s++) isc |= reg == g_cq.src[s];
  if (g_cq.on && (reg == g_cq.reg || reg == g_cq.freg)) isc = 1;
  if (g_cq.on && g_cql_on && (reg == g_cql[0] || reg == g_cql[1])) isc = 1;
  return isd ? sd_promoted((int)year, out) : isc ? cq_promoted((int)year, out) : 0;
}

__declspec(dllexport) int fl26_swiss_promoted(uint32_t reg, uint32_t* out, int cap)
{
  if (!g_base) return 0;
  int year = orc_cal_year();
  int n = fl26_swiss_promoted_year(reg, year, out, cap);
  return n ? n : fl26_swiss_promoted_year(reg, year - 1, out, cap);
}

__declspec(dllexport) int fl26_swiss_season_year(void)
{
  int y = orc_cal_year(), d = today();
  return y < 0 ? -1 : d < 60 ? y - 1 : y;
}

static int br_round_key(uint16_t reg, uint32_t kind)
{
  if (g_sd.on && reg == g_sd.reg)
    for (int r = 0; r < BR_ROUNDS; r++) for (int c = 0; c < 2; c++) if (BR_KIND[r][c] && BR_KIND[r][c] == kind) return (int)(0xC000u + reg * 8u + (unsigned)r);
  if (g_cq.on && reg == g_cq.reg && !g_cql_on) {
    for (int r = 0; r < 3; r++) if (CQ_KIND[r] == kind) return (int)(0xC000u + reg * 8u + (unsigned)r);
  }
  if (g_cq.on && reg == g_cq.freg && kind == 0x35) return (int)(0xC000u + reg * 8u);
  return -1;
}

#define BR_SHAPE_MAX 16
static uint16_t g_bsh_reg[BR_SHAPE_MAX], g_bsh_from[BR_SHAPE_MAX]; static uint8_t g_bsh_clubs[BR_SHAPE_MAX], g_bsh_legs[BR_SHAPE_MAX];
static int g_nbsh = 0;
__declspec(dllexport) int fl26_swiss_rshape(const uint32_t* v, int n)
{
  g_nbsh = 0;
  for (int i = 0; v && i + 3 < n && g_nbsh < BR_SHAPE_MAX; i += 4) {
    g_bsh_reg[g_nbsh] = (uint16_t)v[i]; g_bsh_from[g_nbsh] = (uint16_t)v[i + 1];
    g_bsh_clubs[g_nbsh] = (uint8_t)v[i + 2]; g_bsh_legs[g_nbsh] = (uint8_t)v[i + 3]; g_nbsh++;
  }
  logf("fl26swiss: rshape -- %d league shape rule(s) by season", g_nbsh);
  return g_nbsh;
}
static void br_shape(uint16_t reg, const char* when)
{
  int configured = 0;
  for (int k = 0; k < g_nbsh; k++) configured |= g_bsh_reg[k] == reg;
  if (!configured) return;
  unsigned char* rec = get_rec(reg);
  if (!rec) return;

  int year = *(uint16_t*)(rec + 0x2fc);
  if (year < 1900 || year > 2999) return;
  int selected = -1;
  for (int k = 0; k < g_nbsh; k++) {
    if (g_bsh_reg[k] == reg && g_bsh_from[k] <= year &&
        (selected < 0 || g_bsh_from[k] > g_bsh_from[selected])) selected = k;
  }
  if (selected < 0) return;
  uint32_t a = *(uint32_t*)(rec + 0x308), b = *(uint32_t*)(rec + 0x30c);
  uint32_t na = (a & ~(7u << 29)) | ((uint32_t)(g_bsh_legs[selected] & 7) << 29);
  uint32_t nb = (b & ~0x7fu) | (g_bsh_clubs[selected] & 0x7f);
  if (na == a && nb == b) return;
  *(uint32_t*)(rec + 0x308) = na; *(uint32_t*)(rec + 0x30c) = nb;
  logf("fl26swiss: rshape -- reg %u set to %u clubs x %u for %d (was %u x %u; %s, day %d)", (unsigned)reg,
       (unsigned)g_bsh_clubs[selected], (unsigned)g_bsh_legs[selected], year,
       (unsigned)(b & 0x7f), (unsigned)(a >> 29), when, today());
}
static uint32_t br_registered_team(uint32_t id)
{
  uint32_t count, found = 0;
  unsigned char* teams = team_array(&count);
  if (!teams) return 0;
  for (uint32_t row = 0; row < count; row++) {
    uint32_t handle = team_at(teams, row);
    if ((handle >> 14) != id || (handle & 0x3fff) != row) continue;

    if (teams[(size_t)row * TEAM_STRIDE + CTL_OFF] == 0) return handle;
    if (!found) found = handle;
  }
  return found;
}

static int brreg_score_winner(const uint32_t* slot, uint32_t* winner);
#include "brasil_copa.h"
#include "brasil_regional.h"

#include "selecoes_regionais_runtime.h"
#include "selecoes_regionais_ofi.h"
#include "selecoes_regionais_ufi.h"

#include "copa_pais_runtime.h"
#include "copa_pais_elencos_runtime.h"
#include "copa_pais_tick.h"

#define G30_DATE_RVA  0x37f47f8
#define G30_SIDE_RVA  0x351ae30
#define G30_RT_SITE   0x1579e38
#define G30_RT_N_SITE 0x1579e2e
static void g30_libera(unsigned char* m)
{
  memset(m, 0, MATCH_STRIDE);
  *(uint32_t*)(m + 8) = *(const uint32_t*)(g_base + G30_DATE_RVA);
  *(uint64_t*)(m + 0xc) = 3;
  *(uint32_t*)(m + 4) = 0x3037ffff;
  *(uint16_t*)m = 0xffff;
  uint64_t q = *(const uint64_t*)(g_base + G30_SIDE_RVA);
  for (int k = 0; k < 2; k++) {
    *(uint32_t*)(m + 0x14 + 4 * k) = *(const uint32_t*)(g_base + NOCLUB_RVA);
    for (int j = 0; j < 17; j++) *(uint64_t*)(m + 0x24 + 0x110 * k + 16 * j) = q;
  }
  *(uint64_t*)(m + 0x244) = q;
}
static uint32_t g30_nome[1u << 19];
static uint16_t g30_max[65536];
static uint8_t g30_lista[0x20000 / 8];
static uint8_t g30_fora[0x20000 / 8];
static int g30_cmp(const void* a, const void* b) { uint32_t x = *(const uint32_t*)a, y = *(const uint32_t*)b; return (x > y) - (x < y); }
static int g30_velha(const unsigned char* m, int ano)
{
  uint16_t y = *(const uint16_t*)(m + 8);
  return *(const uint16_t*)m != 0xffff && (m[7] & 0x40) && y >= 1990 && y <= ano - 2;
}
static void g30_tick(unsigned char* mt, uint32_t cap, int hoje)
{
  int ano = orc_cal_year();
  if (ano < 1992 || ano > 2200) return;
  uint32_t i = 0;
  while (i < cap && !g30_velha(mt + (size_t)i * MATCH_STRIDE, ano)) i++;
  if (i == cap) return;
  unsigned char* blk = orc_blk();
  const unsigned char* rs = (const unsigned char*)(g_base + G30_RT_SITE);
  const unsigned char* rc = (const unsigned char*)(g_base + G30_RT_N_SITE);
  if (!blk || rs[0] != 0 /* offline */ || rs[1] != 0 /* offline */ || rs[2] != 0 /* offline */ || rc[0] != 0 /* offline */ || rc[1] != 0 /* offline */) return;
  uint32_t rt = *(const uint32_t*)(rs + 3), nr = *(const uint32_t*)(rc + 2);
  if (!nr || nr > 100000) return;
  uint32_t nn = 0;
  for (uint32_t r = 0; r < nr; r++) {
    const unsigned char* rnd = blk + rt + (size_t)r * 0x208;
    uint16_t reg = *(const uint16_t*)rnd;
    uint32_t n = *(const uint32_t*)(rnd + 0x204) & 0xff;
    if (reg == 0xffff || n < 1 || n > 16) continue;
    for (uint32_t s = 0; s < n; s++)
      for (int l = 0; l < 2; l++) {
        uint16_t w = *(const uint16_t*)(rnd + 4 + 32 * s + 8 + 2 * l);
        if (w == 0xffff) continue;
        if (nn == sizeof g30_nome / 4) return;
        g30_nome[nn++] = (uint32_t)reg << 16 | w;
      }
  }
  qsort(g30_nome, nn, sizeof *g30_nome, g30_cmp);
  memset(g30_lista, 0, sizeof g30_lista);
  const int larga = g_live_id_width == 4;
  for (int d = 0; d < 365; d++) {
    const unsigned char* dia = blk + KC_CAL_BASE + (size_t)d * KC_CAL_STRIDE;
    for (uint32_t q = 0; q < KC_CAL_IDCAP; q++) {
      uint32_t v = larga ? ((const uint32_t*)dia)[q] : ((const uint16_t*)dia)[q];
      if (v == (larga ? UINT32_MAX : 0xffffu)) break;
      for (uint32_t x = v & 0x1ffff; x < 0x20000; x += 0x10000) {
        g30_lista[x >> 3] |= (uint8_t)(1u << (x & 7));
        if (larga) break;
      }
    }
  }
  memset(g30_max, 0, sizeof g30_max);
  for (uint32_t j = 0; j < cap; j++) {
    const unsigned char* m = mt + (size_t)j * MATCH_STRIDE;
    uint16_t reg = *(const uint16_t*)(m + 4), y = *(const uint16_t*)(m + 8);
    if (*(const uint16_t*)m != 0xffff && y != 0xffff && y > g30_max[reg]) g30_max[reg] = y;
  }
  unsigned soltas = 0, edicao = 0, nomeadas = 0, listadas = 0, deslistadas = 0;
  memset(g30_fora, 0, sizeof g30_fora);
  uint16_t ult = 0xffff; int ed = -1;
  for (; i < cap; i++) {
    unsigned char* m = mt + (size_t)i * MATCH_STRIDE;
    if (!g30_velha(m, ano)) continue;
    uint16_t reg = *(const uint16_t*)(m + 4), y = *(const uint16_t*)(m + 8);
    uint32_t id = *(const uint32_t*)m & 0x1ffff;
    if (reg != ult || ed == -1) { const unsigned char* r = get_rec(reg); ult = reg; ed = r ? *(const uint16_t*)(r + 0x2fc) : -2; }
    if (ed == -2 || (ed != 0xffff && y >= ed && g30_max[reg] < y + 2)) { edicao++; continue; }
    uint32_t k = (uint32_t)reg << 16 | (uint16_t)id, lo = 0, n = nn;
    while (lo < n) { uint32_t mid = lo + (n - lo) / 2; if (g30_nome[mid] < k) lo = mid + 1; else n = mid; }
    if (lo < nn && g30_nome[lo] == k) { nomeadas++; continue; }
    if (g30_lista[id >> 3] & (1u << (id & 7))) {
      if (!larga) { listadas++; continue; }
      g30_fora[id >> 3] |= (uint8_t)(1u << (id & 7));
      deslistadas++;
    }
    g30_libera(m);
    soltas++;
  }
  for (int d = 0; deslistadas && d < 365; d++) {
    unsigned char* dia = blk + KC_CAL_BASE + (size_t)d * KC_CAL_STRIDE;
    uint32_t* l = (uint32_t*)dia, w = 0, fora = 0;
    for (uint32_t r = 0; r < KC_CAL_IDCAP; r++) {
      uint32_t x = l[r] & 0x1ffff;
      if (l[r] == UINT32_MAX || l[r] == 0xffffu) continue;
      if (g30_fora[x >> 3] & (1u << (x & 7))) fora++; else l[w++] = l[r];
    }
    if (!fora) continue;
    for (uint32_t q = w; q < KC_CAL_IDCAP; q++) l[q] = 0xffffu;
    *(uint16_t*)(dia + g_live_count) = (uint16_t)w;
  }
  if (soltas || hoje % 30 == 0)
    logf("fl26swiss: G-30 -- day %d: %u played row(s) of %d or before set free as the game's teardown frees them; kept %u of "
         "a last edition, %u a round names, %u a day list names; %u taken out of the day lists (C-06)", hoje, soltas, ano - 2,
         edicao, nomeadas, listadas, deslistadas);
}
static int g_esq_dia = -1;
static void br_esqueleto_tick(void)
{
  int hoje = abs_day();
  if (hoje < 0 || hoje == g_esq_dia) return;
  uint32_t cap = 0;
  unsigned char* mt = br_matches(&cap);
  if (!mt) return;
  g_esq_dia = hoje;
  id16_log();
  g30_tick(mt, cap, hoje);
  unsigned char* livre = 0;
  for (uint32_t i = 0; i < cap && !livre; i++) {
    unsigned char* m = mt + (size_t)i * MATCH_STRIDE;
    if (*(const uint16_t*)m == 0xffff && *(const uint16_t*)(m + 4) == 0xffff && *(const uint16_t*)(m + 8) == 0xffff) livre = m;
  }
  if (!livre) return;
  unsigned soltas = 0, presas = 0, sem_data = 0;
  uint16_t ult_reg = 0xffff; uint8_t ult_kind = 0; unsigned char* rnd = 0;
  for (uint32_t i = 0; i < cap; i++) {
    unsigned char* m = mt + (size_t)i * MATCH_STRIDE;
    if (*(const uint16_t*)m == 0xffff || *(const uint16_t*)(m + 8) != 0xffff) continue;
    sem_data++;
    if ((m[7] & 0x40) || m[10] || m[11] || m[6] < 46 || m[6] > 55) continue;
    uint16_t id = *(const uint16_t*)m, reg = *(const uint16_t*)(m + 4);
    if (reg != ult_reg || m[6] != ult_kind) { ult_reg = reg; ult_kind = m[6]; rnd = ko_round(reg, m[6]); }
    int k = ko_slots(rnd), nomeada = 0;
    for (int s = 0; s < k && s < 16 && !nomeada; s++) {
      const uint16_t* ids = (const uint16_t*)(ko_slot(rnd, s) + 2);
      nomeada = ids[0] == id || ids[1] == id;
    }
    if (nomeada) { presas++; continue; }
    memcpy(m, livre, MATCH_STRIDE);
    soltas++; sem_data--;
  }
  if (soltas || hoje % 30 == 0)
    logf("fl26swiss: HOM-01-27 -- day %d: %u undated knockout row(s) no round names set free (%u still named); %u undated rows left",
         hoje, soltas, presas, sem_data);
}
static void brasil_tick(void)
{
  br_esqueleto_tick();
  pais_tick();
  sr_tick();
  if (pe_lamb_motor_ativo && sru_complementares[0]) {
    void* sru_bloco=orc_blk();
    if (sru_bloco) sru_tick(sru_bloco,orc_cal_year(),today());
  }
  if (sro_ativo) {
    void* sr_bloco=orc_blk();
    if (sr_bloco) sro_tick(sr_bloco,orc_cal_year(),today());
  }
  br_restore_regional_cups();
  br_keep_closed_tables();
  for (int k = 0; k < g_nbsh; k++) br_shape(g_bsh_reg[k], "day");
  {
    static uint32_t last[BR_SHAPE_MAX];
    for (int k = 0; k < g_nbsh; k++) {
      unsigned char* rec = get_rec(g_bsh_reg[k]);
      if (!rec) continue;
      uint32_t v = ((*(uint32_t*)(rec + 0x30c) & 0x7f) << 24) | ((*(uint32_t*)(rec + 0x308) >> 29) << 16) | *(uint16_t*)(rec + 0x2fc);
      if (v == last[k]) continue;
      last[k] = v;
      logf("fl26swiss: rshape -- reg %u now %u clubs x %u, season stamp %u, %u listed (day %d)", (unsigned)g_bsh_reg[k],
           (unsigned)(v >> 24), (unsigned)((v >> 16) & 0xff), (unsigned)(v & 0xffff), rec_count(rec), today());
    }
  }
  br_select_phase_calendar();
  b_access_tick(); sdko_tick(); cquad_tick(); brcup_tick(); brreg_tick();
}

#define BR_LOCAL_CP (CP_BR_BASE+6+BRREG_MAX)

#define LPH_GEN_CP (BR_LOCAL_CP+40)
#define LPH_GEN_MAX 64
static int lph_gen_cp(uint16_t reg);
static uint16_t lph_gen_reg(int cp);
static int lph_gen_entries(int cp, uint16_t* reg, uint8_t* kind, uint8_t* round, int max);

#define LPH_CONJ_CP (LPH_GEN_CP + LPH_GEN_MAX)
static uint16_t lph_conj_reg(int cp);
static int lph_conj_entries(int cp, uint16_t* reg, uint8_t* kind, uint8_t* round, int max);
static const uint16_t br_chile_pg[][8]={{68,3140,4164,5188,68,68},{5459,5459},{613,613},{1091},{1349,1349,1349,1349,1349},{1451,4523,5547,2475,3499},{2174,2174,3198,4222,126,126,126},{3412,3412,3412,3412},{131},{2592,3616,544,544,544,544,544},{2275,2275,2275,2275,2275,2275},{2393,2393,2393},{545},{64122,64122,64122,64122},{64120,64120,64120},{64121,64121,64121,64121,64121,64121,64121},{3405,3405,3405,3405,3405},{1083,2107,59,59,59,59,59},{1054,1054,1054,1054},{2078,2078,2078,2078},{92},{64123,64123},{64124},{64125,64125,64125},{2272,2272,2272,2272},{1563,1563,2587,539,539,539,539,539},{540},{542},{64019,64019},{64020},{64024,64024,64024,64024,64024,64024},{64127},{64128,64128,64128},{64130,64130,64130}};
static const uint8_t br_chile_kind[][8]={{50,51,51,51,52,54},{52,54},{52,54},{54},{50,51,52,54,53},{54,52,52,51,51},{50,51,50,50,51,52,54},{50,51,52,54},{54},{50,50,50,51,52,53,54},{53,50,54,55,51,52},{50,51,52},{54},{51,52,53,54},{50,51,52},{56,57,50,51,52,53,54},{50,51,52,53,54},{50,50,50,51,52,53,54},{51,52,53,54},{51,52,53,54},{54},{53,54},{54},{52,53,54},{51,52,53,54},{50,51,50,50,51,52,53,54},{54},{54},{53,54},{54},{50,51,52,53,55,54},{54},{51,52,53},{51,52,54}};
#define SRO_CP (BR_LOCAL_CP+34)
static int br_cp_reg(int cp)
{
  if (cp >= LPH_GEN_CP && cp < LPH_GEN_CP + LPH_GEN_MAX) return lph_gen_reg(cp);
  if (cp >= LPH_CONJ_CP && cp < LPH_CONJ_CP + 16) return lph_conj_reg(cp);
  if (cp==BR_LOCAL_CP+35 && ven_super_ativa()) return VEN_SUPER;
  if (cp==BR_LOCAL_CP+36 && recopa_peru_ativa()) return 64014;
  if (cp==SRO_CP && sro_ativo) return SRO_RID;
  if (cp==BR_LOCAL_CP && chcup_ativo()) return 68;
  if (cp==BR_LOCAL_CP+1 && ch3_ativo()) return CH3_KO;
  if (cp==BR_LOCAL_CP+2 && chsc_ativa()) return CHSC;
  if (cp==BR_LOCAL_CP+3 && ch1_ativo()) return CH1_DESEMPATE;
  if (cp==BR_LOCAL_CP+4 && anfa_ativa()) return ANFA_A_CHAVE;
  if (cp==BR_LOCAL_CP+5 && anfa_ativa()) return ANFA_B_TITULO;
  if (cp==BR_LOCAL_CP+6 && betcup_ativa()) return BETCUP;
  if (cp==BR_LOCAL_CP+7 && cotorneo_ativo()) return COTORNEO_KO;
  if (cp==BR_LOCAL_CP+8 && col_super_ativa()) return COL_SUPER;
  if (cp==BR_LOCAL_CP+9 && aucup_ativa()) return AUCUP;
  if (cp==BR_LOCAL_CP+10 && ur1_ativa()) return UR1_FINAL;
  if (cp==BR_LOCAL_CP+11 && ur2_ativa()) return UR2_PLAY;
  if (cp==BR_LOCAL_CP+12 && ur_copas_ativas()) return UR_SUPER;
  if (cp==BR_LOCAL_CP+13 && ur_copas_ativas()) return UR_LIGACUP;
  if (cp==BR_LOCAL_CP+14 && fa_ativa()) return FA_CAM;
  if (cp==BR_LOCAL_CP+15 && fa_ativa()) return FA_REV;
  if (cp==BR_LOCAL_CP+16 && na_ativa()) return NA_KO;
  if (cp==BR_LOCAL_CP+17 && ca_ativa()) return CA_CUP;
  if (cp==BR_LOCAL_CP+18 && lpf_campo_ativo()) return LPF_AP;
  if (cp==BR_LOCAL_CP+19 && lpf_campo_ativo()) return LPF_CL;
  if (cp==BR_LOCAL_CP+25 && ce_ativa()) return CE_COPA;
  if (cp==BR_LOCAL_CP+28 && apf_nb_ativa()) return APF_NB_CHAVE;
  if (cp==BR_LOCAL_CP+33 && ti_ativo()) return 64130;
  if (cp==BR_LOCAL_CP+32 && tc_ativa()) return TC_CHAVE;
  if (cp==BR_LOCAL_CP+31 && ofi_super_ativa()) return OFI_SUPER;
  if (cp==BR_LOCAL_CP+30 && pa_ativa()) return PA_KO;
  if (cp==BR_LOCAL_CP+29 && apf_nb_ativa()) return APF_NB_PROMO;
  if (cp==BR_LOCAL_CP+27 && apf_honor_ativa()) return APF_SUPER;
  if (cp==BR_LOCAL_CP+26 && ce_ativa()) return CE_SUPER;
  if (cp==BR_LOCAL_CP+24 && ec27_ativo(orc_cal_year())) return EC27_CHAVE;
  if (cp>=BR_LOCAL_CP+20 && cp<=BR_LOCAL_CP+23 && arg_copas_ativas())
    return cp==BR_LOCAL_CP+20?ARG_SUPER:ARG_TROFEO+cp-(BR_LOCAL_CP+21);
  if (cp == CP_BR_BASE && g_sd.on) return g_sd.reg;
  if (cp == CP_BR_BASE + 1 && g_cq.on && !g_cql_on) return g_cq.reg;
  if (cp == CP_BR_BASE + 2 && g_cq.on) return g_cq.freg;
  if (cp == CP_BR_BASE + 3 && brcup.takeover) return brcup.reg;
  if (cp == CP_BR_BASE + 4 || cp == CP_BR_BASE + 5) return g_b_access_cups[cp - CP_BR_BASE - 4];
  if (cp >= CP_BR_BASE + 6 && cp - CP_BR_BASE - 6 < brreg_count) return brreg[cp - CP_BR_BASE - 6].cup;
  return 0xffff;
}
static int br_cp_of(uint16_t reg)
{
  if (reg==VEN_SUPER && ven_super_ativa()) return BR_LOCAL_CP+35;
  if (reg==64014 && recopa_peru_ativa()) return BR_LOCAL_CP+36;
  if (reg==SRO_RID && sro_ativo) return SRO_CP;
  if (!reg || reg == 0xffff) return -1;
  for (int k = 0; k < 6; k++) if (br_cp_reg(CP_BR_BASE + k) == reg) return CP_BR_BASE + k;
  if (reg==68 && chcup_ativo()) return BR_LOCAL_CP;
  if (reg==CH3_KO && ch3_ativo()) return BR_LOCAL_CP+1;
  if (reg==CHSC && chsc_ativa()) return BR_LOCAL_CP+2;
  if (reg==CH1_DESEMPATE && ch1_ativo()) return BR_LOCAL_CP+3;
  if (reg==ANFA_A_CHAVE && anfa_ativa()) return BR_LOCAL_CP+4;
  if (reg==ANFA_B_TITULO && anfa_ativa()) return BR_LOCAL_CP+5;
  if (reg==BETCUP && betcup_ativa()) return BR_LOCAL_CP+6;
  if (reg==COTORNEO_KO && cotorneo_ativo()) return BR_LOCAL_CP+7;
  if (reg==COL_SUPER && col_super_ativa()) return BR_LOCAL_CP+8;
  if (reg==AUCUP && aucup_ativa()) return BR_LOCAL_CP+9;
  if (reg==UR1_FINAL && ur1_ativa()) return BR_LOCAL_CP+10;
  if (reg==UR2_PLAY && ur2_ativa()) return BR_LOCAL_CP+11;
  if (reg==UR_SUPER && ur_copas_ativas()) return BR_LOCAL_CP+12;
  if (reg==UR_LIGACUP && ur_copas_ativas()) return BR_LOCAL_CP+13;
  if (reg==FA_CAM && fa_ativa()) return BR_LOCAL_CP+14;
  if (reg==FA_REV && fa_ativa()) return BR_LOCAL_CP+15;
  if (reg==NA_KO && na_ativa()) return BR_LOCAL_CP+16;
  if (reg==CA_CUP && ca_ativa()) return BR_LOCAL_CP+17;
  if (reg==LPF_AP && lpf_campo_ativo()) return BR_LOCAL_CP+18;
  if (reg==LPF_CL && lpf_campo_ativo()) return BR_LOCAL_CP+19;
  if (reg==CE_COPA && ce_ativa()) return BR_LOCAL_CP+25;
  if (reg==APF_NB_CHAVE && apf_nb_ativa()) return BR_LOCAL_CP+28;
  if (reg==64130 && ti_ativo()) return BR_LOCAL_CP+33;
  if (reg==TC_CHAVE && tc_ativa()) return BR_LOCAL_CP+32;
  if (reg==OFI_SUPER && ofi_super_ativa()) return BR_LOCAL_CP+31;
  if (reg==PA_KO && pa_ativa()) return BR_LOCAL_CP+30;
  if (reg==APF_NB_PROMO && apf_nb_ativa()) return BR_LOCAL_CP+29;
  if (reg==APF_SUPER && apf_honor_ativa()) return BR_LOCAL_CP+27;
  if (reg==CE_SUPER && ce_ativa()) return BR_LOCAL_CP+26;
  if (reg==EC27_CHAVE && ec27_ativo(orc_cal_year())) return BR_LOCAL_CP+24;
  if (reg==ARG_SUPER && arg_copas_ativas()) return BR_LOCAL_CP+20;
  if (reg>=ARG_TROFEO && reg<=ARG_RECOPA && arg_copas_ativas()) return BR_LOCAL_CP+21+reg-ARG_TROFEO;
  int year = orc_cal_year(), first = -1;
  for (int k = 0; k < brreg_count; k++) {
    if (brreg[k].cup != reg || !brreg[k].nphases) continue;
    if (first < 0) first = k;
    if (brreg_in_year(&brreg[k], year)) first = k;
  }
  if (first >= 0) return CP_BR_BASE + 6 + first;
  return lph_gen_cp(reg);
}

static int br_cp_entries(int cp, uint16_t* reg, uint8_t* kind, uint8_t* round, int max)
{
  int n = 0, r0 = br_cp_reg(cp);
  if (r0 == 0xffff) return 0;
  if (cp >= LPH_GEN_CP && cp < LPH_GEN_CP + LPH_GEN_MAX) return lph_gen_entries(cp, reg, kind, round, max);
  if (cp >= LPH_CONJ_CP && cp < LPH_CONJ_CP + 16) return lph_conj_entries(cp, reg, kind, round, max);
  if (cp==BR_LOCAL_CP+35) {
    unsigned char* r=ko_round(VEN_SUPER,54);
    if (!max || !ko_slots(r)) return 0;
    const unsigned char* m=ko_slot_match(r, 0, 0);
    if (!m || *(const uint16_t*)(m+4)!=VEN_SUPER || *(const uint16_t*)(m+8)!=orc_cal_year()) return 0;
    reg[0]=VEN_SUPER;kind[0]=54;round[0]=0;return 1;
  }
  if (cp==BR_LOCAL_CP+36) {
    unsigned char* r=ko_round(64014,54);
    if (!max || !ko_slots(r)) return 0;
    const unsigned char* m=ko_slot_match(r, 0, 0);
    int y=m?*(const uint16_t*)(m+8):0;
    if (!m || *(const uint16_t*)(m+4)!=64014 || (y!=orc_cal_year() && y!=orc_cal_year()+1)) return 0;
    reg[0]=64014;kind[0]=54;round[0]=0;return 1;
  }
  if (cp==SRO_CP) return sro_paginas(reg,kind,round,max);
  if (cp>=BR_LOCAL_CP && cp<=BR_LOCAL_CP+33) {
    static const unsigned paginas[]={6,2,2,1,5,5,7,4,1,7,6,3,1,4,3,7,5,7,4,4,1,2,1,3,4,8,1,1,2,1,6,1,3,3};
    unsigned local=cp-BR_LOCAL_CP;
    for (int i=0;i<(int)paginas[local] && n<max;i++) {
      uint16_t rid=br_chile_pg[local][i];uint8_t k=br_chile_kind[local][i];
      unsigned char* r=ko_round(rid,k);
      if (!ko_slots(r)) continue;
      const unsigned char* m=ko_slot_match(r, 0, 0);
      if (!m || *(const uint16_t*)(m+4)!=rid || *(const uint16_t*)(m+8)!=orc_cal_year()) continue;
      reg[n]=rid;kind[n]=k;round[n++]=(uint8_t)i;
    }
    return n;
  }
  uint8_t ks[3 * BRCUP_PHASES], rs[3 * BRCUP_PHASES]; int nk = 0;
  if (cp == CP_BR_BASE) { for (int r = 0; r < BR_ROUNDS; r++) for (int c = 0; c < 2; c++) if (BR_KIND[r][c]) { ks[nk] = BR_KIND[r][c]; rs[nk++] = (uint8_t)r; } }
  else if (cp == CP_BR_BASE + 1) { for (int r = 0; r < 3; r++) { ks[nk] = CQ_KIND[r]; rs[nk++] = (uint8_t)r; } }
  else if (cp == CP_BR_BASE + 2) { ks[nk] = 0x35; rs[nk++] = 0; }
  else if (cp == CP_BR_BASE + 3) {
    for (int r = 0; r < BRCUP_PHASES; r++) for (int k = 0; k < 3; k++)
      if (brcup_kinds[r][k]) { ks[nk] = brcup_kinds[r][k]; rs[nk++] = (uint8_t)r; }
  } else if (cp == CP_BR_BASE + 4 || cp == CP_BR_BASE + 5) {
    static const uint8_t phases[] = {0x2e, 0x2f, 0x33, 0x34, 0x35};
    for (unsigned k = 0; k < sizeof phases; k++) { ks[nk] = phases[k]; rs[nk++] = 0; }
  } else {
    const brreg_t* config = &brreg[cp - CP_BR_BASE - 6];
    for (int r = 0; r < config->nphases; r++) {
      ks[nk] = brreg_kind[BRREG_PHASES - config->nphases + r]; rs[nk++] = (uint8_t)r;
      if (config->phases[r].flags & BRREG_BRONZE) { ks[nk] = BRREG_BRONZE_KIND; rs[nk++] = (uint8_t)r; }
    }
    if (config->cup==br_mg.cup && config->league==br_mg.league) {
      ks[nk]=MG_INCONF_SEMI; rs[nk++]=3;
      ks[nk]=MG_INCONF_FINAL; rs[nk++]=4;
      ks[nk]=MG_INTERIOR; rs[nk++]=5;
    }
    if (br_carioca(config)) {
      ks[nk]=RJ_TACA_SEMI; rs[nk++]=3;
      ks[nk]=RJ_TACA_FINAL; rs[nk++]=4;
    }
  }
  for (int i = 0; i < nk && n < max; i++) {
    unsigned char* rnd = ko_round((uint16_t)r0, ks[i]);
    if (ko_slots(rnd) < 1) continue;
    unsigned char* m = ko_slot_match(rnd, 0, 0);
    if (!m || *(uint16_t*)(m + 4) != r0) continue;
    int year = *(uint16_t*)(m + 8);
    if (year < 2026 || year > orc_cal_year()) continue;
    reg[n] = (uint16_t)r0; kind[n] = ks[i]; round[n] = rs[i]; n++;
  }
  return n;
}
