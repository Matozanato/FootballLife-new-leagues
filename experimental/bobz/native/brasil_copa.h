/* Copa do Brasil 128: native round records and match maker, as in the PR's
   Série D and Carabao engines. Each record contains at most 16 ties. */

#define BRCUP_PHASES 9
#define BRCUP_ENTRANTS 128
static const uint8_t brcup_field[BRCUP_PHASES] = {36, 84, 48, 24, 32, 16, 8, 4, 2};
static const uint8_t brcup_entries[BRCUP_PHASES] = {36, 66, 6, 0, 20, 0, 0, 0, 0};
#define BRCUP_MAX_FIELD 84
typedef struct {
  uint16_t reg, year, first_season, season, last_day, day[BRCUP_PHASES][4];
  uint32_t ids[BRCUP_ENTRANTS];
  uint32_t ranking[BRCUP_ENTRANTS];
  uint32_t draw[BRCUP_PHASES - 1][BRCUP_MAX_FIELD];
  uint8_t route[BRCUP_PHASES - 1][BRCUP_MAX_FIELD];
  int ready, takeover, registering, opened, finished, campo_anterior;
} brcup_t;
static brcup_t brcup;
typedef struct {
  uint32_t version, year, ids[BRCUP_ENTRANTS], ranks[BRCUP_ENTRANTS];
  uint64_t pyramid;
} brcup_edition_t;
static brcup_edition_t brcup_earned;
__declspec(dllexport) int fl26_swiss_brcup(const uint32_t* v, int n)
{
  const int dated_fields = 2 + 4 * BRCUP_PHASES;
  if (!v || (n != dated_fields && n != dated_fields + 1) || !v[0] || v[0] > 1022 ||
      v[1] < 2027 || v[1] > 2999) return 0;
  brcup_t config = {0};
  config.reg = (uint16_t)v[0];
  config.year = (uint16_t)v[1];
  uint32_t first_season = n > dated_fields ? v[dated_fields] : v[1];
  if (first_season < 2026 || first_season > v[1]) return 0;
  config.first_season = (uint16_t)first_season;
  unsigned last = 0;
  for (int r = 0; r < BRCUP_PHASES; r++) {
    int slots = r == 4 || r == 5 ? 4 : r == 6 || r == 7 ? 2 : 1;
    for (int j = 0; j < 4; j++) {
      unsigned day = v[2 + 4 * r + j];
      if (j >= slots) { if (day) return 0; continue; }
      if (day <= last || day >= 365) return 0;
      config.day[r][j] = (uint16_t)day;
      last = day;
    }
  }
  brcup = config;
  return BRCUP_PHASES;
}

static int brcup_team(uint32_t id) { return id > 0 && id < 0x3ffffu; }

/* IDs preordered by qualification phase, with the first draw in pair order. */
__declspec(dllexport) int fl26_swiss_brcup_seed(const uint32_t* v, int n)
{
  if (!v || !brcup.reg || n != BRCUP_ENTRANTS + 1 || v[0] != brcup.year || brcup.takeover) return 0;
  for (int i = 0; i < BRCUP_ENTRANTS; i++) {
    if (!brcup_team(v[i + 1])) return 0;
    for (int j = 0; j < i; j++) if (v[i + 1] == v[j + 1]) return 0;
  }
  memcpy(brcup.ids, v + 1, sizeof brcup.ids);
  brcup.ready = 1;
  return BRCUP_ENTRANTS;
}

typedef struct { uint32_t team, rank; int champion; } brcup_state_t;

static int brcup_has(const uint32_t* ids, unsigned n, uint32_t id)
{
  for (unsigned i = 0; i < n; i++) if (ids[i] == id) return 1;
  return 0;
}
__declspec(dllexport) int fl26_swiss_brcup_draw(const uint32_t* in, int n)
{
  if (!in || n < 4 || !brcup.reg || in[0] != brcup.year ||
      in[1] < 2 || in[1] > BRCUP_PHASES) return 0;
  unsigned phase = in[1] - 1, size = brcup_field[phase];
  if (n != (int)size + 2) return 0;
  uint32_t* row = brcup.draw[phase - 1];
  if (row[0])
    return memcmp(row, in + 2, size * sizeof(uint32_t)) ? 0 : (int)size;
  for (unsigned i = 0; i < size; i++)
    if (!brcup_team(in[i + 2]) || brcup_has(in + 2, i, in[i + 2])) return 0;
  memcpy(row, in + 2, size * sizeof(uint32_t));
  return (int)size;
}

/* A bracket ordered by source positions can be configured before the
   matches are played. Its first positions refer to previous winners;
   the remaining positions are the clubs entering at this phase. */
__declspec(dllexport) int fl26_swiss_brcup_route(const uint32_t* in, int n)
{
  if (!in || n < 4 || !brcup.reg || in[0] != brcup.year || brcup.takeover ||
      in[1] < 2 || in[1] > BRCUP_PHASES) return 0;
  unsigned phase = in[1] - 1, size = brcup_field[phase];
  if (n != (int)size + 2) return 0;
  for (unsigned i = 0; i < size; i++)
    if (!in[2 + i] || in[2 + i] > size || brcup_has(in + 2, i, in[2 + i])) return 0;
  uint8_t* route = brcup.route[phase - 1];
  for (unsigned i = 0; i < size; i++) route[i] = (uint8_t)in[2 + i];
  return (int)size;
}

/* The fifth phase separates its current entrants into two RNC blocks. */
__declspec(dllexport) int fl26_swiss_brcup_rnc(const uint32_t* in, int n)
{
  if (!in || n != BRCUP_ENTRANTS + 1 || !brcup.ready || brcup.takeover || in[0] != brcup.year) return 0;
  for (unsigned i = 0; i < BRCUP_ENTRANTS; i++)
    if (!brcup_has(brcup.ids, BRCUP_ENTRANTS, in[1 + i]) || brcup_has(in + 1, i, in[1 + i])) return 0;
  memcpy(brcup.ranking, in + 1, sizeof brcup.ranking);
  return BRCUP_ENTRANTS;
}

/* Claim the native regulation only after every phase has a draw source. */
__declspec(dllexport) int fl26_swiss_brcup_takeover(const uint32_t* in, int n)
{
  if (!in || n != 2 || !brcup.ready || in[0] != brcup.reg || in[1] != brcup.year) return 0;
  for (unsigned phase = 0; phase < BRCUP_PHASES - 1; phase++)
    if (!brcup.route[phase][0] && !brcup.draw[phase][0]) return 0;
  brcup.takeover = 1;
  return BRCUP_ENTRANTS;
}
static int brcup_pair_order(unsigned phase, uint32_t* field, unsigned n)
{
  if (!phase) return 1;
  const uint32_t* draw = brcup.draw[phase - 1];
  const uint8_t* route = brcup.route[phase - 1];
  uint32_t sorted[BRCUP_MAX_FIELD];
  if (draw[0]) {
    for (unsigned i = 0; i < n; i++) {
      unsigned j = 0;
      while (j < n && (field[j] >> 14) != draw[i]) j++;
      if (j == n) return 0;
      sorted[i] = field[j];
    }
  } else if (route[0]) {
    uint32_t by_rank[BRCUP_MAX_FIELD];
    const uint32_t* source = field;
    if (phase == 4 && brcup.ranking[0]) {
      unsigned count = 0;
      const uint32_t* ranking = brcup.season>brcup.first_season && brcup_earned.year==brcup.season?brcup_earned.ranks:
                                brcup.ranking;
      for (unsigned i = 0; i < BRCUP_ENTRANTS; i++)
        for (unsigned j = 0; j < n; j++)
          if ((field[j] >> 14) == ranking[i]) by_rank[count++] = field[j];
      if (count != n) return 0;
      source = by_rank;
    }
    for (unsigned i = 0; i < n; i++) sorted[i] = source[route[i] - 1];
  } else return 0;
  memcpy(field, sorted, n * sizeof(uint32_t));
  return 1;
}

/* The dated REC chooses the 27 orders and quotas, six direct routes, and
   the ranking. This calculation admits each club once and returns the field
   in phase order. A separate validated draw supplies the game seed. */
__declspec(dllexport) int fl26_swiss_brcup_qualify(const uint32_t* in, int n, uint32_t* out, int cap)
{
  if (!in || !out || n < 28 || cap < BRCUP_ENTRANTS) return 0;
  const uint32_t* cursor = in + 20;
  const uint32_t* end = in + n;
  uint32_t used[BRCUP_ENTRANTS];
  unsigned nu = 0;
  for (unsigned i = 0; i < 20; i++) {
    if (!brcup_team(in[i]) || brcup_has(used, nu, in[i])) return 0;
    used[nu++] = in[i];
  }
  for (int route = 0; route < 6; route++) {
    if (cursor == end) return 0;
    unsigned count = *cursor++;
    if (!count || count > (unsigned)(end - cursor)) return 0;
    uint32_t chosen = 0;
    for (unsigned i = 0; i < count; i++) {
      if (!brcup_team(cursor[i])) return 0;
      if (!chosen && !brcup_has(used, nu, cursor[i])) chosen = cursor[i];
    }
    if (!chosen) return 0;
    used[nu++] = chosen;
    cursor += count;
  }
  brcup_state_t states[102];
  unsigned count_states = 0, owed = 0;
  /* G-32: a state that cannot fill its quota (order missing or short, clubs already in, a bad id) leaves those
     places to the national ranking, taken after every state; it no longer empties the whole Cup. */
  for (int s = 0; s < 27; s++) {
    if (end - cursor < 2) return 0;
    unsigned rule = *cursor++, quota = rule & ~0x100u, count = *cursor++;
    unsigned elite_quota = quota - ((rule & 0x100u) != 0);
    if (quota < 3 || quota > 6 || count > (unsigned)(end - cursor) ||
        quota > 102 - count_states - owed) return 0;
    unsigned admitted = 0;
    for (unsigned i = 0; i < count && admitted < elite_quota; i++) {
      uint32_t chosen = cursor[i];
      if (!brcup_team(chosen) || brcup_has(used, nu, chosen)) continue;
      used[nu++] = chosen;
      states[count_states++] = (brcup_state_t){chosen, 0, i == 0};
      admitted++;
    }
    cursor += count;
    if (rule & 0x100u) {
      if (cursor == end) return 0;
      unsigned candidates = *cursor++, cup_place = admitted + 1;
      if (!candidates || candidates > (unsigned)(end-cursor)) return 0;
      for (unsigned i = 0; i < candidates; i++) {
        if (admitted == cup_place || !brcup_team(cursor[i]) || brcup_has(used, nu, cursor[i])) continue;
        used[nu++] = cursor[i];
        states[count_states++] = (brcup_state_t){cursor[i], 0, 0};
        admitted++;
      }
      cursor += candidates;
    }
    owed += quota - admitted;
  }
  if (count_states + owed != 102 || cursor == end) return 0;
  unsigned ranks = *cursor++;
  if (!ranks || ranks != (unsigned)(end - cursor)) return 0;
  for (unsigned i = 0; i < ranks; i++)
    if (!brcup_team(cursor[i]) || brcup_has(cursor, i, cursor[i])) return 0;
  if (owed) fprintf(stderr, "Brazil Cup: %u state place(s) with no club -- taken by the national ranking", owed);
  for (unsigned i = 0; i < ranks && owed; i++) {
    if (brcup_has(used, nu, cursor[i])) continue;
    used[nu++] = cursor[i];
    states[count_states++] = (brcup_state_t){cursor[i], 0, 0};
    owed--;
  }
  if (owed || count_states != 102 || nu != BRCUP_ENTRANTS) return 0;
  for (unsigned i = 0; i < count_states; i++) {
    while (states[i].rank < ranks && cursor[states[i].rank] != states[i].team) states[i].rank++;
  }
  for (unsigned i = 1; i < count_states; i++) {
    brcup_state_t entry = states[i];
    unsigned j = i;
    while (j && (entry.champion > states[j - 1].champion ||
                 (entry.champion == states[j - 1].champion && entry.rank < states[j - 1].rank))) {
      states[j] = states[j - 1];
      j--;
    }
    states[j] = entry;
  }
  for (unsigned i = 0; i < 36; i++) out[i] = states[66 + i].team;
  for (unsigned i = 0; i < 66; i++) out[36 + i] = states[i].team;
  memcpy(out + 102, used + 20, 6 * sizeof(uint32_t));
  memcpy(out + 108, used, 20 * sizeof(uint32_t));
  return BRCUP_ENTRANTS;
}
