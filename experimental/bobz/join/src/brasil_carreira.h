#include "regulamentos.h"
#define BR_RANK_MAX 2048
typedef struct { uint16_t reg; uint8_t quota; } br_federation_t;
typedef struct {
  uint16_t year, size;
  uint32_t ids[BR_STATE_ROWS];
} br_order_t;
static br_federation_t br_federations[BRD_STATES];
static br_order_t br_fed_order[BRD_STATES];

static br_order_t br_cup_state_order[BRD_STATES];
static br_order_t br_boot_order[BRD_STATES];
static uint32_t br_ranking[BR_RANK_MAX];
static uint16_t br_ranking_year, br_ranking_size;
static uint16_t br_top, br_second;
static uint8_t br_configured;
static uint8_t br_fed_games[BRD_STATES];
static uint8_t br_fed_regions[BRD_STATES];
static uint16_t br_fed_selective[BRD_STATES];
static uint8_t br_fed_selective_games[BRD_STATES];
static uint8_t br_fed_selective_flags[BRD_STATES];
#define BR_SELECTIVE_NATIONAL_CUP_ONLY 4u
static br_order_t br_selective_order[BRD_STATES];
typedef struct { uint16_t reg; uint8_t kind, tie; } br_title_route_t;
static br_title_route_t br_cup_titles[6];
static br_federation_t br_cup_feds[BRD_STATES];
static uint8_t br_cup_selective_place[BRD_STATES];
static uint16_t br_registry_reg;
static unsigned br_registry_size;
static uint32_t br_registry_ids[BR_STATE_ROWS];

__declspec(dllexport) int fl26_join_br_registry_only(const uint32_t* in, int n)
{
  if (!in || n < 2 || n > BR_STATE_ROWS+1 || !in[0] || in[0] > 1022 ||
      !br_ids_valid(in+1, n-1)) return 0;
  br_registry_reg = (uint16_t)in[0];
  br_registry_size = (unsigned)n-1;
  memcpy(br_registry_ids, in+1, br_registry_size*sizeof(uint32_t));
  return (int)br_registry_size;
}

__declspec(dllexport) int fl26_join_br_cup_routes(const uint32_t* v, int n)
{
  const int required = 18 + 2 * BRD_STATES;
  if (!v || !br_configured || n < required || n > required + 3 * BRD_STATES || (n-required)%3) return 0;
  br_title_route_t titles[6];
  br_federation_t states[BRD_STATES];
  uint8_t places[BRD_STATES] = {0};
  for (int i = 0; i < 6; i++) {
    uint32_t reg = v[3*i], kind = v[3*i+1], tie = v[3*i+2];
    if (!reg || reg > 1022 || kind < 32 || kind > 54 || tie >= 16) return 0;
    for (int j = 0; j < i; j++)
      if (titles[j].reg == reg && titles[j].kind == kind && titles[j].tie == tie) return 0;
    titles[i] = (br_title_route_t){reg, kind, tie};
  }
  unsigned sum = 0;
  for (int i = 0; i < BRD_STATES; i++) {
    uint32_t reg = v[18+2*i], quota = v[19+2*i];
    if (quota < 3 || quota > 6) return 0;
    int known = 0;
    for (int j = 0; j < BRD_STATES; j++) known |= br_federations[j].reg == reg;
    for (int j = 0; j < i; j++) if (states[j].reg == reg) return 0;
    if (!known) return 0;
    states[i] = (br_federation_t){reg, quota};
    sum += quota;
  }
  if (sum != 102) return 0;
  for (int p = required; p < n; p += 3) {
    int state = 0;
    while (state < BRD_STATES && br_federations[state].reg != v[p]) state++;
    if (state == BRD_STATES || places[state] || !v[p+1] || br_fed_selective[state] != v[p+1] ||
        (v[p+2] != 1 && v[p+2] != 2)) return 0;
    places[state] = (uint8_t)v[p+2];
  }
  memcpy(br_cup_titles, titles, sizeof titles);
  memcpy(br_cup_feds, states, sizeof states);
  memcpy(br_cup_selective_place, places, sizeof places);
  return BRD_STATES;
}

typedef struct {
  uint16_t year, reg[2];
  uint8_t before_count[2], after_count[2], applied;
  uint32_t before[2][BR_STATE_ROWS], after[2][BR_STATE_ROWS];
} br_state_move_t;
#define BR_STATE_MOVES (BRD_STATES * 2)
static br_state_move_t br_state_moves[BR_STATE_MOVES];
typedef struct {
  uint16_t year, reg;
  uint8_t count;
  uint32_t ids[BR_STATE_ROWS];
} br_state_field_t;
static uint16_t br_frevo_top, br_frevo_pool;

__declspec(dllexport) int fl26_join_br_frevo(const uint32_t* in, int n)
{
  if (!in || n != 2 || !in[0] || !in[1] || in[0] > 1022 || in[1] > 1022 || in[0] == in[1]) return 0;
  br_frevo_top = (uint16_t)in[0]; br_frevo_pool = (uint16_t)in[1];
  return 1;
}

__declspec(dllexport) int fl26_join_br_frevo_field(const uint32_t* in, int n, uint32_t* out, int cap)
{
  if (!in || !out || n != 14 || cap < 10 || !br_ids_valid(in, 10) || !br_ids_valid(in + 10, 4)) return 0;
  for (int i = 10; i < 14; i++) if (brd_contains(in, 7, in[i])) return 0;
  uint32_t field[10];
  memcpy(field, in, 7 * sizeof *in);
  memcpy(field + 7, in + 10, 3 * sizeof *in);
  memcpy(out, field, sizeof field);
  return 10;
}

typedef struct {
  uint16_t year, upper, lower, down_table, up_table, qualifier_table;
  uint8_t down_games, up_games, qualifier_games, upper_size, down_count, up_count;
  uint8_t ranks[2][BR_STATE_ROWS];
} br_state_rule_t;
#define BR_STATE_RULES (BRD_STATES * 2)
static br_state_rule_t br_state_rules[BR_STATE_RULES];

__declspec(dllexport) int fl26_join_br_table_stakes(unsigned reg, unsigned next_year, unsigned rank)
{
  int stakes=0;
  for (unsigned k=0; k<BR_STATE_RULES; k++) {
    const br_state_rule_t* rule=br_state_rules+k;
    if (!rule->year || rule->year>next_year || (rule->down_table!=reg && rule->up_table!=reg)) continue;
    int current=1;
    for (unsigned j=0; j<BR_STATE_RULES; j++)
      if (br_state_rules[j].upper==rule->upper && br_state_rules[j].year>rule->year &&
          br_state_rules[j].year<=next_year) current=0;
    if (!current) continue;
    for (int side=0; side<2; side++) {
      if ((side ? rule->up_table : rule->down_table)!=reg ||
          (side ? rule->up_games : rule->down_games)>=64) continue;
      unsigned count=side ? rule->up_count : rule->down_count;
      for (unsigned j=0; j<count; j++) if (rule->ranks[side][j]==rank) stakes|=side ? 1 : 2;
    }
  }
  return stakes;
}

__declspec(dllexport) int fl26_join_br_state_rule(const uint32_t* in, int n)
{
  if (!in || n < 12 || in[0] < 2027 || in[0] > 2999 ||
      !in[1] || (in[1] > 1022 && !fl27_new_league(in[1])) || !in[2] || (in[2] > 1022 && !fl27_new_league(in[2])) || in[1] == in[2] ||
      !in[3] || (in[3] > 1022 && !fl27_new_league(in[3])) || !in[4] || in[4] > 192 ||
      !in[5] || (in[5] > 1022 && !fl27_new_league(in[5])) || (in[6] != 192 && (!(in[6] & 63) || (in[6] & ~191u))) ||
      in[7] > 1022 || in[8] > 63 || (!in[7] != !in[8]) ||
      in[9] < 2 || in[9] > BR_STATE_ROWS || in[10] >= BR_STATE_ROWS ||
      in[11] >= BR_STATE_ROWS || n != 12 + (int)in[10] + (int)in[11]) return 0;
  br_state_rule_t rule = {0};
  rule.year = in[0]; rule.upper = in[1]; rule.lower = in[2];
  rule.down_table = in[3]; rule.down_games = in[4];
  rule.up_table = in[5]; rule.up_games = in[6];
  rule.qualifier_table = in[7]; rule.qualifier_games = in[8]; rule.upper_size = in[9];
  rule.down_count = in[10]; rule.up_count = in[11];
  int first = 12;
  const uint8_t counts[] = {rule.down_count, rule.up_count};
  for (int i = 0; i < 2; i++) {
    if (!br_ids_valid(in + first, counts[i])) return 0;
    for (unsigned j = 0; j < counts[i]; j++) {
      if (in[first + j] > BR_STATE_ROWS) return 0;
      rule.ranks[i][j] = in[first + j];
    }
    first += counts[i];
  }
  br_state_rule_t* target = 0;
  for (int i = 0; i < BR_STATE_RULES; i++) {
    br_state_rule_t* existing = &br_state_rules[i];
    if (!existing->year) {
      if (!target) target = existing;
      continue;
    }
    if (existing->upper == rule.upper && existing->lower == rule.lower) {
      if (existing->year == rule.year) target = existing;
    } else if (existing->upper == rule.upper || existing->lower == rule.lower ||
               (existing->upper == rule.lower && existing->lower == rule.upper)) return 0;
  }
  if (!target) return 0;
  *target = rule;
  return 1;
}

typedef struct { uint16_t year, upper, lower; uint8_t count; uint32_t ids[4]; } br_state_entrants_t;
static br_state_entrants_t br_state_entrants[8];

__declspec(dllexport) int fl26_join_br_state_entrants(const uint32_t* in, int n)
{
  if (!in || n < 4 || n > 7 || in[0] < 2027 || in[0] > 2999 || !in[1] || in[1] > 1022 ||
      !in[2] || in[2] > 1022 || in[1] == in[2] || !br_ids_valid(in + 3, (unsigned)n - 3)) return 0;
  br_state_entrants_t* slot = 0;
  for (int i = 0; i < 8; i++) {
    br_state_entrants_t* e = &br_state_entrants[i];
    if ((e->year == in[0] && e->upper == in[1] && e->lower == in[2]) || (!e->year && !slot)) slot = e;
  }
  if (!slot) return 0;
  *slot = (br_state_entrants_t){(uint16_t)in[0], (uint16_t)in[1], (uint16_t)in[2], (uint8_t)(n - 3)};
  memcpy(slot->ids, in + 3, (size_t)(n - 3) * sizeof *in);
  return n - 3;
}

static uint16_t br_state_ko_regs[8];
static int br_state_ko(uint16_t reg)
{
  for (int i = 0; i < 8; i++) if (reg && br_state_ko_regs[i] == reg) return 1;
  return 0;
}

__declspec(dllexport) int fl26_join_br_state_knockout(const uint32_t* in, int n)
{
  if (!in || n < 1 || n > 8) return 0;
  for (int i = 0; i < n; i++)
    if (!in[i] || in[i] > 1022 || brd_contains(in, (unsigned)i, in[i])) return 0;
  memset(br_state_ko_regs, 0, sizeof br_state_ko_regs);
  for (int i = 0; i < n; i++) br_state_ko_regs[i] = (uint16_t)in[i];
  return n;
}

__declspec(dllexport) int fl26_join_br_state_result(const uint32_t* in, int n)
{
  if (!in || n < 12 || in[0] < 2027 || in[0] > 2999 || !in[1] ||
      (in[1] > 1022 && !fl27_new_league(in[1])) || !in[2] || (in[2] > 1022 && !fl27_new_league(in[2])) || in[1] == in[2]) return 0;
  uint32_t after[2 + 2 * BR_STATE_ROWS];
  if (!fl26_join_brstate_move(in + 3, n - 3, after, sizeof after / sizeof *after)) return 0;
  for (int i = 0; i < 8; i++) {
    const br_state_entrants_t* e = &br_state_entrants[i];
    if (e->year != in[0] || e->upper != in[1] || e->lower != in[2]) continue;
    for (unsigned j = 0; j < e->count; j++) {
      if (after[1] >= BR_STATE_ROWS || brd_contains(in + 8, in[3] + in[4], e->ids[j])) return 0;
      after[2 + after[0] + after[1]++] = e->ids[j];
    }
  }
  if (after[1] < 2) return 0;
  br_state_move_t next = {0};
  next.year = (uint16_t)in[0];
  next.reg[0] = (uint16_t)in[1]; next.reg[1] = (uint16_t)in[2];
  unsigned before_offset = 8, after_offset = 2;
  for (unsigned i = 0; i < 2; i++) {
    next.before_count[i] = (uint8_t)in[3 + i];
    next.after_count[i] = (uint8_t)after[i];
    memcpy(next.before[i], in + before_offset, next.before_count[i] * sizeof(uint32_t));
    memcpy(next.after[i], after + after_offset, next.after_count[i] * sizeof(uint32_t));
    before_offset += next.before_count[i]; after_offset += next.after_count[i];
  }
  br_state_move_t* free_slot = 0;
  for (int i = 0; i < BR_STATE_MOVES; i++) {
    br_state_move_t* slot = &br_state_moves[i];
    if (!slot->year) {
      if (!free_slot) free_slot = slot;
      continue;
    }
    if (slot->reg[0] == next.reg[0] && slot->reg[1] == next.reg[1]) {
      if (slot->year > next.year) return 0;
      if (slot->year == next.year)
        return !memcmp(slot->before_count, next.before_count, sizeof next.before_count) &&
               !memcmp(slot->after_count, next.after_count, sizeof next.after_count) &&
               !memcmp(slot->before, next.before, sizeof next.before) &&
               !memcmp(slot->after, next.after, sizeof next.after);
      free_slot = slot;
      continue;
    }
    if (slot->reg[0] == next.reg[0] || slot->reg[1] == next.reg[1] ||
        (slot->reg[0] == next.reg[1] && slot->reg[1] == next.reg[0])) return 0;
  }
  if (!free_slot) return 0;
  *free_slot = next;
  return 1;
}

static int br_state_merge(const br_state_move_t* above, const br_state_move_t* below,
                          br_state_field_t* out)
{
  if (above->year != below->year || above->reg[1] != below->reg[0]) return 0;
  unsigned count = above->before_count[1];
  if (count != below->before_count[0]) return 0;
  br_state_field_t merged = {.year = above->year, .reg = above->reg[1]};
  for (unsigned j = 0; j < count; j++) {
    uint32_t id = above->before[1][j];
    if (!brd_contains(below->before[0], count, id)) return 0;
    int stays_above = brd_contains(above->after[1], above->after_count[1], id);
    int stays_below = brd_contains(below->after[0], below->after_count[0], id);
    if (!stays_above && !stays_below) return 0;
    if (stays_above && stays_below) merged.ids[merged.count++] = id;
  }
  const br_state_move_t* moves[] = {above, below};
  for (unsigned i = 0; i < 2; i++) {
    unsigned side = 1 - i;
    for (unsigned j = 0; j < moves[i]->after_count[side]; j++) {
      uint32_t id = moves[i]->after[side][j];
      if (brd_contains(above->before[1], count, id)) continue;
      if (merged.count == BR_STATE_ROWS || brd_contains(merged.ids, merged.count, id)) return 0;
      merged.ids[merged.count++] = id;
    }
  }
  if (merged.count < 2) return 0;
  *out = merged;
  return 1;
}

__declspec(dllexport) int fl26_join_br_career(const uint32_t* in, int n)
{
  if (!in || n != 2 + 2 * BRD_STATES || !in[0] || !in[1] || in[0] > 1022 ||
      in[1] > 1022 || in[0] == in[1]) return 0;
  br_federation_t next[BRD_STATES];
  for (int i = 0; i < BRD_STATES; i++) {
    uint32_t reg = in[2 + 2*i], quota = in[3 + 2*i];
    if (!reg || reg > 1022 || reg == in[0] || reg == in[1] ||
        quota != (i == 0 ? 4 : i < 9 ? 3 : 2)) return 0;
    for (int j = 0; j < i; j++) if (next[j].reg == reg) return 0;
    next[i] = (br_federation_t){(uint16_t)reg, (uint8_t)quota};
  }
  memcpy(br_federations, next, sizeof next);
  memset(br_fed_order, 0, sizeof br_fed_order);
  memset(br_cup_state_order, 0, sizeof br_cup_state_order);
  memset(br_cup_selective_place, 0, sizeof br_cup_selective_place);
  memset(br_cup_titles, 0, sizeof br_cup_titles);
  br_registry_reg = 0;
  br_registry_size = 0;
  memset(br_boot_order, 0, sizeof br_boot_order);
  memset(br_fed_games, 0, sizeof br_fed_games);
  memset(br_fed_regions, 0, sizeof br_fed_regions);
  memset(br_fed_selective, 0, sizeof br_fed_selective);
  memset(br_fed_selective_games, 0, sizeof br_fed_selective_games);
  memset(br_fed_selective_flags, 0, sizeof br_fed_selective_flags);
  memset(br_selective_order, 0, sizeof br_selective_order);
  br_top = (uint16_t)in[0]; br_second = (uint16_t)in[1];
  br_configured = 1;
  return BRD_STATES;
}

__declspec(dllexport) int fl26_join_br_fed_games(const uint32_t* in, int n)
{
  if (!br_configured || !in || n != BRD_STATES) return 0;
  for (int i = 0; i < n; i++) if (!(in[i] & 63) || in[i] & ~191u) return 0;
  for (int i = 0; i < n; i++) br_fed_games[i] = (uint8_t)in[i];
  return n;
}

__declspec(dllexport) int fl26_join_br_fed_regions(const uint32_t* in, int n)
{
  if (!br_configured || !in || n != BRD_STATES) return 0;
  for (int i = 0; i < n; i++) if (!in[i] || in[i] > 5) return 0;
  for (int i = 0; i < n; i++) br_fed_regions[i] = (uint8_t)in[i];
  return n;
}

__declspec(dllexport) int fl26_join_br_selective(const uint32_t* in, int n)
{
  if (!br_configured || !in || n < 3 || n > 3 * BRD_STATES || n % 3) return 0;
  uint16_t regs[BRD_STATES] = {0};
  uint8_t games[BRD_STATES] = {0}, flags[BRD_STATES] = {0};
  for (int p = 0; p < n; p += 3) {
    unsigned reg = in[p + 1], expected = in[p + 2];
    unsigned games_only = expected & 255u;

    if (!reg || (reg > 1022 && !fl27_new_league(reg)) || (games_only != 255 && (!(games_only & 63) || (games_only & 64))) ||
        (expected & ~2047u) || ((expected >> 8) & BR_SELECTIVE_NATIONAL_CUP_ONLY &&
                                expected != (BR_SELECTIVE_NATIONAL_CUP_ONLY << 8 | 255u))) return 0;
    int state = -1;
    for (int i = 0; i < BRD_STATES; i++) {
      if (br_federations[i].reg == in[p]) state = i;
      if (regs[i] == reg || br_federations[i].reg == reg) return 0;
    }
    if (state < 0 || regs[state]) return 0;
    regs[state] = (uint16_t)reg;
    games[state] = (uint8_t)expected;
    flags[state] = (uint8_t)(expected >> 8);
  }
  memcpy(br_fed_selective, regs, sizeof regs);
  memcpy(br_fed_selective_games, games, sizeof games);
  memcpy(br_fed_selective_flags, flags, sizeof flags);
  memset(br_selective_order, 0, sizeof br_selective_order);
  return n / 3;
}

__declspec(dllexport) int fl26_join_br_selective_result(const uint32_t* in, int n)
{
  if (!in || n < 4 || n > BR_STATE_ROWS + 2 || in[0] < 2027 || in[0] > 2999 ||
      !in[1] || !br_ids_valid(in + 2, n - 2)) return 0;
  for (int i = 0; i < BRD_STATES; i++) {
    if (br_fed_selective[i] != in[1]) continue;
    br_order_t* entry = &br_selective_order[i];
    if (entry->year > in[0]) return 0;
    entry->year = (uint16_t)in[0]; entry->size = (uint16_t)(n - 2);
    memcpy(entry->ids, in + 2, (size_t)(n - 2) * sizeof(uint32_t));
    return n - 2;
  }
  return 0;
}

__declspec(dllexport) int fl26_join_br_fed_result(const uint32_t* in, int n)
{
  if (!br_configured || !in || n < 4 || n > BR_STATE_ROWS + 2 ||
      in[0] < 2027 || in[0] > 2999 || !br_ids_valid(in + 2, (unsigned)n - 2)) return 0;
  for (int i = 0; i < BRD_STATES; i++)
    if (br_federations[i].reg == in[1] && n - 2 >= br_federations[i].quota) {
      br_order_t* dst = &br_fed_order[i];
      if (dst->year > in[0]) return 0;
      dst->year = (uint16_t)in[0]; dst->size = (uint16_t)(n - 2);
      memcpy(dst->ids, in + 2, (size_t)(n - 2) * sizeof(uint32_t));
      return n - 2;
    }
  return 0;
}

__declspec(dllexport) int fl26_join_br_ranking(const uint32_t* in, int n)
{
  if (!in || n < 2 || n > BR_RANK_MAX + 1 || in[0] < 2027 || in[0] > 2999 ||
      in[0] < br_ranking_year || !br_ids_valid(in + 1, (unsigned)n - 1)) return 0;
  memcpy(br_ranking, in + 1, (size_t)(n - 1) * sizeof(uint32_t));
  br_ranking_year = (uint16_t)in[0]; br_ranking_size = (uint16_t)(n - 1);
  return n - 1;
}

static unsigned br_opening_year;

__declspec(dllexport) int fl26_join_br_opening(const uint32_t* in, int n)
{
  if (!in || n != 1 || in[0] < 2026 || in[0] > 2998) return 0;
  br_opening_year = in[0];
  return 1;
}

__declspec(dllexport) int fl26_join_br_boot_field(const uint32_t* in, int n)
{
  if (!br_configured || !in || n < 2 || n > BR_STATE_ROWS + 1 ||
      !br_ids_valid(in + 1, (unsigned)n - 1)) return 0;
  for (int i = 0; i < BRD_STATES; i++) {
    if (br_federations[i].reg != in[0]) continue;
    br_boot_order[i].year = (uint16_t)(br_opening_year ? br_opening_year + 1 : 2027);
    br_boot_order[i].size = (uint16_t)(n - 1);
    memcpy(br_boot_order[i].ids, in + 1, (size_t)(n - 1) * sizeof(uint32_t));
    return n - 1;
  }
  return 0;
}

typedef int (*br_state_reader)(uint16_t reg, uint16_t year, unsigned games, uint32_t* ids);

static int br_frevo_feed(uint16_t year, br_state_reader read)
{
  uint32_t candidates[2 * BR_STATE_ROWS];
  if (read(br_frevo_top, year, 191, candidates) != 10 ||
      read(br_frevo_pool, year, 192, candidates + 10) != 4) return 0;
  br_state_move_t move = {.year = year, .reg = {br_frevo_top, 0}, .before_count = {10, 0}, .after_count = {10, 0}};
  if (!fl26_join_br_frevo_field(candidates, 14, move.after[0], BR_STATE_ROWS) ||
      read(br_frevo_top, year, 0, move.before[0]) != 10) return 0;
  br_state_move_t* slot = 0;
  for (int i = 0; i < BR_STATE_MOVES; i++) {
    if (!br_state_moves[i].year && !slot) slot = &br_state_moves[i];
    if (br_state_moves[i].reg[0] != br_frevo_top) continue;
    if (br_state_moves[i].reg[1] || br_state_moves[i].year > year) return 0;
    slot = &br_state_moves[i];
    break;
  }
  if (!slot) return 0;
  if (slot->year != year) *slot = move;
  return 1;
}

static int br_state_movers(const br_state_rule_t* rule,uint16_t year,br_state_reader read,uint32_t* out)
{
  uint32_t table[BR_STATE_ROWS];
  unsigned offset=0;
  for (unsigned side=0;side<2;side++) {
    uint16_t reg=side ? rule->up_table : rule->down_table;
    unsigned games=side ? rule->up_games : rule->down_games;
    unsigned count=side ? rule->up_count : rule->down_count;
    if (!count) continue;
    int n=read(reg,year,games,table);
    if (n<(int)count || n>BR_STATE_ROWS || !br_ids_valid(table,n)) return -1;
    for (unsigned j=0;j<count;j++) {
      unsigned rank=rule->ranks[side][j];
      if (!rank || rank>(unsigned)n) return -1;
      out[offset++]=table[rank-1];
    }
  }
  return (int)offset;
}

static int br_state_verify_paired(const br_state_move_t* move,br_state_reader read)
{
  if (!fl27_new_league(move->reg[0]) && !fl27_new_league(move->reg[1])) return 1;
  const br_state_rule_t* rule=0;
  for (unsigned j=0;j<BR_STATE_RULES;j++) {
    const br_state_rule_t* r=&br_state_rules[j];
    if (r->upper==move->reg[0] && r->lower==move->reg[1] && r->year<=move->year &&
        (!rule || r->year>rule->year)) rule=r;
  }
  uint32_t movers[2*BR_STATE_ROWS];
  if (!rule || br_state_movers(rule,move->year,read,movers)<0) return 0;
  unsigned n=rule->down_count+rule->up_count;
  for (unsigned j=0;j<n;j++) {
    unsigned side=j>=rule->down_count;
    if (!brd_contains(move->before[side],move->before_count[side],movers[j]) ||
        !brd_contains(move->after[1-side],move->after_count[1-side],movers[j])) return 0;
  }
  return 1;
}

static unsigned br_state_feed_rule(const br_state_rule_t* rule, br_state_reader read)
{
  uint32_t upper[BR_STATE_ROWS], lower[BR_STATE_ROWS];
  int upper_count = read(rule->upper, rule->year, 0, upper);
  if (upper_count < 2 || upper_count > BR_STATE_ROWS || !br_ids_valid(upper, upper_count)) return 0;
  unsigned result = 0;
  if (br_configured && rule->qualifier_table) {
    uint32_t qualifying[BR_STATE_ROWS + 2] = {rule->year, rule->upper};
    int n = read(rule->qualifier_table, rule->year, rule->qualifier_games, qualifying + 2);
    if (n >= 2 && n <= upper_count && br_ids_valid(qualifying + 2, n)) {
      int in_division = 1;
      for (int i = 0; i < n; i++) in_division &= brd_contains(upper, upper_count, qualifying[2 + i]);
      if (in_division && fl26_join_br_fed_result(qualifying, n + 2) == n) result |= 1;
    }
  }
  int lower_count = read(rule->lower, rule->year, 0, lower);
  if (lower_count < 2 || lower_count > BR_STATE_ROWS || !br_ids_valid(lower, lower_count)) return result;
  uint32_t move[8 + 4 * BR_STATE_ROWS] = {rule->year, rule->upper, rule->lower,
                                      upper_count, lower_count, rule->down_count,
                                      rule->up_count, rule->upper_size};
  int offset = 8;
  memcpy(move + offset, upper, upper_count * sizeof(uint32_t)); offset += upper_count;
  memcpy(move + offset, lower, lower_count * sizeof(uint32_t)); offset += lower_count;
  int movers=br_state_movers(rule,rule->year,read,move+offset);
  if (movers<0) return result;
  offset+=movers;
  if (fl26_join_br_state_result(move, offset)) result |= 2;
  return result;
}

#include "escolha.h"
static void logf(const char* fmt, ...);

static void br_selective_missing(const char* what, unsigned year, unsigned state)
{
  static uint16_t said[2][BRD_STATES];
  uint16_t* mark = &said[what[0] == 'C'][state];
  if (*mark == year) return;
  *mark = (uint16_t)year;
  logf("Brazil %u: selective cup %u (regulation %u) has no result -- %s goes by the state order",
       year, br_fed_selective[state], br_federations[state].reg, what);
}
static int br_make_field(unsigned year, const uint32_t* higher, unsigned num_higher,
                         const uint32_t* down, unsigned num_down, const uint32_t* last32,
                         uint32_t* result)
{
  if (!br_configured || !br_ranking_year || year < br_ranking_year) return 0;
  const sp_decision_t* choice=NULL;
  brd_state_t sources[BRD_STATES];
  for (int i = 0; i < BRD_STATES; i++) {
    const br_order_t* table = &br_fed_order[i];
    if (table->year != year) table = &br_boot_order[i];
    if (table->year != year) return 0;
    sources[i] = (brd_state_t){table->ids, table->size, br_federations[i].quota};
    if (br_fed_selective_flags[i] & BR_SELECTIVE_NATIONAL_CUP_ONLY) continue;
    const sp_decision_t* candidate=sp_choice(i,year);
    if(candidate) {
      if(!sp_available(candidate,higher,num_higher) || !sp_available(candidate,down,num_down) ||
         !sp_available(candidate,last32,32))return 0;
      sources[i].selective=&candidate->serie_d;sources[i].selective_count=1;choice=candidate;continue;
    }
    unsigned fallback_year = br_opening_year ? br_opening_year + 1 : 2027;
    if (br_fed_selective[i] && br_selective_order[i].year != year && year != fallback_year)
      br_selective_missing("Serie D place", year, (unsigned)i);
    if (br_fed_selective[i] && br_selective_order[i].year == year) {
      unsigned skip = br_fed_selective_flags[i] & 1;
      sources[i].selective = br_selective_order[i].ids + skip;
      sources[i].selective_count = br_selective_order[i].size - skip;
      sources[i].keep_league_champion = (br_fed_selective_flags[i] & 2) &&
        table->ids[0] == br_selective_order[i].ids[0];
    }
  }
  uint32_t temp[BRD_TEAMS];
  int count=brd_assemble(choice?temp:result,higher,num_higher,down,num_down,sources,last32,
                         br_ranking,br_ranking_size,br_fed_regions[0]?br_fed_regions:0);
  if(choice) {
    if(!sp_correct(choice,temp,count,0))return 0;
    memcpy(result,temp,sizeof temp);
  }
  return count;
}

__declspec(dllexport) int fl26_join_br_field(const uint32_t* in, int n, uint32_t* out, int cap)
{
  if (!in || !out || n < 35 || cap < BRD_TEAMS || in[1] > 68 ||
      (in[2] != 2 && in[2] != 6) || n != (int)(35 + in[1] + in[2])) return 0;
  return br_make_field(in[0], in + 3, in[1], in + 3 + in[1], in[2],
                       in + 3 + in[1] + in[2], out);
}
