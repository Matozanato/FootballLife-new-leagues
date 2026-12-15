#define PE_HUANUCO_PROVINCIAL
#define PE_AREQUIPA_PROVINCIAL
#define PE_PAC_LIGA 63084u
#define PE_PAC_CHAVE 64108u
#define PE_PAC_DESTINO 63021u
#define PE_AMAZONAS_POSICOES
#define PE_PROVINCIAL_DIRETA
#define PE_BAGUA_POSICOES
#define PE_GRUPOS_SEQUENCIAIS
#define PE_FINAIS_DISTRITAIS
#define PE_VAGAS_LOCAIS
#define PE_GRUPOS_FINAIS

#define BRREG_MAX 256
#define BRREG_GROUPS 8
#define BRREG_GROUP_SIZE 32
#define BRREG_PHASES 6
#define BRREG_TIES 16
#define BRREG_PREVIOUS 0x8000u
#define BRREG_LOSER 0x4000u
#define BRREG_OVERALL 0x1000u
#define BRREG_FIRST_HALF 0x2000u
#define BRREG_SECOND_HALF 0x3000u
#define BRREG_GROUP_LEADERS 0x5000u
#define BRREG_GROUP_CHALLENGERS 0x6000u
#define BRREG_INTERIOR 0x7000u
#define BRREG_BY_PERCENT 0x9000u
#define BRREG_GROUP_TOP_FOUR 0xa000u
#define BRREG_BEST_LOSER 0xb000u
#define BRREG_EARLY_WINNER 0xc000u
#define BRREG_SECOND_MASK 0xd000u
#define BRREG_SECOND_ORDER 0xe000u
#define BRREG_THIRD_ORDER 0xe100u
#define BRREG_FOURTH_ORDER 0xe200u
#define BRREG_STATE 2
#define BRREG_DROP 3
#define BRREG_DIRECT 4
#define BRREG_QUALIFIER 5
#define BRREG_TABLE 6
#define BRREG_AGGREGATE 0x100u
#define BRREG_POINTS 0x200u
#define BRREG_RESEED 0x400u
#define BRREG_RESEED_FIRST 0x800u
#define BRREG_FIXED_HOME 0x1000u
#define BRREG_SKIP_PLAY_IN 0x2000u
#define BRREG_BRONZE 0x4000u
#define BRREG_BRONZE_KIND 0x31u
#define BRREG_CONDITIONAL_DROP 0x8000u
#define BRREG_MARANHAO_CAMPAIGN 0x10000u
#define BRREG_SEMI_TABLE 0x20000u
#define BRREG_FINAL_FEED 0x40000u
#define BRREG_FINAL_WILDCARD 0x80000u
#define BRREG_FINAL_SLOT 0x300000u
#define BRREG_OPTIONAL_GROUP 0x400000u
#define BRREG_LOWER_FIELD 0x800000u
#define BRREG_FIRST_HOME 0x1000000u
static const uint8_t brreg_kind[BRREG_PHASES] = {0x2f, 0x30, 0x32, 0x33, 0x34, 0x35};
typedef struct {
  uint16_t first, second, count, bronze_first, bronze_second, ref[BRREG_TIES][2];
  uint32_t flags;
} brreg_phase_t;
typedef struct {
  uint16_t league, cup, year, first_year, first, games, active, ngroups, nphases;
  uint32_t ids[BRREG_GROUPS][BRREG_GROUP_SIZE];
  uint32_t init_ids[BRREG_GROUPS][BRREG_GROUP_SIZE];
  uint8_t group_sizes[BRREG_GROUPS];
  brreg_phase_t phases[BRREG_PHASES];
  int opening, done;
} brreg_t;
static brreg_t brreg[BRREG_MAX];
static int brreg_count;
static uint8_t br_continental[65536];
#define BRREG_STATES 27
#define BRREG_STATE_MAX 48
typedef struct {
  uint32_t version, year;
  uint16_t regs[BRREG_STATES];
  uint8_t counts[BRREG_STATES];
  uint8_t pad[2];
  uint32_t ids[BRREG_STATES][BRREG_STATE_MAX];
  uint64_t pyramid;
} brreg_states_t;
static brreg_states_t brreg_states_earned, brreg_states_handoff;
static int brreg_states_handoff_tl = -1;
typedef struct {
  uint16_t league, year;
  uint8_t group, place, grid_index, num;
  uint32_t candidates[16];
} brreg_reserve_t;
static brreg_reserve_t br_reserves[32];
static unsigned br_num_reserves;

static uint64_t brreg_states_digest(const brreg_states_t* s)
{
  uint64_t v = brcup_hash(s->pyramid, s->year);
  for (unsigned i = 0; i < BRREG_STATES; i++) {
    v = brcup_hash(brcup_hash(v, s->regs[i]), s->counts[i]);
    for (unsigned j = 0; j < s->counts[i] && j < BRREG_STATE_MAX; j++)
      v = brcup_hash(v, s->ids[i][j]);
  }
  return v;
}

static int brreg_states_read_file(const wchar_t* path, brreg_states_t* s)
{
  HANDLE file = CreateFileW(path, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, 0, NULL);
  if (file == INVALID_HANDLE_VALUE) return 0;
  DWORD n = 0;
  uint64_t check = 0;
  int ok = GetFileSize(file, NULL) == sizeof *s + sizeof check &&
           ReadFile(file, s, sizeof *s, &n, NULL) && n == sizeof *s &&
           ReadFile(file, &check, sizeof check, &n, NULL) && n == sizeof check &&
           s->version == 1 && check == brreg_states_digest(s);
  CloseHandle(file);
  return ok;
}

static int brreg_states_save(const brreg_states_t* s)
{
  char dir[1024], path[1152];
  wchar_t dest[1152], folder[MAX_PATH], tmp[MAX_PATH];
  if (!s->pyramid || !fl26_save_dir(dir, sizeof dir) || !fl26_u2w(dir, folder, MAX_PATH)) return 0;
  uint64_t digest = brreg_states_digest(s);
  snprintf(path, sizeof path, "%s\\fl27-regstates-%u-%016llx-%016llx.bin", dir, (unsigned)s->year,
           (unsigned long long)s->pyramid, (unsigned long long)digest);
  if (!fl26_u2w(path, dest, 1152)) return 0;
  brreg_states_t stored;
  if (brreg_states_read_file(dest, &stored)) {
    int igual = memcmp(s, &stored, sizeof stored) == 0;
    if (igual) fl27_tocar(dest);
    return igual;
  }
  if (!GetTempFileNameW(folder, L"brr", 0, tmp)) return 0;
  HANDLE h = CreateFileW(tmp, GENERIC_WRITE, 0, NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
  DWORD n = 0;
  int ok = h != INVALID_HANDLE_VALUE && WriteFile(h, s, sizeof *s, &n, NULL) && n == sizeof *s &&
           WriteFile(h, &digest, sizeof digest, &n, NULL) && n == sizeof digest && FlushFileBuffers(h);
  if (h != INVALID_HANDLE_VALUE) CloseHandle(h);
  if (ok && MoveFileExW(tmp, dest, MOVEFILE_WRITE_THROUGH)) return 1;
  DeleteFileW(tmp);
  return brreg_states_read_file(dest, &stored) && memcmp(s, &stored, sizeof stored) == 0;
}

static int brreg_states_restore(uint16_t year)
{
  uint64_t pyramid = brcup_pyramid();
  if (pyramid && brreg_states_handoff.year == year && brreg_states_handoff.pyramid == pyramid &&
      brreg_states_handoff_tl == g_timeline) {
    brreg_states_earned = brreg_states_handoff;
    brreg_states_handoff_tl = -1;
    return 1;
  }
  char folder[1024], pattern[1152];
  wchar_t path[1152], directory[1024];
  if (!pyramid || !fl26_save_dir(folder, sizeof folder) || !fl26_u2w(folder, directory, 1024)) return -1;
  snprintf(pattern, sizeof pattern, "%s\\fl27-regstates-%u-%016llx-*.bin", folder, (unsigned)year,
           (unsigned long long)pyramid);
  if (!fl26_u2w(pattern, path, 1152)) return -1;
  WIN32_FIND_DATAW hit;
  HANDLE scan = FindFirstFileW(path, &hit);
  if (scan == INVALID_HANDLE_VALUE) return 0;
  int found = 0;
  FILETIME melhor = {0, 0};
  brreg_states_t candidate, selected;
  do {
    if (swprintf(path, 1152, L"%ls\\%ls", directory, hit.cFileName) <= 0 ||
        !brreg_states_read_file(path, &candidate) || candidate.year != year ||
        candidate.pyramid != pyramid) continue;
    if (fl27_mais_novo(&hit, &melhor)) selected = candidate;
    found++;
  } while (FindNextFileW(scan, &hit));
  FindClose(scan);
  if (!found) return 0;
  if (found > 1)
    logf("Brazil: %d state orders of season %u for this pyramid in the save folder; the last written taken (PERSISTENCIA-1012 E3)",
         found, (unsigned)year);
  brreg_states_earned = selected;
  return 1;
}

__declspec(dllexport) int fl26_swiss_brregional_states(uint32_t year, const uint32_t* in, int n)
{
  if (!in || n < BRREG_STATES * 4 || year < 2027 || year > 2999) return 0;
  brreg_states_t next = {.version = 1, .year = year};
  int p = 0;
  for (int s = 0; s < BRREG_STATES; s++) {
    if (n - p < 2) return 0;
    uint32_t reg = in[p++], cnt = in[p++];
    if (!reg || reg > 1022 || cnt < 2 || cnt > BRREG_STATE_MAX || n - p < (int)cnt) return 0;
    for (int j = 0; j < s; j++) if (next.regs[j] == reg) return 0;
    next.regs[s] = (uint16_t)reg;
    next.counts[s] = (uint8_t)cnt;
    for (uint32_t j = 0; j < cnt; j++) {
      uint32_t id = in[p++];
      if (!brcup_team(id) || brcup_has(next.ids[s], j, id)) return 0;
      next.ids[s][j] = id;
    }
  }
  if (p != n) return 0;
  next.pyramid = brcup_pyramid();
  if (next.pyramid) brreg_states_save(&next);
  brreg_states_handoff = next;
  brreg_states_handoff_tl = g_timeline;
  brreg_states_earned = next;
  return BRREG_STATES;
}

__declspec(dllexport) int fl26_swiss_br_continental(const uint32_t* v, int n)
{
  if (!v || n < 1 || n > 512) return 0;
  for (int i=0; i<n; i++) if (!v[i] || v[i]>=65535) return 0;
  memset(br_continental,0,sizeof br_continental);
  for (int i=0; i<n; i++) br_continental[v[i]]=1;
  return n;
}

__declspec(dllexport) int fl26_swiss_brregional_reserve(const uint32_t* v, int n)
{
  if (!v || n<4 || n>18 || !v[0] || v[0]>1022 || v[1]<2026 || v[1]>2999) return 0;
  for (int i=2; i<n; i++) if (!brcup_team(v[i]) || brcup_has(v+2,i-2,v[i])) return 0;
  brreg_reserve_t next={.league=v[0],.year=v[1],.num=n-2};
  int seat=-1, schedule=-1;
  for (int k=0; k<brreg_count; k++) {
    brreg_t* cfg=&brreg[k];
    if (cfg->league!=next.league || cfg->first_year!=next.year || cfg->active!=1) continue;
    unsigned count=0;
    for (int g=0; g<cfg->ngroups; g++) {
      count+=cfg->group_sizes[g];
      for (int j=0; j<cfg->group_sizes[g]; j++) {
        uint32_t club=cfg->ids[g][j];
        if (club==v[2]) { next.group=g; next.place=j; seat=k; }
        else if (brcup_has(v+3,n-3,club)) return 0;
      }
    }
    for (int i=0; i<brgrid_count; i++) if (brgrid[i].reg==v[0] && brgrid[i].clubs==count)
      for (unsigned j=0; j<count; j++) if (brgrid[i].ids[j]==v[2]) { schedule=i; next.grid_index=j; }
  }
  if (seat<0 || schedule<0) return 0;
  memcpy(next.candidates,v+2,(size_t)(n-2)*sizeof *v);
  for (unsigned i=0; i<br_num_reserves; i++)
    if (br_reserves[i].league==next.league && br_reserves[i].year==next.year &&
        br_reserves[i].group==next.group && br_reserves[i].place==next.place) {
      br_reserves[i]=next; return next.num;
    }
  if (br_num_reserves>=32) return 0;
  br_reserves[br_num_reserves++]=next;
  return next.num;
}

static int brreg_apply_field(brreg_t* cfg, const uint32_t next_ids[BRREG_GROUPS][BRREG_GROUP_SIZE])
{
  unsigned count = 0;
  int same = 1;
  for (int g = 0; g < cfg->ngroups; g++) {
    count += cfg->group_sizes[g];
    for (int j = 0; j < cfg->group_sizes[g]; j++)
      if (cfg->ids[g][j] != next_ids[g][j]) same = 0;
  }
  if (same) return 1;
  for (int i = 0; i < brgrid_count; i++) {
    brgrid_t* grid = &brgrid[i];
    if (grid->reg != cfg->league || grid->clubs != count) continue;
    uint32_t next_grid[BRREG_GROUP_SIZE] = {0};
    uint8_t used[BRREG_GROUP_SIZE] = {0};
    for (int g = 0; g < cfg->ngroups; g++) {
      for (int j = 0; j < cfg->group_sizes[g]; j++) {
        uint32_t old = cfg->ids[g][j];
        unsigned m = 0;
        while (m < count && (used[m] || grid->ids[m] != old)) m++;
        if (m == count) return 0;
        used[m] = 1;
        next_grid[m] = next_ids[g][j];
      }
    }
    memcpy(grid->ids, next_grid, (size_t)count * sizeof(uint32_t));
    memcpy(cfg->ids, next_ids, sizeof cfg->ids);
    return 1;
  }
  return 0;
}

typedef struct { uint16_t reg; uint8_t quota; } brreg_quota_t;

static int brreg_pick_block(const brreg_states_t* st, const brreg_quota_t* spec, unsigned nspec,
                            const uint32_t* excluded, unsigned nexcl,
                            uint32_t* picked, unsigned* total_picked, unsigned want,
                            int check_registered, uint32_t* out_block)
{
  unsigned got = 0;

  for (unsigned q = 0; q < nspec && got < want; q++) {
    int si = -1;
    for (int s = 0; s < BRREG_STATES; s++) if (st->regs[s] == spec[q].reg) { si = s; break; }
    if (si < 0) continue;
    unsigned admitted = 0;
    for (unsigned j = 0; j < st->counts[si] && admitted < spec[q].quota && got < want; j++) {
      uint32_t id = st->ids[si][j];
      if (!brcup_team(id) || brcup_has(excluded, nexcl, id) || brcup_has(picked, *total_picked, id)) continue;
      if (check_registered && (br_registered_team(id) >> 14) != id) continue;
      picked[(*total_picked)++] = id;
      out_block[got++] = id;
      admitted++;
    }
  }

  for (unsigned q = 0; q < nspec && got < want; q++) {
    int si = -1;
    for (int s = 0; s < BRREG_STATES; s++) if (st->regs[s] == spec[q].reg) { si = s; break; }
    if (si < 0) continue;
    for (unsigned j = 0; j < st->counts[si] && got < want; j++) {
      uint32_t id = st->ids[si][j];
      if (!brcup_team(id) || brcup_has(excluded, nexcl, id) || brcup_has(picked, *total_picked, id)) continue;
      if (check_registered && (br_registered_team(id) >> 14) != id) continue;
      picked[(*total_picked)++] = id;
      out_block[got++] = id;
    }
  }
  return got == want;
}

#include "sorteio_verde.h"

static int brreg_build_renewed_field(uint16_t league, const brreg_states_t* st,
                                     const uint32_t* excluded, unsigned nexcl,
                                     int check_registered, uint32_t out[BRREG_GROUPS][BRREG_GROUP_SIZE])
{
  memset(out, 0, sizeof(uint32_t) * BRREG_GROUPS * BRREG_GROUP_SIZE);
  uint32_t picked[BRREG_GROUP_SIZE];
  unsigned npicked = 0;
  if (league == 1020)
    return br_verde_renovar(st, excluded, nexcl, check_registered, out);
  if (league == 1021) {
    static const brreg_quota_t ne[] = {{995,3},{996,3},{1003,2},{999,2},{1009,2},{1012,2},{1007,2},{1014,2},{1010,2}};
    uint32_t b[20];
    if (!brreg_pick_block(st, ne, 9, excluded, nexcl, picked, &npicked, 20, check_registered, b))
      return 0;
    for (unsigned k = 0; k < 20; k++) out[k & 3][k >> 2] = b[k];
    return 1;
  }
  if (league == 1022) {
    static const brreg_quota_t sse[] = {{1015,2},{1011,2},{990,2},{993,2},{991,2},{994,2}};
    uint32_t b[12];
    if (!brreg_pick_block(st, sse, 6, excluded, nexcl, picked, &npicked, 12, check_registered, b))
      return 0;
    for (unsigned k = 0; k < 12; k++) out[k & 1][k >> 1] = b[k];
    return 1;
  }
  return 0;
}

static unsigned brreg_collect_continental(int year, uint32_t* out, unsigned cap)
{
  unsigned n = 0;
  uint32_t mcap = 0;
  const unsigned char* data = br_matches(&mcap);
  if (data) {
    for (uint32_t i = 0; i < mcap; i++) {
      const unsigned char* m = data + (size_t)i * MATCH_STRIDE;
      if (*(const uint16_t*)m == 0xffff || *(const uint16_t*)(m + 8) != year ||
          !br_continental[*(const uint16_t*)(m + 4)]) continue;
      uint32_t h = *(const uint32_t*)(m + 0x14) >> 14, a = *(const uint32_t*)(m + 0x18) >> 14;
      if (brcup_team(h) && !brcup_has(out, n, h) && n < cap) out[n++] = h;
      if (brcup_team(a) && !brcup_has(out, n, a) && n < cap) out[n++] = a;
    }
  }
  for (uint32_t r = 1; r < 65535u; r++) {
    if (!br_continental[r]) continue;
    unsigned char* rec = get_rec((uint16_t)r);
    if (!rec || *(const uint16_t*)(rec + 0x2fc) != year) continue;
    unsigned rc = rec_count(rec);
    const uint32_t* cl = rec_clubs(rec);
    for (unsigned i = 0; i < rc; i++) {
      uint32_t id = cl[i] >> 14;
      if (brcup_team(id) && !brcup_has(out, n, id) && n < cap) out[n++] = id;
    }
  }
  return n;
}

#include "copa_venezuela.h"
#include "copa_chile_liga.h"
#include "copa_liga_ec_runtime.h"
#include "ascenso_chile.h"
#include "betplay.h"
static int ch_registering,ch_year,ch_day=-1,ch_timeline;
static int ven_registering, ven_attempt_year, ven_attempt_day=-1, ven_attempt_timeline;

static struct {
  uint16_t frevo, forro, first, year;
  uint32_t ids[31];
} br_forro;
static int br_forro_registering;
static int sp_defer(int year);
static int brcup_campo_adia(uint16_t reg);
static int brreg_defer_grid(uint16_t reg)
{
  if (brcup_campo_adia(reg)) return 1;
  if (reg==63063 && !pe_lamb_motor_ativo) return 1;

  if (br_forro.forro && reg==br_forro.forro && orc_cal_year()>=br_forro.year) return !br_forro_registering;
  if(reg==72)return sp_defer(orc_cal_year());
  if(reg==COL_GROUPS && co_opened()){
    for(int i=0;i<brreg_count;i++)if(brreg[i].league==COL_GROUPS && co_config(brreg+i))
      return !co_registering && !br_reg_matches(reg,orc_cal_year(),NULL);
  }
  if (reg==ECL_GRUPOS) return !ecl_registrando;
  if (reg==CH_COPA_GRUPO) {
    for(int i=0;i<brreg_count;i++)if(ch_config(brreg+i))return !ch_registering && !br_reg_matches(reg,orc_cal_year(),NULL);
    return 0;
  }
  if (reg == VEN_GROUP) {
    for (int i=0;i<brreg_count;i++) if (ven_config(brreg+i))
      return !ven_registering && !br_reg_matches(reg,orc_cal_year(),NULL);
    return 0;
  }
  if (reg < 1020 || reg > 1022) return 0;
  int year = orc_cal_year();
  if (year < 2026) return 0;
  if (brreg_states_handoff_tl == g_timeline &&
      brreg_states_handoff.year == (uint32_t)(year + 1)) year++;
  for (int i = 0; i < brreg_count; i++) {
    const brreg_t* cfg = &brreg[i];
    if (cfg->league != reg || cfg->active != 1 || year <= cfg->first_year) continue;
    if (cfg->year == year && cfg->opening) return 0;
    if (br_reg_matches(reg, year, 0)) return 0;
    logf("Brazil: deferring regional grid %u for season %d until state merit draw", reg, year);
    return 1;
  }
  return 0;
}

static int brreg_eligible_field(brreg_t* cfg, int year, int games)
{
  if(cfg->league==COL_GROUPS && co_config(cfg))return co_field(cfg,year,games);
  if (ecl_config(cfg)) return ecl_campo(cfg,year,games);
  if (ch_config(cfg)) return ch_field(cfg,year,games);
  if (ven_config(cfg)) return ven_field(cfg,year,games);
  if (year > cfg->first_year && (cfg->league == 1020 || cfg->league == 1021 || cfg->league == 1022)) {
    unsigned count = 0;
    for (int g = 0; g < cfg->ngroups; g++) count += cfg->group_sizes[g];
    if (games) {

      unsigned char* reg = get_rec(cfg->league);
      if (!reg || rec_count(reg) != count) return 1;
      uint32_t saved[BRREG_GROUPS][BRREG_GROUP_SIZE] = {{0}};
      unsigned pos = 0;
      const uint32_t* cl = rec_clubs(reg);
      for (int g = 0; g < cfg->ngroups; g++)
        for (int j = 0; j < cfg->group_sizes[g]; j++) saved[g][j] = cl[pos++] >> 14;
      brreg_apply_field(cfg, saved);
      return 1;
    }
    uint64_t pyr = brcup_pyramid();
    int sem_arquivo = 0;
    if (brreg_states_earned.year != (uint32_t)year || (pyr && brreg_states_earned.pyramid != pyr)) {
      memset(&brreg_states_earned, 0, sizeof brreg_states_earned);
      sem_arquivo = brreg_states_restore((uint16_t)year) == 0;
    }
    if (brreg_states_earned.year == (uint32_t)year && (!pyr || brreg_states_earned.pyramid == pyr)) {
      uint32_t excluded[256];
      unsigned nexcl = brreg_collect_continental(year, excluded, 256);
      uint32_t renewed[BRREG_GROUPS][BRREG_GROUP_SIZE];
      if (brreg_build_renewed_field(cfg->league, &brreg_states_earned, excluded, nexcl, 1, renewed) &&
          brreg_apply_field(cfg, renewed)) {
        logf("Brazil: regulation %u season %d renewed %u clubs from state results (%u continental excluded)",
             cfg->league, year, count, nexcl);
        return 1;
      }
    }

    if (sem_arquivo && today() >= (int)cfg->first - 3) {
      static int dito[3] = {-1, -1, -1};
      int k = cfg->league - 1020;
      if (dito[k] != year) {
        dito[k] = year;
        logf("Brazil: regulation %u season %d: no state orders of this career in the save folder (fl27-regstates-%d-*.bin); "
             "opened with the reference field (PERSISTENCIA-1012 E3)", cfg->league, year, year);
      }
      return 1;
    }
    return 0;
  }
  if (year == cfg->first_year && !games && (cfg->league == 1020 || cfg->league == 1021 || cfg->league == 1022))
    brreg_apply_field(cfg, cfg->init_ids);
  for (unsigned k=0; k<br_num_reserves; k++) {
    const brreg_reserve_t* rule=&br_reserves[k];
    if (rule->league!=cfg->league || rule->year!=cfg->first_year) continue;
    uint32_t* seat=&cfg->ids[rule->group][rule->place];
    uint32_t pick=rule->candidates[0];
    if (year==rule->year) {
      unsigned char* reg=get_rec(cfg->league);
      if (!reg) return 0;
      if (games) {

        unsigned matches=0;
        for (unsigned i=0; i<rec_count(reg); i++) {
          uint32_t id=rec_clubs(reg)[i]>>14;
          if (brcup_has(rule->candidates,rule->num,id)) { pick=id; matches++; }
        }
        if (matches!=1) return 0;
      } else {
        uint32_t cap=0;
        const unsigned char* data=br_matches(&cap);
        if (!data) return 0;
        uint8_t excluded[16]={0};
        for (uint32_t i=0; i<cap; i++) {
          const unsigned char* m=data+(size_t)i*MATCH_STRIDE;
          if (*(const uint16_t*)m==0xffff || *(const uint16_t*)(m+8)!=year ||
              !br_continental[*(const uint16_t*)(m+4)]) continue;
          uint32_t home=*(const uint32_t*)(m+0x14)>>14, away=*(const uint32_t*)(m+0x18)>>14;
          for (unsigned j=0; j<rule->num; j++)
            if (rule->candidates[j]==home || rule->candidates[j]==away) excluded[j]=1;
        }
        pick=0;
        for (unsigned j=0; j<rule->num && !pick; j++) if (!excluded[j]) pick=rule->candidates[j];
        if (!pick) return 0;
      }
    }
    if (*seat==pick) continue;
    unsigned count=0;
    for (int g=0; g<cfg->ngroups; g++) count+=cfg->group_sizes[g];
    for (int i=0; i<brgrid_count; i++) {
      brgrid_t* grid=&brgrid[i];
      if (grid->reg!=cfg->league || grid->clubs!=count) continue;
      grid->ids[rule->grid_index]=pick;
      *seat=pick;
      logf("Brazil: regulation %u season %d admitted %u in place of opening seed %u",
           cfg->league,year,pick,rule->candidates[0]);
      break;
    }
  }
  return 1;
}
static struct { uint16_t league, cup; uint32_t capital[3]; } br_mg;
enum { MG_INCONF_SEMI=0x28, MG_INCONF_FINAL=0x29, MG_INTERIOR=0x31 };
enum { RJ_CARIOCA=1011, RJ_FINAIS=804, RJ_GRUPO_X=805, RJ_TACA_SEMI=0x28, RJ_TACA_FINAL=0x29 };
enum { PA_LIGA=1001, PA_FINAIS=824, PA_GRAO=14 };

static int br_carioca(const brreg_t* c)
{
  return c->league==RJ_CARIOCA && c->cup==RJ_FINAIS && c->ngroups==2 &&
         c->group_sizes[0]==6 && c->group_sizes[1]==6 && c->nphases==3;
}

__declspec(dllexport) int fl26_swiss_br_mineiro(const uint32_t* v, int n)
{
  if (!v || n!=5 || !v[0] || v[0]>1022 || !v[1] || v[1]>1022 || v[0]==v[1]) return 0;
  for (int k=2;k<5;k++)
    if (!brcup_team(v[k]) || brcup_has(v+2,k-2,v[k])) return 0;
  br_mg.league=v[0]; br_mg.cup=v[1];
  memcpy(br_mg.capital,v+2,sizeof br_mg.capital);
  return 1;
}

typedef struct {
  uint16_t source, reg, first, games, starting_year;
  uint8_t count;
  uint16_t seeds[BRREG_GROUP_SIZE];
} br_state_pool_t;
static br_state_pool_t br_state_pools[27];
static unsigned br_state_pool_count;
static uint16_t br_state_pool_registering;

__declspec(dllexport) int fl26_swiss_br_calendar_ids(uint8_t* ids, int capacity)
{
  if (!ids || capacity < 1023) return 0;

  int n = 0;
  for (int i = 0; i < brgrid_count; i++)
    if (brgrid[i].reg < capacity) { ids[brgrid[i].reg] = 1; n++; }
  for (int i = 0; i < brreg_count; i++) {
    if (brreg[i].league < capacity) { ids[brreg[i].league] = 1; n++; }
    if (brreg[i].cup < capacity) { ids[brreg[i].cup] = 1; n++; }
  }
  for (unsigned i = 0; i < br_state_pool_count; i++)
    if (br_state_pools[i].reg < capacity) { ids[br_state_pools[i].reg] = 1; n++; }
  ids[0] = 0;
  return n > 0;
}

static const br_state_pool_t* br_state_pool_for(uint16_t reg)
{
  for (unsigned i = 0; i < br_state_pool_count; i++)
    if (br_state_pools[i].reg == reg) return &br_state_pools[i];
  return 0;
}

static int brreg_valid_ref(const brreg_t* config, int phase, unsigned code)
{
  unsigned index = code & 0xffu;
  if (!index || code > UINT16_MAX) return 0;
  unsigned src = code & 0xff00u;
  if (src == BRREG_PREVIOUS || (src == BRREG_LOSER && config->active >= BRREG_STATE))
    return phase > 0 && index <= config->phases[phase - 1].count;
  if (phase && config->active < BRREG_STATE) return 0;
  if (src>=BRREG_SECOND_ORDER && src<=BRREG_FOURTH_ORDER) {
    unsigned pos=1+(src-BRREG_SECOND_ORDER)/256u;
    if (phase || config->group_sizes[0]<=pos ||
        (config->active!=BRREG_STATE && config->active!=BRREG_TABLE) || config->league<63033 || config->league>=63057 ||
        index>config->ngroups) return 0;
    for (int g=0;g<config->ngroups;g++)
      if (config->group_sizes[g]!=config->group_sizes[0]) return 0;
    return 1;
  }
  if (src==BRREG_SECOND_MASK) {
    if (phase || config->active!=BRREG_STATE || config->league<63033 || config->league>=63057 ||
        (index>>config->ngroups) || !(index & (index-1u))) return 0;
    unsigned size=0;
    for (int g=0;g<config->ngroups;g++) if (index&(1u<<g)) {
      if (config->group_sizes[g]<2 || (size && size!=config->group_sizes[g])) return 0;
      size=config->group_sizes[g];
    }
    return 1;
  }
  if (src == BRREG_EARLY_WINNER || src == BRREG_BEST_LOSER) {
    unsigned f=index>>5, rank=index&31u;
    if (src==BRREG_BEST_LOSER && phase==1 && !f && config->active==BRREG_DIRECT)
      return config->phases[0].second && rank && rank<=config->phases[0].count;
    return config->league>=63033 && config->league<63057 &&
           (config->active==BRREG_DIRECT || config->active==BRREG_STATE) &&
           f<(unsigned)phase && rank && rank<=config->phases[f].count &&
           (src==BRREG_EARLY_WINNER || config->phases[f].second);
  }
  if (src == BRREG_OVERALL && config->active >= BRREG_STATE) {
    unsigned n = 0;
    for (int g = 0; g < config->ngroups; g++) n += config->group_sizes[g];
    return index <= n;
  }
  if ((src == BRREG_FIRST_HALF || src == BRREG_SECOND_HALF) && config->active >= BRREG_STATE)
    return config->ngroups == 1 && index <= config->group_sizes[0];
  if ((src == BRREG_GROUP_LEADERS || src == BRREG_GROUP_CHALLENGERS) && config->active >= BRREG_STATE) {
    for (int g = 0; g < config->ngroups; g++) if (config->group_sizes[g] < 3) return 0;
    return index <= config->ngroups * (src == BRREG_GROUP_LEADERS ? 1u : 2u);
  }
  if (src == BRREG_INTERIOR && config->active == BRREG_STATE)
    return config->ngroups == 3 && index <= 4;
  if (src == BRREG_GROUP_TOP_FOUR) {
    if (phase || config->active != BRREG_STATE || config->ngroups != 4 || index > 16) return 0;
    for (int g = 0; g < 4; g++) if (config->group_sizes[g] < 4) return 0;
    return 1;
  }
  if (src == BRREG_BY_PERCENT && config->active == BRREG_STATE) {
    if (config->ngroups != 3 || index > 8) return 0;
    for (int g = 0; g < 3; g++) if (config->group_sizes[g] < 3) return 0;
    return 1;
  }
  return (src >> 8) < config->ngroups && index <= config->group_sizes[src >> 8];
}

#include "primera_b.h"
static void pc_ordena_grupo(br_row_t* g,unsigned n);
static int pe2_pool(uint16_t);
static int simon_q(unsigned);
static void simon_tick(int,int);
static void tarija_tick(int,int);
static int simon_pares(unsigned,const br_row_t[BRREG_GROUPS][BRREG_GROUP_SIZE],const uint32_t*,uint32_t*);
static int simon_indireto(int,uint32_t*);
static int pe2_ordem(br_row_t*,int,const uint16_t*,int,int);

__declspec(dllexport) int fl26_swiss_brregional(const uint32_t* v, int n)
{
  const int metro = v && n >= 9 && v[0] == METRO_LIGA && v[1] == METRO_REDUCIDO &&
                    v[3] == BRREG_STATE && v[5] == METRO_JOGOS && v[6] == 1 &&
                    v[7] == 3 && v[8] == METRO_CLUBES;
  const int co = v && n>=18 && v[0]==COL_GROUPS && v[1]==COL_FINAL && v[3]==1 && v[5]==24 &&
                 v[6]==2 && v[7]==1 && v[8]==4 && v[13]==4;
  const int ven2 = v && n>=19 && v[0]==346 && v[1]==1370 && v[3]==BRREG_STATE && v[6]==2 &&
                   v[8]==9 && v[18]==8 && ((v[2]==2026 && v[5]==242 && v[7]==4) ||
                   (v[2]>=2027 && v[5]==256 && v[7]==3));
  const int ven = v && n>=9 && v[0]==VEN_GROUP && v[1]==VEN_CUP && v[3]==1 && v[6]==1 && v[7]==4 &&
                  ((v[2]==2026 && v[5]==54 && v[8]==19) || (v[2]>=2027 && v[5]==60 && v[8]==20));
  int sb=v && n>=8 && v[6]==6 && ((v[0]==12717 && v[1]==13741 && v[3]==BRREG_STATE && v[5]==72 && v[7]==4) ||
         ((v[0]==429 || v[0]==1453 || v[0]==2477) && v[0]==v[1] && v[3]==BRREG_TABLE && v[5]==66 && !v[7]));
  const int pac=v && n>=19 && v[0]==PE_PAC_LIGA && v[1]==PE_PAC_CHAVE &&
                (v[2]==2026 || v[2]==2027) && v[3]==BRREG_STATE && v[5]==20 && v[6]==1 && v[7]==2 && v[8]==10;
  const int peru=v && n>=8 && ((v[0]>=63033 && v[0]<63057) || v[0]==63063 || v[0]==63082) && v[1]==v[0]+1024u &&
                 (v[3]==BRREG_STATE || v[3]==BRREG_DIRECT);
  const int pisco=v && n>=8 && v[0]==v[1] && !v[7] && v[3]==BRREG_TABLE &&
    ((n==26 && v[0]==63278 && v[5]==18 && v[6]==4 &&
      v[8]==4 && v[13]==4 && v[18]==3 && v[22]==3) ||
     (n==18 && v[0]==63279 && v[5]==12 && v[6]==2 && v[8]==4 && v[13]==4));
  const int peru_tabela=v && n>=8 && ((v[0]>=63033 && v[0]<63057) || (v[0]>=FL27_EXT_EXTRA && v[0]<FL27_EXT_EXTRA+16) || v[0]==63059 || v[0]==63078 || v[0]==63079) && v[1]==v[0] &&
                        v[3]==BRREG_TABLE;
  if (!v || n < 8 ||
      !(pac || pisco || peru_tabela || sb || (v[0]==ECL_GRUPOS && v[1]==ECL_CHAVE && v[2]>=2027 && v[3]==1 && v[5]==48 && v[6]==4 && v[7]==3) || (v[0]==CH_B && (v[1]==CH_TITULO || v[1]==CH_PERMANENCIA) && v[3]==BRREG_STATE && v[5]==240 && v[6]==1 && v[7]==1) || (v[0]==CH_COPA_GRUPO && v[1]==CH_COPA_FINAL && v[3]==1 && v[5]==48 && v[6]==4 && v[7]==2) || co || ven || ven2 || metro || (v[0]==344 && v[1]==6488 && v[3]==BRREG_STATE && v[5]==144 && v[6]==2 && v[7]==3) || (v[0] >= 1 && v[0] <= 1022 && v[1] >= 1 && v[1] <= 1022) ||
        (fl27_new_league(v[0]) && v[1] == v[0] + 1024u &&
         (v[3] == BRREG_STATE || (v[3]==BRREG_DIRECT && v[5]==0 && v[6]==1))) ||
        (v[0] == 538 && v[1] == 4096 && v[3] == BRREG_STATE && v[5] == 64 && v[6] == 4 && v[7] == 3)) ||
      (v[0] == v[1]) != (v[3] == BRREG_TABLE) ||
      v[2] < 2026 || v[2] > 2999 || v[3] > BRREG_TABLE ||
      (v[3] < BRREG_STATE && v[4] < 4) || v[4] >= 365 ||
      (v[3] != BRREG_DIRECT && !v[5]) || (!metro && !(v[0]==56320 && v[1]==57344 && v[3]==BRREG_STATE && v[5]==448 && v[6]==2 && v[7]==4) && v[5] > 256u) ||
      !v[6] || (v[6]>4 && !peru_tabela && !peru && !sb && !(v[0]==50176 && v[1]==51200 && v[3]==BRREG_STATE &&
                                v[5]==96 && v[6]==8 && v[7]==4)) || v[6] > BRREG_GROUPS || (!v[7]) != (v[3] == BRREG_TABLE) ||
      v[7] > (peru ? BRREG_PHASES : 5)) return 0;
  brreg_t config = {0};
  config.league = v[0]; config.cup = v[1]; config.year = config.first_year = v[2]; config.active = v[3];
  config.first = v[4]; config.games = v[5]; config.ngroups = v[6]; config.nphases = v[7];
  uint32_t seen[BRREG_GROUPS * BRREG_GROUP_SIZE];
  int count = 0, p = 8;
  for (int g = 0; g < config.ngroups; g++) {
    if (p >= n || v[p] < 2 || v[p] > BRREG_GROUP_SIZE || v[p] >= (unsigned)(n - p)) return 0;
    config.group_sizes[g] = (uint8_t)v[p++];
    if(config.league==56320 && config.group_sizes[g]!=14)return 0;
    if(config.league==50176 && config.group_sizes[g]!=4)return 0;
    for (int i = 0; i < config.group_sizes[g]; i++) {
      unsigned id = v[p++];
      if (!id || id > 0x3ffffu) return 0;
      for (int j = 0; j < count; j++) if (seen[j] == id) return 0;
      seen[count++] = id;
      config.ids[g][i] = id;
    }
  }
  if (count > BRREG_GROUP_SIZE) return 0;
  memcpy(config.init_ids, config.ids, sizeof config.ids);
  unsigned last = config.first;
  if (config.active == BRREG_DIRECT && last) last--;
  for (int i = 0; i < config.nphases; i++) {
    if (n - p < 3) return 0;
    unsigned first = v[p++], second = v[p++], shape = v[p++];
    unsigned ties = shape & 255u, flags = shape & ~255u;
    if (first <= last || first >= 365 || (second && (second <= first || second >= 365)) ||
        !ties || ties > (peru ? BRREG_TIES : 8) || n - p < (int)(2 * ties) ||
        (flags & ~(BRREG_AGGREGATE | BRREG_POINTS | BRREG_RESEED | BRREG_RESEED_FIRST |
                   BRREG_FIXED_HOME | BRREG_SKIP_PLAY_IN | BRREG_BRONZE | BRREG_CONDITIONAL_DROP |
                   BRREG_MARANHAO_CAMPAIGN | BRREG_SEMI_TABLE | BRREG_FINAL_FEED | BRREG_FINAL_WILDCARD | BRREG_FINAL_SLOT | BRREG_OPTIONAL_GROUP |
                   BRREG_LOWER_FIELD | BRREG_FIRST_HOME)) ||
        ((flags & BRREG_LOWER_FIELD) && (config.active != BRREG_DIRECT || i || config.ngroups != 1)) ||
        ((flags & BRREG_OPTIONAL_GROUP) && (!peru || config.active!=BRREG_STATE ||
          config.nphases!=1 || ties!=1 || second || flags!=BRREG_OPTIONAL_GROUP)) ||
        ((flags & BRREG_FINAL_SLOT) && !(flags & BRREG_FINAL_WILDCARD)) ||
        ((flags & BRREG_FINAL_WILDCARD) && (!peru || !(flags & BRREG_FINAL_FEED) ||
          i!=0 || ties!=3 || count!=6)) ||
        ((flags & BRREG_FINAL_FEED) && (!fl27_new_league(config.league) ||
          i+1!=config.nphases || !second ||
          !((peru && config.active==BRREG_STATE && ties==6 && config.ngroups==5) || (config.league==63082 && config.active==BRREG_STATE && ties==4 && config.ngroups==2) ||
            (config.active==BRREG_DIRECT && (ties==3 || ties==4) && (i || count==(int)(2*ties)))))) ||
        ((flags & BRREG_SEMI_TABLE) && (config.active != BRREG_STATE || i + 2 != config.nphases ||
                                        ties != 2 || !second)) ||
        ((flags & BRREG_MARANHAO_CAMPAIGN) && (i != 0 || config.active != BRREG_STATE ||
          config.ngroups != 3 || config.group_sizes[0] != 6 || config.group_sizes[1] != 3 ||
          config.group_sizes[2] != 3 || config.games != 27 || config.nphases != 3 || ties != 4)) ||
        ((flags & BRREG_CONDITIONAL_DROP) && (config.active != BRREG_DROP || config.nphases != 1 ||
                                            ties != 1 || !second || count != 12)) ||
        ((flags & BRREG_BRONZE) && (i == 0 || i + 1 != config.nphases || ties != 1 ||
                                   config.phases[i - 1].count != 2)) ||
        ((flags & BRREG_SKIP_PLAY_IN) && i < 2) ||
        ((flags & BRREG_POINTS) && !second) ||
        ((flags & (BRREG_RESEED | BRREG_RESEED_FIRST | BRREG_FIRST_HOME)) && !i) || (flags && config.active < BRREG_STATE)) return 0;
    brreg_phase_t* phase = &config.phases[i];
    phase->first = first; phase->second = second; phase->count = ties; phase->flags = flags;
    for (unsigned t = 0; t < ties; t++) {
      for (int s = 0; s < 2; s++) {
        unsigned ref = v[p++];
        if (!brreg_valid_ref(&config, i, ref) || (s && phase->ref[t][0] == ref)) return 0;
        for (unsigned j = 0; j < t; j++)
          if (phase->ref[j][0] == ref || phase->ref[j][1] == ref) return 0;
        phase->ref[t][s] = ref;
      }
    }
    if (flags & BRREG_OPTIONAL_GROUP) {
      unsigned a=phase->ref[0][0],b=phase->ref[0][1];
      if (a>=BRREG_GROUPS*256u || b!=a+1 || (a&255u)!=1) return 0;
    }
    if (flags & BRREG_BRONZE) {
      if (n - p < 2) return 0;
      unsigned bronze = v[p++], back = v[p++];
      if (bronze <= last || bronze > first || (back && (back <= bronze || back >= 365))) return 0;
      phase->bronze_first = (uint16_t)bronze;
      phase->bronze_second = (uint16_t)back;
    }
    last = second ? second : first;
  }
  if (n != p) return 0;
  if (pac && ((config.phases[0].count!=3 && config.phases[0].count!=4) ||
              config.phases[1].count!=2 || !config.phases[0].second ||
              !config.phases[1].second || config.phases[0].flags ||
              config.phases[1].flags!=BRREG_FIXED_HOME)) return 0;
  if (config.nphases) {
    unsigned last_round = config.phases[config.nphases - 1].count;
    if (config.active == BRREG_QUALIFIER ? last_round != 4 :
        (config.active != BRREG_DROP && last_round != 1 && !pac &&
         !(config.phases[config.nphases-1].flags & BRREG_FINAL_FEED))) return 0;
  }
  int accepted = config.nphases ? config.nphases : 1;
  for (int i = 0; i < brreg_count; i++) {
    if (brreg[i].cup != config.cup || brreg[i].first_year != config.first_year) continue;
    brreg[i] = config;
    return accepted;
  }
  if (brreg_count >= BRREG_MAX) return 0;
  brreg[brreg_count++] = config;
  return accepted;
}

typedef struct { const br_row_t* row; unsigned matches; } br_percent_row_t;

static int br_percent_better(const br_percent_row_t* left, const br_percent_row_t* right)
{
  int a = left->row->pts * (int)right->matches;
  int b = right->row->pts * (int)left->matches;
  return a == b ? br_better(left->row, right->row) : a > b;
}

static uint32_t brreg_percent_seed(const brreg_t* config, br_row_t groups[BRREG_GROUPS][BRREG_GROUP_SIZE],
                                   unsigned rank)
{
  br_percent_row_t thirds[3], seeds[8];
  for (int g = 0; g < 3; g++) {
    int games = config->group_sizes[g] - 1;
    seeds[2*g] = (br_percent_row_t){&groups[g][0], games};
    seeds[2*g+1] = (br_percent_row_t){&groups[g][1], games};
    thirds[g] = (br_percent_row_t){&groups[g][2], games};
  }
  unsigned worst = 0;
  for (unsigned i = 1; i < 3; i++)
    if (br_percent_better(&thirds[worst], &thirds[i])) worst = i;
  unsigned next = 6;
  for (unsigned i = 0; i < 3; i++) if (i != worst) seeds[next++] = thirds[i];
  for (unsigned a = 1; a < 8; a++)
    for (unsigned b = a; b && br_percent_better(&seeds[b], &seeds[b - 1]); b--) {
      br_percent_row_t swap = seeds[b]; seeds[b] = seeds[b - 1]; seeds[b - 1] = swap;
    }
  return seeds[rank].row->club;
}

#include "primera_c.h"

static uint8_t brreg_phase_kind(const brreg_t*,int);
static int brreg_results(const brreg_t*,int,uint32_t*,uint32_t*);

static uint32_t brreg_seed(unsigned code, const brreg_t* config, br_row_t groups[BRREG_GROUPS][BRREG_GROUP_SIZE],
                           const br_row_t* total, br_row_t halves[2][BRREG_GROUP_SIZE],
                           const uint32_t* winners, const uint32_t* losers)
{
  if ((config->league==AUF_C_FINAL && code==0x1001u) ||
      (config->league==AUF_C_INICIAL && ((code&0xff00u)==BRREG_GROUP_LEADERS ||
                                        (code&0xff00u)==BRREG_GROUP_CHALLENGERS)))
    return auf_c_seed(code,config,groups);
  unsigned rank = (code & 0xffu) - 1;
  switch (code & 0xff00u) {
    case BRREG_PREVIOUS: return winners[rank];
    case BRREG_LOSER: return losers[rank];
    case BRREG_SECOND_ORDER:
    case BRREG_THIRD_ORDER:
    case BRREG_FOURTH_ORDER: {
      unsigned pos=1+((code&0xff00u)-BRREG_SECOND_ORDER)/256u;
      br_row_t linhas[BRREG_GROUPS];
      for (int g=0;g<config->ngroups;g++) linhas[g]=groups[g][pos];
      br_sort(linhas,config->ngroups);
      return linhas[rank].club;
    }
    case BRREG_SECOND_MASK: {
      const br_row_t* best=NULL;
      for (int g=0;g<config->ngroups;g++) if ((code&255u)&(1u<<g))
        if (!best || br_better(&groups[g][1],best)) best=&groups[g][1];
      return best?best->club:0;
    }
    case BRREG_EARLY_WINNER: {
      uint32_t prior[BRREG_TIES];unsigned f=(code&255u)>>5;
      return brreg_results(config,f,prior,NULL)?prior[rank&31u]:0;
    }
    case BRREG_BEST_LOSER: {
      br_row_t rows[BRREG_TIES];
      uint32_t eliminados[BRREG_TIES];
      unsigned f=(code&255u)>>5;
      unsigned n=config->phases[f].count;
      rank&=31u;
      if (rank>=n || !brreg_results(config,f,NULL,eliminados)) return 0;
      losers=eliminados;
      for (unsigned i = 0; i < n; i++) {
        if (!(losers[i] >> 14)) return 0;
        rows[i] = (br_row_t){.club = losers[i], .pos = (int)i};
      }
      const uint8_t kind=brreg_phase_kind(config,f);
      br_count(rows, n, &config->cup, 1, config->year, config->cup, &kind, 1, 1);
      for (unsigned i = 0; i < n; i++) if (rows[i].played != 2) return 0;
      br_sort(rows, n);
      return rows[rank].club;
    }
    case BRREG_OVERALL: return total[rank].club;
    case BRREG_BY_PERCENT: return brreg_percent_seed(config, groups, rank);
    case BRREG_GROUP_TOP_FOUR: {
      br_row_t candidates[16];
      for (int g = 0; g < 4; g++) memcpy(candidates + 4*g, groups[g], 4*sizeof candidates[0]);
      br_sort(candidates,16);
      return candidates[rank].club;
    }
    case BRREG_FIRST_HALF: return halves[0][rank].club;
    case BRREG_SECOND_HALF: return halves[1][rank].club;
    case BRREG_GROUP_LEADERS:
    case BRREG_GROUP_CHALLENGERS: {
      br_row_t candidates[BRREG_GROUPS * 2];
      int first = (code & 0xff00u) == BRREG_GROUP_LEADERS ? 0 : 1;
      int n = 0;
      for (int g = 0; g < config->ngroups; g++)
        for (int j = first; j <= first * 2; j++) candidates[n++] = groups[g][j];
      br_sort(candidates, n);
      return candidates[rank].club;
    }
    case BRREG_INTERIOR: {
      br_row_t contenders[] = {groups[1][0], groups[1][1], groups[2][0], groups[2][1]};
      br_sort(contenders, 4);
      return contenders[rank].club;
    }
    default: return groups[code >> 8][rank].club;
  }
}

static uint8_t brreg_phase_kind(const brreg_t* config, int phase)
{
  return brreg_kind[BRREG_PHASES - config->nphases + phase];
}

static int brreg_em_campo(const unsigned char* m) { return m[0x1d] | m[0x20] | m[0x1e] | m[0x21]; }
static uint32_t brreg_advantage(const uint32_t* slot, unsigned mode)
{
  const uint16_t* ids = (const uint16_t*)(slot + 2);
  unsigned char* a = ko_sl_match(slot, 0);
  if (!a || !(a[7] & 0x40)) return 0;
  int home_goals = a[0x1c] - a[0x1f];
  uint32_t w;
  if (ids[1] == 0xffff) {
    if (!home_goals && brreg_em_campo(a) && brreg_score_winner(slot, &w)) return canon_club(w);
    return canon_club(*(uint32_t*)(a + (home_goals >= 0 ? 0x14 : 0x18)));
  }
  unsigned char* b = ko_sl_match(slot, 1);
  if (!b || !(b[7] & 0x40)) return 0;
  int away_goals = b[0x1f] - b[0x1c];
  int balance = home_goals + away_goals;
  if (!balance && brreg_em_campo(b) && brreg_score_winner(slot, &w)) return canon_club(w);
  if (mode & BRREG_POINTS) {
    int points = (home_goals > 0) - (home_goals < 0) + (away_goals > 0) - (away_goals < 0);
    if (points || !(mode & BRREG_AGGREGATE)) balance = points;
  }
  return canon_club(*(uint32_t*)(a + (balance > 0 ? 0x14 : 0x18)));
}

static int brreg_score_winner(const uint32_t* slot, uint32_t* winner)
{
  const uint16_t* ids = (const uint16_t*)(slot + 2);
  const unsigned char* first = ko_sl_match(slot, 0);
  if (!first || !(first[7] & 0x40)) return 0;
  uint32_t home = *(const uint32_t*)(first + 0x14), away = *(const uint32_t*)(first + 0x18);
  int goals = ko_goals(first, 0) - ko_goals(first, 1);
  int penalties = first[0x1e] - first[0x21];
  if (ids[1] != 0xffff) {
    const unsigned char* second = ko_sl_match(slot, 1);
    if (!second || !(second[7] & 0x40) || !same_club(home, *(const uint32_t*)(second + 0x18)) ||
        !same_club(away, *(const uint32_t*)(second + 0x14))) return 0;
    goals += ko_goals(second, 1) - ko_goals(second, 0);
    penalties = second[0x21] - second[0x1e];
  }
  if (!goals) goals = penalties;
  if (!goals && ids[1] != 0xffff) {

    static uint16_t avisado = 0xffff;
    if (avisado != ids[1]) {
      avisado = ids[1];
      logf("fl26swiss: tie %u/%u level on aggregate with no shoot-out; the second leg's host goes through", ids[0], ids[1]);
    }
    *winner = away;
    return 1;
  }
  if (!goals) return 0;
  *winner = goals > 0 ? home : away;
  return 1;
}

#include "copa_peru_lambayeque_runtime.h"
static int brreg_kind_results(const brreg_t* config, uint8_t kind, const brreg_phase_t* stage,
                              uint32_t* winners, uint32_t* losers)
{
  unsigned char* round = ko_round(config->cup, kind);
  if (ko_slots(round) != stage->count ||
      !br_round_complete(config->cup, kind, config->year, stage->count, stage->second != 0)) return 0;
  unsigned seen = 0;
  for (int j = 0; j < stage->count; j++) {
    uint32_t* slot = ko_slot(round, j);
    unsigned t = (slot[3] >> 22) & 0x1f;
    if (t >= stage->count || (seen & (1u << t))) return 0;
    seen |= 1u << t;
    int lamb=(config->league==PE_LAMB_LIGA && config->cup==PE_LAMB_CHAVE &&
              (config->year==2026 || config->year==2027) && stage->second);
    if (winners || losers || lamb) {
      uint32_t winner=0;
      if (lamb) {
        if (!pe_lamb_resultado(slot,&winner)) return 0;
      } else if (stage->flags & (BRREG_POINTS | BRREG_AGGREGATE)) {
        winner=brreg_advantage(slot,stage->flags);
      } else if (!brreg_score_winner(slot,&winner)) return 0;
      if (!(winner >> 14)) return 0;
      if (winners) winners[t] = canon_club(winner);
      if (losers) losers[t] = canon_club(same_club(winner, slot[0]) ? slot[1] : slot[0]);
    }
  }
  return 1;
}

static int pc_compara(const br_row_t*,const br_row_t*);

static int pe_pac_tabela_ordem(const br_row_t* a,const br_row_t* b)
{
  int ordem=pc_compara(a,b);
  return ordem?ordem:a->w-b->w;
}

static void pe_pac_ordenar(br_row_t* tabela,unsigned n)
{
  for (unsigned i=1;i<n;i++) {
    br_row_t linha=tabela[i];
    unsigned j=i;
    for (;j && pe_pac_tabela_ordem(&linha,tabela+j-1)>0;j--) tabela[j]=tabela[j-1];
    tabela[j]=linha;
  }
}

static int pe_pac_vagas(const brreg_t* config,uint32_t campo[2])
{
  const unsigned fase=config->nphases-1;
  const uint8_t kind=brreg_phase_kind(config,fase);
  uint32_t vencedores[2];
  if (config->phases[fase].count!=2 ||
      !brreg_kind_results(config,kind,&config->phases[fase],vencedores,NULL) ||
      same_club(vencedores[0],vencedores[1])) return 0;
  br_row_t campanha[2]={{.club=vencedores[0]},{.club=vencedores[1]}};
  br_count(campanha,2,&config->cup,1,config->year,config->cup,&kind,1,0);
  if (campanha[0].played!=2 || campanha[1].played!=2) return 0;

  int ordem=pe_pac_tabela_ordem(campanha,campanha+1);

  unsigned primeiro=ordem<0;
  campo[0]=vencedores[primeiro];campo[1]=vencedores[1-primeiro];
  return 1;
}

#define AUF_DIV_D 5120u
#define AUF_PLAYOFF_D 6144u
static int brreg_tables(const brreg_t*, int, br_row_t[BRREG_GROUPS][BRREG_GROUP_SIZE], br_row_t*);
static int auf_dc_config(brreg_t*);

static int brreg_results(const brreg_t* config, int index, uint32_t* winners, uint32_t* losers)
{
  if (config->league==AUF_C_FINAL && config->cup==AUF_C_ACESSO && index==0) {
    uint32_t initial=auf_c_inicial_winner(config->year);
    br_row_t groups[BRREG_GROUPS][BRREG_GROUP_SIZE], ranked[BRREG_GROUP_SIZE];
    if (!initial || brreg_tables(config,config->year,groups,ranked)!=18) return 0;
    for (int i=0;i<18;i++) if(ranked[i].played!=17) return 0;
    if(same_club(initial,ranked[0].club) || same_club(initial,ranked[1].club)) {
      if(winners) winners[0]=ranked[1].club;
      if(losers) losers[0]=ranked[2].club;
      return 1;
    }
  }

  if (config->league == AUF_DIV_D && config->cup == AUF_PLAYOFF_D &&
      config->nphases == 4 && index == 3) {
    uint32_t winner, runner;
    if (!brreg_kind_results(config, brreg_phase_kind(config,2), &config->phases[2], &winner, &runner)) return 0;
    br_row_t groups[BRREG_GROUPS][BRREG_GROUP_SIZE], overall[BRREG_GROUP_SIZE];
    int clubs=brreg_tables(config,config->year,groups,overall);
    if(clubs<8 || clubs>12 || overall[0].played!=clubs-1)return 0;
    if (same_club(winner,overall[0].club)) {
      if (winners) winners[0] = winner;
      if (losers) losers[0] = runner;
      return 1;
    }
  }
  return brreg_kind_results(config,brreg_phase_kind(config,index),&config->phases[index],winners,losers);
}

static int br_para_eliminated(const brreg_t* elite, int phase, br_row_t* rows)
{
  if (phase < 0 || phase > 1 || elite->cup != PA_FINAIS || elite->nphases != 3) return 0;
  unsigned count = elite->phases[phase].count;
  uint32_t lost[4];
  if (count != (phase ? 2u : 4u) || !brreg_results(elite, phase, NULL, lost)) return 0;
  for (unsigned i = 0; i < count; i++) rows[i] = (br_row_t){.club = lost[i], .pos = (int)i};
  const uint16_t regs[] = {elite->league, elite->cup};
  br_count(rows, count, regs, 2, elite->year, 0, NULL, 0, 1);
  for (unsigned i = 0; i < count; i++) if (rows[i].played != 7 + phase) return 0;
  br_sort(rows, count);
  return count;
}

static int br_grao_seeds(const brreg_t* cup, int phase, br_row_t* overall)
{
  if (phase == 2) return 1;
  for (int i = 0; i < brreg_count; i++) {
    const brreg_t* elite = &brreg[i];
    if (elite->league == cup->league && elite->cup == PA_FINAIS && elite->year == cup->year)
      return br_para_eliminated(elite, phase, overall + (phase ? 2 : 4));
  }
  return 0;
}

static int br_mg_interior(const uint32_t* winners, const uint32_t* losers)
{
  for (int i=0;i<2;i++)
    if (!brcup_has(br_mg.capital,3,winners[i] >> 14) || brcup_has(br_mg.capital,3,losers[i] >> 14)) return 0;
  return 1;
}

static int brreg_bronze(const brreg_t* config, uint32_t* winner, uint32_t* loser)
{
  unsigned char* round = ko_round(config->cup, BRREG_BRONZE_KIND);
  if (!orc_fresh(config->cup, round, config->year) || ko_slots(round) != 1) return 0;
  uint32_t* slot = ko_slot(round, 0);
  if (!brreg_score_winner(slot, winner)) return 0;
  *loser = same_club(*winner, slot[0]) ? slot[1] : slot[0];
  return 1;
}

static const brgrid_t* brreg_grid(uint16_t reg, unsigned count)
{
  for (int i = 0; i < brgrid_count; i++)
    if (brgrid[i].reg == reg && brgrid[i].clubs == count) return &brgrid[i];
  return 0;
}

#include "equador.h"

__declspec(dllexport) int fl26_swiss_brstate_pool(const uint32_t* v, int n)
{
  int auf = auf_c_pool(v,n);
  int pe=v && n>=8 && v[0]==344 && pe2_pool(v[1]) && n==(v[1]>=4440?8:9) && v[3]==6;
  int sb=v && n==9 && (v[0]==429 || v[0]==1453 || v[0]==2477) && simon_q(v[1]) && v[3]==6;
  if (!v || (!auf && !pe && !sb && n!=9 && n!=11) || !v[0] || (!auf && !sb && v[0]>1022) || v[1]==v[0] ||
      (!auf && !pe && !sb && v[1] > 1022 && (!ec_fonte(v[1]) || ec_fonte(v[1]) != v[0])) || !brreg_grid((uint16_t)v[1], n - 5) || v[2] >= 365 ||
      (!pe && v[3] != (unsigned)n - 6 && v[3] != 2 * ((unsigned)n - 6)) ||
      v[4] < 2026 || v[4] > 2999) return 0;
  br_state_pool_t next = {.source = v[0], .reg = v[1], .first = v[2], .games = v[3],
                          .starting_year = v[4], .count = (uint8_t)(n - 5)};
  int knockout = (v[5] & BRREG_PREVIOUS) != 0;
  if (knockout && next.count != 4) return 0;
  for (int i = 0; i < next.count; i++) {
    if (!v[5 + i] || v[5 + i] > UINT16_MAX) return 0;
    if (((v[5 + i] & BRREG_PREVIOUS) != 0) != knockout) return 0;
    for (int j = 0; j < i; j++) if (next.seeds[j] == v[5 + i]) return 0;
    next.seeds[i] = (uint16_t)v[5 + i];
  }
  for (unsigned i = 0; i < br_state_pool_count; i++) {
    if (br_state_pools[i].reg != next.reg) continue;
    br_state_pools[i] = next;
    return 1;
  }
  if (br_state_pool_count >= sizeof br_state_pools / sizeof *br_state_pools) return 0;
  br_state_pools[br_state_pool_count++] = next;
  return 1;
}

__declspec(dllexport) int fl26_swiss_brstate_forro(const uint32_t* v, int n)
{
  if (!v || n != 35 || !v[0] || v[0] > 1022 || v[1] == v[0] || v[1] > 1022 ||
      !brreg_grid((uint16_t)v[1], 24) || v[2] >= 365 || v[3] < 2026 || v[3] > 2999) return 0;
  for (int i = 4; i < n; i++) {
    if (!v[i] || v[i] > 0x3ffffu) return 0;
    for (int j = 4; j < i; j++) if (v[j] == v[i]) return 0;
  }
  br_forro.frevo = (uint16_t)v[0]; br_forro.forro = (uint16_t)v[1];
  br_forro.first = (uint16_t)v[2]; br_forro.year = (uint16_t)v[3];
  memcpy(br_forro.ids, v + 4, sizeof br_forro.ids);
  return 31;
}

static int pacena_order(br_row_t* rows, unsigned n, unsigned year)
{
  int away[BRREG_GROUP_SIZE] = {0};
  uint32_t count = 0;
  const unsigned char* matches = br_matches(&count);
  for (uint32_t k = 0; matches && k < count; k++) {
    const unsigned char* m = matches + (size_t)k * MATCH_STRIDE;
    if (*(const uint16_t*)m == 0xffff || !(m[7] & 0x40) ||
        *(const uint16_t*)(m+4) != 538 || *(const uint16_t*)(m+8) != year) continue;
    for (unsigned i=0; i<n; i++)
      if (same_club(rows[i].club, *(const uint32_t*)(m+0x18))) away[i] += m[0x1f];
  }
  for (unsigned i=0; i<n; i++) rows[i].pos = -away[i];
  br_sort(rows, n);
  desempate_sorteio(rows,n,sizeof *rows,br_q,(int)year);
  return 1;
}

#include "futve2.h"

static int brreg_lower_pick(const brreg_t* final, const brreg_t* top, const uint32_t* listed,
                            unsigned count, uint32_t* ids)
{
  unsigned n = 0, want = final->group_sizes[0];
  const brreg_t* pool[] = {final, top};
  for (int s = 0; s < 2; s++)
    for (int g = 0; g < pool[s]->ngroups; g++)
      for (int j = 0; j < pool[s]->group_sizes[g]; j++) {
        uint32_t id = pool[s]->init_ids[g][j];
        int taken = 0;
        for (unsigned k = 0; k < count; k++) taken |= (listed[k] >> 14) == id;
        for (unsigned k = 0; k < n; k++) taken |= ids[k] == id;
        if (taken) continue;
        if (n == want) return -1;
        ids[n++] = id;
      }
  return n == want ? (int)n : -1;
}

static int brreg_in_year(const brreg_t*, int);

static int brreg_lower_field(const brreg_t* final, int year, uint32_t* ids)
{
  if (final->active != BRREG_DIRECT || !(final->phases[0].flags & BRREG_LOWER_FIELD)) return 0;
  const brreg_t* top = 0;
  for (int i = 0; i < brreg_count; i++)
    if (brreg[i].league == final->league && brreg[i].active == BRREG_STATE && brreg_in_year(&brreg[i], year))
      top = &brreg[i];
  unsigned char* rec = get_rec(final->league);
  if (!top || !rec) return -1;
  return brreg_lower_pick(final, top, rec_clubs(rec), rec_count(rec), ids);
}

static int brreg_tables(const brreg_t* config, int year, br_row_t groups[BRREG_GROUPS][BRREG_GROUP_SIZE],
                        br_row_t* overall)
{
  brreg_t copy;
  if(config->league==5120 || config->league==17408) {
    copy=*config;
    if(!auf_dc_config(&copy))return 0;
    config=&copy;
  }
  unsigned n = 0;
  for (int g = 0; g < config->ngroups; g++) n += config->group_sizes[g];
  if(ch_ascenso_config(config)){
    if(!ch_ascenso_table(config,year,overall))return 0;
    memcpy(groups[0],overall,16*sizeof *overall);
    return 1;
  }
  if(ecl_config(config)) return ecl_tabelas(config,year,groups,overall,1);
  if(ch_config(config)){
    uint32_t best[4];if(!ch_semis(config,year,best))return 0;
    for(unsigned i=0;i<4;i++)groups[0][i]=(br_row_t){.club=best[i]};
    return 1;
  }
  if(co_config(config))return co_seeds(config,year,groups);
  if (ven2_config(config)) return ven2_rank(config,VEN_LOW,year,groups);
  if (ven_config(config)) return ven_seeds(config,year,groups[0]);
  if (config->league == METRO_LIGA && config->cup == METRO_REDUCIDO) {
    unsigned char* rec=get_rec(config->league);
    uint32_t cap=0;
    const unsigned char* matches=br_matches(&cap);
    unsigned n=rec?rec_count(rec):0;
    if (!n || !metro_order(matches,cap,year,rec_clubs(rec),n,overall)) return 0;
    memcpy(groups[0],overall,n*sizeof(*overall));
    return (int)n;
  }
  int linked_table = config->active == BRREG_STATE || config->active == BRREG_DROP ||
                     config->active == BRREG_QUALIFIER || config->active == BRREG_TABLE;
  unsigned char* rec = linked_table ? get_rec(config->league) : 0;
  const brgrid_t* plan = rec ? brreg_grid(config->league, n) : 0;
  unsigned slots[BRREG_GROUP_SIZE];
  if (linked_table && (!rec || rec_count(rec) != n || !plan ||
      !brgrid_slots(plan, rec_clubs(rec), slots))) return 0;
  uint32_t lower[BRREG_GROUP_SIZE];
  int lower_n = brreg_lower_field(config, year, lower);
  if (lower_n < 0) return 0;
  unsigned used = 0;
  for (int g = 0; g < config->ngroups; g++) {
    unsigned count = config->group_sizes[g];
    for (unsigned j = 0; j < count; j++) {
      uint32_t team = lower_n ? lower[j] : config->ids[g][j];
      if (rec) {
        unsigned k = 0;
        while (k < n && plan->ids[k] != team) k++;
        if (k == n) return 0;
        team = rec_clubs(rec)[slots[k]];
      } else team = br_registered_team(team);
      if (!(team >> 14) || team == UINT32_MAX) return 0;
      groups[g][j] = (br_row_t){.club = team, .pos = (int)(used + j)};
    }
    int ec = config->active == BRREG_TABLE && (ec_ativo(config->league, year) || (config->league==224 && year>=2027));
    if (ec && !ec_ordem(groups[g], count, config->league, 0, year)) return 0;
    if (!ec && config->active != BRREG_DIRECT)
      br_count(groups[g], count, &config->league, 1, year, 0, 0, 0, 1);
    memcpy(overall + used, groups[g], count * sizeof(br_row_t));
    if (config->league == 538 && config->cup == 4096) {
      if (!pacena_order(groups[g], count, year)) return 0;
    } else if (config->league==56320 && config->cup==57344) {
      pc_ordena_grupo(groups[g],count);desempate_sorteio(groups[g],count,sizeof(br_row_t),pc_q,year);
    }
    else if (config->league==50176 || config->league==AUF_C_INICIAL || config->league==AUF_C_FINAL) auf_c_sort(groups[g],count,0);
    else if (config->league==PE_PAC_LIGA) pe_pac_ordenar(groups[g],count);
    else if (config->league==344) {
      if (!pe2_ordem(groups[g],count,&config->league,1,year) && groups[g][0].played==16) return 0;
    } else if (config->league==429 || config->league==1453 || config->league==2477 || config->league==12717) {
      if (!pe2_ordem(groups[g],count,&config->league,1,year) && groups[g][0].played==2*(int)(count-1)) return 0;
    } else if (!ec) { br_sort(groups[g], count); br_state_group_cd(groups[g], count, config->league, (uint16_t)year); }
    used += count;
  }
  if (config->league==AUF_C_INICIAL || config->league==AUF_C_FINAL) auf_c_sort(overall,n,0);
  else if (config->league==PE_PAC_LIGA) memcpy(overall,groups[0],n*sizeof *overall);
  else { br_sort(overall,n); if (config->ngroups > 1) br_state_group_cd(overall, n, config->league, (uint16_t)year); }
  if (config->ngroups == 1 && linked_table && config->games == n * (n - 1) / 2) {
    br_state_tiebreaks(overall,n,config->league,(uint16_t)year);
    memcpy(groups[0],overall,n * sizeof(*overall));
  }
  if (((config->league==br_mg.league && config->cup==br_mg.cup) || br_carioca(config)) && config->ngroups==2 &&
      config->group_sizes[0]==6 && config->group_sizes[1]==6) {
    for (int pos=0;pos<6;pos++) {
      overall[2*pos]=groups[0][pos]; overall[2*pos+1]=groups[1][pos];
      br_sort(overall+2*pos,2);
      if (br_carioca(config) || (config->league < 1024 && br_state_wins_first[config->league] >= 5)) {
        br_row_t *a=overall+2*pos, *b=a+1;
        int result;
        if (a->pts==b->pts && a->w==b->w && a->gd==b->gd && a->gf==b->gf &&
            br_direct_result(config->league,year,a->club,b->club,&result) && result<0) {
          br_row_t tmp=*a; *a=*b; *b=tmp;
        }
      }
    }
  }
  return (int)n;
}

static int brreg_half_tables(const brreg_t* config, br_row_t halves[2][BRREG_GROUP_SIZE])
{
  const unsigned n = config->group_sizes[0];
  const brgrid_t* plan = brreg_grid(config->league, n);
  unsigned char* rec = get_rec(config->league);
  unsigned slots[BRREG_GROUP_SIZE];
  if (!plan || !(plan->flags & BRGRID_RETURN) || !rec || rec_count(rec) != n ||
      !brgrid_slots(plan, rec_clubs(rec), slots)) return 0;
  const uint32_t* teams = rec_clubs(rec);
  uint8_t assignments[BRREG_GROUP_SIZE][BRREG_GROUP_SIZE] = {{0}};
  for (unsigned i = 0; i < plan->count; i++) {
    const brgrid_pair_t* pair = &plan->pairs[i];
    assignments[slots[pair->home]][slots[pair->away]] = (uint8_t)(pair->leg + 1);
  }
  uint32_t cap = 0;
  unsigned char* matches = br_matches(&cap);
  if (!matches) return 0;
  memset(halves, 0, 2 * BRREG_GROUP_SIZE * sizeof(br_row_t));
  for (unsigned i = 0; i < n; i++) {
    halves[0][i].club = halves[1][i].club = teams[i];
    halves[0][i].pos = halves[1][i].pos = (int)i;
  }
  for (uint32_t i = 0; i < cap; i++) {
    const unsigned char* m = matches + (size_t)i * MATCH_STRIDE;
    if (*(const uint16_t*)m == 0xffff || !(m[7] & 0x40) || *(const uint16_t*)(m + 4) != config->league ||
        *(const uint16_t*)(m + 8) != config->year) continue;
    unsigned h = 0, a = 0;
    while (h < n && !same_club(teams[h], *(const uint32_t*)(m + 0x14))) h++;
    while (a < n && !same_club(teams[a], *(const uint32_t*)(m + 0x18))) a++;
    if (h == n || a == n || !assignments[h][a]) return 0;
    br_row_t* row = halves[assignments[h][a] - 1];
    int goal_h = m[0x1c], goal_a = m[0x1f];
    row[h].pts += goal_h > goal_a ? 3 : goal_h == goal_a;
    row[a].pts += goal_a > goal_h ? 3 : goal_h == goal_a;
    row[h].w += goal_h > goal_a; row[a].w += goal_a > goal_h;
    row[h].gd += goal_h - goal_a; row[a].gd += goal_a - goal_h;
    row[h].gf += goal_h; row[a].gf += goal_a;
  }
  br_sort(halves[0], n); br_sort(halves[1], n);
  return 1;
}

static unsigned brreg_append(uint32_t* out, unsigned n, uint32_t handle)
{
  uint32_t id = handle >> 14;
  if (!id || handle == UINT32_MAX || n == BRREG_GROUP_SIZE) return n;
  for (unsigned i = 0; i < n; i++) if (out[i] == id) return n;
  out[n++] = id;
  return n;
}

static int br_ma_campaign(const brreg_t* config, br_row_t* rows, int n)
{
  const brgrid_t* grid = brreg_grid(config->league, 12);
  unsigned char* rec = get_rec(config->league);
  unsigned slots[12];
  if (!grid || !rec || rec_count(rec) != 12 || !brgrid_slots(grid, rec_clubs(rec), slots)) return 0;
  const uint32_t* teams = rec_clubs(rec);
  uint32_t omitted[3][2];
  unsigned pairs = 0;
  for (unsigned i = 0; i < grid->count; i++) {
    const brgrid_pair_t* pair = &grid->pairs[i];
    if (pair->md || !brcup_has(config->ids[0], 6, grid->ids[pair->home])) continue;
    if (pairs == 3 || !brcup_has(config->ids[0], 6, grid->ids[pair->away])) return 0;
    omitted[pairs][0] = teams[slots[pair->home]];
    omitted[pairs++][1] = teams[slots[pair->away]];
  }
  if (pairs != 3) return 0;
  uint32_t cap = 0;
  const unsigned char* table = br_matches(&cap);
  if (!table) return 0;
  for (int i = 0; i < n; i++) rows[i].pts = rows[i].w = rows[i].gd = rows[i].gf = 0;
  unsigned seen = 0, group_games = 0;
  for (uint32_t i = 0; i < cap; i++) {
    const unsigned char* m = table + (size_t)i * MATCH_STRIDE;
    uint16_t reg = *(const uint16_t*)(m+4);
    if ((reg != config->league && reg != config->cup) || *(const uint16_t*)m == 0xffff ||
        *(const uint16_t*)(m+8) != config->year || !(m[7] & 0x40)) continue;
    uint32_t clubs[2] = {*(const uint32_t*)(m+0x14), *(const uint32_t*)(m+0x18)};
    if (reg == config->league) {
      group_games++;
      unsigned j = 0;
      while (j < pairs && !(same_club(clubs[0], omitted[j][0]) && same_club(clubs[1], omitted[j][1]))) j++;
      if (j < pairs) {
        if (seen & (1u << j)) return 0;
        seen |= 1u << j;
        continue;
      }
    }
    int goals[2] = {m[0x1c], m[0x1f]};
    for (unsigned side = 0; side < 2; side++) for (int k = 0; k < n; k++) {
      if (!same_club(clubs[side], rows[k].club)) continue;
      int gf = goals[side], ga = goals[1-side];
      rows[k].pts += gf > ga ? 3 : gf == ga;
      rows[k].w += gf > ga;
      rows[k].gf += gf;
      rows[k].gd += gf-ga;
    }
  }
  return seen == 7 && group_games == config->games;
}

static int pe_local_regulamento(int ano,uint16_t r);
static int pe_ano_regra(int ano);
#define BRREG_ANO_REGRA pe_ano_regra
static int brreg_in_year(const brreg_t* config, int year)
{
  int local=pe_local_regulamento(0,config->league);

#ifndef BRREG_ANO_REGRA
#define BRREG_ANO_REGRA(a) (a)
#endif
  if (year < config->first_year || (local && BRREG_ANO_REGRA(year)!=config->first_year)) return 0;
  for (int i = 0; i < brreg_count; i++)
    if (brreg[i].cup == config->cup && brreg[i].first_year > config->first_year && brreg[i].first_year <= year)
      return 0;
  return 1;
}

static int brcup_best_campaign(br_row_t* rows, const unsigned* stages, unsigned n,
                               const uint32_t* already, unsigned taken, uint32_t* chosen)
{
  int best = -1, tied = 0;
  for (unsigned k = 0; k < n; k++) {
    if (brcup_has(already, taken, rows[k].club >> 14)) continue;
    if (best >= 0 && stages[k] < stages[best]) continue;
    br_row_t a = rows[k];
    a.pos = 0;
    if (best >= 0 && stages[k] == stages[best]) {
      br_row_t b = rows[best];
      b.pos = 0;
      if (br_better(&b, &a)) continue;
      if (!br_better(&a, &b)) { tied = 1; continue; }
    }
    best = (int)k;
    tied = 0;
  }
  if (best < 0 || tied) return 0;
  *chosen = rows[best].club >> 14;
  return 1;
}

__declspec(dllexport) int fl26_swiss_brcup_regional_substitute(uint32_t reg, uint32_t kind, uint32_t seed,
                    uint32_t year, const uint32_t* taken, unsigned count, uint32_t* chosen)
{
  if (!g_base || !taken || !chosen || count < 20 || count > 25 || year < 2026 || year > 2999) return 0;
  if (g_sd.on && reg == g_sd.reg && kind == 0x35 && seed == 0) {

    br_row_t rows[4] = {0};
    unsigned stages[4] = {2, 2, 1, 1};
    uint32_t ties[32][3];
    if (sd_round(5, year, ties) != 2) return 0;
    for (int i = 0; i < 2; i++)
      rows[i].club = same_club(ties[i][0], ties[i][2]) ? ties[i][1] : ties[i][0];
    if (sd_round(4, year, ties) != 2) return 0;
    for (int i = 0; i < 2; i++) rows[2+i].club = ties[i][2];
    uint16_t regs[BR_MAXG+1];
    for (int i = 0; i < g_sd.ng; i++) regs[i] = g_sd.g[i];
    regs[g_sd.ng] = g_sd.reg;
    br_count(rows, 4, regs, g_sd.ng+1, year, 0, 0, 0, 1);
    return brcup_best_campaign(rows, stages, 4, taken, count, chosen);
  }
  for (int i = 0; i < brreg_count; i++) {
    brreg_t config = brreg[i];
    if (config.cup != reg || config.active != 1 || !brreg_in_year(&config, year)) continue;
    int final = config.nphases-1;
    int first_group = 0, end_group = config.ngroups;
    if (kind == 0x34 && config.ngroups == 4 && config.nphases == 3 && seed < 2) {
      final--; first_group = 2*(int)seed; end_group = first_group + 2;
    } else if (kind != 0x35 || seed != 0) return 0;
    config.year = (uint16_t)year;
    int played = 0;
    if (br_reg_matches(config.league, year, &played) != config.games || played != config.games) return 0;
    br_row_t rows[BRREG_GROUP_SIZE] = {0};
    unsigned stage[BRREG_GROUP_SIZE] = {0}, n = 0;
    for (int g = first_group; g < end_group; g++)
      for (unsigned j = 0; j < config.group_sizes[g]; j++) {
        uint32_t handle = br_registered_team(config.ids[g][j]);
        if (n == BRREG_GROUP_SIZE || !brcup_team(handle >> 14)) return 0;
        rows[n++].club = handle;
      }
    uint8_t kinds[BRREG_PHASES];
    for (int r = 0; r <= final; r++) {
      uint32_t win[BRREG_TIES], lost[BRREG_TIES];
      if (!brreg_results(&config, r, win, lost)) return 0;
      kinds[r] = brreg_phase_kind(&config, r);
      for (unsigned t = 0; t < config.phases[r].count; t++)
        for (unsigned j = 0; j < n; j++) {
          if (same_club(rows[j].club, lost[t])) stage[j] = (unsigned)r+1;
          if (r == final && t == seed && same_club(rows[j].club, win[t])) stage[j] = (unsigned)r+2;
        }
    }
    uint16_t regs[] = {config.league, config.cup};
    br_count(rows, n, regs, 2, year, config.cup, kinds, final+1, 1);
    return brcup_best_campaign(rows, stage, n, taken, count, chosen);
  }
  return 0;
}

__declspec(dllexport) uint32_t fl26_swiss_ch_liguilla_winner(unsigned year)
{
    int played=0;
    if(year<2026 || year>2999 || br_reg_matches(CH_LIGUILLA,year,&played)!=12 || played!=12)return 0;
    for(int i=0;i<brreg_count;i++){
        brreg_t c=brreg[i];
        if(c.league!=CH_B || c.cup!=CH_LIGUILLA || c.nphases!=3 || !brreg_in_year(&c,(int)year))continue;
        c.year=(uint16_t)year;
        uint32_t winner=0;
        for(int r=0;r<3;r++)if(!brreg_results(&c,r,r==2?&winner:NULL,NULL))return 0;
        return winner>>14;
    }
    return 0;
}
static uint16_t brreg_registering;

static void brreg_register(uint16_t reg, int year, const char* label)
{
  brreg_registering = reg;
  orc_register(reg, year, label);
  brreg_registering = 0;
}

static uint32_t auf_c_inicial_winner(uint16_t year)
{
  for (int i=0;i<brreg_count;i++) {
    brreg_t c=brreg[i];
    uint32_t winner=0;
    if (c.league!=AUF_C_INICIAL || c.cup!=AUF_C_CHAVE || !brreg_in_year(&c,year)) continue;
    c.year=year;
    if (brreg_results(&c,1,&winner,0)) return winner;
  }
  return 0;
}

static int auf_d_promoted(uint16_t year, uint32_t* winner)
{
  for (int i=0; i<brreg_count; i++) {
    brreg_t config = brreg[i];
    if (config.league != AUF_DIV_D || config.cup != AUF_PLAYOFF_D || !brreg_in_year(&config,year)) continue;
    config.year = year;
    return brreg_results(&config,3,winner,0);
  }
  return 0;
}

__declspec(dllexport) int fl26_swiss_ven_table(uint16_t reg,int year,uint32_t* out,uint8_t* played,int capacity)
{
  if(reg!=VEN_TOP && reg!=VEN_LOW)return -1;
  for(int i=0;i<brreg_count;i++){
    brreg_t c=brreg[i];
    if(!ven2_config(&c) || !brreg_in_year(&c,year))continue;
    if(!out || !played || capacity<(reg==VEN_TOP?14:17))return 0;
    br_row_t rows[BRREG_GROUPS][BRREG_GROUP_SIZE];
    c.year=year;int n=ven2_rank(&c,reg,year,rows);
    if(!n)return 0;
    if(reg==VEN_TOP){
      for(int j=0;j<n;j++){out[j]=rows[0][j].club;played[j]=(uint8_t)rows[0][j].played;}
      return n;
    }
    uint32_t winner=0;
    if(!brreg_results(&c,c.nphases-1,&winner,NULL))return 0;
    if(ven2_reserve(winner>>14))return -2;
    int used=0;
    for(int selection_pass=0;selection_pass<2;selection_pass++)for(int g=0;g<2;g++)for(int j=0;j<c.group_sizes[g];j++){
      const br_row_t* r=&rows[g][j];int champ=same_club(winner,r->club);
      if(selection_pass==0 ? !champ : champ)continue;
      if(selection_pass && !used)return 0;
      out[used]=r->club;played[used++]=(uint8_t)r->played;
    }
    return used==17?used:0;
  }
  return -1;
}

static uint16_t pacena_final(uint16_t reg)
{
  if (reg == AUF_DIV_D) for (int i=0; i<brreg_count; i++)
    if (brreg[i].league == reg && brreg[i].cup == AUF_PLAYOFF_D) return AUF_PLAYOFF_D;
  if(reg==ECL_GRUPOS)for(int i=0;i<brreg_count;i++)if(ecl_config(brreg+i))return ECL_CHAVE;
  if(reg==CH_COPA_GRUPO)for(int i=0;i<brreg_count;i++)if(ch_config(brreg+i))return CH_COPA_FINAL;
  if(reg==COL_I && co_owned_playoff(COL_QF))return COL_QF;
  if((reg==COL_II || reg==COL_GROUPS) && co_owned_playoff(COL_FINAL))return COL_FINAL;
  if (reg==VEN_LOW) for (int i=0;i<brreg_count;i++) if (ven2_config(brreg+i)) return VEN2_FINAL;
  if (reg==VEN_GROUP) for (int i=0;i<brreg_count;i++) if (ven_config(brreg+i)) return VEN_CUP;
  if (reg == 538) for (int i=0; i<brreg_count; i++)
    if (brreg[i].league == reg && brreg[i].cup == 4096) return 4096;
  return reg;
}

static int brreg_owns_bracket(uint16_t reg, int year)
{
  for (int i = 0; i < brreg_count; i++) {
    const brreg_t* config = &brreg[i];
    if (config->cup == reg && config->active && config->active != BRREG_TABLE &&
        (!co_config(config) || co_opened()) &&
        brreg_in_year(config, year)) return 1;
  }
  return 0;
}

static int ca_porta_fechada(uint32_t reg);
static int chcup_ativo(void);
static int arg_copas_ativas(void);
static int col_super_ativa(void);
static int ce_ativa(void);
static int ur_copas_ativas(void);
static int recopa_peru_ativa(void);
static int aucup_ativa(void);
static int betcup_ativa(void);
static int apf_honor_ativa(void);

static int supercopa_porta_fechada(uint32_t reg, uint32_t year)
{

  return (reg == 92 && arg_copas_ativas()) || (reg == 131 && col_super_ativa()) || (reg == 540 && ce_ativa()) ||
         (reg == 542 && apf_honor_ativa()) ||
         (reg == 545 && ur_copas_ativas()) || (reg == 64014 && year >= 2027 && recopa_peru_ativa()) ||

         (reg == 539 && ce_ativa()) || (reg == 544 && aucup_ativa()) || (reg == 126 && betcup_ativa());
}
__declspec(dllexport) int fl26_swiss_brregional_blocks_legacy(uint32_t reg, uint32_t year)
{

  return reg && (reg <= 1022 || fl27_new_cup(reg) || reg == METRO_REDUCIDO || reg == VEN2_FINAL || reg==CH_TITULO || reg==CH_PERMANENCIA) && reg != brreg_registering && year >= 2026 && year <= 2999 &&
         (brreg_owns_bracket((uint16_t)reg, (int)year) || ca_porta_fechada(reg) || (reg == 68 && chcup_ativo()) ||
          supercopa_porta_fechada(reg, year));
}

static int brreg_can_catch(const br_row_t* high, const br_row_t* low, int remaining)
{
  int points = high->pts - low->pts;
  return points < remaining * 3 || (points == remaining * 3 && high->w - low->w <= remaining);
}

static unsigned char* brreg_leg(const brreg_t* config, uint8_t kind, int year)
{
  unsigned char* round = ko_round(config->cup, kind);
  if (!orc_fresh(config->cup, round, year) || ko_slots(round) != 1) return 0;
  return ko_slot_match(round, 0, 0);
}

static int brreg_conditional_drop(const brreg_t* config, int year, int day, uint32_t* out, int cap)
{
  if (cap < 2) return 0;
  int played = 0;
  if (br_reg_matches(config->league, year, &played) != config->games || played != config->games) return 0;
  br_row_t groups[BRREG_GROUPS][BRREG_GROUP_SIZE], ranked[BRREG_GROUP_SIZE];
  if (brreg_tables(config, year, groups, ranked) != 12) return 0;
  br_row_t high = ranked[9], low = ranked[10];
  const brreg_phase_t* phase = &config->phases[0];
  const uint8_t kinds[] = {0x35, 0x34};
  if (brreg_can_catch(&high, &low, 2)) {
    unsigned char* first = brreg_leg(config, kinds[0], year);
    if (!first && day >= phase->first - 3 && day <= phase->first && get_rec(config->cup)) {
      uint32_t ties[2] = {low.club, high.club};
      br_new_edition(config->cup, kinds, 2, year, "permanencia goiana");
      brreg_register(config->cup, year, "permanencia goiana");
      br_make_kind(config->cup, kinds[0], ties, 2, phase->first, 0, "permanencia goiana");
      br_list(config->cup, ties, 2);
      sched_rebuild("permanencia goiana");
    }
    if (!first || !(first[7] & 0x40)) return 0;
    br_row_t candidates[2] = {{.club = high.club, .pos = 0}, {.club = low.club, .pos = 1}};
    const uint16_t regs[] = {config->league, config->cup};
    br_count(candidates, 2, regs, 2, year, config->cup, kinds, 1, 1);
    if (brreg_can_catch(&candidates[0], &candidates[1], 1)) {
      unsigned char* second = brreg_leg(config, kinds[1], year);
      if (!second && day >= phase->second - 3 && day <= phase->second) {
        uint32_t ties[2] = {high.club, low.club};
        br_make_kind(config->cup, kinds[1], ties, 2, phase->second, 0, "permanencia goiana");
        sched_rebuild("permanencia goiana");
      }
      if (!second || !(second[7] & 0x40)) return 0;
      br_count(candidates, 2, regs, 2, year, config->cup, kinds, 2, 1);
    }
    br_sort(candidates, 2);
    low = candidates[1];
  }
  out[0] = low.club >> 14;
  out[1] = ranked[11].club >> 14;
  return 2;
}

static int br_potiguar_order(const brreg_t* config,const br_row_t* ranked,uint32_t* out)
{
  uint32_t winner, runner, semi_winners[2], semi_losers[2], qual_losers[2];
  if (config->nphases!=3 || config->phases[0].count!=2 || config->phases[1].count!=2 ||
      config->phases[2].count!=1 || !brreg_results(config,0,NULL,qual_losers) ||
      !brreg_results(config,1,semi_winners,semi_losers) ||
      !brreg_results(config,2,&winner,&runner) ||
      !has_club(semi_winners,2,winner) || !has_club(semi_winners,2,runner)) return 0;
  br_row_t middle[4]={0};
  for (int k=0;k<4;k++) {
    middle[k].club=k<2 ? semi_losers[k] : qual_losers[k-2];
    int pos=0;
    while (pos<6 && !same_club(ranked[pos].club,middle[k].club)) pos++;
    if (pos==6) return 0;
    middle[k].pos=pos;
  }
  const uint16_t regs[]={config->league,config->cup};
  uint8_t kind=brreg_phase_kind(config,1);
  br_count(middle,4,regs,2,config->year,config->cup,&kind,1,1);
  for (int k=0;k<4;k++) if (middle[k].played!=(k<2 ? 9 : 7)) return 0;
  br_sort(middle,4);
  for (int start=0,end;start<4;start=end) {
    end=start+1;
    while (end<4 && middle[start].pts==middle[end].pts && middle[start].w==middle[end].w &&
           middle[start].gd==middle[end].gd && middle[start].gf==middle[end].gf) end++;
    int result;
    if (end==start+2 && br_direct_result(config->league,config->year,middle[start].club,middle[start+1].club,&result) && result<0) {
      br_row_t tmp=middle[start]; middle[start]=middle[start+1]; middle[start+1]=tmp;
    }
  }
  uint32_t result[8];
  unsigned n=brreg_append(result,0,winner);
  n=brreg_append(result,n,runner);
  for (int k=0;k<4;k++) n=brreg_append(result,n,middle[k].club);
  for (int k=6;k<8;k++) n=brreg_append(result,n,ranked[k].club);
  if (n!=8) return 0;
  memcpy(out,result,sizeof result);
  return 8;
}

__declspec(dllexport) int fl26_swiss_brstate_pool_order(uint32_t reg,uint32_t year,uint32_t* out,int cap);

static int br_carioca_order(const brreg_t* c,const br_row_t* ranked,uint32_t* out)
{
  uint32_t result[12],winner,runner,lost[2],bottom[4];
  unsigned n=0;
  for (int cup=0;cup<2;cup++) {
    uint8_t semi=cup ? RJ_TACA_SEMI : brreg_phase_kind(c,1);
    uint8_t final=cup ? RJ_TACA_FINAL : brreg_phase_kind(c,2);
    if (!brreg_kind_results(c,final,&c->phases[2],&winner,&runner) ||
        !brreg_kind_results(c,semi,&c->phases[1],NULL,lost)) return 0;
    n=brreg_append(result,n,winner);
    n=brreg_append(result,n,runner);
    for (int i=0;i<12;i++)
      if (has_club(lost,2,ranked[i].club)) n=brreg_append(result,n,ranked[i].club);
    if (n!=4u*(cup+1)) return 0;
  }
  if (fl26_swiss_brstate_pool_order(RJ_GRUPO_X,c->year,bottom,4)!=4) return 0;
  for (int i=0;i<4;i++) {
    int j=8;
    while (j<12 && (ranked[j].club>>14)!=bottom[i]) j++;
    if (j==12) return 0;
    n=brreg_append(result,n,ranked[j].club);
  }
  if (n!=12) return 0;
  memcpy(out,result,sizeof result);
  return 12;
}

__declspec(dllexport) int fl26_swiss_brstate_order(uint32_t league, uint32_t year, uint32_t* out, int cap)
{
  if (!out || year < 2026 || year > 2999) return 0;
  for (int i = 0; i < brreg_count; i++) {
    brreg_t config = brreg[i];
    if (config.league == PA_LIGA && config.cup == PA_GRAO) {
      if (league == PA_GRAO && brreg_in_year(&config, year) && cap >= 2 && config.nphases == 3) {
        uint32_t winner, runner;
        config.year = (uint16_t)year;
        if (!brreg_results(&config, 2, &winner, &runner)) return 0;
        out[0] = winner >> 14; out[1] = runner >> 14;
        return 2;
      }
      continue;
    }
    if (!brreg_in_year(&config, year) ||
        !((config.active == BRREG_STATE && config.league == league) ||
          (config.active == BRREG_DIRECT && config.cup == league))) continue;
    config.year = (uint16_t)year;
    if((config.league==5120 || config.league==17408) && !auf_dc_config(&config))return 0;
    if (config.active == BRREG_STATE) {
      int played = 0;
      if (br_reg_matches(config.league, year, &played) != config.games || played != config.games) return 0;
    }
    br_row_t groups[BRREG_GROUPS][BRREG_GROUP_SIZE], ranked[BRREG_GROUP_SIZE];
    int n = brreg_tables(&config, year, groups, ranked);
    if (n < 2 || cap < n) return 0;
    if (br_carioca(&config)) return br_carioca_order(&config,ranked,out);
    if (config.active==BRREG_STATE && league==1012 && config.cup==828 && n==8)
      return br_potiguar_order(&config,ranked,out);
    if (config.phases[0].flags & BRREG_MARANHAO_CAMPAIGN) {
      if (!br_ma_campaign(&config, ranked, n)) return 0;
      br_sort(ranked, n);
    }
    uint32_t classified[BRREG_GROUP_SIZE], win[BRREG_TIES], eliminated[BRREG_TIES];
    unsigned count = 0;
    if (config.league==br_mg.league && config.cup==br_mg.cup && config.nphases==3 && n==12) {
      uint32_t champion, runner, semis[2], lost[2], fifth, sixth;
      if (!brreg_results(&config,2,&champion,&runner) || !brreg_results(&config,1,semis,lost) ||
          !brreg_kind_results(&config,MG_INCONF_FINAL,&config.phases[2],&fifth,&sixth)) return 0;
      count=brreg_append(classified,count,champion);
      count=brreg_append(classified,count,runner);
      if (br_mg_interior(semis,lost)) {
        uint32_t third, fourth;
        if (!brreg_kind_results(&config,MG_INTERIOR,&config.phases[2],&third,&fourth)) return 0;
        count=brreg_append(classified,count,third);
        count=brreg_append(classified,count,fourth);
      } else {
        for (int j=0;j<n;j++) if (has_club(lost,2,ranked[j].club))
          count=brreg_append(classified,count,ranked[j].club);
      }
      count=brreg_append(classified,count,fifth);
      count=brreg_append(classified,count,sixth);
      if (!brreg_kind_results(&config,MG_INCONF_SEMI,&config.phases[1],0,lost)) return 0;
      for (int j=0;j<n;j++) if (has_club(lost,2,ranked[j].club))
        count=brreg_append(classified,count,ranked[j].club);
      if (count!=8) return 0;
      for (int j=0;j<n;j++) count=brreg_append(classified,count,ranked[j].club);
      if (count!=12) return 0;
      memcpy(out,classified,count*sizeof(*out));
      return n;
    }
    for (int r = config.nphases - 1; r >= 0; r--) {
      if (!brreg_results(&config, r, win, eliminated)) return 0;
      if (r == config.nphases - 1) {
        count = brreg_append(classified, count, win[0]);
        count = brreg_append(classified, count, eliminated[0]);
        if (config.phases[r].flags & BRREG_BRONZE) {
          uint32_t bronze, fourth;
          if (!brreg_bronze(&config, &bronze, &fourth)) return 0;
          count = brreg_append(classified, count, bronze);
          count = brreg_append(classified, count, fourth);
        }
      }
      if (config.phases[r].flags & BRREG_SEMI_TABLE) {
        br_row_t losers[2] = {{.club = eliminated[0]}, {.club = eliminated[1], .pos = 1}};
        uint8_t kind = brreg_phase_kind(&config, r);
        br_count(losers, 2, &config.cup, 1, year, config.cup, &kind, 1, 1);
        br_sort(losers, 2);
        count = brreg_append(classified, count, losers[0].club);
        count = brreg_append(classified, count, losers[1].club);
      }
      if (config.league == PA_LIGA && config.cup == PA_FINAIS && r < 2) {
        br_row_t campaign[4];
        int placed = br_para_eliminated(&config, r, campaign);
        if (!placed) return 0;
        for (int j = 0; j < placed; j++) count = brreg_append(classified, count, campaign[j].club);
        continue;
      }
      for (int j = 0; j < n; j++)
        for (unsigned k = 0; k < config.phases[r].count; k++)
          if (same_club(ranked[j].club, eliminated[k])) count = brreg_append(classified, count, ranked[j].club);
    }
    for (int j = 0; j < n; j++) count = brreg_append(classified, count, ranked[j].club);
    if (count != (unsigned)n) return 0;
    memcpy(out, classified, count * sizeof(uint32_t));
    return n;
  }
  return 0;
}

__declspec(dllexport) int fl26_swiss_brstate_losses(uint32_t cup, uint32_t year, uint32_t* out, int cap)
{
  if (!out || year < 2026 || year > 2999) return 0;
  for (int i = 0; i < brreg_count; i++) {
    brreg_t config = brreg[i];
    if (config.active != BRREG_DROP || config.cup != cup || !brreg_in_year(&config, year)) continue;
    config.year = (uint16_t)year;
    if (config.phases[0].flags & BRREG_CONDITIONAL_DROP)
      return brreg_conditional_drop(&config, year, -100, out, cap);
    int stage = config.nphases - 1, count = config.phases[stage].count;
    uint32_t lost[BRREG_TIES];
    if (count > cap || !brreg_results(&config, stage, 0, lost)) return 0;
    for (int t = 0; t < count; t++) {
      if (!(lost[t] >> 14) || lost[t] == UINT32_MAX) return 0;
      for (int j = 0; j < t; j++) if (same_club(lost[t], lost[j])) return 0;
      out[t] = lost[t] >> 14;
    }
    return count;
  }
  return 0;
}

__declspec(dllexport) int fl26_swiss_brstate_group_last(uint32_t league, uint32_t year, uint32_t* out, int cap)
{
  if (!out || year < 2026 || year > 2999) return 0;
  for (int i = 0; i < brreg_count; i++) {
    brreg_t* config = &brreg[i];
    if (config->active != BRREG_STATE || config->league != league || config->ngroups < 2 ||
        config->ngroups > cap || !brreg_in_year(config, year)) continue;
    br_row_t rows[BRREG_GROUPS][BRREG_GROUP_SIZE], overall[BRREG_GROUP_SIZE];
    int played = 0;
    if (br_reg_matches(config->league, year, &played) != config->games || played != config->games ||
        !brreg_tables(config, year, rows, overall)) return 0;
    br_row_t last[BRREG_GROUPS];
    for (int g = 0; g < config->ngroups; g++) {
      last[g] = rows[g][config->group_sizes[g] - 1];
      if (!(last[g].club >> 14)) return 0;
    }
    br_sort(last, config->ngroups);
    for (int g = 0; g < config->ngroups; g++)
      out[g] = last[config->ngroups - 1 - g].club >> 14;
    return config->ngroups;
  }
  return 0;
}

__declspec(dllexport) int fl26_swiss_brstate_pool_order(uint32_t reg, uint32_t year, uint32_t* out, int cap)
{
  if (!out || year < 2026 || year > 2999) return 0;
  for (unsigned p = 0; p < br_state_pool_count; p++) {
    const br_state_pool_t* pool = &br_state_pools[p];
    if (pool->reg != reg || year < pool->starting_year || cap < pool->count) continue;
    int expected = pool->games * pool->count / 2;
    int played = 0;
    if (br_reg_matches(pool->reg, year, &played) != expected || played != expected)
      return 0;
    unsigned char* rec = get_rec(pool->reg);
    if (!rec || rec_count(rec) != pool->count) return 0;
    const uint32_t* clubs = rec_clubs(rec);
    br_row_t rows[BRREG_GROUP_SIZE];
    for (int j = 0; j < pool->count; j++) rows[j] = (br_row_t){.club = clubs[j], .pos = j};
    if (ec_fonte(pool->reg)) {
      if (!ec_pool_ativo(pool->reg,year) || !ec_ordem(rows,pool->count,pool->source,pool->reg,year)) return 0;
    } else {
      br_count(rows, pool->count, &pool->reg, 1, year, 0, 0, 0, 1);
      if(pool->reg==AUF_C_FINAL) auf_c_sort(rows,pool->count,0);
      else br_sort(rows, pool->count);
    }
    for (int j = 0; j < pool->count; j++) out[j] = rows[j].club >> 14;
    return pool->count;
  }
  return 0;
}

__declspec(dllexport) int fl26_swiss_auf_c_acessos(uint32_t year, uint32_t* out, int capacity)
{
  if (!out || capacity<2 || year<2026 || year>2999) return 0;
  uint32_t ranked[18];
  if (fl26_swiss_brstate_pool_order(AUF_C_FINAL,year,ranked,18)!=18) return 0;
  for (int i=0;i<brreg_count;i++) {
    brreg_t c=brreg[i];
    uint32_t second=0;
    if (c.league!=AUF_C_FINAL || c.cup!=AUF_C_ACESSO || !brreg_in_year(&c,year)) continue;
    c.year=(uint16_t)year;
    if (!brreg_results(&c,0,&second,0) || ranked[0]==(second>>14)) return 0;
    out[0]=ranked[0];out[1]=second>>14;
    return 2;
  }
  return 0;
}

#include "auf_campos.h"
__declspec(dllexport) int fl26_swiss_auf_d_acesso(uint32_t year,uint32_t* id)
{
  uint32_t winner=0;
  if(!id || year<2026 || year>2999 || !auf_d_promoted((uint16_t)year,&winner))return 0;
  *id=winner>>14;
  return *id!=0;
}
static int ur2_ativa(void);
static int ur2_tabela(int ano,co_row_t* t);
#include "medias_b.h"

static int ec27_ativo(int ano);
static int ec27_ordem(int ano,uint32_t* out,uint8_t* played,int cap);

__declspec(dllexport) int fl26_swiss_ec_table(uint16_t reg, int year, uint32_t* out, uint8_t* played, int capacity)
{
    if (reg==224 && ec27_ativo(year)) return ec27_ordem(year,out,played,capacity);
    if (!ec_ativo(reg,year)) return -1;
    const uint16_t fases_a[]={7168,9216,11264}, fases_b[]={13312,15360};
    const uint16_t* fases=reg==224 ? fases_a : fases_b;
    const int n=reg==224 ? 16 : 12, grupos=reg==224 ? 3 : 2;
    if (!br_state_pool_for(fases[0])) return -1;
    if (!out || !played || capacity<n) return 0;
    int concluidos=0;
    if (br_reg_matches(reg,year,&concluidos)!=n*(n-1) || concluidos!=n*(n-1)) return 0;
    unsigned char* rec=get_rec(reg);
    if (!rec || rec_count(rec)!=n) return 0;
    uint32_t handles[16];uint8_t jogos[16];unsigned pos=0, usados=0;
    for(int i=0;i<grupos;i++) {
        uint32_t ids[6];
        const br_state_pool_t* pool=br_state_pool_for(fases[i]);
        if (!pool || pool->source!=reg || fl26_swiss_brstate_pool_order(fases[i],year,ids,6)!=pool->count) return 0;
        for(unsigned j=0;j<pool->count;j++) {
            int k=0;
            while(k<n && rec_clubs(rec)[k]>>14!=ids[j]) k++;
            if(k==n || (usados&(1u<<k)) || pos>=n) return 0;
            usados|=1u<<k; handles[pos]=rec_clubs(rec)[k];
            jogos[pos++]=(uint8_t)(2*(n-1)+pool->games);
        }
    }
    if(pos!=n)return 0;
    memcpy(out,handles,n*sizeof *out);memcpy(played,jogos,n);
    return n;
}

static void br_state_pool_tick(int year, int day)
{
  for (unsigned p = 0; p < br_state_pool_count; p++) {
    const br_state_pool_t* pool = &br_state_pools[p];
    if (ec_fonte(pool->reg) && !ec_pool_ativo(pool->reg,year)) continue;
    unsigned char* registration = get_rec(pool->reg);
    if (!registration) continue;
    if (rec_count(registration) > pool->count) {

      uint32_t empty = 0;
      orc_list(pool->reg, &empty, 0);
      logf("fl26brasil: old field cleared from final pool %u", pool->reg);
    }
    if (year < pool->starting_year || day < pool->first - 3 || day > pool->first ||
        br_reg_matches(pool->reg, year, 0)) continue;
    for (int i = 0; i < brreg_count; i++) {
      brreg_t* config = &brreg[i];
      int knockout = (pool->seeds[0] & BRREG_PREVIOUS) != 0;
      if (!brreg_in_year(config, year) ||
          (knockout ? config->active != BRREG_QUALIFIER || config->cup != pool->source :
                      (config->active != BRREG_STATE && config->active != BRREG_TABLE) ||
                       config->league != pool->source)) continue;
      int played = 0;
      if (br_reg_matches(config->league, year, &played) != config->games || played != config->games) break;
      br_row_t rows[BRREG_GROUPS][BRREG_GROUP_SIZE], overall[BRREG_GROUP_SIZE];
      if (!brreg_tables(config, year, rows, overall)) break;
      uint32_t clubs[BRREG_GROUP_SIZE];
      int valid = 1;
      if (knockout) {
        brreg_t edition = *config;
        edition.year = (uint16_t)year;
        uint32_t winners[BRREG_TIES];
        valid = brreg_results(&edition, edition.nphases - 1, winners, 0);
        for (int j = 0; j < 4 && valid; j++) {
          unsigned rank = pool->seeds[j] & 255u;
          if (rank < 1 || rank > 4) { valid = 0; break; }
          clubs[j] = winners[rank - 1];
        }
      } else {
        for (int j = 0; j < pool->count; j++) {
          unsigned source = pool->seeds[j] >> 8, rank = pool->seeds[j] & 255u;
          if (!rank || source >= config->ngroups || rank > config->group_sizes[source]) { valid = 0; break; }
          clubs[j] = rows[source][rank - 1].club;
        }
      }
      if (!valid) break;
      if (pool->reg!=AUF_C_FINAL && !ec_fonte(pool->reg) && !pe2_pool(pool->reg) && !simon_q(pool->reg) && (knockout || config->active == BRREG_TABLE)) {
        br_row_t campaign[6];
        for (int j = 0; j < pool->count; j++) campaign[j] = (br_row_t){.club = clubs[j], .pos = j};
        br_count(campaign, pool->count, &config->league, 1, year, 0, 0, 0, 1);
        br_sort(campaign, pool->count);
        for (int j = 0; j < brgrid_count; j++) {
          brgrid_t* grid = &brgrid[j];
          if (grid->reg != pool->reg || grid->clubs != pool->count) continue;
          unsigned homes[6] = {0};
          for (unsigned k = 0; k < grid->count; k++) homes[grid->pairs[k].home]++;
          unsigned top = 0, bottom = pool->count / 2;
          for (int k = 0; k < pool->count; k++) {
            unsigned rank = homes[k] >= pool->count / 2 ? top++ : bottom++;
            if (rank >= pool->count) { valid = 0; break; }
            grid->ids[k] = campaign[rank].club >> 14;
          }
          if (top != pool->count / 2) valid = 0;
          break;
        }
      }
      if (!valid) break;
      br_state_pool_registering = pool->reg;
      orc_list(pool->reg, clubs, pool->count);
      br_rodadas_nova_edicao(pool->reg,orc_cal_year(),"brasil_regional");
      start_stage(0, pool->reg);
      uint16_t id = pool->reg;
      struct { uint16_t* b; uint16_t* e; uint16_t* c; } list = {&id, &id + 1, &id + 1};
      ((regall_fn)(uintptr_t)(g_base + REGALL_RVA))(0, &list);
      run_flush();
      br_state_pool_registering = 0;
      break;
    }
  }
}

static void br_forro_tick(int year, int day)
{
  unsigned char* rec = br_forro.forro ? get_rec(br_forro.forro) : 0;
  if (!rec || year < br_forro.year || day < br_forro.first - 3 || day > br_forro.first ||
      br_reg_matches(br_forro.forro, year, 0)) return;
  uint32_t ranked[BRREG_GROUP_SIZE], clubs[24];
  const char* why = 0;
  unsigned count = 0;
  if (fl26_swiss_brstate_order(br_forro.frevo, year, ranked, BRREG_GROUP_SIZE) != 10) why = "the Frevo's order is not ready";
  for (int i = 0; !why && i < 31; i++) {
    uint32_t id = br_forro.ids[i];
    int retained = 0;
    for (int j = 0; j < 7; j++) retained |= ranked[j] == id;
    if (retained) continue;
    uint32_t club = br_registered_team(id);
    if (count == 24) why = "the Frevo's top 7 are not 7 of the 31";
    else if ((club >> 14) != id) why = "a club of the 31 has no team record";
    else clubs[count++] = club;
  }
  if (!why && count != 24) why = "the Frevo's top 7 are not 7 of the 31";
  if (why) {
    logf("Brazil: Forro %d day %d -- %s%s", year, day, why, day < br_forro.first ? ", again tomorrow" : "");
    if (day < br_forro.first) return;

    count = rec_count(rec);
    if (count != 24) return;
    memcpy(clubs, rec_clubs(rec), sizeof clubs);
  }
  br_temporada_anterior_sai(br_forro.forro, year, "brasil_regional forro");
  br_forro_registering = 1;
  orc_list(br_forro.forro, clubs, 24);
  br_rodadas_nova_edicao(br_forro.forro,orc_cal_year(),"brasil_regional");
  start_stage(0, br_forro.forro);
  uint16_t id = br_forro.forro;
  struct { uint16_t* b; uint16_t* e; uint16_t* c; } list = {&id, &id + 1, &id + 1};
  ((regall_fn)(uintptr_t)(g_base + REGALL_RVA))(0, &list);
  run_flush();
  br_forro_registering = 0;
  logf("Brazil: Forro %d registered on day %d: %d matches, %s", year, day, br_reg_matches(br_forro.forro, year, 0),
       why ? "the 24 it held" : "the 31 less the Frevo's top 7");
}

#define BR_MIN_MATCH_GAP 3

static int brreg_day_available(const uint8_t busy[365], int day, int gap)
{
  for (int d = day - gap + 1; d < day + gap; d++)
    if (d >= 0 && d < 365 && busy[d]) return 0;
  return 1;
}

static int brreg_nearby_day(const uint8_t busy[365], int nominal, int earliest, int latest,
                            int radius, int gap)
{
  if (earliest < 0) earliest = 0;
  if (latest > 364) latest = 364;
  for (int offset = 0; offset <= radius; offset++) {
    int before = nominal - offset, after = nominal + offset;
    if (JANELA_FIM(before)) before = -1;
    if (JANELA_FIM(after)) after = -1;
    if (before >= earliest && before <= latest && brreg_day_available(busy, before, gap))
      return before;
    if (offset && after >= earliest && after <= latest && brreg_day_available(busy, after, gap))
      return after;
  }
  return -1;
}

static int brreg_free_day(const uint8_t busy[365], int nominal, int earliest, int latest)
{
  return brreg_nearby_day(busy, nominal, earliest, latest, 2, 1);
}

static int brreg_spaced_legs(const uint8_t busy[365], int first, int second,
                             int earliest, int latest, int radius, uint16_t dates[2])
{
  if (earliest < 0) earliest = 0;
  if (latest > 364) latest = 364;
  for (int offset = 0; offset <= radius; offset++) {
    const int candidates[] = {first - offset, first + offset};
    for (int i = 0; i <= (offset != 0); i++) {
      const int day = candidates[i];
      if (day < earliest || day > latest - BR_MIN_MATCH_GAP || JANELA_FIM(day) ||
          !brreg_day_available(busy, day, BR_MIN_MATCH_GAP)) continue;
      const int reply = brreg_nearby_day(busy, second, day + BR_MIN_MATCH_GAP,
                                         latest, radius, BR_MIN_MATCH_GAP);
      if (reply < 0) continue;
      dates[0] = (uint16_t)day;
      dates[1] = (uint16_t)reply;
      return 1;
    }
  }
  return 0;
}

static void brreg_reserve_cup(uint8_t busy[365], unsigned year, uint32_t home, uint32_t away)
{
  if (!brcup_active(year)) return;
  const uint32_t* clubs = year == brcup.first_season ? brcup.ids :
                          year == brcup_earned.year ? brcup_earned.ids : 0;
  if (!clubs) return;
  unsigned start = 0;
  int entered = 0;
  for (int p = 0; p < BRCUP_PHASES; p++) {
    unsigned n = brcup_entries[p];
    entered |= brcup_has(clubs + start, n, home) || brcup_has(clubs + start, n, away);
    start += n;
    if (entered) for (int j = 0; j < 4; j++)
      if (brcup.day[p][j]) busy[brcup.day[p][j]] = 1;
  }
}

static int brreg_schedule_dates(uint16_t reg, uint8_t kind, uint32_t* field, unsigned ties,
                          int year, int today_idx, int first, int second, int latest, const char* label,
                          const uint16_t requested[][2])
{

  uint8_t busy[16][365] = {{0}};
  uint16_t dates[16][2] = {{0}};
  uint32_t cap = 0;
  const unsigned char* table = br_matches(&cap);
  if (!table || !ties || ties > 16) return 0;

  const int preferred_radius = reg == brcup.reg || second ? 4 : 2;
  const int radius = reg == brcup.reg ? 21 : (second ? 10 : preferred_radius);
  if (reg != brcup.reg && second && second < MONTH0[3] && latest >= MONTH0[3])
    latest = MONTH0[3] - 1;
  const int scan_radius = radius + BR_MIN_MATCH_GAP - 1;
  for (uint32_t i = 0; i < cap; i++) {
    const unsigned char* m = table + (size_t)i * MATCH_STRIDE;
    if (*(const uint16_t*)m == 0xffff || *(const uint16_t*)(m+8) != year ||
        (*(const uint16_t*)(m+4) == reg && m[6] == kind) ||
        m[10] < 1 || m[10] > 12 || m[11] < 1 || m[11] > 31) continue;
    int d = MONTH0[m[10]-1] + m[11]-1;
    if (d >= 365 || (!requested && abs(d-first) > scan_radius && (!second || abs(d-second) > scan_radius))) continue;
    uint32_t h = *(const uint32_t*)(m+0x14), a = *(const uint32_t*)(m+0x18);
    for (unsigned t = 0; t < ties; t++)
      if ((!requested || abs(d-requested[t][0]) <= scan_radius ||
           (second && abs(d-requested[t][1]) <= scan_radius)) &&
          (same_club(field[2*t], h) || same_club(field[2*t+1], h) ||
          same_club(field[2*t], a) || same_club(field[2*t+1], a))) busy[t][d] = 1;
  }
  const int inicio=first, volta=second;
  for (unsigned t = 0; t < ties; t++) {
    first=requested ? requested[t][0] : inicio+(reg==6488 && kind==0x33 && t==1);
    second=requested ? requested[t][1] : volta+(reg==6488 && kind==0x34 && t==1 ? 2 : 0);
    int desde=today_idx;
    if (requested && reg==brcup.reg && brcup_pre_lib_edicao(year) && first==brcup.day[4][2] &&
        second==brcup.day[4][3] && desde<first) desde=first;
    if (reg != brcup.reg)
      brreg_reserve_cup(busy[t], year, field[2*t] >> 14, field[2*t+1] >> 14);
    if (second && (brreg_spaced_legs(busy[t], first, second, desde, latest, preferred_radius, dates[t]) ||
        (radius > preferred_radius && brreg_spaced_legs(busy[t], first, second, desde, latest, radius, dates[t]))))
      continue;
    int d1 = second ? -1 : brreg_nearby_day(busy[t], first, desde, latest, radius, BR_MIN_MATCH_GAP);
    int d2 = 0;
    if (d1 < 0) {

      d1 = brreg_free_day(busy[t], first, desde, second ? second - 1 : latest);
      d2 = second && d1 >= 0 ? brreg_free_day(busy[t], second, d1 + 1, latest) : 0;
      if (d1 >= 0 && d2 >= 0)
        logf("Brazil reg %u: no two-day spacing for tie %u (%u v %u), window %d/%d",
             reg, t, field[2*t] >> 14, field[2*t+1] >> 14, first, second);
    }
    if (d1 < 0 || d2 < 0) {
      logf("Brazil reg %u: no available date for tie %u (%u v %u), window %d/%d",
           reg, t, field[2*t] >> 14, field[2*t+1] >> 14, first, second);
      return 0;
    }
    dates[t][0] = (uint16_t)d1;
    dates[t][1] = (uint16_t)d2;
  }
  return br_make_kind_dates(reg, kind, field, ties * 2, inicio, volta, dates, label);
}

static int brreg_schedule(uint16_t reg, uint8_t kind, uint32_t* field, unsigned ties,
                          int year, int today_idx, int first, int second, int latest, const char* label)
{
  return brreg_schedule_dates(reg,kind,field,ties,year,today_idx,first,second,latest,label,NULL);
}

#include "apf_copa_runtime.h"
#include "apf_primera_c.h"
#include "caliente_runtime.h"
static int pe_inf_publicado(int ano);
static uint32_t pe_inf_copa_time(int ano,unsigned pos);
static const uint32_t* pe_inf_liga3_edicao(int ano,unsigned g);
static uint32_t pe_inf_tradicion_time(int ano,unsigned g,unsigned pos);
#include "liga3_runtime.h"
#include "copa_peru_runtime.h"
#include "futve_finais_runtime.h"
#include "ofi_a.h"
static void campo_tela(uint32_t cid, int ano, int dia, const uint32_t* ids, unsigned n);
#include "ofi_b_runtime.h"

#include "primera_c_native.h"
#include "liga2_finais.h"
#include "liga1_runtime.h"
#include "recopa_peru.h"
#include "chile_segunda_runtime.h"
#include "copa_chile_nacional_runtime.h"
#include "supercopa_chile_runtime.h"
#include "chile_anfa_runtime.h"
#include "copa_colombia_runtime.h"
#include "agenda.h"
#include "colombia_ascenso_runtime.h"
#include "superliga_colombia_runtime.h"
#include "primera_auf_runtime.h"
#include "segunda_auf_runtime.h"
#include "copas_janeiro_runtime.h"
#include "federal_a_runtime.h"
#include "primera_nacional_runtime.h"
#include "liga_profesional_runtime.h"
#include "copa_argentina_runtime.h"
#include "copas_argentinas_runtime.h"
#include "equador_2027_runtime.h"
#include "copa_equador_runtime.h"
#include "apf_honor_runtime.h"
#include "ascenso_ec_runtime.h"
#include "pichincha_runtime.h"
#include "apf_nacional_b_runtime.h"
#include "apf_bc_runtime.h"
#include "apf_profissionais_runtime.h"
#include "apf_intermedia_runtime.h"
#include "supercopa_ofi_runtime.h"
#include "supercopa_futve_runtime.h"
#include "ofi_virada.h"
#include "tradicion_runtime.h"
#include "peru_inferiores_runtime.h"
#include "promocional_runtime.h"
#include "copa_auf_runtime.h"

static int br_mg_rank(const br_row_t* overall, uint32_t club)
{
  for (int j=0;j<12;j++) if (same_club(overall[j].club,club)) return j;
  return 12;
}

static void br_state_trophies(brreg_t* config, int day, int rio)
{
  if (config->nphases!=3 || config->ngroups!=2 || config->group_sizes[0]!=6 || config->group_sizes[1]!=6) return;
  uint8_t semi=rio ? RJ_TACA_SEMI : MG_INCONF_SEMI;
  uint8_t final=rio ? RJ_TACA_FINAL : MG_INCONF_FINAL;
  for (int i=0;i<(rio ? 2 : 3);i++) {
    uint8_t kind=i==0 ? semi : i==1 ? final : MG_INTERIOR;
    int phase=i==0 ? 1 : 2;
    const brreg_phase_t* stage=&config->phases[phase];
    if (day < stage->first-3 || day>stage->first ||
        orc_fresh(config->cup,ko_round(config->cup,kind),config->year)) continue;
    uint32_t field[4], winners[2];
    if (i==0 && !brreg_results(config,0,0,field)) continue;
    if (i==1 && !brreg_kind_results(config,semi,&config->phases[1],field,0)) continue;
    if (i==2 && (!brreg_results(config,1,winners,field) || !br_mg_interior(winners,field))) continue;
    br_row_t groups[BRREG_GROUPS][BRREG_GROUP_SIZE], overall[BRREG_GROUP_SIZE];
    if (brreg_tables(config,config->year,groups,overall)!=12) continue;
    for (unsigned t=0;t<stage->count;t++) {
      uint32_t* pair=field+2*t;
      int best_first=br_mg_rank(overall,pair[0])<br_mg_rank(overall,pair[1]);
      if (stage->second ? best_first : !best_first) {
        uint32_t swap=pair[0]; pair[0]=pair[1]; pair[1]=swap;
      }
    }
    const char* label=rio ? "Taca Rio" : i==2 ? "Trofeu Campeao do Interior" : "Trofeu Inconfidencia";
    br_new_edition(config->cup,&kind,1,config->year,label);
    brreg_schedule(config->cup,kind,field,stage->count,config->year,day,stage->first,stage->second,
                   phase==1 ? config->phases[2].first-1 : (stage->second ? stage->second : stage->first)+2,
                   label);
  }
}

static int br_restore_cup_identity(unsigned char* group, const unsigned char* cup,
                                   uint16_t group_reg, uint16_t cup_reg, uint32_t group_cid)
{
  if (!group || !cup || *(const uint16_t*)group != group_reg || *(const uint16_t*)cup != cup_reg ||
      *(const uint32_t*)(cup + 0x80) != group_cid - 3) return 0;
  uint32_t* cid = (uint32_t*)(group + 0x80);
  if (*cid != (group_cid & 255) && *cid != group_cid) return 0;
  const uint32_t region_mask = 63u << 7;
  uint32_t* flags = (uint32_t*)(group + 0x30c);
  uint32_t parent_region = *(const uint32_t*)(cup + 0x30c) & region_mask;
  if (parent_region != (16u << 7)) return 0;
  int wide = cup[0x2ff] == 0x5a && cup[0x2fe] == 16;
  if (*cid == group_cid && (*flags & region_mask) == parent_region &&
      (!wide || (group[0x2ff] == 0x5a && group[0x2fe] == 16))) return 0;
  *cid = group_cid;
  *flags = (*flags & ~region_mask) | parent_region;
  if (wide) { group[0x2fe] = cup[0x2fe]; group[0x2ff] = cup[0x2ff]; }
  return 1;
}

static void br_restore_regional_cups(void)
{
  for (int i = 0; i < brreg_count; i++) {
    const brreg_t* config = &brreg[i];
    if (config->league < 1020 || config->league > 1022 || config->cup != config->league - 3) continue;
    uint32_t cid = 933u + (config->league - 1020u);
    if (br_restore_cup_identity(get_rec(config->league), get_rec(config->cup), config->league, config->cup, cid))
      logf("Brazil: restored regional group %u to competition %u, region 16", config->league, cid);
  }
}

#include "adesoes.h"
static void trfa_tick(int ano,int dia);
static void ti_tick(int ano,int dia);
static int ti_ativo(void);

static void col_c2_tick(int,int);
static void br_temporadas_civis(int year);
#include "campo_blocos.h"
#include "copa_rio.h"
#include "brcup_campo.h"
static void brreg_tick(void)
{
  if (!g_base || !g_tramp_setcl || !brreg_count) return;
  int year = orc_cal_year(), day = today();
  campo_tick(year);
  br_temporadas_civis(year);
  for(int i=0;i<brreg_count;i++)
    if(brreg[i].league==5120 || brreg[i].league==17408)auf_dc_config(&brreg[i]);
  sp_tick(year,day);
  br_forro_tick(year, day);
  br_state_pool_tick(year, day);
  trfa_tick(year,day);
  ti_tick(year,day);
  tarija_tick(year,day);
  simon_tick(year,day);
  apf_copa_tick(year,day);
  apf_super_tick(year,day);
  apf_nb_tick(year,day);
  apf_bc_tick(year,day);
  apf_prof_tick(year,day);
  apf_intermedia_tick(year,day);
  pa_tick(year,day);
  ven_elite_tick(year,day);
  ven_super_tick(year,day);
  ofi_virada_tick(year,day);
  ofib_tick(year,day);
  ofi_super_tick(year,day);
  pe_inf_abrir(year,day);
  caliente_tick(year,day);
  pe1_tick(year,day);
  recopa_peru_tick(year,day);
  ch3_tick(year,day);
  chcup_tick(year,day);
  pb_descenso_tick(year,day);
  ch_copa_tick(year,day);
  chsc_tick(year,day);
  anfa_tick(year,day);
  co_desempates_liga_tick(year,day);
  cotorneo_tick(year,day);
  col_super_tick(year,day);
  col_c2_tick(year,day);
  ur1_tick(year,day);
  ur2_tick(year,day);
  ur_copas_tick(year,day);
  fa_tick(year,day);
  na_tick(year,day);
  lpf_tick(year,day);
  ca_tick(year,day);
  arg_copas_tick(year,day);
  ec27_tick(year,day);
  ce_tick(year,day);
  pich_tick(year,day);
  asc_ec_tick(year,day);
  aucup_tick(year,day);
  betcup_tick(year,day);
  liga3_tick(year,day);
  pe_local_tick(year,day);
  pe_tacna_tick(year,day);
  cperu_tick(year,day);
  tc_tick(year,day);
  pe_inf_tick(year,day);
  for (int i = 0; i < brreg_count; i++) {
    brreg_t* config = &brreg[i];
    if (!brreg_in_year(config, year) || (config->league==PE_LAMB_LIGA && !pe_lamb_motor_ativo)) continue;
    if(co_config(config) && !co_opened())continue;
    if (config->active == BRREG_TABLE) continue;
    if (config->active && config->year != year) {
      config->year = (uint16_t)year;
      config->opening = config->done = 0;
    }
    if ((ch_ascenso_config(config) || fl27_new_cup(config->cup) || config->cup == METRO_REDUCIDO || config->cup == VEN2_FINAL) && config->done &&
        !brreg_results(config, config->nphases - 1, 0, 0)) config->done = 0;
    if(co_config(config) && config->done){
      uint32_t winner;
      if(!brreg_results(config,config->nphases-1,&winner,0))config->done=0;
    }
    if (!config->active || config->year != year || config->done || day < config->first - 3) continue;
    rio_campo(config, year);
    brcup_campo(config, year, 1);
    int played = 0, games = config->active == BRREG_DIRECT ? 0 : br_reg_matches(config->league, year, &played);
    if(config->league==COL_GROUPS && co_config(config)){
      if(games){co_day=-1;if(games!=config->games || played!=games)continue;}
      else {
        if(day>config->first)continue;
        if(co_year!=year || co_day!=day || co_timeline!=g_timeline)config->opening=0;
      }
    }
    if(ecl_config(config)){
      if(games){ecl_dia=-1;if(games!=config->games || played!=games)continue;}
      else {
        if(day>config->first)continue;
        if(year!=ecl_ano || day!=ecl_dia || g_timeline!=ecl_timeline)config->opening=0;
      }
    }
    if(ch_config(config)){
      if(games){ch_day=-1;if(games!=config->games || played!=games)continue;}
      else {
        if(day>config->first)continue;
        if(year!=ch_year || day!=ch_day || g_timeline!=ch_timeline)config->opening=0;
      }
    }
    if (ven_config(config)) {
      if (games) {
        ven_attempt_day=-1;
        if (games!=config->games || played!=games) continue;
      } else {
        if (day>config->first) continue;
        if (year!=ven_attempt_year || day!=ven_attempt_day || g_timeline!=ven_attempt_timeline)
          config->opening=0;
      }
    }
    if (config->active==1 && !brreg_eligible_field(config,year,games)) continue;
    if (config->active < BRREG_STATE && !games && !config->opening && day <= config->first) {
      uint32_t clubs[BRREG_GROUP_SIZE];
      unsigned n = 0;
      for (int g = 0; g < config->ngroups; g++)
        for (int j = 0; j < config->group_sizes[g]; j++) clubs[n++] = br_registered_team(config->ids[g][j]);
      int ready = 1;
      for (unsigned k = 0; k < n; k++) if (!(clubs[k] >> 14)) ready = 0;
      if (!ready || !get_rec(config->league)) continue;
      config->opening = 1;
      if(config->league==COL_GROUPS && co_config(config)){co_registering=1;co_year=year;co_day=day;co_timeline=g_timeline;}
      if(ecl_config(config)){ecl_registrando=1;ecl_ano=year;ecl_dia=day;ecl_timeline=g_timeline;}
      if(ch_config(config)){ch_registering=1;ch_year=year;ch_day=day;ch_timeline=g_timeline;}
      if (ven_config(config)) {
        ven_registering=1;ven_attempt_year=year;ven_attempt_day=day;ven_attempt_timeline=g_timeline;
      }
      orc_list(config->league, clubs, n);
      br_rodadas_nova_edicao(config->league,orc_cal_year(),"brasil_regional");
      start_stage(0, config->league);
      uint16_t id = config->league;
      struct { uint16_t* b; uint16_t* e; uint16_t* c; } list = {&id, &id + 1, &id + 1};
      ((regall_fn)(uintptr_t)(g_base + REGALL_RVA))(0, &list);
      if(config->league==COL_GROUPS && co_config(config))co_registering=0;
      if(ecl_config(config))ecl_registrando=0;
      if(ch_config(config))ch_registering=0;
      if (ven_config(config)) ven_registering=0;
      run_flush();
      continue;
    }
    unsigned expected=config->games;
    if (config->league==METRO_LIGA && config->cup==METRO_REDUCIDO) {
      unsigned char* r=get_rec(METRO_LIGA);
      unsigned n=r?rec_count(r):0;
      if (n<20 || n>METRO_MAX) continue;
      expected=n*(n-1);
    }
    if (games != expected || played != games) continue;
    if (config->active==BRREG_DIRECT && !pe_local_direta(config,year)) continue;
    int mineiro=config->cup==br_mg.cup && config->league==br_mg.league && config->nphases==3;
    if(config->league==OFI_A)ofi_permanencia(config,day);
    if (mineiro || br_carioca(config)) br_state_trophies(config,day,!mineiro);
    if (config->phases[0].flags & BRREG_CONDITIONAL_DROP) {
      uint32_t dropped[2];
      config->done = brreg_conditional_drop(config, year, day, dropped, 2) == 2;
      continue;
    }
    br_row_t ranks[BRREG_GROUPS][BRREG_GROUP_SIZE];
    br_row_t overall[BRREG_GROUP_SIZE], halves[2][BRREG_GROUP_SIZE];
    for (int r = 0; r < config->nphases; r++) {
      if (brreg_results(config, r, 0, 0)) {
        if (r == config->nphases - 1) {
          if (config->active == BRREG_QUALIFIER) {
            uint32_t qualified[BRREG_TIES];
            config->done = brreg_results(config, r, qualified, 0);
            continue;
          }
          if (config->phases[r].flags & BRREG_FINAL_FEED) {
            config->done=brreg_results(config,r,NULL,NULL);
            continue;
          }
          if (config->active == BRREG_DROP) {
            uint32_t ids[BRREG_TIES];
            config->done = fl26_swiss_brstate_losses(config->cup, year, ids, BRREG_TIES) != 0;
            continue;
          }
          if (ecl_config(config)) {
            uint32_t w,l;
            if (brreg_results(config,r,&w,&l)) {const uint32_t t[]={w>>14,l>>14};chsc_reter(ECL_CHAVE,t,2);}
          }
          uint32_t champion;
          uint32_t primera_c[7];
          if ((config->league==PE_PAC_LIGA && pe_pac_vagas(config,primera_c) && (champion=primera_c[0])) ||
              (pc_config(config) && brreg_results(config,0,primera_c,0) && (champion=primera_c[6])) ||
              (config->league!=PE_PAC_LIGA && !pc_config(config) && brreg_results(config, config->cup==PE2_CHAVE?1:r, primera_c, 0) &&
               (champion=primera_c[0]))) {
            cupwin_t* entry = cupwin_of(config->cup);
            if (!entry && g_ncupwin < CUPWIN_MAX) {
              entry = &g_cupwin[g_ncupwin++];
              entry->reg = config->cup;
            }
            if (entry) {
              entry->day = abs_day(); entry->club = champion;
              state_store(); config->done = 1;
            }
          }
        }
        continue;
      }
      const brreg_phase_t* stage = &config->phases[r];
      unsigned opening = stage->bronze_first ? stage->bronze_first : stage->first;
      if (day < (int)opening - 3 || day > stage->first) break;
      uint32_t previous[BRREG_TIES] = {0}, eliminated[BRREG_TIES] = {0}, pairings[BRREG_TIES * 2];
      if (r && !brreg_results(config, r - 1, previous, eliminated)) break;
      if (config->cup!=733 && !brreg_tables(config, year, ranks, overall)) break;

      if (stage->flags & BRREG_OPTIONAL_GROUP) {
        const br_row_t* grupo=ranks[stage->ref[0][0]>>8];
        if (grupo[0].pts!=grupo[1].pts) break;
      }
      if (config->league == PA_LIGA && config->cup == PA_GRAO && !br_grao_seeds(config, r, overall)) break;
      int halves_needed = 0;
      for (unsigned t = 0; t < stage->count; t++)
        for (unsigned s = 0; s < 2; s++) {
          unsigned group = stage->ref[t][s] & 0xff00u;
          halves_needed |= group == BRREG_FIRST_HALF || group == BRREG_SECOND_HALF;
        }
      if (halves_needed && !brreg_half_tables(config, halves)) break;
      if(r==1 && config->league==OFI_A) {
        if(!ofi_ordenar_chave(previous,8,config,brreg_phase_kind(config,0)))break;
      } else if(r && config->cup==CH_LIGUILLA && config->league==CH_B){
        if(!ch_ascenso_bye(overall,year) || !metro_reseed(overall,previous,config->phases[r-1].count))break;
      } else if (r && config->cup == METRO_REDUCIDO && config->league == METRO_LIGA) {
        if (!metro_reseed(overall,previous,config->phases[r-1].count)) break;
      } else if (stage->flags & (BRREG_RESEED | BRREG_RESEED_FIRST)) {
        br_row_t winners[BRREG_TIES];
        unsigned n = config->phases[r - 1].count;
        for (unsigned j = 0; j < n; j++) winners[j] = (br_row_t){.club = previous[j], .pos = (int)j};
        const uint16_t regs[] = {config->league, config->cup};
        const uint8_t* kinds = stage->flags & BRREG_SKIP_PLAY_IN ? brreg_kind + BRREG_PHASES - 3 : 0;
        br_count(winners, n, regs, (stage->flags & BRREG_RESEED_FIRST) ? 1 : 2, year, config->cup,
                 kinds, kinds ? 3 : 0, 0);
        br_sort(winners, n);
        for (unsigned j = 0; j < n; j++) previous[j] = winners[j].club;
      }
      int valid = 1;
      if (config->cup==733) valid=simon_indireto(year,pairings);
      else if (config->cup==13741) valid=simon_pares(r,ranks,previous,pairings);
      else if (config->cup==PE2_CHAVE) valid=pe2_chaves(config,r,ranks,previous,eliminated,pairings);
      else if (pc_config(config)) valid=pc_series(config,r,ranks,previous,pairings);
      else for (int t = 0; t < stage->count; t++) {
        uint32_t left = brreg_seed(stage->ref[t][0], config, ranks, overall, halves, previous, eliminated);
        uint32_t right = brreg_seed(stage->ref[t][1], config, ranks, overall, halves, previous, eliminated);
        if (halves_needed && same_club(left, right)) {
          for (unsigned j = 0; j < config->group_sizes[0]; j++)
            if (!same_club(left, overall[j].club)) { right = overall[j].club; break; }
        }
        if (!(left >> 14) || !(right >> 14) || same_club(left, right)) { valid = 0; break; }
        for (int j = 0; j < 2 * t; j++)
          if (same_club(left, pairings[j]) || same_club(right, pairings[j])) valid = 0;
        if(co_config(config)){
          if(!co_home(config,r,year,&left,&right)){valid=0;break;}
        } else if (r && mineiro) {
          if (br_mg_rank(overall,right)<br_mg_rank(overall,left)) { uint32_t swap=left; left=right; right=swap; }
        } else if (r && !(stage->flags & BRREG_FIXED_HOME) && config->active == BRREG_QUALIFIER) {
          unsigned rank[2] = {BRREG_GROUP_SIZE, BRREG_GROUP_SIZE};
          for (int group = 0; group < config->ngroups; group++) {
            for (unsigned j = 0; j < config->group_sizes[group]; j++) {
              if (same_club(left, ranks[group][j].club)) rank[0] = j;
              if (same_club(right, ranks[group][j].club)) rank[1] = j;
            }
          }
          if (rank[1] < rank[0]) { uint32_t swap = left; left = right; right = swap; }
        } else if (r && !(stage->flags & BRREG_FIXED_HOME) && (stage->second || config->active >= BRREG_STATE)) {
          br_row_t campaign[2] = {{.club = left, .pos = 0}, {.club = right, .pos = 1}};
          const uint16_t regs[] = {config->league, config->cup};
          const uint8_t* kinds = stage->flags & BRREG_SKIP_PLAY_IN ? brreg_kind + BRREG_PHASES - 3 : 0;
          if (config->league == 538 && config->cup == 4096) {
            uint8_t prior = brreg_phase_kind(config, r-1);
            br_count(campaign, 2, &config->cup, 1, year, config->cup, &prior, 1, 1);
          } else if (config->phases[0].flags & BRREG_MARANHAO_CAMPAIGN) {
            if (!br_ma_campaign(config, campaign, 2)) { valid = 0; break; }
          } else {
            br_count(campaign, 2, regs, (stage->flags & (BRREG_RESEED_FIRST | BRREG_FIRST_HOME)) ? 1 : 2, year, config->cup,
                     kinds, kinds ? 3 : 0, 0);
          }
          if (br_better(&campaign[1], &campaign[0])) { uint32_t swap = left; left = right; right = swap; }
        }
        if (stage->second) {
          pairings[2*t] = right; pairings[2*t+1] = left;
        } else {
          pairings[2*t] = left; pairings[2*t+1] = right;
        }
      }
      if (!valid) break;
      if (!r) {
        if (!get_rec(config->cup)) break;
        br_new_edition(config->cup, brreg_kind, BRREG_PHASES, year, "regional cup");
        if (!br_reg_matches(config->cup, year, 0)) brreg_register(config->cup, year, "regional cup");
      }
      int latest = r + 1 < config->nphases ? config->phases[r + 1].first - 1 : 364;
      if (stage->flags & (BRREG_FINAL_FEED | BRREG_OPTIONAL_GROUP)) {
        latest=pe_local_prazo_preliminar(config->league,year)-1;
        if (latest<stage->first || latest<stage->second) break;
      }
      brreg_schedule(config->cup, brreg_phase_kind(config, r), pairings, stage->count,
                     year, day, stage->first, stage->second, latest, "regional cup");
      if (stage->flags & BRREG_BRONZE) {
        const uint8_t bronze_kind = BRREG_BRONZE_KIND;
        br_new_edition(config->cup, &bronze_kind, 1, year, "regional bronze");
        unsigned char* bronze = ko_round(config->cup, bronze_kind);
        if (!orc_fresh(config->cup, bronze, year))
          brreg_schedule(config->cup, bronze_kind, eliminated, 1, year, day, stage->bronze_first,
                         stage->bronze_second, latest, "regional bronze");
      }
      if (brreg_results(config, r, 0, 0)) {
        br_list(config->cup, pairings, stage->count * 2);
        sched_rebuild("regional cup");
      }
      break;
    }
  }
}
