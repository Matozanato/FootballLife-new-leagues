#define BR_STATS_BUCKETS 8192
#define BR_MATCH_PLAYERS 17
#define BR_MATCH_PLAYER_START 0x24
#define BR_MATCH_PLAYER_STRIDE 0x10

typedef struct {
  uint32_t handle_lo, player, club, place, value;
} br_rank_row;

typedef struct {
  br_rank_row row;
  unsigned date;
} br_stat_entry;

typedef struct {
  br_rank_row row[RANK_ROWS];
  uint32_t count;
} br_rank_list;

static _Thread_local br_stat_entry br_stats_entries[BR_STATS_BUCKETS];
static _Thread_local br_rank_list br_stats_lists[2];

static int br_stats_regs(uint16_t host, uint16_t season, uint8_t regs[BR_STATS_REG_CAP])
{
  int found = 0;
  for (int i = 0; i < g_br_catalog_count && !found; i++) found = g_br_catalog[i] == host;
  for (int i = 0; i < g_nlph && !found; i++) {
    if (g_lph[i].reg != host) continue;
    for (int j = 0; j < g_br_catalog_count && !found; j++) found = g_br_catalog[j] == g_lph[i].host;
  }
  if (!br_fixture_reg(host) || !found || season < 1990 || season > 2200) return 0;
  regs[fl27_reg_slot(host)] = 1;
  for (int i = 0; i < g_nlph; i++) {
    uint16_t reg = g_lph[i].reg;
    if (g_lph[i].host == host && reg && reg < 1023) regs[fl27_reg_slot(reg)] = 1;
  }
  for (int i = 0; i < brreg_count; i++) {
    const brreg_t* definition = &brreg[i];
    uint16_t reg = definition->cup;
    if (definition->league != host || !brreg_in_year(definition, season)) continue;
    if ((definition->active == 1 || definition->active == BRREG_STATE) && (br_fixture_reg(reg) || fl27_new_cup(reg)))
      regs[fl27_reg_slot(reg)] = 1;
  }
  return 1;
}

static int br_stats_record(uint32_t low, uint32_t player, uint32_t club, unsigned date, unsigned value)
{
  unsigned pos = (player * 2654435761u) & (BR_STATS_BUCKETS - 1);
  for (unsigned attempt = 0; attempt < BR_STATS_BUCKETS; attempt++) {
    br_stat_entry* entry = &br_stats_entries[pos];
    if (!entry->row.player || entry->row.player == player) {
      if (!entry->row.player || date >= entry->date) {
        entry->row.handle_lo = low;
        entry->row.player = player;
        entry->row.club = club;
        entry->date = date;
      }
      entry->row.value += value;
      return 1;
    }
    pos = (pos + 1) & (BR_STATS_BUCKETS - 1);
  }
  return 0;
}

static void br_stats_insert(br_rank_list* list, br_rank_row row)
{
  unsigned slot = list->count;
  if (slot == RANK_ROWS) {
    slot--;
    if (list->row[slot].value > row.value ||
        (list->row[slot].value == row.value && list->row[slot].player < row.player)) return;
  } else list->count++;
  while (slot && (list->row[slot - 1].value < row.value ||
         (list->row[slot - 1].value == row.value && list->row[slot - 1].player > row.player))) {
    list->row[slot] = list->row[slot - 1];
    slot--;
  }
  list->row[slot] = row;
}

static br_rank_list* br_stats_from_matches(uint16_t reg, uint16_t season, int assists)
{
  uint8_t regs[BR_STATS_REG_CAP] = {0};
  if (!br_stats_regs(reg, season, regs)) return NULL;
  uint32_t capacity;
  const unsigned char* matches = br_matches(&capacity);
  if (!matches) return NULL;
  memset(br_stats_entries, 0, sizeof br_stats_entries);
  unsigned played = 0;
  for (uint32_t i = 0; i < capacity; i++) {
    const unsigned char* match = matches + (size_t)i * MATCH_STRIDE;
    if (*(const uint16_t*)match == 0xffff || !(match[7] & 0x40) ||
        *(const uint16_t*)(match + 8) != season) continue;
    unsigned regulation = *(const uint16_t*)(match + 4);
    regulation = fl27_reg_slot(regulation);
    if (regulation >= sizeof regs || !regs[regulation]) continue;
    played++;
    unsigned date = (unsigned)match[10] * 32 + match[11];
    for (unsigned side = 0; side < 2; side++) {
      uint32_t club = *(const uint32_t*)(match + 0x14 + side * 4);
      if (!brcup_team(club >> 14)) continue;
      const unsigned char* row = match + BR_MATCH_PLAYER_START +
                                 side * BR_MATCH_PLAYERS * BR_MATCH_PLAYER_STRIDE;
      for (unsigned j = 0; j < BR_MATCH_PLAYERS; j++, row += BR_MATCH_PLAYER_STRIDE) {
        uint32_t player = *(const uint32_t*)(row + 4);
        unsigned value = row[8 + assists];
        if (!value || !player || player == UINT32_MAX) continue;
        if (!br_stats_record(*(const uint32_t*)row, player, club, date, value)) return NULL;
      }
    }
  }
  if (!played) return NULL;
  br_rank_list* list = &br_stats_lists[assists];
  memset(list, 0, sizeof *list);
  for (unsigned i = 0; i < BR_STATS_BUCKETS; i++) {
    br_rank_row row = br_stats_entries[i].row;
    if (row.value) br_stats_insert(list, row);
  }
  for (unsigned i = 0; i < list->count; i++)
    list->row[i].place = i && list->row[i - 1].value == list->row[i].value ? list->row[i - 1].place : i + 1;
  return list;
}

static unsigned char* br_rank_display(uint64_t reg, uint64_t key, uint64_t assists)
{
  uint16_t year = (uint16_t)key;
  if (year == 0xffff || !year) year = (uint16_t)orc_cal_year();
  br_rank_list* list = br_stats_from_matches((uint16_t)reg, year, (assists & 0xff) != 0);
  if (list && list->count) return (unsigned char*)list;
  return ((rank_fn)(uintptr_t)(g_base + RANK_RVA))(reg, key, assists);
}

static unsigned char* br_rank_awards(uint16_t reg, int assists, unsigned original)
{
  unsigned char* record = get_rec(reg);
  uint16_t season = record ? *(const uint16_t*)(record + 0x2fc) : 0xffff;
  if (season == 0xffff || !season) season = (uint16_t)orc_cal_year();
  br_rank_list* list = br_stats_from_matches(reg, season, assists);
  if (list && list->count) return (unsigned char*)list;
  return ((unsigned char*(*)(uint16_t))(uintptr_t)(g_base + original))(reg);
}

static unsigned char* br_award_goals(uint16_t reg)
{
  return br_rank_awards(reg, 0, 0x157c5f0);
}

static unsigned char* br_award_assists(uint16_t reg)
{
  return br_rank_awards(reg, 1, 0x157c5e0);
}

#define BR_AWARD_COUNT 92
#define BR_AWARD_SIZE 20
#define BR_AWARD_NATIVE_RVA 0x157c530
#define BR_AWARD_RECORD_SIZE 0x748

static int br_award_final(uint16_t reg, uint16_t season)
{
  if (reg == AUF_DIV_D || reg == AUF_PLAYOFF_D) {
    uint32_t winner;
    return auf_d_promoted(season,&winner);
  }
  if (g_br_catalog_count >= 4) {
    if (reg == g_br_catalog[2] && g_cq.on) return br_round_complete(g_cq.freg, 0x35, season, 1, 1);
    if (reg == g_br_catalog[3] && g_sd.on) return br_round_complete(g_sd.reg, 0x35, season, 1, 1);
  }
  for (int i = 0; i < brreg_count; i++) {
    const brreg_t* definition = &brreg[i];
    if ((definition->league != reg || definition->active != BRREG_STATE) && definition->cup != reg) continue;
    if (!definition->nphases || !brreg_in_year(definition, season)) continue;
    int final = definition->nphases - 1;
    const brreg_phase_t* phase = &definition->phases[final];
    return br_round_complete(definition->cup, brreg_phase_kind(definition, final),
                             season, phase->count, phase->second != 0);
  }
  return -1;
}

static unsigned char* br_awards_display(uint16_t reg, uint16_t season)
{
  typedef unsigned char* (*awards_fn)(uint16_t, uint16_t);
  unsigned char* native = ((awards_fn)(uintptr_t)(g_base + BR_AWARD_NATIVE_RVA))(reg, season);
  if (season == 0xffff || !season) season = (uint16_t)orc_cal_year();
  uint8_t eligible[BR_STATS_REG_CAP] = {0};
  if (!br_stats_regs(reg, season, eligible)) return native;
  int final = br_award_final(reg, season);
  if (!final || (!native && final < 0)) return native;

  static _Thread_local unsigned char copy[BR_AWARD_RECORD_SIZE];
  if (native) memcpy(copy, native, sizeof copy);
  else {
    memset(copy, 0, sizeof copy);
    ((void(*)(void*))(uintptr_t)(g_base + 0xafc3b0))(copy);
    *(uint16_t*)copy = reg;
  }
  int written = 0;
  for (unsigned assists = 0; assists < 2; assists++) {
    const br_rank_list* list = br_stats_from_matches(reg, season, assists);
    if (!list || !list->count) continue;
    const br_rank_row* winner = &list->row[0];
    unsigned kind = assists + 1;

    unsigned char* slot = NULL;
    for (unsigned i = 0; i < BR_AWARD_COUNT; i++) {
      unsigned char* entry = copy + 4 + i * BR_AWARD_SIZE;
      if (*(uint32_t*)entry == kind) {
        if (*(uint16_t*)(entry + 16) == season)
          for (unsigned j = 0; j < list->count && list->row[j].place == 1; j++)
            if (list->row[j].player == *(uint32_t*)(entry + 8)) winner = &list->row[j];
        *(uint32_t*)entry = 0xe;
      }
      if (!slot && *(uint32_t*)entry == 0xe) slot = entry;
    }
    if (!slot) continue;
    *(uint32_t*)slot = kind;
    *(uint32_t*)(slot + 4) = winner->handle_lo;
    *(uint32_t*)(slot + 8) = winner->player;
    *(uint32_t*)(slot + 12) = winner->club;
    *(uint16_t*)(slot + 16) = season;
    *(uint16_t*)(slot + 18) = (uint16_t)winner->value;
    written++;
  }
  return written ? copy : native;
}

static void br_stats_menu(ci_vec_t* menu, uint16_t reg)
{
  if (!menu || !menu->b || menu->e <= menu->b) return;
  unsigned char* record = get_rec(reg);
  if (!record) return;
  uint16_t year = *(const uint16_t*)(record + 0x2fc);
  if (year == 0xffff || !year) year = (uint16_t)orc_cal_year();
  for (ci_item_t* item = menu->b; item < menu->e; item++) {
    if (item->type == 0xa) {
      if (!item->en && br_award_final(reg, year) == 1 && br_awards_display(reg, year)) item->en = 1;
      continue;
    }
    if (item->en || (item->type != 7 && item->type != 8)) continue;
    br_rank_list* list = br_stats_from_matches(reg, year, item->type == 8);
    if (list && list->count) item->en = 1;
  }
}
