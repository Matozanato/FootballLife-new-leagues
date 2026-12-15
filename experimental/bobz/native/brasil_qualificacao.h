/* Série D field selection by eligibility order. Entries use the persistent
   club ID and provide full state lists with replacement candidates. */
#define BRD_TEAMS 96
#define BRD_STATES 27
#define BR_STATE_ROWS 48
typedef struct {
  const uint32_t* ranked;
  unsigned count, quota;
  const uint32_t* selective;
  unsigned selective_count;
  unsigned keep_league_champion;
} brd_state_t;

static int brd_contains(const uint32_t* ids, unsigned n, uint32_t club)
{
  for (unsigned i = 0; i < n; i++) if (ids[i] == club) return 1;
  return 0;
}

static int br_ids_valid(const uint32_t* ids, unsigned count)
{
  for (unsigned i = 0; i < count; i++)
    if (!ids[i] || ids[i] > 0x3ffffu || brd_contains(ids, i, ids[i])) return 0;
  return 1;
}

/* All clubs with complete standings and all crossing results must be known
   before either division's membership is published. */
__declspec(dllexport) int fl26_join_brstate_move(const uint32_t* v, int n, uint32_t* out, int cap)
{
  if (!v || !out || n < 5 || cap < 4) return 0;
  unsigned upper = v[0], lower = v[1], down = v[2], up = v[3], want = v[4];
  if (upper < 2 || upper > BR_STATE_ROWS || lower < 2 || lower > BR_STATE_ROWS ||
      down >= upper || up > lower || upper + lower + 2 > (unsigned)cap ||
      upper - down + up != want || want > BR_STATE_ROWS || lower - up + down > BR_STATE_ROWS ||
      n != (int)(5 + upper + lower + down + up)) return 0;
  const uint32_t* a = v + 5;
  const uint32_t* b = a + upper;
  const uint32_t* relegated = b + lower;
  const uint32_t* promoted = relegated + down;
  if (!br_ids_valid(a, upper + lower) || !br_ids_valid(relegated, down) || !br_ids_valid(promoted, up)) return 0;
  for (unsigned i = 0; i < down; i++) if (!brd_contains(a, upper, relegated[i])) return 0;
  for (unsigned i = 0; i < up; i++) if (!brd_contains(b, lower, promoted[i])) return 0;
  unsigned k = 0;
  out[k++] = want;
  out[k++] = lower - up + down;
  for (unsigned i = 0; i < upper; i++) if (!brd_contains(relegated, down, a[i])) out[k++] = a[i];
  for (unsigned i = 0; i < up; i++) out[k++] = promoted[i];
  for (unsigned i = 0; i < lower; i++) if (!brd_contains(promoted, up, b[i])) out[k++] = b[i];
  for (unsigned i = 0; i < down; i++) out[k++] = relegated[i];
  return (int)k;
}

static int brd_add(uint32_t* field, unsigned* n, uint32_t club, const uint32_t* blocked, unsigned nb)
{
  if (!club || club > 0x3ffffu || *n >= BRD_TEAMS || brd_contains(field, *n, club) ||
      brd_contains(blocked, nb, club)) return 0;
  field[(*n)++] = club;
  return 1;
}

static int brd_assemble(uint32_t out[BRD_TEAMS], const uint32_t* excluded, unsigned excluded_count,
                       const uint32_t* down, unsigned down_count, const brd_state_t* states,
                       const uint32_t* last32, const uint32_t* national, unsigned national_count,
                       const uint8_t* regions)
{
  uint32_t selected[BRD_TEAMS];
  uint8_t missing[BRD_STATES] = {0};
  unsigned count = 0, total_quota = 0;
  if ((down_count != 2 && down_count != 6) || !br_ids_valid(excluded, excluded_count) ||
      !br_ids_valid(last32, 32)) return 0;
  for (unsigned i = 0; i < down_count; i++)
    if (!brd_add(selected, &count, down[i], excluded, excluded_count)) return 0;
  for (unsigned s = 0; s < BRD_STATES; s++) {
    unsigned quota = states[s].quota, admitted = 0;
    if (quota < 2 || quota > 4) return 0;
    total_quota += quota;
    if (states[s].keep_league_champion && states[s].count)
      admitted += brd_add(selected, &count, states[s].ranked[0], excluded, excluded_count);
    for (unsigned i = 0; i < states[s].selective_count && admitted < quota; i++) {
      if (brd_add(selected, &count, states[s].selective[i], excluded, excluded_count)) {
        admitted++;
        break;
      }
    }
    for (unsigned i = 0; i < states[s].count && admitted < quota; i++)
      admitted += brd_add(selected, &count, states[s].ranked[i], excluded, excluded_count);
    if (admitted != quota && !regions) return 0;
    missing[s] = (uint8_t)(quota - admitted);
  }
  if (total_quota != 64) return 0;
  if (regions) {
    for (unsigned s = 0; s < BRD_STATES; s++) {
      for (unsigned pass = 0; pass < 2 && missing[s]; pass++) {
        for (unsigned other = 0; other < BRD_STATES && missing[s]; other++) {
          if (s == other || (regions[s] != regions[other]) != pass) continue;
          for (unsigned i = 0; i < states[other].count && missing[s]; i++)
            missing[s] -= brd_add(selected, &count, states[other].ranked[i], excluded, excluded_count);
        }
      }
      for (unsigned i = 0; i < national_count && missing[s]; i++)
        missing[s] -= brd_add(selected, &count, national[i], excluded, excluded_count);
      if (missing[s]) return 0;
    }
  }
  for (unsigned i = 0; i < 32; i++) {
    if (count == BRD_TEAMS && !brd_contains(selected, count, last32[i]) &&
        !brd_contains(excluded, excluded_count, last32[i])) return 0;
    brd_add(selected, &count, last32[i], excluded, excluded_count);
  }
  for (unsigned i = 0; i < national_count && count < BRD_TEAMS; i++)
    brd_add(selected, &count, national[i], excluded, excluded_count);
  if (count != BRD_TEAMS) return 0;
  memcpy(out, selected, sizeof selected);
  return (int)count;
}

/* In-process callback for a rollover consumer. Lists are length-prefixed.
   excluded, relegated, 27 state lists (quota + count), last 32, then ranking. */
__declspec(dllexport) int fl26_join_brd_qualify(const uint32_t* data, int size, uint32_t* out, int capacity)
{
  if (!data || !out || size < 32 || capacity < BRD_TEAMS) return 0;
  unsigned length = (unsigned)size, cursor = 0;
  unsigned nx = data[cursor++];
  if (nx > 68 || nx >= length - cursor) return 0;
  const uint32_t* excluded = data + cursor;
  cursor += nx;
  unsigned nd = data[cursor++];
  if (nd > length - cursor) return 0;
  const uint32_t* down = data + cursor;
  cursor += nd;
  brd_state_t states[BRD_STATES];
  for (unsigned s = 0; s < BRD_STATES; s++) {
    if (length - cursor < 2) return 0;
    unsigned quota = data[cursor++], count = data[cursor++];
    if (count > length - cursor) return 0;
    states[s] = (brd_state_t){data + cursor, count, quota};
    cursor += count;
  }
  if (length - cursor < 33) return 0;
  const uint32_t* last32 = data + cursor;
  cursor += 32;
  unsigned nr = data[cursor++];
  if (nr != length - cursor) return 0;
  return brd_assemble(out, excluded, nx, down, nd, states, last32, data + cursor, nr, 0);
}
