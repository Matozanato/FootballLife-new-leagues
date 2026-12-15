#define BRCUP_PHASES 9
#define BRCUP_ENTRANTS 128
static const uint8_t brcup_field[BRCUP_PHASES] = {36, 84, 48, 24, 32, 16, 8, 4, 2};
static const uint8_t brcup_entries[BRCUP_PHASES] = {36, 66, 6, 0, 20, 0, 0, 0, 0};
#define BRCUP_MAX_FIELD 84
#include "copa_brasil_campo_anterior.h"
static const uint8_t brcup_kinds[BRCUP_PHASES][3] = {
  {0x20, 0x21}, {0x22, 0x23, 0x24}, {0x25, 0x26}, {0x27}, {0x30, 0x28}, {0x31, 0x2e}, {0x33}, {0x34}, {0x35}
};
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

static brcup_edition_t brcup_handoff;
static int brcup_handoff_timeline = -1;
static int brcup_saved_opening(uint32_t* ids);
static const uint32_t* const brcup_aberturas[]={brcup.ids,brcup_inscritos_anterior,brcup_inscritos_195};
static const uint32_t* const brcup_rankings[]={brcup.ranking,brcup_ranking_anterior,brcup_ranking_195};
static int brcup_save_edition(const brcup_edition_t* field);
static int brcup_restore_edition(uint16_t year);
static const uint32_t* brcup_ids(void)
{
  if (brcup.season>brcup.first_season && brcup_earned.year==brcup.season) return brcup_earned.ids;
  return brcup_aberturas[brcup.campo_anterior];
}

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

static uint64_t brcup_hash(uint64_t h, uint32_t value)
{
  return (h ^ value) * UINT64_C(1099511628211);
}

static uint64_t brcup_pyramid(void)
{
  if (!g_sd.on || g_sd.ng != 16) return 0;
  uint64_t h = UINT64_C(14695981039346656037);
  for (int i = -2; i < g_sd.ng; i++) {
    uint16_t reg = i == -2 ? 29 : i == -1 ? 163 : g_sd.g[i];
    unsigned char* rec = get_rec(reg);
    unsigned n = i < 0 ? 20 : 6;
    if (!rec || rec_count(rec) != n) return 0;
    uint32_t sorted[20];
    for (unsigned j = 0; j < n; j++) {
      uint32_t id = rec_clubs(rec)[j] >> 14;
      if (!id || id == 0x3ffffu || brcup_has(sorted, j, id)) return 0;
      unsigned k = j;
      while (k && sorted[k-1] > id) { sorted[k] = sorted[k-1]; k--; }
      sorted[k] = id;
    }
    h = brcup_hash(h, reg);
    for (unsigned j = 0; j < n; j++) h = brcup_hash(h, sorted[j]);
  }
  return h;
}

static uint64_t brcup_digest(const brcup_edition_t* e)
{
  uint64_t v = brcup_hash(e->pyramid, e->year);
  for (unsigned i = 0; i < BRCUP_ENTRANTS; i++) v = brcup_hash(brcup_hash(v, e->ids[i]), e->ranks[i]);
  return v;
}

static int brcup_read_file(const wchar_t* path, brcup_edition_t* e)
{
  HANDLE file = CreateFileW(path, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, 0, NULL);
  if (file == INVALID_HANDLE_VALUE) return 0;
  DWORD n = 0;
  uint64_t check = 0;
  int ok = GetFileSize(file, NULL) == sizeof *e + sizeof check &&
           ReadFile(file, e, sizeof *e, &n, NULL) && n == sizeof *e &&
           ReadFile(file, &check, sizeof check, &n, NULL) && n == sizeof check &&
           e->version == 1 && check == brcup_digest(e);
  CloseHandle(file);
  return ok;
}

static void fl27_tocar(const wchar_t* path)
{
  HANDLE h = CreateFileW(path, FILE_WRITE_ATTRIBUTES, FILE_SHARE_READ | FILE_SHARE_WRITE, NULL, OPEN_EXISTING, 0, NULL);
  if (h == INVALID_HANDLE_VALUE) return;
  FILETIME agora;
  GetSystemTimeAsFileTime(&agora);
  SetFileTime(h, NULL, NULL, &agora);
  CloseHandle(h);
}
static int fl27_mais_novo(const WIN32_FIND_DATAW* hit, FILETIME* melhor)
{
  if (CompareFileTime(&hit->ftLastWriteTime, melhor) < 0) return 0;
  *melhor = hit->ftLastWriteTime;
  return 1;
}

static int brcup_save_edition(const brcup_edition_t* e)
{
  char dir[1024], path[1152];
  wchar_t dest[1152], folder[MAX_PATH], tmp[MAX_PATH];
  if (!e->pyramid || !fl26_save_dir(dir, sizeof dir) || !fl26_u2w(dir, folder, MAX_PATH)) return 0;
  uint64_t digest = brcup_digest(e);
  snprintf(path, sizeof path, "%s\\fl27-copa-%u-%016llx-%016llx.bin", dir, (unsigned)e->year,
           (unsigned long long)e->pyramid, (unsigned long long)digest);
  if (!fl26_u2w(path, dest, 1152)) return 0;
  brcup_edition_t stored;
  if (brcup_read_file(dest, &stored)) {
    int igual = memcmp(e, &stored, sizeof stored) == 0;
    if (igual) fl27_tocar(dest);
    return igual;
  }
  if (!GetTempFileNameW(folder, L"bcp", 0, tmp)) return 0;
  HANDLE h = CreateFileW(tmp, GENERIC_WRITE, 0, NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
  DWORD n = 0;
  int ok = h != INVALID_HANDLE_VALUE && WriteFile(h, e, sizeof *e, &n, NULL) && n == sizeof *e &&
           WriteFile(h, &digest, sizeof digest, &n, NULL) && n == sizeof digest && FlushFileBuffers(h);
  if (h != INVALID_HANDLE_VALUE) CloseHandle(h);
  if (ok && MoveFileExW(tmp, dest, MOVEFILE_WRITE_THROUGH)) return 1;
  DeleteFileW(tmp);
  return brcup_read_file(dest, &stored) && memcmp(e, &stored, sizeof stored) == 0;
}

static int brcup_restore_edition(uint16_t year)
{
  uint64_t pyramid = brcup_pyramid();
  if (pyramid && brcup_handoff.year == year && brcup_handoff.pyramid == pyramid &&
      brcup_handoff_timeline == g_timeline) {
    brcup_earned = brcup_handoff;
    brcup_handoff_timeline = -1;
    return 1;
  }
  char folder[1024], pattern[1152];
  wchar_t path[1152], directory[1024];
  if (!pyramid || !fl26_save_dir(folder, sizeof folder) || !fl26_u2w(folder, directory, 1024)) return -1;
  snprintf(pattern, sizeof pattern, "%s\\fl27-copa-%u-%016llx-*.bin", folder, (unsigned)year,
           (unsigned long long)pyramid);
  if (!fl26_u2w(pattern, path, 1152)) return -1;
  WIN32_FIND_DATAW hit;
  HANDLE scan = FindFirstFileW(path, &hit);
  if (scan == INVALID_HANDLE_VALUE) return 0;
  int found = 0;
  FILETIME melhor = {0, 0};
  uint32_t opening[BRCUP_MAX_FIELD];
  int played_field = brcup_saved_opening(opening);
  brcup_edition_t candidate, selected;
  do {
    if (swprintf(path, 1152, L"%ls\\%ls", directory, hit.cFileName) <= 0 ||
        !brcup_read_file(path, &candidate) || candidate.year != year || candidate.pyramid != pyramid) continue;
    if (played_field) {
      unsigned i = 0;
      while (i < brcup_entries[0] && brcup_has(candidate.ids, brcup_entries[0], opening[i])) i++;
      if (i != brcup_entries[0]) continue;
    }
    if (fl27_mais_novo(&hit, &melhor)) selected = candidate;
    found++;
  } while (FindNextFileW(scan, &hit));
  FindClose(scan);
  if (!found) return 0;
  if (found > 1)
    logf("Brazil cup %u, season %u: %d qualified fields of this pyramid in the save folder; the last written taken (PERSISTENCIA-1012 E3)",
         brcup.reg, (unsigned)year, found);
  brcup_earned = selected;
  return 1;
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

__declspec(dllexport) int fl26_swiss_brcup_rnc(const uint32_t* in, int n)
{
  if (!in || n != BRCUP_ENTRANTS + 1 || !brcup.ready || brcup.takeover || in[0] != brcup.year) return 0;
  for (unsigned i = 0; i < BRCUP_ENTRANTS; i++)
    if (!brcup_has(brcup.ids, BRCUP_ENTRANTS, in[1 + i]) || brcup_has(in + 1, i, in[1 + i])) return 0;
  memcpy(brcup.ranking, in + 1, sizeof brcup.ranking);
  return BRCUP_ENTRANTS;
}

__declspec(dllexport) int fl26_swiss_brcup_takeover(const uint32_t* in, int n)
{
  if (!in || n != 2 || !brcup.ready || in[0] != brcup.reg || in[1] != brcup.year) return 0;
  for (unsigned phase = 0; phase < BRCUP_PHASES - 1; phase++)
    if (!brcup.route[phase][0] && !brcup.draw[phase][0]) return 0;
  brcup.takeover = 1;
  return BRCUP_ENTRANTS;
}

static int brcup_active(uint32_t year)
{
  return brcup.takeover && year >= brcup.first_season && year <= 2999;
}

__declspec(dllexport) int fl26_swiss_brcup_blocks_legacy(uint32_t reg, uint32_t year)
{
  return reg == brcup.reg && brcup_active(year) && !brcup.registering;
}

static void brcup_begin_season(uint16_t year, uint16_t day)
{
  static int timeline = -1;
  if (brcup.season != year || day < brcup.last_day || timeline != g_timeline) {
    brcup.opened = brcup.finished = 0;
    memset(&brcup_earned, 0, sizeof brcup_earned);
  }
  timeline = g_timeline;
  brcup.season = year;
  brcup.last_day = day;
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
                                brcup_rankings[brcup.campo_anterior];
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
  if (owed) logf("Brazil Cup: %u state place(s) with no club -- taken by the national ranking", owed);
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

__declspec(dllexport) int fl26_swiss_brcup_edition(uint32_t year, const uint32_t* input, int n,
                                                   const uint32_t* ranks, unsigned rank_count)
{
  brcup_edition_t edition = {.version = 1, .year = year};
  if (year <= brcup.first_season || year > 2999 || !brcup.takeover || !ranks || !rank_count ||
      rank_count > 2048 || fl26_swiss_brcup_qualify(input, n, edition.ids, BRCUP_ENTRANTS) != BRCUP_ENTRANTS) return 0;
  unsigned count = 0;
  for (unsigned i = 0; i < rank_count; i++) {
    if (!brcup_team(ranks[i]) || brcup_has(ranks, i, ranks[i])) return 0;
    if (brcup_has(edition.ids, BRCUP_ENTRANTS, ranks[i])) edition.ranks[count++] = ranks[i];
  }
  for (unsigned i = 0; i < BRCUP_ENTRANTS; i++) {
    uint32_t id = edition.ids[i];
    if (!brcup_has(edition.ranks, count, id)) edition.ranks[count++] = id;
  }
  edition.pyramid = brcup_pyramid();
  if (count != BRCUP_ENTRANTS || !brcup_save_edition(&edition)) return 0;
  brcup_handoff = edition;
  brcup_handoff_timeline = g_timeline;
  return BRCUP_ENTRANTS;
}

static unsigned brcup_chunk(int phase, unsigned remaining)
{
  if (phase == 4 || phase == 5) return brcup_field[phase] / 2;
  return remaining > 32 ? 32 : remaining;
}

static void chsc_reter(uint16_t rid, const uint32_t* ids, unsigned n);

__declspec(dllexport) int fl26_swiss_brcup_finalists(uint32_t reg, uint32_t kind, uint32_t seed,
                                                     uint32_t year, uint32_t* out)
{
  if (!g_base || !out || !reg || reg > 1022 || kind > 0x36 || seed >= 16 ||
      year < 2026 || year > 2999) return 0;
  unsigned char* round = ko_round((uint16_t)reg, kind);
  int n = ko_slots(round);
  int two_legs = 1;
  if (reg == 31 && reg == brcup.reg && brcup_active(year) && kind == brcup_kinds[BRCUP_PHASES - 1][0]) {
    two_legs = brcup.day[BRCUP_PHASES - 1][1] != 0;
    uint32_t present[2];
    if (!br_round_legs((uint16_t)reg, kind, year, 1, present)) return 0;

    if (!seed && !(present[0] | present[1])) {
      uint32_t kept[3];
      if (fl26_swiss_kept_table(reg, 400, kept, 3) != 3 || kept[0] != year ||
          !brcup_team(kept[1]) || !brcup_team(kept[2]) || kept[1] == kept[2]) return 0;
      out[0] = kept[1]; out[1] = kept[2];
      return 2;
    }
  }
  if (!n || n > 16 || !br_round_complete(reg, kind, year, n, two_legs)) return 0;
  for (int t = 0; t < n; t++) {
    const uint32_t* slot = ko_slot(round, t);
    if (((slot[3] >> 22) & 31) != seed) continue;
    uint32_t w = 0;
    if (!brreg_score_winner(slot, &w)) return 0;
    unsigned win = w >> 14, a = slot[0] >> 14, b = slot[1] >> 14;
    if (!brcup_team(a) || !brcup_team(b) || a == b || (win != a && win != b)) return 0;
    out[0] = win; out[1] = win == a ? b : a;
    return 2;
  }
  return 0;
}

static int brcup_round(int phase, uint32_t* out, int require_result)
{
  unsigned want = brcup_field[phase] / 2, count = 0;
  for (int i = 0; i < 3 && brcup_kinds[phase][i]; i++) {
    unsigned target = brcup_chunk(phase, (want - count) * 2) / 2;
    unsigned char* round = ko_round(brcup.reg, brcup_kinds[phase][i]);
    int legs = (phase >= 4 && phase <= 7) || (phase == BRCUP_PHASES - 1 && brcup.day[phase][1]);
    if (ko_slots(round) != (int)target ||
        !br_round_complete(brcup.reg, brcup_kinds[phase][i], brcup.season, target, legs)) return 0;
    unsigned seen = 0;
    for (unsigned j = 0; j < target; j++) {
      uint32_t* slot = ko_slot(round, (int)j);
      unsigned seed = (slot[3] >> 22) & 0x1f;
      if (seed >= target || (seen & (1u << seed))) return 0;
      seen |= 1u << seed;
      if (require_result) {
        uint32_t winner = 0;
        if (!brreg_score_winner(slot, &winner) || !(winner >> 14)) return 0;
        out[count + seed] = canon_club(winner);
      }
    }
    count += target;
  }
  return count == want;
}

static int brcup_saved_opening(uint32_t* ids)
{
  if (!brcup_round(0, 0, 0)) return 0;
  unsigned n = 0;
  for (unsigned i = 0; i < 3 && brcup_kinds[0][i]; i++) {
    unsigned char* round = ko_round(brcup.reg, brcup_kinds[0][i]);
    for (int j = 0; j < ko_slots(round); j++) {
      const uint32_t* pair = ko_slot(round, j);
      for (int side = 0; side < 2; side++) {
        uint32_t id = pair[side] >> 14;
        if (n >= brcup_entries[0] || !brcup_team(id) || brcup_has(ids, n, id)) return 0;
        ids[n++] = id;
      }
    }
  }
  return n == brcup_entries[0];
}

static void brcup_pending(int year, int day, int phase, const char* reason, uint32_t detail)
{
  static int seen_year, seen_day, seen_phase;
  static const char* seen_reason;
  if (year == seen_year && day == seen_day && phase == seen_phase && reason == seen_reason) return;
  seen_year = year;
  seen_day = day;
  seen_phase = phase;
  seen_reason = reason;
  logf("Brazil cup %u, season %d day %d phase %d: %s (%u)", brcup.reg, year, day, phase + 1, reason, detail);
}

#include "copa_brasil_pre_lib_2027.h"

static unsigned brcup_candidatas_do_par(const uint32_t* const* campos,unsigned n,uint32_t a,uint32_t b)
{
  unsigned mascara=0;
  for (unsigned c=0;c<n;c++)
    for (unsigned j=0;j<36;j+=2)
      if (a==campos[c][j] && b==campos[c][j+1]) mascara|=1u<<c;
  return mascara;
}

static unsigned brcup_evidencias(uint32_t ano,const uint32_t* const* campos,unsigned n,int* evidencias)
{
  unsigned candidatas=(1u<<n)-1;
  uint32_t campo[36];
  int completa=brcup_saved_opening(campo);
  if (completa) for (unsigned i=0;i<36;i+=2)
    candidatas&=brcup_candidatas_do_par(campos,n,campo[i],campo[i+1]);
  uint32_t cap=0;
  const unsigned char* partidas=br_matches(&cap);
  *evidencias=completa;
  for (uint32_t i=0;partidas && i<cap;i++) {
    const unsigned char* m=partidas+(size_t)i*MATCH_STRIDE;
    if (*(const uint16_t*)m==0xffff || *(const uint16_t*)(m+8)!=ano ||
        *(const uint16_t*)(m+4)!=brcup.reg ||
        (m[6]!=brcup_kinds[0][0] && m[6]!=brcup_kinds[0][1])) continue;
    uint32_t a=*(const uint32_t*)(m+0x14)>>14,b=*(const uint32_t*)(m+0x18)>>14;
    candidatas&=brcup_candidatas_do_par(campos,n,a,b);
    *evidencias=1;
  }
  return candidatas;
}

static int brcup_abertura_anterior(uint32_t ano)
{
  if (ano!=brcup.first_season && ano!=brcup.year) return 0;
  const unsigned n=sizeof brcup_aberturas/sizeof *brcup_aberturas;
  int evidencias;
  unsigned candidatas=brcup_evidencias(ano,brcup_aberturas,n,&evidencias);
  if (!evidencias) return ano==brcup.first_season?0:-2;
  for (unsigned c=0;c<n;c++) if (candidatas==(1u<<c)) return (int)c;
  return -1;
}

static int brcup_referencia_carreira_nova(void)
{
  unsigned char* liga=get_rec(29);
  if (!g_new_career || !liga || rec_count(liga)!=20) return 0;
  const uint32_t* clubes=rec_clubs(liga);
  for (unsigned i=0;i<20;i++)
    if (!(clubes[i]>>14) || !brcup_has(brcup.ids+108,20,clubes[i]>>14) ||
       has_club(clubes,i,clubes[i])) return 0;
  return 1;
}

static void brcup_tick(void)
{
  if (!g_tramp_setcl) return;
  int year = orc_cal_year();
  if (year < 0 || !brcup_active((uint32_t)year)) return;
  int day = today();
  if (day < 0) return;
  brcup_begin_season((uint16_t)year, (uint16_t)day);
  if (brcup.finished) return;
  if (day < brcup.day[0][0] - 3) return;
  int anterior=0;

  static int ref_ano=-1, ref_tl=-1;
  int restaurada=year<=brcup.first_season ? 0 : brcup_earned.year==(unsigned)year ? 1 :
                 ref_ano==year && ref_tl==g_timeline ? 0 : brcup_restore_edition(year);
  if (restaurada<=0) {
    if (year>brcup.first_season && year!=brcup.year) {
      if (restaurada<0) {
        brcup_pending(year,day,0,"awaiting the qualified field of this career",year);
        return;
      }
      int evidencias;
      if (!brcup_evidencias((uint32_t)year,brcup_aberturas,1,&evidencias) && evidencias) {
        brcup_pending(year,day,0,"no qualified field of this career saved and the saved opening is not the reference field",0);
        return;
      }
      if (ref_ano!=year || ref_tl!=g_timeline) {
        ref_ano=year; ref_tl=g_timeline;
        logf("Brazil cup %u, season %d: no qualified field of this career in the save folder (fl27-copa-%d-*.bin); "
             "opened with the reference field of 128 (PERSISTENCIA-1012 E3)", brcup.reg, year, year);
      }
    } else {
      anterior=brcup_abertura_anterior((uint32_t)year);
      if (anterior==-2 && brcup_referencia_carreira_nova()) anterior=0;
      if (anterior<0) {
        brcup_pending(year,day,0,"saved opening does not identify one known competition field",0);
        return;
      }
    }
  } else {
    const uint32_t* campo=brcup_earned.ids;
    int evidencias;
    if (!brcup_evidencias((uint32_t)year,&campo,1,&evidencias)) {
      brcup_pending(year,day,0,"saved opening disagrees with the qualified field of this career",0);
      return;
    }
  }
  brcup.campo_anterior=anterior;
  const uint32_t* ids = brcup_ids();
  unsigned offset = 0;
  for (int r = 0; r < BRCUP_PHASES; r++) {
    unsigned arrivals = brcup_entries[r];
    if (brcup_round(r, 0, 0)) { offset += arrivals; continue; }
    if (day < brcup.day[r][0] - 3) return;
    uint32_t field[BRCUP_MAX_FIELD];
    unsigned winners = r ? brcup_field[r - 1] / 2 : 0;
    if (r && !brcup_round(r - 1, field, 1)) return;
    for (unsigned i = 0; i < arrivals; i++) {
      uint32_t handle = br_registered_team(ids[offset + i]);
      if (!handle || has_club(field, winners + i, handle)) {
        brcup_pending(year, day, r, handle ? "duplicate in phase" : "club has no active registration", ids[offset + i]);
        return;
      }
      field[winners + i] = handle;
    }
    if (!brcup_pair_order((unsigned)r, field, brcup_field[r])) return;
    if (!r && !brcup.opened) {
      int played;
      int existing = br_reg_matches(brcup.reg, year, &played);
      if (existing || !get_rec(brcup.reg)) {
        brcup_pending(year, day, r, existing ? "native schedule already active" : "missing regulation", existing);
        return;
      }
      uint8_t kinds[3 * BRCUP_PHASES];
      memcpy(kinds, brcup_kinds, sizeof kinds);
      br_new_edition(brcup.reg, kinds, sizeof kinds, year, "Copa do Brasil");
      brcup.registering = 1;
      orc_register(brcup.reg, year, "Copa do Brasil");
      brcup.registering = 0;
      if (br_reg_matches(brcup.reg, year, &played) != 0) {
        logf("Brazil cup %u: native fixtures already present for %u; custom fixtures deferred",
             brcup.reg, year);
        return;
      }
      brcup.opened = 1;
    }
    unsigned tiles = brcup_field[r];
    for (unsigned j = 0, chunk = 0; j < tiles; chunk++) {
      unsigned size = brcup_chunk(r, tiles - j);
      uint8_t kind = brcup_kinds[r][chunk];
      unsigned window = (r == 4 || r == 5) ? 2 * chunk : 0;
      uint16_t first = brcup.day[r][window], second = brcup.day[r][window + 1];
      if (!br_round_complete(brcup.reg, kind, year, size / 2, second != 0)) {
        if (day > first) {
          brcup_pending(year, day, r, "phase could not be registered by match day", first);
          return;
        }
        int latest = r + 1 < BRCUP_PHASES ? brcup.day[r + 1][0] - 1 : 364;
        uint16_t dias[16][2];
        int protegidos=0;
        if (r==4 && !window && brcup_pre_lib_edicao(year)) {
          for (unsigned t=0;t<size/2;t++) { dias[t][0]=first;dias[t][1]=second; }
          protegidos=brcup_pre_libertadores(field+j,size/2,year,dias);
        }
        int made = brreg_schedule_dates(brcup.reg,kind,field+j,size/2,year,day,first,second,latest,
                                        "Copa do Brasil",protegidos?dias:NULL);
        if (!made && !protegidos && (unsigned)year == brcup.first_season &&
            !br_round_complete(brcup.reg, kind, year, size / 2, second != 0)) {

          br_make_kind(brcup.reg, kind, field + j, size, first, second, "Copa do Brasil");
        }
      }
      j += size;
    }
    if (!brcup_round(r, 0, 0)) {
      brcup_pending(year, day, r, "incomplete bracket after scheduling", tiles);
      return;
    }
    br_list(brcup.reg, field, tiles);
    sched_rebuild("Copa do Brasil");
    return;
  }
  uint32_t winner = 0;
  if (brcup_round(BRCUP_PHASES - 1, &winner, 1)) {
    uint32_t finalists[3] = {(uint32_t)year};
    if (brcup.reg == 31 && fl26_swiss_brcup_finalists(
        brcup.reg, brcup_kinds[BRCUP_PHASES - 1][0], 0, year, finalists + 1) == 2)
      chsc_reter(brcup.reg, finalists, 3);
    cupwin_t* record = cupwin_of(brcup.reg);
    if (!record && g_ncupwin < CUPWIN_MAX) {
      record = &g_cupwin[g_ncupwin++];
      record->reg = brcup.reg;
    }
    if (record) {
      record->day = abs_day();
      record->club = winner;
      state_store();
      brcup.finished = 1;
    }
  }
}
