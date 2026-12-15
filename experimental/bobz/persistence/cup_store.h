/* BobZ96 cup persistence extracted from brasil_copa.h and brasil_engine.h.
   Powered by FL ModStudio. Preserve the upstream notices and terms. */
#ifndef BOBZ_CUP_STORE_H
#define BOBZ_CUP_STORE_H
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
/* One transfer from the actual closing results to the new calendar. A load
   without that transfer must match what the save itself records. */
static brcup_edition_t brcup_handoff;
static int brcup_handoff_timeline = -1;
static int brcup_saved_opening(uint32_t* ids);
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
    uint16_t reg = i == -2 ? CUP_UPPER_RID : i == -1 ? CUP_LOWER_RID : g_sd.g[i];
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

/* PERSISTENCIA-1012 E3: a pasta do save pode ter mais de uma edição da mesma (ano, pirâmide): uma virada rejogada depois de
   um ramo abandonado (o jogo fechado sem salvar) ou de uma carga de save antigo grava outro campo com os mesmos inscritos
   das Séries. Vale o gravado por último -- a regra da economia (ramo novo); regravar um campo igual o marca como o último. */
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
    if (igual) fl27_tocar(dest);                     /* E3: the same field written again is the last written */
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

/* 1 = the season's field restored; 0 = no file of this (year, pyramid) fits the save (none, or none with its opening);
   -1 = cannot tell yet (the pyramid's lists are not complete, no save folder) */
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
    if (fl27_mais_novo(&hit, &melhor)) selected = candidate;   /* E3: the last written, not «exactly one» */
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
static void sd_check_timeline(void) {
  static int tl = -1;
  if (tl != (abs_day(), g_timeline)) { tl = g_timeline; for (int r = 0; r < BR_ROUNDS; r++) g_sd.made[r] = -1000; g_sd.champ_year = -1000; }
}
static void cq_check_timeline(void) {
  static int tl = -1;
  if (tl != (abs_day(), g_timeline)) { tl = g_timeline; g_cq.made = g_cq.fmade = -1000; }
}
#endif
