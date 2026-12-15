typedef void (*br_result_list_fn)(uint16_t, vec_t*, uint16_t);
typedef void (*br_push_u32_fn)(vec_t*, const uint32_t*);

static int br_result_reg(uint16_t reg, int season)
{
  if (reg==COL_GROUPS) return co_opened() && brreg_owns_bracket(COL_FINAL,season);
  if (reg == METRO_REDUCIDO || reg==CH_TITULO || reg==CH_PERMANENCIA) return brreg_owns_bracket(reg, season);
  if ((!br_fixture_reg(reg) && !fl27_new_cup(reg)) || season < 1990 || season > 2200) return 0;
  uint8_t regs[BR_STATS_REG_CAP] = {0};
  for (int i = 0; i < g_br_catalog_count; i++) {
    if (br_stats_regs(g_br_catalog[i], (uint16_t)season, regs) && regs[fl27_reg_slot(reg)]) return 1;
  }
  return brreg_owns_bracket(reg, season);
}

static const unsigned char* br_result_context(void)
{
  const unsigned char* owner = ((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  const unsigned char* data = owner ? *(const unsigned char* const*)(owner + 0x50) : NULL;
  return data ? data + 0x35960 : NULL;
}

static uint16_t br_result_round(const unsigned char* match)
{
  return *(const uint16_t*)(match + 6) & 0xfff;
}

static int br_result_played(const unsigned char* match, uint16_t reg, uint16_t season, unsigned round)
{
  return (uint16_t)*(const uint32_t*)match != 0xffff && (match[7] & 0x40) &&
         *(const uint16_t*)(match + 4) == reg && *(const uint16_t*)(match + 8) == season &&
         br_result_round(match) == round;
}

static unsigned br_result_collect(const unsigned char* matches, uint32_t capacity,
                                  uint32_t* ids, unsigned limit, uint16_t reg, uint16_t season,
                                  unsigned round, uint16_t current, int knockout)
{
  if (!matches) return 0;
  uint32_t date = 0;
  if (knockout) {
    for (uint32_t i = 0; i < capacity; i++) {
      const unsigned char* match = matches + (size_t)i * MATCH_STRIDE;
      if (*(const uint16_t*)match != current || !br_result_played(match, reg, season, round)) continue;
      uint32_t candidate = *(const uint32_t*)(match + 8);
      if (date && date != candidate) return 0;
      date = candidate;
    }
    if (!date) return 0;
  }
  unsigned n = 0;
  for (uint32_t i = 0; i < capacity; i++) {
    const unsigned char* match = matches + (size_t)i * MATCH_STRIDE;
    if (!br_result_played(match, reg, season, round) ||
        (date && *(const uint32_t*)(match + 8) != date)) continue;
    uint32_t id = *(const uint32_t*)match;
    unsigned j = 0;
    while (j < n && ids[j] != id) j++;
    if (j != n) continue;
    if (n == limit) return 0;
    ids[n++] = id;
  }
  return n;
}

static unsigned br_result_ids(uint32_t* ids, unsigned limit, uint16_t reg, uint16_t season,
                              unsigned round, uint16_t current, int knockout)
{
  uint32_t capacity = 0;
  const unsigned char* matches = br_matches(&capacity);
  return br_result_collect(matches, capacity, ids, limit, reg, season, round, current, knockout);
}

static void br_league_day_results(uint16_t reg, vec_t* out, uint16_t day)
{
  const unsigned char* context = br_result_context();
  int year = orc_cal_year();
  if (context && out && *(const uint16_t*)(context + 0xa) == reg && br_result_reg(reg, year)) {
    uint32_t ids[64];
    unsigned round = *(const uint32_t*)(context + 0x10);
    int knockout = br_cp_of(reg) >= CP_BR_BASE;
    unsigned n = br_result_ids(ids, 64, reg, (uint16_t)year, round, *(const uint16_t*)(context + 8), knockout);
    if (n) {
      br_push_u32_fn push = (br_push_u32_fn)(uintptr_t)(g_base + 0x47be40);
      out->e = out->b;
      for (unsigned i = 0; i < n; i++) push(out, ids + i);
      static unsigned logged;
      if (logged++ < 12) logf("Brazil results: league %u round %u, %u actual fixtures", reg, round, n);
      return;
    }
  }
  ((br_result_list_fn)(uintptr_t)(g_base + 0x1510bd0))(reg, out, day);
}

static void br_knockout_day_results(vec_t* out, const vec_t* native)
{
  typedef void (*copy_fn)(vec_t*, const vec_t*);
  copy_fn copy = (copy_fn)(uintptr_t)(g_base + 0xaf85c0);
  const unsigned char* context = br_result_context();
  if (context) {
    uint16_t reg = *(const uint16_t*)(context + 0xa);
    int year = orc_cal_year();
    if (br_result_reg(reg, year)) {
      uint32_t ids[16];
      unsigned round = *(const uint32_t*)(context + 0x10);
      unsigned n = br_result_ids(ids, 16, reg, (uint16_t)year, round, *(const uint16_t*)(context + 8), 1);
      if (n) {
        struct { uint32_t slot, id; } rows[16];
        for (unsigned i = 0; i < n; i++) {
          rows[i].slot = i;
          rows[i].id = ids[i];
        }
        vec_t fixtures = {(unsigned char*)rows, (unsigned char*)(rows + n), (unsigned char*)(rows + n)};
        copy(out, &fixtures);

        if (native->b && native->e - native->b >= 8) {
          uint32_t current = *(const uint16_t*)(context + 8);
          for (unsigned i = 0; i < n; i++) if ((uint16_t)ids[i] == current) {
            *(uint32_t*)(native->b + 4) = ids[i];
            break;
          }
        }
        static unsigned logged;
        if (logged++ < 12) logf("Brazil results: knockout %u round %u, %u actual fixtures", reg, round, n);
        return;
      }
    }
  }
  copy(out, native);
}

static void br_club_strip(vec_t* out, uint32_t packed_date)
{
  typedef void (*strip_fn)(vec_t*, uint32_t);
  strip_fn native = (strip_fn)(uintptr_t)(g_base + 0x157b300);
  const unsigned char* block = br_blk();
  uint32_t capacity;
  const unsigned char* matches = br_matches(&capacity);
  const uint16_t year = (uint16_t)packed_date;
  const uint16_t date = ((packed_date >> 16) & 0xff) * 32 + (packed_date >> 24);
  const uint32_t club = block ? *(const uint32_t*)(block + USER_CLUB_OFF) >> 14 : 0;
  if (!matches || !brcup_team(club) || !date || year < 1990 || year > 2200) {
    native(out, packed_date);
    return;
  }
  uint32_t past_id = 0, next_id[4] = {0};
  uint16_t past_date = 0, next_date[4] = {0};
  unsigned future = 0;
  for (uint32_t i = 0; i < capacity; i++) {
    const unsigned char* match = matches + (size_t)i * MATCH_STRIDE;
    uint32_t id = *(const uint32_t*)match;
    if ((uint16_t)id == 0xffff || *(const uint16_t*)(match + 8) != year) continue;
    unsigned home = *(const uint32_t*)(match + 0x14) >> 14, away = *(const uint32_t*)(match + 0x18) >> 14;
    if ((home != club && away != club) || !home || !away || home == away ||
        home >= 0x3ffff || away >= 0x3ffff) continue;
    uint16_t when = (unsigned)match[10] * 32 + match[11];
    if (!match[10] || match[10] > 12 || !match[11] || match[11] > 31) continue;
    if (match[7] & 0x40) {
      if (when <= date && (!past_date || when > past_date)) { past_date = when; past_id = id; }
    } else if (when >= date) {
      unsigned j = 0;
      while (j < future && next_date[j] <= when && next_id[j] != id) j++;
      if (j >= 4 || (j < future && next_id[j] == id)) continue;
      if (future < 4) future++;
      for (unsigned k = future - 1; k > j; k--) {
        next_id[k] = next_id[k - 1];
        next_date[k] = next_date[k - 1];
      }
      next_id[j] = id;
      next_date[j] = when;
    }
  }
  if (!past_date && !future) {
    native(out, packed_date);
    return;
  }
  br_push_u32_fn push = (br_push_u32_fn)(uintptr_t)(g_base + 0x47be40);
  if (past_date) push(out, &past_id);
  for (unsigned i = 0; i < future && i + (past_date != 0) < 4; i++) push(out, next_id + i);
}

static uint32_t br_strip_card(void* card, const vec_t* matches, unsigned index)
{
  const uint32_t* ids = (const uint32_t*)matches->b;
  int visible = ids && matches->e >= matches->b && index < (size_t)(matches->e - matches->b) / sizeof(*ids);
  if (card) ((void(*)(void*, unsigned, unsigned))(uintptr_t)(g_base + 0xe4c240))(card, visible, 2);
  return visible ? ids[index] : UINT32_MAX;
}

static int br_strip_install(uint64_t base)
{
  unsigned char* site = (unsigned char*)(uintptr_t)(base + 0xcd6a18);
  static const unsigned char guard_tail[] = {0,0,0,0,0,0,0,0};
  if (site[0] != 0xe9 || memcmp(site + 5, guard_tail, sizeof guard_tail)) return 1;
  int32_t previous;
  memcpy(&previous, site + 1, sizeof previous);
  if (0xcd6a1d + (int64_t)previous != 0x252e8e0) return 1;
  unsigned char* stub = near_alloc(base);
  if (!stub) return 1;
  unsigned char code[] = {
    0,0,0,
    0,0,0,0,0,
    0,0,0,0,0,
    0,0,0,0,0,0,0,0,0,0,
    0,0, 0,0,0,
    0,0,
    0,0,
    0,0,0,0,0,0,0,0,0,0,0,0,0,0,
    0,0,0,0,0,0,0,0,0,0,0,0,0,0
  };
  uint64_t handler = (uint64_t)(uintptr_t)br_strip_card;
  uint64_t draw = base + 0xcd6a25, skip = base + 0xcd6ead;
  memcpy(code + 15, &handler, sizeof handler);
  memcpy(code + 38, &draw, sizeof draw);
  memcpy(code + 52, &skip, sizeof skip);
  memcpy(stub, code, sizeof code);
  FlushInstructionCache(GetCurrentProcess(), stub, sizeof code);
  int64_t delta = (intptr_t)stub - (intptr_t)(site + 5);
  DWORD saved;
  if (delta < INT32_MIN || delta > INT32_MAX || !VirtualProtect(site, 5, PAGE_EXECUTE_READWRITE, &saved)) {
    VirtualFree(stub, 0, MEM_RELEASE);
    return 1;
  }
  int32_t relative = (int32_t)delta;
  memcpy(site + 1, &relative, sizeof relative);
  VirtualProtect(site, 5, saved, &saved);
  FlushInstructionCache(GetCurrentProcess(), site, 5);
  return 0;
}

static int br_panel_widen(uint64_t base, unsigned rva, const char* stock, const char* full, size_t size)
{
  unsigned char* site = (unsigned char*)(uintptr_t)(base + rva);
  if (!memcmp(site, full, size)) return 0;
  if (memcmp(site, stock, size)) return 1;
  DWORD previous;
  if (!VirtualProtect(site, size, PAGE_EXECUTE_READWRITE, &previous)) return 1;
  memcpy(site, full, size);
  VirtualProtect(site, size, previous, &previous);
  FlushInstructionCache(GetCurrentProcess(), site, size);
  return 0;
}
