/* Powered by FL ModStudio. Matozanato and contributors. BobZ96 modifications. See LICENSE and LICENSE-MIT. */
#include <windows.h>
#include <stdint.h>
#include <string.h>
#include <stdio.h>
#include <stdarg.h>

static char g_log[2048];
static int g_log_len;

static void logf(const char* fmt, ...)
{
  char line[400];
  va_list ap; va_start(ap, fmt);
  int n = vsnprintf(line, sizeof line - 1, fmt, ap);
  va_end(ap);
  if (n < 0) return;
  if (n > (int)sizeof line - 2) n = (int)sizeof line - 2;
  line[n++] = '\n';
  if (g_log_len + n < (int)sizeof g_log) { memcpy(g_log + g_log_len, line, n); g_log_len += n; }
}

static wchar_t g_trace_path[MAX_PATH + 40];
static int g_trace_on, g_trace_lines;
static void trace(const char* fmt, ...)
{
  if (!g_trace_on || g_trace_lines >= 300 || !g_trace_path[0]) return;
  FILE* f = _wfopen(g_trace_path, g_trace_lines ? L"ab" : L"wb");
  if (!f) return;
  g_trace_lines++;
  va_list ap; va_start(ap, fmt);
  vfprintf(f, fmt, ap);
  va_end(ap);
  fputc('\n', f);
  fclose(f);
}

static uint64_t B;
#define VA(x) (B + ((uint64_t)(x) - 0x140000000ULL))

#define TSC_VT       0x14271c8c8
#define TSC_DTOR     0x140c93200
#define TSC_INIT     0x140c95420
#define TSC_DECIDE   0x140c95a10
#define TSC_CANCEL   0x140c95920
#define ROWS_CLEAR   0x140c97010
#define ROWS_PUSH    0x140c97070
#define ROWS_FREE    0x140c96fa0
#define TSC_INSERT   0x140c934f0
#define INSERT_LEN   6
#define TSC_PICK     0x140c94330
#define PICK_LEN     5
#define TSC_JUMP     0x140c942a0
#define JUMP_LEN     11
#define LIST_SET     0x140e411f0
#define ROW_EMBLEM   0x140c96090
#define EMBLEM_CALL  0x140c97417
#define IMG_SHOW     0x140e4c240
#define IMG_SIZE     0x140e77290
#define IMG_COMP     0x140e5cb30
#define INFO_FN      0x140c6ccb0
#define INFO_CALL    0x140c98bcf
#define INFO_THIS    0x140c98799
#define SLOT_FN      0x140c94fa0
#define SLOT_CALL    0x140c98f8a
#define INFO_LAST    0xbc
#define CWC_CID      1
#define INFO_ICONS   6

#define CI_VT        0x142677860
#define CI_DTOR      0x140accc00
#define CI_INIT      0x140accce0
#define CI_DECIDE    0x140acd2c0
#define CI_CANCEL    0x140ca7010
#define CI_CELLS     0x140acd350
#define CI_COUNT     0x140e41fe0
#define CI_PREVIEW   0x140acd560
#define CI_RESERVE   0x140acdac0
#define CUR_LIST     0x140e3d130
#define CUR_INDEX    0x140e3d8e0
#define LABEL_FN     0x1415787c0
#define LABEL_CALL   0x140acd4ef
#define STR_ASSIGN   0x140402240
#define REGION_COMPS 0x1415789c0
#define COMPS_CALL   0x140acd5e9

#define GAME_FN      0x1414b6a60
#define GAME_DATA    0x48
#define REG_FIND     0x1414bb000
#define REG_CID      0x80
#define CLUB_REGION  1

#define NAME_GET     0x1414efd00
#define NAME_GET_HEX "@HEX_21951232_13@"
#define LANG_CODES   0x14296ad14
#define LANG_CODES_HEX "@HEX_43424532_96@"
#define NLANG        24

#define STR_FREE     0x1403fb5b0
#define STR_FREE_HEX "@HEX_4172720_16@"

#define NG        6
#define NCTRY     1024
#define HEAD_SLOT 123
#define PSEUDO    0x0C0F0000u
#define MAXR      1024
#define MAXC      512
#define ROW       0x70

static const char* const GNAME[NG] = { "UEFA", "CONMEBOL", "CONCACAF", "AFC", "CAF", "OFC" };
static int8_t g_slot[1024];
static int16_t g_sctry[1024];
static int8_t g_reg[256];
static char g_cname[NCTRY][40];
static int g_head[NG] = { HEAD_SLOT, HEAD_SLOT, HEAD_SLOT, HEAD_SLOT, HEAD_SLOT, HEAD_SLOT };
static int g_emb[NG];
static int g_tables;
#define REAL_CTRY 512

#define NV 6
static char g_vcode[NV][4];
static char g_vname[NV][NCTRY][40];
static int g_nv;
static const int32_t* g_lang;
static int g_lang_seen = -1000, g_lang_v = -1;
static int g_free_ok;

static int lang_variant(void)
{
  if (!g_lang) return -1;
  int i = *g_lang;
  if (i == g_lang_seen) return g_lang_v;
  const char* code = i >= 0 && i < NLANG ? (const char*)(uintptr_t)VA(LANG_CODES) + 4 * i : 0;
  g_lang_seen = i;
  g_lang_v = -1;
  for (int v = 0; code && v < g_nv; v++) if (!strcmp(g_vcode[v], code)) g_lang_v = v;
  trace("names: the game's language %d (%s): %s", i, code ? code : "none yet",
        g_lang_v >= 0 ? g_vcode[g_lang_v] : "the confnames line");
  return g_lang_v;
}

static const char* cname(int c)
{
  int v = lang_variant();
  return v >= 0 && g_vname[v][c][0] ? g_vname[v][c] : g_cname[c];
}

static const char FOLD[] = "aaaaaaaceeeeiiiidnooooo~ouuuuytsaaaaaaaceeeeiiiidnooooo~ouuuuyty"
                           "aaaaaaccccccccddddeeeeeeeeeegggggggghhhhiiiiiiiiiiiijjkkkllllllllll"
                           "nnnnnnnnnoooooooorrrrrrssssssssttttttuuuuuuuuuuuuwwyyyzzzzzzs";
static uint32_t fold_next(const unsigned char** p)
{
  const unsigned char* s = *p;
  uint32_t cp = s[0];
  int n = 1;
  if (cp >= 0xc0 && cp < 0xe0 && (s[1] & 0xc0) == 0x80) { cp = (cp & 0x1f) << 6 | (s[1] & 0x3f); n = 2; }
  else if (cp >= 0xe0 && cp < 0xf0 && (s[1] & 0xc0) == 0x80 && (s[2] & 0xc0) == 0x80) {
    cp = (cp & 0x0f) << 12 | (s[1] & 0x3f) << 6 | (s[2] & 0x3f); n = 3;
  }
  *p = s + n;
  if (cp >= 'A' && cp <= 'Z') return cp + 32;
  if (cp >= 0xc0 && cp < 0x180) return (unsigned char)FOLD[cp - 0xc0];
  return cp;
}
static int name_cmp(const char* a, const char* b)
{
  const unsigned char *p = (const unsigned char*)a, *q = (const unsigned char*)b;
  while (*p && *q) {
    uint32_t x = fold_next(&p), y = fold_next(&q);
    if (x != y) return x < y ? -1 : 1;
  }
  if (*p || *q) return *p ? 1 : -1;
  return strcmp(a, b);
}

static void tables_init(void)
{
  if (g_tables) return;
  memset(g_slot, 0xff, sizeof g_slot);
  memset(g_sctry, 0xff, sizeof g_sctry);
  memset(g_reg, 0xff, sizeof g_reg);
  g_tables = 1;
}

typedef uint64_t (*fn1_t)(void*);
typedef uint64_t (*fn2_t)(void*, uint64_t);
typedef void (*vecop_t)(void*);
typedef void (*push_t)(void*, const void*);
typedef void (*list_set_t)(void*, uint32_t, uint32_t, uint32_t, float, float);
typedef void (*count_t)(void*, uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*reserve_t)(void*, uint64_t);
typedef uint32_t (*cur_list_t)(void*);
typedef uint32_t (*cur_index_t)(void*, uint32_t);
typedef void* (*label_t)(void*, uint32_t);
typedef void* (*assign_t)(void*, const void*, uint64_t, uint64_t);
typedef void* (*comps_t)(void*, void*);
typedef char* (*game_t)(void);
typedef char* (*reg_find_t)(void*, uint32_t);
typedef void (*row_emblem_t)(void*, void*, uint32_t, void*);
typedef void (*img_show_t)(void*, uint32_t, uint32_t);
typedef uint32_t (*img_size_t)(void*, uint32_t*);
typedef uint32_t (*img_comp_t)(void*, uint32_t, uint32_t, uint32_t);
typedef uint32_t* (*info_t)(uint32_t*, uint32_t);
typedef uint32_t (*slot_fn_t)(void*);

static fn2_t t_insert, t_pick, t_jump;

typedef struct { char *b, *e, *c; } rvec;

#define K_GAME  (-1)
#define K_CTRY  100
#define K_BACK  (-2)
typedef struct {
  char* obj;
  rvec master;
  char* vis_b;
  uint64_t vis_n;
  int open;
  int ctry;
  int nmem[NG];
  uint16_t ccnt[NCTRY];
  uint16_t cslot[NCTRY];
  int16_t kind[MAXR];
} tstate;
static tstate g_ts[8];

static char* g_ts_pending[8];

static void ts_pend(char* t, int on)
{
  for (int i = 0; i < 8; i++) if (g_ts_pending[i] == t) { if (!on) g_ts_pending[i] = 0; return; }
  if (on) for (int i = 0; i < 8; i++) if (!g_ts_pending[i]) { g_ts_pending[i] = t; return; }
}

static int ts_pending(char* t)
{
  for (int i = 0; i < 8; i++) if (g_ts_pending[i] == t) return 1;
  return 0;
}
static char g_srow[ROW];
static char g_sname[96];

static uint64_t nrows(const rvec* v) { return v->b ? (uint64_t)(v->e - v->b) / ROW : 0; }
static int grp_slot(uint32_t s) { return s < 1024 ? g_slot[s] : -1; }
static int ctry_slot(uint32_t s) { return s < 1024 ? g_sctry[s] : -1; }
static const char* str_of(const char* s) { return *(const uint64_t*)(s + 0x18) >= 16 ? *(char* const*)s : s; }

static void set_str(char* s, const char* txt, int n)
{
  memset(s, 0, 0x20);
  if (n <= 15) {
    memcpy(s, txt, n);
    *(uint64_t*)(s + 0x18) = 15;
  } else {
    *(const char**)s = txt;
    *(uint64_t*)(s + 0x18) = (uint64_t)n;
  }
  *(uint64_t*)(s + 0x10) = (uint64_t)n;
}

static const char* our_row(uint32_t slot, const char* fmt, ...)
{
  char* r = g_srow;
  memset(r, 0, ROW);
  *(uint32_t*)r = slot;
  va_list ap; va_start(ap, fmt);
  int n = vsnprintf(g_sname, sizeof g_sname, fmt, ap);
  va_end(ap);
  if (n < 0) n = 0;
  if (n > (int)sizeof g_sname - 1) n = (int)sizeof g_sname - 1;
  set_str(r + 0x20, g_sname, n);
  set_str(r + 0x40, "", 0);
  r[0x60] = 1;
  return r;
}

static int is_header(const char* row)
{
  if (*(char* const*)(row + 8) != *(char* const*)(row + 0x10)) return 0;
  uint32_t s = *(const uint32_t*)row;
  int any = s == HEAD_SLOT || ctry_slot(s) >= 0;
  for (int g = 0; g < NG; g++) if ((uint32_t)g_head[g] == s) any = 1;
  const char* nm = str_of(row + 0x20);
  return any && (nm[0] == '+' || nm[0] == '-') && nm[1] == ' ';
}

static tstate* ts_find(char* t)
{
  if (!t) return 0;
  for (int i = 0; i < 8; i++) if (g_ts[i].obj == t) return &g_ts[i];
  return 0;
}

static int ts_valid(tstate* s)
{
  rvec* vis = (rvec*)(s->obj + 0x100);
  return vis->b == s->vis_b && nrows(vis) == s->vis_n;
}

static void ts_drop(tstate* s)
{
  if (s->master.b) ((vecop_t)VA(ROWS_FREE))(&s->master);
  memset(s, 0, sizeof *s);
}

static uint64_t ts_cur(char* t) { return (uint64_t)*(uint32_t*)(t + 0x118) + *(uint32_t*)(t + 0x11c); }

static void ts_cursor(char* t, uint64_t idx, int live)
{
  int32_t off = *(int32_t*)(t + 0x11c);
  if (off < 0 || (uint64_t)off > idx) { off = 0; *(int32_t*)(t + 0x11c) = 0; }
  *(uint32_t*)(t + 0x118) = (uint32_t)(idx - (uint64_t)off);
  *(uint8_t*)(t + 0x99) |= 6;
  if (live && !*(uint8_t*)(t + 0x9b))
    ((list_set_t)VA(LIST_SET))(t, *(uint32_t*)(t + 0xf4), *(uint32_t*)(t + 0x11c), 0, 0.0f, 0.0f);
}

static void ts_count(tstate* s)
{
  memset(s->nmem, 0, sizeof s->nmem);
  memset(s->ccnt, 0, sizeof s->ccnt);
  for (uint64_t i = 0; i < nrows(&s->master); i++) {
    uint32_t slot = *(uint32_t*)(s->master.b + i * ROW);
    int g = grp_slot(slot), c = ctry_slot(slot);
    if (g < 0) continue;
    s->nmem[g]++;
    if (c >= 0 && !s->ccnt[c]++) s->cslot[c] = (uint16_t)slot;
  }
  if (s->open >= 0 && !s->nmem[s->open]) s->open = -1;
  if (s->open < 0 || s->ctry < 0 || !s->ccnt[s->ctry]) s->ctry = -1;
}

static int world_owner(int w, const int16_t* ord, int nc)
{
  const char* n = g_cname[w];
  size_t ln = strlen(n), bl = 0;
  int best = -1;
  for (int j = 0; j < nc; j++) {
    const char* o = g_cname[ord[j]];
    size_t lo = strlen(o);
    if (lo > bl && lo < ln && n[ln - lo - 1] == ' ' && !strcmp(n + ln - lo, o)) { best = j; bl = lo; }
  }
  return best;
}

static void ts_layout(tstate* s)
{
  rvec* vis = (rvec*)(s->obj + 0x100);
  push_t push = (push_t)VA(ROWS_PUSH);
  uint64_t n = nrows(&s->master), first = n, k = 0;
  for (uint64_t i = 0; i < n; i++)
    if (grp_slot(*(uint32_t*)(s->master.b + i * ROW)) >= 0) { first = i; break; }
  ((vecop_t)VA(ROWS_CLEAR))(vis);
  if (s->open < 0) {
    for (uint64_t i = 0; i < first; i++) { push(vis, s->master.b + i * ROW); s->kind[k++] = K_GAME; }
    for (int g = 0; g < NG; g++) {
      if (!s->nmem[g]) continue;
      push(vis, our_row((uint32_t)g_head[g], "+ %s (%d)", GNAME[g], s->nmem[g]));
      s->kind[k++] = (int16_t)g;
    }
    for (uint64_t i = first; i < n; i++)
      if (grp_slot(*(uint32_t*)(s->master.b + i * ROW)) < 0) { push(vis, s->master.b + i * ROW); s->kind[k++] = K_GAME; }
  } else if (s->ctry < 0) {

    static uint8_t done[NCTRY];
    static int16_t ord[NCTRY];
    int nc = 0;
    memset(done, 0, sizeof done);
    push(vis, our_row((uint32_t)g_head[s->open], "- %s", GNAME[s->open]));
    s->kind[k++] = K_BACK;
    for (uint64_t i = first; i < n; i++) {
      uint32_t slot = *(uint32_t*)(s->master.b + i * ROW);
      int c = ctry_slot(slot);
      if (grp_slot(slot) != s->open || c < 0 || c >= REAL_CTRY || done[c]) continue;
      done[c] = 1;
      int j = nc++;
      for (; j > 0 && name_cmp(cname(ord[j - 1]), cname(c)) > 0; j--) ord[j] = ord[j - 1];
      ord[j] = (int16_t)c;
    }
    for (int j = 0; j < nc; j++) {
      push(vis, our_row(s->cslot[ord[j]], "+ %s (%d)", cname(ord[j]), s->ccnt[ord[j]]));
      s->kind[k++] = (int16_t)(K_CTRY + ord[j]);
      for (uint64_t i = first; i < n; i++) {
        uint32_t slot = *(uint32_t*)(s->master.b + i * ROW);
        int c = ctry_slot(slot);
        if (c < REAL_CTRY || done[c] || grp_slot(slot) != s->open || world_owner(c, ord, nc) != j) continue;
        done[c] = 1;
        push(vis, our_row(s->cslot[c], "+ %s (%d)", cname(c), s->ccnt[c]));
        s->kind[k++] = (int16_t)(K_CTRY + c);
        trace("select team %p: the world's row %s under its country %s", s->obj, g_cname[c], g_cname[ord[j]]);
      }
    }
    for (uint64_t i = first; i < n; i++) {
      char* r = s->master.b + i * ROW;
      uint32_t slot = *(uint32_t*)r;
      if (grp_slot(slot) != s->open) continue;
      int c = ctry_slot(slot);
      if (c < 0) { push(vis, r); s->kind[k++] = K_GAME; continue; }
      if (done[c]) continue;
      done[c] = 1;
      push(vis, our_row(s->cslot[c], "+ %s (%d)", cname(c), s->ccnt[c]));
      s->kind[k++] = (int16_t)(K_CTRY + c);
    }
  } else {
    push(vis, our_row(s->cslot[s->ctry], "- %s", cname(s->ctry)));
    s->kind[k++] = K_BACK;
    for (uint64_t i = first; i < n; i++) {
      char* r = s->master.b + i * ROW;
      uint32_t slot = *(uint32_t*)r;
      if (grp_slot(slot) == s->open && ctry_slot(slot) == s->ctry) { push(vis, r); s->kind[k++] = K_GAME; }
    }
  }
  s->vis_b = vis->b;
  s->vis_n = nrows(vis);
  *(uint8_t*)(s->obj + 0x99) |= 6;
  if (ts_cur(s->obj) >= s->vis_n) ts_cursor(s->obj, 0, 0);
}

static int64_t ts_kind_at(tstate* s, int kind)
{
  for (uint64_t i = 0; i < s->vis_n; i++) if (s->kind[i] == kind) return (int64_t)i;
  return -1;
}

static int64_t ts_slot_at(tstate* s, uint32_t slot)
{
  rvec* vis = (rvec*)(s->obj + 0x100);
  for (uint64_t i = 0; i < s->vis_n; i++)
    if (s->kind[i] == K_GAME && *(uint32_t*)(vis->b + i * ROW) == slot) return (int64_t)i;
  return -1;
}

static int64_t ts_first_ours(tstate* s)
{
  for (uint64_t i = 0; i < s->vis_n; i++) if (s->kind[i] != K_GAME) return (int64_t)i;
  return 0;
}

static tstate* ts_take(char* t)
{
  tstate* s = ts_find(t);
  if (s && ts_valid(s)) return s;
  rvec* vis = (rvec*)(t + 0x100);
  rvec m = *vis;
  int heads = 0;
  for (uint64_t i = 0; i < nrows(&m); i++) heads += is_header(m.b + i * ROW);
  if (s) {
    trace("select team %p: the rows changed outside (%llu rows, %d of ours), taken again",
          t, (unsigned long long)nrows(&m), heads);
    ts_drop(s);
    s = 0;
  }
  if (heads) {
    rvec f = { 0, 0, 0 };
    push_t push = (push_t)VA(ROWS_PUSH);
    for (uint64_t i = 0; i < nrows(&m); i++)
      if (!is_header(m.b + i * ROW)) push(&f, m.b + i * ROW);
    ((vecop_t)VA(ROWS_FREE))(&m);
    m = f;
    *vis = m;
    *(uint8_t*)(t + 0x99) |= 6;
    if (ts_cur(t) >= nrows(&m)) ts_cursor(t, 0, 0);
  }
  int nmem[NG] = { 0 }, groups = 0, members = 0;
  for (uint64_t i = 0; i < nrows(&m); i++) {
    int g = grp_slot(*(uint32_t*)(m.b + i * ROW));
    if (g >= 0) { if (!nmem[g]++) groups++; members++; }
  }
  if (groups < 2 || members < 6 || nrows(&m) + NG > MAXR) {
    trace("select team %p: %llu rows, %d groups, %d grouped -- left as it is",
          t, (unsigned long long)nrows(&m), groups, members);
    return 0;
  }
  for (int i = 0; i < 8 && !s; i++) if (!g_ts[i].obj) s = &g_ts[i];
  if (!s) { trace("select team %p: no free state", t); return 0; }
  memset(s, 0, sizeof *s);
  s->obj = t;
  s->open = s->ctry = -1;
  s->master = m;
  memset(vis, 0, sizeof *vis);
  ts_count(s);
  return s;
}

static void ts_trace(tstate* s, const char* what)
{
  trace("select team %p: %s -- %s%s%s, %llu rows shown, cursor %llu", s->obj, what,
        s->open >= 0 ? GNAME[s->open] : "the confederations", s->ctry >= 0 ? " / " : "",
        s->ctry >= 0 ? cname(s->ctry) : "", (unsigned long long)s->vis_n, (unsigned long long)ts_cur(s->obj));
}

static void ts_enter(tstate* s, int kind)
{
  if (kind == K_BACK) {
    int g = s->open, c = s->ctry;
    if (c >= 0) { s->ctry = -1; ts_layout(s); ts_cursor(s->obj, (uint64_t)ts_kind_at(s, K_CTRY + c), 1); }
    else { s->open = -1; ts_layout(s); ts_cursor(s->obj, (uint64_t)ts_kind_at(s, g), 1); }
    ts_trace(s, "back");
    return;
  }
  if (kind >= K_CTRY) s->ctry = kind - K_CTRY;
  else { s->open = kind; s->ctry = -1; }
  ts_layout(s);
  ts_cursor(s->obj, s->vis_n > 1 ? 1 : 0, 1);
  ts_trace(s, "in");
}

static void ts_level_of(tstate* s, uint32_t slot)
{
  s->open = grp_slot(slot);
  s->ctry = -1;
  if (s->open >= 0 && !s->nmem[s->open]) s->open = -1;
  if (s->open >= 0) s->ctry = ctry_slot(slot);
}

static int name_is(const char* x, const char* nm)
{
  size_t l = strlen(nm);
  return l && !strncmp(x, nm, l) && (x[l] == 0 || (x[l] == ' ' && x[l + 1] == '('));
}

static int ts_level_of_text(tstate* s, const char* nm, int* focus)
{
  const char* x = nm + 2;
  for (int g = 0; g < NG; g++) {
    size_t l = strlen(GNAME[g]);
    if (!strncmp(x, GNAME[g], l) && (x[l] == 0 || x[l] == ' ')) {
      if (nm[0] == '+') { s->open = -1; s->ctry = -1; *focus = g; }
      else { s->open = g; s->ctry = -1; *focus = K_BACK; }
      return 1;
    }
  }
  for (uint64_t i = 0; i < nrows(&s->master); i++) {
    uint32_t slot = *(uint32_t*)(s->master.b + i * ROW);
    int c = ctry_slot(slot);
    if (c < 0) continue;

    int hit = name_is(x, g_cname[c]);
    for (int v = 0; !hit && v < g_nv; v++) hit = name_is(x, g_vname[v][c]);
    if (!hit) continue;
    s->open = grp_slot(slot);
    if (nm[0] == '+') { s->ctry = -1; *focus = K_CTRY + c; }
    else { s->ctry = c; *focus = K_BACK; }
    return 1;
  }
  return 0;
}

static uint64_t ts_init(char* t, uint64_t a)
{
  uint64_t cur = ts_cur(t);
  rvec* vis = (rvec*)(t + 0x100);
  int at_slot = -1;
  char at_text[96] = "";
  if (cur < nrows(vis)) {
    char* r = vis->b + cur * ROW;
    if (is_header(r)) snprintf(at_text, sizeof at_text, "%s", str_of(r + 0x20));
    else at_slot = (int)*(uint32_t*)r;
  }
  int club_col = *(uint8_t*)(t + 0x9b) != 0;
  tstate* fresh = ts_find(t);
  int was_valid = fresh && ts_valid(fresh);
  tstate* s = ts_take(t);
  ts_pend(t, !s);
  if (s && !was_valid) {

    int focus = K_GAME;
    int64_t to = -1;
    if (at_slot >= 0 && (cur > 0 || club_col)) ts_level_of(s, (uint32_t)at_slot);
    if (at_text[0] && !ts_level_of_text(s, at_text, &focus)) focus = K_GAME;
    ts_layout(s);
    if (at_slot >= 0) to = ts_slot_at(s, (uint32_t)at_slot);
    if (focus != K_GAME) to = ts_kind_at(s, focus);
    if (to < 0) to = ts_first_ours(s);
    ts_cursor(t, (uint64_t)to, 0);
    trace("select team %p: init, %llu rows -> %llu shown (%d %d %d %d %d %d), cursor %lld",
          t, (unsigned long long)nrows(&s->master), (unsigned long long)s->vis_n, s->nmem[0], s->nmem[1],
          s->nmem[2], s->nmem[3], s->nmem[4], s->nmem[5], (long long)to);
    ts_trace(s, "init");
  }
  return ((fn2_t)VA(TSC_INIT))(t, a);
}

static uint64_t ts_decide(char* t, uint64_t a)
{
  if (!*(uint8_t*)(t + 0x9b)) {
    tstate* s = ts_find(t);
    if (s) s = ts_take(t);
    if (s) {
      uint64_t cur = ts_cur(t);
      if (cur < s->vis_n && s->kind[cur] != K_GAME) {
        *(uint8_t*)(t + 0x9c) = 0;
        ts_enter(s, s->kind[cur]);
        return 0;
      }
    }
  }
  return ((fn2_t)VA(TSC_DECIDE))(t, a);
}

static uint64_t ts_cancel(char* t, uint64_t a)
{
  if (!*(uint8_t*)(t + 0x9b)) {
    tstate* s = ts_find(t);
    if (s) s = ts_take(t);
    if (s && s->open >= 0) {
      *(uint8_t*)(t + 0x9c) = 0;
      ts_enter(s, K_BACK);
      return 0;
    }
  }
  return ((fn2_t)VA(TSC_CANCEL))(t, a);
}

static uint64_t ts_dtor(char* t, uint64_t a)
{
  tstate* s = ts_find(t);
  if (s) ts_drop(s);
  ts_pend(t, 0);
  return ((fn2_t)VA(TSC_DTOR))(t, a);
}

static tstate* ts_late(char* t)
{
  if (!ts_pending(t)) return 0;
  tstate* s = ts_take(t);
  if (!s) return 0;
  ts_pend(t, 0);
  s->open = s->ctry = -1;
  ts_layout(s);
  ts_cursor(t, (uint64_t)ts_first_ours(s), 0);
  trace("select team %p: taken after init, %llu rows -> %llu shown", t,
        (unsigned long long)nrows(&s->master), (unsigned long long)s->vis_n);
  return s;
}

static uint64_t ts_insert(char* t, uint64_t row)
{
  tstate* s = ts_find(t);
  if (s) s = ts_take(t);
  if (!s) {
    uint64_t r = t_insert(t, row);
    ts_late(t);
    return r;
  }
  rvec* vis = (rvec*)(t + 0x100);
  uint64_t cur = ts_cur(t);
  int hk = cur < s->vis_n ? s->kind[cur] : K_GAME;
  uint32_t cslot = cur < s->vis_n && hk == K_GAME ? *(uint32_t*)(vis->b + cur * ROW) : 0xffffffffu;
  rvec keep = *vis;
  *vis = s->master;
  uint64_t r = t_insert(t, row);
  s->master = *vis;
  *vis = keep;
  if (nrows(&s->master) + NG > MAXR) {
    ((vecop_t)VA(ROWS_FREE))(vis);
    *vis = s->master;
    memset(&s->master, 0, sizeof s->master);
    s->obj = 0;
    *(uint8_t*)(t + 0x99) |= 6;
    if (ts_cur(t) >= nrows(vis)) ts_cursor(t, 0, 0);
    trace("select team %p: more than %d rows, the game's list again", t, MAXR - NG);
    return r;
  }
  ts_count(s);
  ts_layout(s);
  int64_t to = hk != K_GAME ? ts_kind_at(s, hk) : ts_slot_at(s, cslot);
  ts_cursor(t, (uint64_t)(to >= 0 ? to : ts_first_ours(s)), 0);
  trace("select team %p: a row added after init (slot %u), %llu rows", t,
        row ? *(uint32_t*)(uintptr_t)row : 0, (unsigned long long)nrows(&s->master));
  return r;
}

static void ts_open_for(tstate* s, uint32_t slot)
{
  int g = grp_slot(slot);
  if (g < 0 || !s->nmem[g]) {
    if (s->open < 0) return;
    s->open = s->ctry = -1;
  } else {
    int c = ctry_slot(slot);
    if (s->open == g && s->ctry == c) return;
    s->open = g;
    s->ctry = c;
  }
  ts_layout(s);
  ts_trace(s, "for the game's own cursor");
}

static uint64_t ts_pick(char* t, uint64_t team)
{
  tstate* s = ts_find(t);
  if (s) s = ts_take(t);
  else s = ts_late(t);
  if (s) {
    uint32_t id = (uint32_t)team;
    uint64_t n = nrows(&s->master);
    for (uint64_t i = 0; i < n; i++) {
      char* r = s->master.b + i * ROW;
      char *cb = *(char**)(r + 8), *ce = *(char**)(r + 0x10);
      int hit = 0;
      for (char* c = cb; c && c < ce; c += 0x50) if (*(uint32_t*)c == id) { hit = 1; break; }
      if (hit) { ts_open_for(s, *(uint32_t*)r); break; }
    }
  }
  return t_pick(t, team);
}

static uint64_t ts_jump(char* t, uint64_t slot)
{
  tstate* s = ts_find(t);
  if (s) s = ts_take(t);
  else s = ts_late(t);
  if (s) ts_open_for(s, (uint32_t)slot);
  return t_jump(t, slot);
}

typedef struct {
  char* obj;
  uint32_t* master;
  uint32_t mn;
  uint32_t* vis_b;
  uint32_t vis_n;
  int open;
  int nmem[NG];
} cstate;
static cstate g_cs[4];
static int g_ci_open = -1;
static uint32_t g_ci_last = 0xffffffffu;

static int grp_reg(uint32_t r) { return r < 256 ? g_reg[r] : -1; }
static int is_pseudo(uint32_t r) { return r >= PSEUDO && r < PSEUDO + NG; }
typedef struct { uint32_t *b, *e, *c; } uvec;

static cstate* cs_find(char* t)
{
  for (int i = 0; i < 4; i++) if (g_cs[i].obj == t) return &g_cs[i];
  return 0;
}
static int cs_valid(cstate* s)
{
  uvec* v = (uvec*)(s->obj + 0x90);
  return v->b == s->vis_b && (uint32_t)(v->e - v->b) == s->vis_n;
}
static void cs_drop(cstate* s)
{
  if (s->master) HeapFree(GetProcessHeap(), 0, s->master);
  memset(s, 0, sizeof *s);
}

static void cs_sort(uint32_t* r, uint32_t n)
{
  static char key[MAXC][64];
  if (!g_free_ok || n < 2 || n > MAXC) return;
  for (uint32_t i = 0; i < n; i++) {
    char s[0x20];
    ((label_t)VA(LABEL_FN))(s, r[i]);
    snprintf(key[i], sizeof key[i], "%s", str_of(s));
    if (*(uint64_t*)(s + 0x18) >= 0x10) {
      uint32_t heap = 2;
      ((void (*)(uint32_t*, void*))VA(STR_FREE))(&heap, *(void**)s);
    }
  }
  for (uint32_t i = 1; i < n; i++) {
    uint32_t x = r[i];
    char t[64];
    memcpy(t, key[i], sizeof t);
    uint32_t j = i;
    for (; j > 0 && name_cmp(key[j - 1], t) > 0; j--) { r[j] = r[j - 1]; memcpy(key[j], key[j - 1], sizeof t); }
    r[j] = x;
    memcpy(key[j], t, sizeof t);
  }
}

static void cs_layout(cstate* s)
{
  uvec* v = (uvec*)(s->obj + 0x90);
  uint32_t need = s->mn + NG, first = s->mn, k = 0;
  if (!v->b || (uint64_t)(v->c - v->b) < need) ((reserve_t)VA(CI_RESERVE))(v, need);
  for (uint32_t i = 0; i < s->mn; i++) if (grp_reg(s->master[i]) >= 0) { first = i; break; }
  if (s->open < 0) {
    for (uint32_t i = 0; i < first; i++) v->b[k++] = s->master[i];
    for (int g = 0; g < NG; g++) if (s->nmem[g]) v->b[k++] = PSEUDO + (uint32_t)g;
    for (uint32_t i = first; i < s->mn; i++) if (grp_reg(s->master[i]) < 0) v->b[k++] = s->master[i];
  } else {
    v->b[k++] = PSEUDO + (uint32_t)s->open;
    uint32_t k0 = k;
    for (uint32_t i = first; i < s->mn; i++) if (grp_reg(s->master[i]) == s->open) v->b[k++] = s->master[i];
    cs_sort(v->b + k0, k - k0);
  }
  v->e = v->b + k;
  s->vis_b = v->b;
  s->vis_n = k;
  g_ci_open = s->open;
}

static int64_t cs_index_of(cstate* s, uint32_t r)
{
  for (uint32_t i = 0; i < s->vis_n; i++) if (s->vis_b[i] == r) return i;
  return -1;
}

static void cs_redraw(cstate* s, int64_t idx)
{
  char* t = s->obj;
  if (idx < 0 || (uint64_t)idx >= s->vis_n) idx = 0;
  ((fn1_t)VA(CI_CELLS))(t);
  ((count_t)VA(CI_COUNT))(t, 0, s->vis_n, 1, 0);
  uint32_t list = ((cur_list_t)VA(CUR_LIST))(t);
  ((list_set_t)VA(LIST_SET))(t, list, (uint32_t)idx, 0, 0.0f, 0.0f);
  if (s->vis_n) ((fn2_t)VA(CI_PREVIEW))(t, s->vis_b[idx]);
}

static void cs_go(cstate* s, int g)
{
  int was = s->open;
  s->open = g;
  cs_layout(s);
  int64_t to = g >= 0 ? (s->vis_n > 1 ? 1 : 0) : cs_index_of(s, PSEUDO + (uint32_t)was);
  cs_redraw(s, to);
  trace("competition info %p: %s %s, %u shown, cursor %lld", s->obj, g >= 0 ? "in" : "back from",
        GNAME[g >= 0 ? g : was], s->vis_n, (long long)to);
}

static uint64_t ci_init(char* t, uint64_t a)
{
  uint64_t ret = ((fn2_t)VA(CI_INIT))(t, a);
  cstate* s = cs_find(t);
  if (s) cs_drop(s);
  uvec* v = (uvec*)(t + 0x90);
  uint32_t n = v->b ? (uint32_t)(v->e - v->b) : 0;
  int nmem[NG] = { 0 }, groups = 0, members = 0;
  for (uint32_t i = 0; i < n; i++) {
    int g = grp_reg(v->b[i]);
    if (g >= 0) { if (!nmem[g]++) groups++; members++; }
  }
  if (groups < 2 || members < 6 || n + NG > MAXC) {
    trace("competition info %p: %u categories, %d groups, %d grouped -- left as it is", t, n, groups, members);
    return ret;
  }
  for (int i = 0; i < 4 && !s; i++) if (!g_cs[i].obj) s = &g_cs[i];
  if (!s) { trace("competition info %p: no free state", t); return ret; }
  uint32_t* m = (uint32_t*)HeapAlloc(GetProcessHeap(), 0, (n + 1) * sizeof *m);
  if (!m) return ret;
  uint32_t mn = 0;
  for (uint32_t i = 0; i < n; i++) if (!is_pseudo(v->b[i])) m[mn++] = v->b[i];
  memset(s, 0, sizeof *s);
  s->obj = t;
  s->master = m;
  s->mn = mn;
  s->open = -1;
  memcpy(s->nmem, nmem, sizeof nmem);
  int lg = grp_reg(g_ci_last);
  int64_t to = -1;
  if (lg >= 0 && s->nmem[lg]) s->open = lg;
  cs_layout(s);
  if (s->open >= 0) to = cs_index_of(s, g_ci_last);
  for (uint32_t i = 0; to < 0 && i < s->vis_n; i++) if (is_pseudo(s->vis_b[i])) to = i;
  cs_redraw(s, to);
  trace("competition info %p: init, %u categories -> %u shown (%d %d %d %d %d %d), %s open, cursor %lld",
        t, mn, s->vis_n, nmem[0], nmem[1], nmem[2], nmem[3], nmem[4], nmem[5],
        s->open >= 0 ? GNAME[s->open] : "none", (long long)to);
  return ret;
}

static uint64_t ci_decide(char* t, uint64_t a)
{
  cstate* s = cs_find(t);
  if (s && cs_valid(s)) {
    uint32_t list = ((cur_list_t)VA(CUR_LIST))(t);
    uint32_t idx = ((cur_index_t)VA(CUR_INDEX))(t, list);
    if (idx < s->vis_n) {
      uint32_t r = s->vis_b[idx];
      if (is_pseudo(r)) {
        int g = (int)(r - PSEUDO);
        cs_go(s, s->open == g ? -1 : g);
        return 0;
      }
      g_ci_last = r;
    }
  }
  return ((fn2_t)VA(CI_DECIDE))(t, a);
}

static uint64_t ci_cancel(char* t, uint64_t a)
{
  cstate* s = cs_find(t);
  if (s && cs_valid(s) && s->open >= 0) {
    cs_go(s, -1);
    g_ci_last = 0xffffffffu;
    return 0;
  }
  if (s) g_ci_last = 0xffffffffu;
  return ((fn2_t)VA(CI_CANCEL))(t, a);
}

static uint64_t ci_dtor(char* t, uint64_t a)
{
  cstate* s = cs_find(t);
  if (s) cs_drop(s);
  return ((fn2_t)VA(CI_DTOR))(t, a);
}

typedef struct { uint16_t *b, *e, *c; } hvec;
static uint16_t g_cups[NG][16];
static int g_ncups[NG];
static uint32_t reg_cid(void* data, uint16_t rid)
{
  const char* rec = data ? ((reg_find_t)VA(REG_FIND))(data, rid) : 0;
  return rec && *(const uint16_t*)rec == rid ? *(const uint32_t*)(rec + REG_CID) : 0;
}
static void* cg_comps(uint32_t* region, hvec* out)
{
  if (!region || !is_pseudo(*region)) return ((comps_t)VA(REGION_COMPS))(region, out);
  int g = (int)(*region - PSEUDO);
  uint32_t club = CLUB_REGION;
  void* r = ((comps_t)VA(REGION_COMPS))(&club, out);
  char* game = ((game_t)VA(GAME_FN))();
  void* data = game ? *(void**)(game + GAME_DATA) : 0;
  uint16_t* k = out->b;
  for (uint16_t* p = out->b; p && p < out->e; p++) {
    uint32_t cid = reg_cid(data, *p);
    int keep = 0;
    for (int i = 0; cid && i < g_ncups[g]; i++) if (g_cups[g][i] == cid) keep = 1;
    if (keep) *k++ = *p;
  }
  if (out->b) out->e = k;
  trace("competition info: the right side of %s, %d competitions", GNAME[g], out->b ? (int)(k - out->b) : 0);
  return r;
}

static char g_lname[NG][24];
static void* cg_label(void* out, uint32_t region)
{
  if (!is_pseudo(region)) return ((label_t)VA(LABEL_FN))(out, region);
  int g = (int)(region - PSEUDO);
  int n = snprintf(g_lname[g], sizeof g_lname[g], "%s %s", g_ci_open == g ? "-" : "+", GNAME[g]);
  char src[0x20];
  set_str(src, g_lname[g], n);
  char* o = (char*)out;
  memset(o, 0, 0x20);
  *(uint64_t*)(o + 0x18) = 15;
  ((assign_t)VA(STR_ASSIGN))(o, src, 0, ~0ULL);
  return out;
}

static void cg_emblem(void* img, void* frame, uint32_t slot, void* path)
{
  const char* row = (const char*)path - 0x40;
  if (img && frame && is_header(row)) {
    const char* nm = str_of(row + 0x20) + 2;
    for (int g = 0; g < NG; g++) {
      size_t k = strlen(GNAME[g]);
      if (!g_emb[g] || (uint32_t)g_head[g] != slot || strncmp(nm, GNAME[g], k) || (nm[k] && nm[k] != ' ')) continue;
      ((img_show_t)VA(IMG_SHOW))(img, 1, 2);
      ((img_show_t)VA(IMG_SHOW))(frame, 0, 2);
      *((unsigned char*)img + 0x1c4) = 1;
      uint32_t cid = (uint32_t)g_emb[g];
      uint32_t size = ((img_size_t)VA(IMG_SIZE))(img, &cid);
      ((img_comp_t)VA(IMG_COMP))(img, cid, size, 0);
      return;
    }
  }
  ((row_emblem_t)VA(ROW_EMBLEM))(img, frame, slot, path);
}

static int ts_row_group(char* t)
{
  tstate* s = ts_find(t);
  if (!s || !ts_valid(s) || *(uint8_t*)(t + 0x9b)) return -1;
  uint64_t cur = ts_cur(t);
  if (cur >= s->vis_n) return -1;
  int k = s->kind[cur];
  if (k >= 0 && k < NG) return k;
  if (k == K_BACK && s->open >= 0 && s->ctry < 0) return s->open;
  return -1;
}

static uint32_t* cg_info(uint32_t* info, uint32_t league, char* t)
{
  uint32_t* r = ((info_t)VA(INFO_FN))(info, league);
  int g = ts_row_group(t);
  if (g < 0 || !r) return r;
  int n = 0;
  for (int i = 0; i < g_ncups[g] && n < INFO_ICONS; i++)
    if (g_cups[g][i] != CWC_CID) r[1 + n++] = g_cups[g][i];
  for (int i = n; i < INFO_ICONS; i++) r[1 + i] = 0xffffffffu;
  r[7] = r[8] = 0xffffffffu;
  if (r[0] == 0xffffffffu) r[0] = 0;
  trace("league info: %s, %d continental cups", GNAME[g], n);
  return r;
}

static char* g_li_panel;
static int g_li_group = -1;
static uint32_t cg_slot(char* t, uint64_t unused, char* panel)
{
  (void)unused;
  uint32_t slot = ((slot_fn_t)VA(SLOT_FN))(t);
  int g = ts_row_group(t);
  if (panel && (panel != g_li_panel || g != g_li_group)) {
    if (g >= 0 || g_li_group >= 0) {
      *(uint32_t*)(panel + INFO_LAST) = ~slot;
      trace("league info: redraw, %s -> %s", g_li_group >= 0 ? GNAME[g_li_group] : "-", g >= 0 ? GNAME[g] : "-");
    }
    g_li_panel = panel;
    g_li_group = g;
  }
  return slot;
}

#define LS_VT         0x1426745e8
#define LS_INIT       0x140b3be30
#define LS_DECIDE     0x140c6bdd0
#define LS_CANCEL     0x140ca7010
#define LS_ITEMS      0x140c6bc30
#define LS_INFO       0x140b3bb50
#define LS_CUR        0x140e3d140
#define LS_NAME       0x14150adf0
#define LS_NAME_CALL  0x140c6c6de
#define LS_INFO_CALL  0x140b3bbb0
#define LS_CID_REG    0x1415177e0
#define LS_REG_SLOT   0x1414cb2e0
#define LS_RANK       0x140ead990
#define LS_MARK       0xC0F0u
#define LS_ROW        12
#define LS_MAX        1024
#define LS_PK         96
#define LS_OWNER      0x143705e10

#define LS_TAB_CNT    0x141517802
#define LS_TAB_MAX    0x141517817
#define LS_TAB_BASE   0x141517833
#define LS_SELECT     0x141263162

typedef struct {
  char* obj;
  char* master;
  uint32_t mn;
  int8_t g[LS_MAX];
  int16_t c[LS_MAX];
  uint32_t rank[LS_MAX];
  uint32_t ord[LS_MAX];
  char* vis_b;
  uint32_t vis_n;
  int open, ctry;
  int nmem[NG];
  uint16_t ccnt[NCTRY];
  uint32_t ccid[NCTRY];
  uint32_t gcid[NG];
  uint32_t gfirst[NG];
  int16_t kind[LS_MAX + NG + 2];
  int16_t pick[LS_MAX];
  uint16_t vmi[LS_MAX + NG + 2];
  struct { uint16_t slot, reg; int16_t view; } pk[LS_PK];
} lstate;

#define NVIEW 64
static struct { uint16_t slot, n; uint32_t* t; char name[64]; } g_view[NVIEW];
static int g_nview;
static lstate g_ls;
static uint32_t g_ls_last = 0xffffffffu;
static int g_ls_on;

typedef struct { char *b, *e, *c; } lvec;
static uint32_t ls_nvis(char* t) { lvec* v = (lvec*)(t + 0x90); return v->b ? (uint32_t)((v->e - v->b) / LS_ROW) : 0; }
static int ls_valid(lstate* s, char* t)
{
  return s->obj && s->obj == t && s->master && ((lvec*)(t + 0x90))->b == s->vis_b && ls_nvis(t) == s->vis_n;
}
static void ls_drop(lstate* s)
{
  if (s->master) HeapFree(GetProcessHeap(), 0, s->master);
  s->master = 0; s->obj = 0; s->mn = 0; s->vis_b = 0; s->vis_n = 0;
}
static uint32_t ls_cid(lstate* s, uint32_t i) { return *(uint32_t*)(s->master + (uint64_t)i * LS_ROW); }

static uint32_t ls_put(lstate* s, char* v, uint32_t k, int16_t kind, uint32_t cid, uint32_t mi)
{
  char* r = v + (uint64_t)k * LS_ROW;
  if (kind == K_GAME) { memcpy(r, s->master + (uint64_t)mi * LS_ROW, LS_ROW); s->vmi[k] = (uint16_t)mi; }
  else {
    memset(r, 0, LS_ROW);
    *(uint32_t*)r = cid;
    *(uint16_t*)(r + 4) = 0xffff;
    *(uint16_t*)(r + 6) = (uint16_t)LS_MARK;
    *(int32_t*)(r + 8) = kind;
  }
  s->kind[k] = kind;
  return k + 1;
}

static int ls_layout(lstate* s)
{
  lvec* v = (lvec*)(s->obj + 0x90);
  static char buf[(LS_MAX + NG + 2) * LS_ROW];
  static int16_t ord[NCTRY];
  static uint8_t done[NCTRY];
  char* out = buf;
  uint32_t cap = v->b ? (uint32_t)((v->c - v->b) / LS_ROW) : 0, k = 0;
  int nc = 0;
  if (s->open < 0) {
    for (int g = 0; g < NG; g++)
      if (s->nmem[g]) k = ls_put(s, out, k, (int16_t)g, s->gcid[g], 0);
    for (uint32_t j = 0; j < s->mn; j++)
      if (s->g[s->ord[j]] < 0) k = ls_put(s, out, k, K_GAME, 0, s->ord[j]);
  } else if (s->ctry < 0) {
    k = ls_put(s, out, k, K_BACK, s->gcid[s->open], 0);
    memset(done, 0, sizeof done);

    for (uint32_t i = 0; i < s->mn; i++) {
      int c = s->c[i];
      if (s->g[i] != s->open || c < 0 || c >= REAL_CTRY || done[c]) continue;
      done[c] = 1;
      int j = nc++;
      for (; j > 0 && name_cmp(cname(ord[j - 1]), cname(c)) > 0; j--) ord[j] = ord[j - 1];
      ord[j] = (int16_t)c;
    }
    for (int j = 0; j < nc; j++) {
      k = ls_put(s, out, k, (int16_t)(K_CTRY + ord[j]), s->ccid[ord[j]], 0);
      for (uint32_t i = 0; i < s->mn; i++) {
        int c = s->c[i];
        if (s->g[i] != s->open || c < REAL_CTRY || done[c] || world_owner(c, ord, nc) != j) continue;
        done[c] = 1;
        k = ls_put(s, out, k, (int16_t)(K_CTRY + c), s->ccid[c], 0);
      }
    }
    for (uint32_t j = 0; j < s->mn; j++) {
      uint32_t i = s->ord[j];
      int c = s->c[i];
      if (s->g[i] != s->open) continue;
      if (c < 0) { k = ls_put(s, out, k, K_GAME, 0, i); continue; }
      if (done[c]) continue;
      done[c] = 1;
      k = ls_put(s, out, k, (int16_t)(K_CTRY + c), s->ccid[c], 0);
    }
  } else {
    k = ls_put(s, out, k, K_BACK, s->ccid[s->ctry], 0);
    for (uint32_t j = 0; j < s->mn; j++) {
      uint32_t i = s->ord[j];
      if (s->g[i] == s->open && s->c[i] == s->ctry) k = ls_put(s, out, k, K_GAME, 0, i);
    }
  }
  if (!k || k > cap) return 0;
  memcpy(v->b, buf, (uint64_t)k * LS_ROW);
  v->e = v->b + (uint64_t)k * LS_ROW;
  s->vis_b = v->b;
  s->vis_n = k;
  return 1;
}

static int64_t ls_index(lstate* s, int16_t kind, uint32_t cid)
{
  for (uint32_t i = 0; i < s->vis_n; i++)
    if (s->kind[i] == kind && (kind != K_GAME || *(uint32_t*)(s->vis_b + (uint64_t)i * LS_ROW) == cid)) return i;
  return -1;
}

static void ls_redraw(lstate* s, int64_t idx)
{
  char* t = s->obj;
  if (idx < 0 || (uint64_t)idx >= s->vis_n) idx = 0;
  ((fn1_t)VA(LS_ITEMS))(t);
  ((count_t)VA(CI_COUNT))(t, 0, s->vis_n, 1, 0);
  uint32_t list = ((cur_list_t)VA(CUR_LIST))(t);
  ((list_set_t)VA(LIST_SET))(t, list, (uint32_t)idx, 0, 0.0f, 0.0f);
  ((void (*)(void*, uint32_t, uint32_t))VA(LS_INFO))(t, 0, 0);
}

static void ls_go(lstate* s, int g, int c)
{
  int was_g = s->open, was_c = s->ctry;
  int64_t to;
  if (g == -2) {
    if (s->ctry >= 0) s->ctry = -1;
    else s->open = -1;
  } else {
    s->open = g;
    s->ctry = c;
  }
  if (!ls_layout(s)) { s->open = was_g; s->ctry = was_c; return; }
  if (g == -2) to = was_c >= 0 ? ls_index(s, (int16_t)(K_CTRY + was_c), 0) : ls_index(s, (int16_t)was_g, 0);
  else to = s->vis_n > 1 ? 1 : 0;
  ls_redraw(s, to);
  trace("rumo ao estrelato %p: %s %s, %u shown, cursor %lld", s->obj, g == -2 ? "up from" : "into",
        g == -2 ? (was_c >= 0 ? cname(was_c) : GNAME[was_g]) : (c >= 0 ? cname(c) : GNAME[g]), s->vis_n, (long long)to);
}

static char* ls_block(void)
{
  char* o = *(char**)VA(LS_OWNER);
  return o ? *(char**)(o + 0x48) : 0;
}
static int ls_inview(int v, uint32_t club)
{
  for (uint32_t k = 0; k < g_view[v].n; k++) if (g_view[v].t[k] == club) return 1;
  return 0;
}

static uint32_t ls_best(char* blk, uint32_t slot, int v, uint32_t* cid, uint32_t* in, uint32_t* of)
{
  uint32_t n = *(uint32_t*)(blk + *(uint32_t*)VA(LS_TAB_CNT + 3)), best = 0xffff;
  uint32_t cap = *(uint32_t*)VA(LS_TAB_MAX + 3), tab = *(uint32_t*)VA(LS_TAB_BASE + 3);
  uint64_t top = 0;
  if (n > cap) n = cap;
  for (uint32_t i = 0; i < n; i++) {
    char* r = blk + tab + (uint64_t)i * 0x314;
    uint32_t k = *(uint16_t*)(r + 0x30a) & 0x7f, hit = 0, rid = *(uint16_t*)r;
    if (!k || rid == 0xffff) continue;
    if (v >= 0) {
      for (uint32_t j = 0; j < k; j++) hit += (uint32_t)ls_inview(v, ((uint32_t*)(r + 0x170))[j] >> 14);
      if (hit * 2 <= k) continue;
    } else {
      if (((uint32_t (*)(uint32_t))VA(LS_REG_SLOT))(rid) != slot) continue;
      hit = k;
    }
    uint64_t sc = (uint64_t)hit * 1000000u / k * 1000u + hit;
    if (sc > top) { top = sc; best = rid; *cid = *(uint32_t*)(r + 0x80); *in = hit; *of = k; }
  }
  return best;
}

static int ls_picks(lstate* s, char* m, uint32_t n)
{
  char* blk = ls_block();
  if (!blk) { trace("rumo ao estrelato: no season block -- Select Team's other items left out"); return 0; }
  static uint8_t seen[1024];
  memset(seen, 0, sizeof seen);
  for (uint32_t i = 0; i < n; i++) {
    uint32_t cid = ls_cid(s, i);
    unsigned char flag = 0;
    uint32_t reg = (uint16_t)((uint64_t (*)(uint32_t*, unsigned char*))VA(LS_CID_REG))(&cid, &flag);
    uint32_t slot = reg == 0xffff ? HEAD_SLOT : ((uint32_t (*)(uint32_t))VA(LS_REG_SLOT))(reg);
    if (slot < 1024) seen[slot] = 1;
  }
  int npk = 0;
  for (uint32_t sl = 0; sl < 1024 && npk < LS_PK; sl++) {
    if (grp_slot(sl) < 0 || seen[sl] || sl == HEAD_SLOT) continue;
    int v = -1;
    for (int k = 0; k < g_nview; k++) if (g_view[k].slot == sl) { v = k; break; }
    uint32_t cid = 0, in = 0, of = 0, reg = ls_best(blk, sl, v, &cid, &in, &of);
    if (reg == 0xffff || !cid || cid >= 0x10000) {
      trace("rumo ao estrelato: slot %u (%s) -- no regulation of the season holds its clubs, left out", sl,
            v >= 0 ? g_view[v].name : "a league");
      continue;
    }
    char* r = m + (uint64_t)(n + npk) * LS_ROW;
    memset(r, 0, LS_ROW);
    *(uint32_t*)r = cid;
    *(uint16_t*)(r + 4) = 0xffff;
    s->pk[npk].slot = (uint16_t)sl; s->pk[npk].reg = (uint16_t)reg; s->pk[npk].view = (int16_t)v;
    s->pick[n + npk] = (int16_t)npk;
    trace("rumo ao estrelato: slot %u (%s) -> competition %u, regulation %u (%u of its %u clubs the item's)", sl,
          v >= 0 ? g_view[v].name : "a league", cid, reg, in, of);
    npk++;
  }
  s->mn = n + npk;
  return npk;
}

static uint64_t ls_init(char* t, uint64_t a)
{
  lstate* s = &g_ls;
  ls_drop(s);
  uint64_t ret = ((fn2_t)VA(LS_INIT))(t, a);
  lvec* v = (lvec*)(t + 0x90);
  uint32_t n = ls_nvis(t);
  if (!g_ls_on || n < 6 || n + LS_PK > LS_MAX) { trace("rumo ao estrelato %p: %u rows -- left as it is", t, n); return ret; }
  char* m = (char*)HeapAlloc(GetProcessHeap(), 0, (uint64_t)(n + LS_PK) * LS_ROW);
  if (!m) return ret;
  memcpy(m, v->b, (uint64_t)n * LS_ROW);
  memset(s, 0, sizeof *s);
  s->obj = t; s->master = m; s->mn = n; s->open = -1; s->ctry = -1;
  for (uint32_t i = 0; i < n; i++) s->pick[i] = -1;
  int npk = ls_picks(s, m, n);
  int groups = 0, members = 0;
  for (uint32_t i = 0; i < s->mn; i++) {
    uint32_t cid = ls_cid(s, i);
    unsigned char flag = 0;
    uint32_t reg = s->pick[i] >= 0 ? 0 : (uint16_t)((uint64_t (*)(uint32_t*, unsigned char*))VA(LS_CID_REG))(&cid, &flag);
    uint32_t slot = s->pick[i] >= 0 ? s->pk[s->pick[i]].slot
                  : reg == 0xffff ? HEAD_SLOT : ((uint32_t (*)(uint32_t))VA(LS_REG_SLOT))(reg);
    s->g[i] = (int8_t)grp_slot(slot);
    s->c[i] = s->g[i] >= 0 ? (int16_t)ctry_slot(slot) : -1;
    s->rank[i] = ((uint32_t (*)(uint32_t))VA(LS_RANK))(slot);
    s->ord[i] = i;
    for (uint32_t j = i; j > 0 && s->rank[s->ord[j - 1]] > s->rank[i]; j--) { s->ord[j] = s->ord[j - 1]; s->ord[j - 1] = i; }
  }
  for (uint32_t j = 0; j < s->mn; j++) {
    uint32_t i = s->ord[j];
    int g = s->g[i], c = s->c[i];
    if (g < 0) continue;
    if (!s->nmem[g]++) { groups++; s->gfirst[g] = ls_cid(s, i); }
    members++;
    if (c >= 0 && !s->ccnt[c]++) s->ccid[c] = ls_cid(s, i);
  }
  for (int g = 0; g < NG; g++) s->gcid[g] = g_emb[g] ? (uint32_t)g_emb[g] : s->gfirst[g];
  if (groups < 2 || members < 6) {
    trace("rumo ao estrelato %p: %u rows, %d groups, %d grouped -- left as it is", t, n, groups, members);
    ls_drop(s);
    return ret;
  }
  int64_t to = -1;
  for (uint32_t i = 0; i < s->mn && g_ls_last != 0xffffffffu; i++)
    if (ls_cid(s, i) == g_ls_last && s->g[i] >= 0) { s->open = s->g[i]; s->ctry = s->c[i]; break; }
  if (!ls_layout(s)) {
    s->open = s->ctry = -1;
    if (!ls_layout(s)) { trace("rumo ao estrelato %p: no room -- left as it is", t); ls_drop(s); return ret; }
  }
  if (s->open >= 0) to = ls_index(s, K_GAME, g_ls_last);
  ls_redraw(s, to);
  trace("rumo ao estrelato %p: init, %u leagues (%d of Select Team's) -> %u shown (%d %d %d %d %d %d), %s open, cursor %lld", t, s->mn, npk,
        s->vis_n, s->nmem[0], s->nmem[1], s->nmem[2], s->nmem[3], s->nmem[4], s->nmem[5],
        s->ctry >= 0 ? cname(s->ctry) : s->open >= 0 ? GNAME[s->open] : "none", (long long)to);
  return ret;
}

static uint64_t ls_decide(char* t, uint64_t a)
{
  lstate* s = &g_ls;
  if (ls_valid(s, t)) {
    uint32_t idx = ((uint32_t (*)(void*))VA(LS_CUR))(t);
    if (idx < s->vis_n) {
      int k = s->kind[idx];
      if (k == K_BACK) { ls_go(s, -2, -1); return 0; }
      if (k >= 0 && k < NG) { ls_go(s, k, -1); return 0; }
      if (k >= K_CTRY) { ls_go(s, s->open, k - K_CTRY); return 0; }
      g_ls_last = *(uint32_t*)(s->vis_b + (uint64_t)idx * LS_ROW);
      int pk = k == K_GAME ? s->pick[s->vmi[idx]] : -1;
      if (pk >= 0) {
        uint32_t reg = s->pk[pk].reg;
        uint64_t r = ((fn2_t)VA(LS_DECIDE))(t, a);
        char* blk = ls_block();
        if (blk) {
          uint16_t* cho = (uint16_t*)(blk + *(uint32_t*)VA(LS_SELECT + 4));
          trace("rumo ao estrelato: slot %u chosen, competition %u, regulation %u (the game's %u)", s->pk[pk].slot,
                g_ls_last, reg, *cho);
          *cho = (uint16_t)reg;
        }
        return r;
      }
    }
  }
  return ((fn2_t)VA(LS_DECIDE))(t, a);
}

static uint64_t ls_cancel(char* t, uint64_t a)
{
  lstate* s = &g_ls;
  if (ls_valid(s, t) && s->open >= 0) { ls_go(s, -2, -1); return 0; }
  g_ls_last = 0xffffffffu;
  return ((fn2_t)VA(LS_CANCEL))(t, a);
}

static char g_lsname[96];
static void* cg_ls_name(void* out, uint32_t* cid, char* t, uint64_t idx)
{
  lstate* s = &g_ls;
  if (!ls_valid(s, t) || idx >= s->vis_n) return ((void* (*)(void*, uint32_t*))VA(LS_NAME))(out, cid);
  int k = s->kind[idx], n, pk = k == K_GAME ? s->pick[s->vmi[idx]] : -1;
  if (k == K_GAME && (pk < 0 || s->pk[pk].view < 0)) return ((void* (*)(void*, uint32_t*))VA(LS_NAME))(out, cid);
  if (k == K_GAME) n = snprintf(g_lsname, sizeof g_lsname, "%s", g_view[s->pk[pk].view].name);
  else if (k == K_BACK) n = snprintf(g_lsname, sizeof g_lsname, "- %s", s->ctry >= 0 ? cname(s->ctry) : GNAME[s->open]);
  else if (k < NG) n = snprintf(g_lsname, sizeof g_lsname, "+ %s (%d)", GNAME[k], s->nmem[k]);
  else n = snprintf(g_lsname, sizeof g_lsname, "+ %s (%d)", cname(k - K_CTRY), s->ccnt[k - K_CTRY]);
  if (n < 0) n = 0;
  if (n > (int)sizeof g_lsname - 1) n = (int)sizeof g_lsname - 1;
  char src[0x20];
  set_str(src, g_lsname, n);
  char* o = (char*)out;
  memset(o, 0, 0x20);
  *(uint64_t*)(o + 0x18) = 15;
  ((assign_t)VA(STR_ASSIGN))(o, src, 0, ~0ULL);
  return out;
}

static uint32_t* cg_ls_info(uint32_t* info, uint32_t league, char* t)
{
  lstate* s = &g_ls;
  int g = -1;
  if (ls_valid(s, t)) {

    for (int i = 0; i < NG && g < 0; i++)
      if (g_emb[i] && league == (uint32_t)g_emb[i] && s->nmem[i]) g = i;
    if (g < 0) {
      uint32_t idx = ((uint32_t (*)(void*))VA(LS_CUR))(t);
      int k = idx < s->vis_n ? s->kind[idx] : K_GAME;
      if (k >= 0 && k < NG && !g_emb[k]) g = k;
      else if (k == K_BACK && s->ctry < 0 && !g_emb[s->open]) g = s->open;
    }
  }
  if (g < 0) return ((info_t)VA(INFO_FN))(info, league);
  uint32_t* r = ((info_t)VA(INFO_FN))(info, s->gfirst[g]);
  if (!r) return r;
  int n = 0;
  for (int i = 0; i < g_ncups[g] && n < INFO_ICONS; i++)
    if (g_cups[g][i] != CWC_CID) r[1 + n++] = g_cups[g][i];
  for (int i = n; i < INFO_ICONS; i++) r[1 + i] = 0xffffffffu;
  r[7] = r[8] = 0xffffffffu;
  trace("rumo ao estrelato: league info, %s, %d continental cups", GNAME[g], n);
  return r;
}

static unsigned char* near_alloc(uint64_t exe_base)
{
  for (uint64_t a = (exe_base & ~0xffffULL) - 0x10000; a > exe_base - 0x70000000ULL; a -= 0x10000) {
    void* p = VirtualAlloc((void*)(uintptr_t)a, 0x1000, MEM_COMMIT|MEM_RESERVE, PAGE_EXECUTE_READWRITE);
    if (p) return (unsigned char*)p;
  }
  return 0;
}

static int put_bytes(unsigned char* at, const unsigned char* b, int len)
{
  DWORD old;
  if (!VirtualProtect(at, len, PAGE_EXECUTE_READWRITE, &old)) return 0;
  memcpy(at, b, len);
  VirtualProtect(at, len, old, &old);
  FlushInstructionCache(GetCurrentProcess(), at, len);
  return 1;
}

static int put_qword(uint64_t va, uint64_t v) { return put_bytes((unsigned char*)(uintptr_t)va, (unsigned char*)&v, 8); }

static int jmp_rax(unsigned char* s, int n, uint64_t to)
{
  s[n++] = 0x48; s[n++] = 0xb8; *(uint64_t*)(s + n) = to; n += 8;
  s[n++] = 0xff; s[n++] = 0xe0;
  return n;
}

static int jmp_abs(unsigned char* s, int n, uint64_t to)
{
  s[n++] = 0xff; s[n++] = 0x25; *(uint32_t*)(s + n) = 0; n += 4; *(uint64_t*)(s + n) = to; n += 8;
  return n;
}

static int path_is_fl27(const char* p)
{
  const char* b = p + strlen(p);
  while (b > p && b[-1] != '\\' && b[-1] != '/') b--;
  return _stricmp(b, "FL_2027.exe") == 0;
}

static int exe_is_fl27(void)
{
  char p[MAX_PATH + 1];
  DWORD k = GetModuleFileNameA(NULL, p, MAX_PATH);
  if (!k || k >= MAX_PATH) return 0;
  p[k] = 0;
  return path_is_fl27(p);
}

static const struct { uint64_t va; const char* hex; const char* what; } SIGS[] = {
  { TSC_INIT,   "@HEX_1777440_12@", "Select Team init" },
  { TSC_DECIDE, "@HEX_2280176_12@", "Select Team decide" },
  { TSC_CANCEL, "@HEX_2660992_12@", "Select Team cancel" },
  { TSC_DTOR,   "@HEX_2260528_12@", "Select Team dtor" },
  { ROWS_CLEAR, "@HEX_2259200_12@", "rows clear" },
  { ROWS_PUSH,  "@HEX_2261280_12@", "rows push_back" },
  { ROWS_FREE,  "@HEX_2702656_12@", "rows free" },
  { TSC_INSERT, "@HEX_2442272_12@", "rows sorted insert" },
  { TSC_PICK,   "@HEX_13187376_12@", "cursor on a team" },
  { TSC_JUMP,   "@HEX_13187232_14@", "cursor on a slot" },
  { LIST_SET,   "@HEX_5070848_12@", "list cursor" },
  { CI_INIT,    "@HEX_2530352_12@", "Competition Info init" },
  { CI_DECIDE,  "@HEX_11323584_12@", "Competition Info decide" },
  { CI_DTOR,    "@HEX_2260528_12@", "Competition Info dtor" },
  { CI_CANCEL,  "@HEX_13264400_10@", "the menus' Back" },
  { CI_CELLS,   "@HEX_1777728_12@", "Competition Info cells" },
  { CI_COUNT,   "@HEX_14947808_12@", "list item count" },
  { CI_PREVIEW, "@HEX_2464560_14@", "Competition Info preview" },
  { CI_RESERVE, "@HEX_2354832_12@", "regions reserve" },
  { CUR_LIST,   "@HEX_14927664_12@", "current list" },
  { CUR_INDEX,  "@HEX_14929312_12@", "list index" },
  { LABEL_FN,   "@HEX_2816352_12@", "category name" },
  { LABEL_CALL, "@HEX_11324143_12@", "the category name's call" },
  { STR_ASSIGN, "@HEX_2283920_12@", "string assign" },
  { REGION_COMPS, "@HEX_2398672_14@", "a region's competitions" },
  { COMPS_CALL, "@HEX_11324393_10@", "the right side's call of it" },
  { ROW_EMBLEM, "@HEX_13194896_12@", "a row's emblem" },
  { EMBLEM_CALL, "@HEX_13199895_8@", "the row emblem's call" },
  { IMG_SHOW,   "@HEX_14989376_12@", "show an image" },
  { IMG_SIZE,   "@HEX_2617136_12@", "an emblem's size" },
  { IMG_COMP,   "@HEX_10048864_12@", "a competition's emblem" },
  { INFO_FN,    "@HEX_2654960_12@", "League Info's competitions" },
  { INFO_CALL,  "@HEX_13205967_8@", "League Info's call of it" },
  { SLOT_FN,    "@HEX_13187330_7@", "the slot under the cursor" },
  { SLOT_CALL,  "@HEX_13206922_11@", "League Info's update's call of it" },
  { INFO_THIS,  "@HEX_13204889_34@", "League Info's this" },
  { GAME_FN,    "@HEX_21717088_8@", "the game" },
  { REG_FIND,   "@HEX_21734912_20@", "a regulation by id" },
};

static int hexeq(uint64_t va, const char* hex)
{
  const unsigned char* p = (const unsigned char*)(uintptr_t)VA(va);
  for (int i = 0; hex[2 * i]; i++) {
    unsigned v;
    if (sscanf(hex + 2 * i, "%2x", &v) != 1 || p[i] != (unsigned char)v) return 0;
  }
  return 1;
}

static const uint64_t OWN[] = { TSC_INSERT, TSC_PICK, TSC_JUMP, LABEL_CALL, COMPS_CALL, EMBLEM_CALL,
                                INFO_CALL, SLOT_CALL, INFO_THIS };
static int own_site(uint64_t va)
{
  for (unsigned i = 0; i < sizeof OWN / sizeof OWN[0]; i++) if (OWN[i] == va) return 1;
  return 0;
}

static int sig_state(uint64_t va, const char* hex)
{
  if (hexeq(va, hex)) return 1;
  if (own_site(va)) return 0;
  const unsigned char* p = (const unsigned char*)(uintptr_t)VA(va);
  int n = (int)strlen(hex) / 2, k = 5;
  if (p[0] != 0xe9) return 0;
  while (k < n && (p[k] == 0x90 || p[k] == 0xcc)) k++;
  return k < n && hexeq(va + k, hex + 2 * k) ? 2 : 0;
}

static const struct { uint64_t va; const char* hex; const char* what; } LS_SIGS[] = {
  { LS_INIT,      "@HEX_11777072_12@", "the «Liga» list's init" },
  { LS_DECIDE,    "@HEX_13022160_12@", "its decide" },
  { LS_CANCEL,    "@HEX_13264400_10@", "the menus' Back" },
  { LS_ITEMS,     "@HEX_5750469_12@", "its items" },
  { LS_INFO,      "@HEX_2464560_14@", "its right side" },
  { LS_CUR,       "@HEX_14927680_12@", "its cursor" },
  { LS_NAME,      "@HEX_2283920_12@", "a competition's name" },
  { LS_NAME_CALL, "@HEX_13024478_10@", "the row painter's call of it" },
  { LS_INFO_CALL, "@HEX_11776432_10@", "the right side's call of League Info" },
  { LS_CID_REG,   "@HEX_3618544_14@", "a competition's regulation" },
  { LS_REG_SLOT,  "@HEX_21801184_12@", "a regulation's slot" },
  { 0x1414b6a60,  "@HEX_21717088_7@", "the season's block" },
  { LS_TAB_CNT,   "448b8b", "the regulations' count" },
  { LS_TAB_MAX,   "4181f8", "the regulations' capacity" },
  { LS_TAB_BASE,  "4881c1", "the regulations' table" },
  { LS_SELECT,    "@HEX_11456233_4@", "the creation's selector reading the regulation" },
  { CI_COUNT,     "@HEX_14947808_12@", "list item count" },
  { LIST_SET,     "@HEX_5070848_12@", "list cursor" },
  { CUR_LIST,     "@HEX_14927664_12@", "current list" },
  { STR_ASSIGN,   "@HEX_2283920_12@", "string assign" },
  { INFO_FN,      "@HEX_2654960_12@", "League Info's competitions" },
};

static int ls_install(uint64_t exe_base)
{
  char p[MAX_PATH + 40];
  HMODULE me = 0;
  if (GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                         (LPCSTR)(void*)ls_install, &me) && GetModuleFileNameA(me, p, MAX_PATH)) {
    char* b = p + strlen(p);
    while (b > p && b[-1] != '\\' && b[-1] != '/') b--;
    strcpy(b, "fl26confgroups-rae.off");
    if (GetFileAttributesA(p) != INVALID_FILE_ATTRIBUTES) {
      logf("confgroups: Rumo ao Estrelato list: off (fl26confgroups-rae.off) -- the game's list");
      return 1;
    }
  }
  const struct { uint64_t slot, want; } VT[] = {
    { LS_VT + 0xd8, LS_INIT }, { LS_VT + 0x188, LS_DECIDE }, { LS_VT + 0x190, LS_CANCEL } };
  for (unsigned i = 0; i < sizeof VT / sizeof VT[0]; i++)
    if (*(uint64_t*)(uintptr_t)VA(VT[i].slot) != VA(VT[i].want)) {
      logf("confgroups: Rumo ao Estrelato list: off vtable 0x%llx is 0x%llx, not 0x%llx (another mod?) -- the game's list",
           (unsigned long long)VT[i].slot, (unsigned long long)(*(uint64_t*)(uintptr_t)VA(VT[i].slot) - B + 0x140000000ULL),
           (unsigned long long)VT[i].want);
      return 2;
    }
  for (unsigned i = 0; i < sizeof LS_SIGS / sizeof LS_SIGS[0]; i++) {
    uint64_t va = LS_SIGS[i].va;
    int mid = va == LS_NAME_CALL || va == LS_INFO_CALL || va == LS_TAB_CNT || va == LS_TAB_MAX || va == LS_TAB_BASE ||
              va == LS_SELECT;
    int st = mid ? hexeq(LS_SIGS[i].va, LS_SIGS[i].hex)
                                                                          : sig_state(LS_SIGS[i].va, LS_SIGS[i].hex);
    if (!st) {
      logf("confgroups: Rumo ao Estrelato list: off bytes at 0x%llx [%s] are not FL 2027 1.00's -- the game's list",
           (unsigned long long)LS_SIGS[i].va, LS_SIGS[i].what);
      return 2;
    }
  }

  if (!hexeq(LS_RANK, "@HEX_1846144_5@") && !hexeq(LS_RANK, "48ba")) {
    logf("confgroups: Rumo ao Estrelato list: off bytes at 0x%llx [Select Team's order] are neither the game's nor "
         "fl26comptab's -- the game's list", (unsigned long long)LS_RANK);
    return 2;
  }
  unsigned char* t = near_alloc(exe_base);
  if (!t) { logf("confgroups: Rumo ao Estrelato list: off no page within 2 GB of the exe"); return 3; }
  memset(t, 0xcc, 0x1000);
  int n = 0;
  unsigned char* name = t + n;
  t[n++] = 0x4d; t[n++] = 0x89; t[n++] = 0xf0; t[n++] = 0x4d; t[n++] = 0x89; t[n++] = 0xf9;
  n = jmp_rax(t, n, (uint64_t)(uintptr_t)cg_ls_name);
  n = (n + 15) & ~15;
  unsigned char* info = t + n;
  t[n++] = 0x4d; t[n++] = 0x89; t[n++] = 0xe8;
  n = jmp_rax(t, n, (uint64_t)(uintptr_t)cg_ls_info);
  FlushInstructionCache(GetCurrentProcess(), t, 0x1000);
  g_ls_on = 1;
  const struct { uint64_t slot; void* fn; } NEWVT[] = {
    { LS_VT + 0xd8, (void*)ls_init }, { LS_VT + 0x188, (void*)ls_decide }, { LS_VT + 0x190, (void*)ls_cancel } };
  for (unsigned i = 0; i < sizeof NEWVT / sizeof NEWVT[0]; i++)
    if (!put_qword(VA(NEWVT[i].slot), (uint64_t)(uintptr_t)NEWVT[i].fn)) {
      logf("confgroups: Rumo ao Estrelato list: VirtualProtect failed at the vtable 0x%llx", (unsigned long long)NEWVT[i].slot);
      return 4;
    }
  const struct { uint64_t va; unsigned char* to; } CALLS[2] = { { LS_NAME_CALL, name }, { LS_INFO_CALL, info } };
  for (int i = 0; i < 2; i++) {
    unsigned char c[5] = { 0xe8 };
    *(int32_t*)(c + 1) = (int32_t)((int64_t)(uintptr_t)CALLS[i].to - (int64_t)(VA(CALLS[i].va) + 5));
    if (!put_bytes((unsigned char*)(uintptr_t)VA(CALLS[i].va), c, 5)) {
      logf("confgroups: Rumo ao Estrelato list: VirtualProtect failed at 0x%llx", (unsigned long long)CALLS[i].va);
      return 4;
    }
  }
  logf("confgroups: Rumo ao Estrelato list: ok -- by confederation, then country, as Select Team");
  return 0;
}

#define NUM_SIG      0x141508af6
#define NUM_BYTE     0x141508b07
#define NUM_SIG_HEX  "@HEX_22053110_25@"
#define NUM_DONE_HEX "@DONE_22053110_25@"
#define NUM_NEW      0x21

static int num_floor(int fl27)
{
  static const unsigned char b = NUM_NEW;
  if (!fl27) { logf("confgroups: team numbers: off not FL 2027"); return 1; }
  if (hexeq(NUM_SIG, NUM_DONE_HEX)) { logf("confgroups: team numbers: ok (already written)"); return 0; }
  if (!hexeq(NUM_SIG, NUM_SIG_HEX)) {
    logf("confgroups: team numbers: off bytes at 0x%llx are not FL 2027 1.00's -- nothing written, "
         "the game keeps its floor of 39", (unsigned long long)NUM_SIG);
    return 2;
  }
  if (!put_bytes((unsigned char*)(uintptr_t)VA(NUM_BYTE), &b, 1)) {
    logf("confgroups: team numbers: off VirtualProtect failed at 0x%llx -- the game keeps its floor of 39",
         (unsigned long long)NUM_BYTE);
    return 4;
  }
  logf("confgroups: team numbers: ok -- attack / midfield / defence of a weak club show below 39 (1 byte)");
  return 0;
}

__declspec(dllexport) int fl26_confgroups_numbers(uint64_t exe_base)
{
  B = exe_base;
  return num_floor(exe_is_fl27());
}

static int g_installed;

static void names_find(void)
{
  g_lang = 0;
  if (hexeq(NAME_GET, NAME_GET_HEX) && hexeq(LANG_CODES, LANG_CODES_HEX)) {
    int32_t disp = *(const int32_t*)(uintptr_t)VA(NAME_GET + 2);
    g_lang = (const int32_t*)(uintptr_t)(VA(NAME_GET) + 6 + (int64_t)disp);
  }
  g_free_ok = hexeq(STR_FREE, STR_FREE_HEX);
  char codes[NV * 4 + 1] = "";
  for (int v = 0; v < g_nv; v++) { strcat(codes, v ? " " : ""); strcat(codes, g_vcode[v]); }
  if (g_lang)
    logf("confgroups: names: the game's language at 0x%llx; names of their own in %s", (unsigned long long)
         ((uint64_t)(uintptr_t)g_lang - B + 0x140000000ULL), g_nv ? codes : "none (the confnames line)");
  else
    logf("confgroups: names: off bytes at 0x%llx / 0x%llx are not FL 2027 1.00's -- the confnames line in every "
         "language", (unsigned long long)NAME_GET, (unsigned long long)LANG_CODES);
  if (!g_free_ok)
    logf("confgroups: Competition Info: off bytes at 0x%llx are not FL 2027 1.00's -- the countries in the game's order",
         (unsigned long long)STR_FREE);
}

__declspec(dllexport) int fl26_confgroups_install(uint64_t exe_base)
{
  B = exe_base;
  tables_init();
  if (g_installed) { logf("confgroups: ok (already installed)"); return 0; }
  if (!exe_is_fl27()) { logf("confgroups: off not FL 2027"); return 1; }
  int ns = 0, nr = 0, gs = 0, gr = 0;
  for (int i = 0; i < 1024; i++) if (g_slot[i] >= 0) { ns++; gs |= 1 << g_slot[i]; }
  for (int i = 0; i < 256; i++) if (g_reg[i] >= 0) { nr++; gr |= 1 << g_reg[i]; }
  if (!ns && !nr) { logf("confgroups: off no slot or region in the confgroups line"); return 1; }

  const struct { uint64_t slot, want; const char* what; } VT[] = {
    { TSC_VT + 0x18,  TSC_DTOR,   "Select Team vtable +0x18" },
    { TSC_VT + 0xd8,  TSC_INIT,   "Select Team vtable +0xd8" },
    { TSC_VT + 0x188, TSC_DECIDE, "Select Team vtable +0x188" },
    { TSC_VT + 0x190, TSC_CANCEL, "Select Team vtable +0x190" },
    { CI_VT + 0x18,   CI_DTOR,    "Competition Info vtable +0x18" },
    { CI_VT + 0xd8,   CI_INIT,    "Competition Info vtable +0xd8" },
    { CI_VT + 0x188,  CI_DECIDE,  "Competition Info vtable +0x188" },
    { CI_VT + 0x190,  CI_CANCEL,  "Competition Info vtable +0x190" },
  };
  for (unsigned i = 0; i < sizeof VT / sizeof VT[0]; i++)
    if (*(uint64_t*)(uintptr_t)VA(VT[i].slot) != VA(VT[i].want)) {
      logf("confgroups: off %s is 0x%llx, not 0x%llx (another mod?) -- nothing written", VT[i].what,
           (unsigned long long)(*(uint64_t*)(uintptr_t)VA(VT[i].slot) - B + 0x140000000ULL),
           (unsigned long long)VT[i].want);
      return 2;
    }
  for (unsigned i = 0; i < sizeof SIGS / sizeof SIGS[0]; i++) {
    int st = sig_state(SIGS[i].va, SIGS[i].hex);
    if (!st) {
      logf("confgroups: off bytes at 0x%llx [%s] are not FL 2027 1.00's -- nothing written",
           (unsigned long long)SIGS[i].va, SIGS[i].what);
      return 2;
    }
    if (st == 2)
      logf("confgroups: 0x%llx [%s] starts with another module's jump; called through it",
           (unsigned long long)SIGS[i].va, SIGS[i].what);
  }

  names_find();
  unsigned char* t = near_alloc(exe_base);
  if (!t) { logf("confgroups: off no page within 2 GB of the exe"); return 3; }
  memset(t, 0xcc, 0x1000);
  int n = 0;

  const struct { uint64_t va; int len; fn2_t* tr; void* to; } HK[3] = {
    { TSC_INSERT, INSERT_LEN, &t_insert, (void*)ts_insert },
    { TSC_PICK,   PICK_LEN,   &t_pick,   (void*)ts_pick },
    { TSC_JUMP,   JUMP_LEN,   &t_jump,   (void*)ts_jump },
  };
  unsigned char* entry[3];
  for (int i = 0; i < 3; i++) {
    n = (n + 15) & ~15;
    *HK[i].tr = (fn2_t)(void*)(t + n);
    memcpy(t + n, (void*)(uintptr_t)VA(HK[i].va), HK[i].len); n += HK[i].len;
    n = jmp_abs(t, n, VA(HK[i].va) + HK[i].len);
    n = (n + 15) & ~15;
    entry[i] = t + n;
    n = jmp_rax(t, n, (uint64_t)(uintptr_t)HK[i].to);
  }
  n = (n + 15) & ~15;
  unsigned char* lab = t + n;
  n = jmp_rax(t, n, (uint64_t)(uintptr_t)cg_label);
  n = (n + 15) & ~15;
  unsigned char* comps = t + n;
  n = jmp_rax(t, n, (uint64_t)(uintptr_t)cg_comps);
  n = (n + 15) & ~15;
  unsigned char* emb = t + n;
  n = jmp_rax(t, n, (uint64_t)(uintptr_t)cg_emblem);
  n = (n + 15) & ~15;
  unsigned char* info = t + n;
  t[n++] = 0x4c; t[n++] = 0x8b; t[n++] = 0x87; *(uint32_t*)(t + n) = 0x98; n += 4;
  n = jmp_rax(t, n, (uint64_t)(uintptr_t)cg_info);
  n = (n + 15) & ~15;
  unsigned char* slot = t + n;
  t[n++] = 0x49; t[n++] = 0x89; t[n++] = 0xd8;
  n = jmp_rax(t, n, (uint64_t)(uintptr_t)cg_slot);
  FlushInstructionCache(GetCurrentProcess(), t, 0x1000);

  const struct { uint64_t slot; void* fn; } NEWVT[] = {
    { TSC_VT + 0x18, (void*)ts_dtor }, { TSC_VT + 0xd8, (void*)ts_init },
    { TSC_VT + 0x188, (void*)ts_decide }, { TSC_VT + 0x190, (void*)ts_cancel },
    { CI_VT + 0x18, (void*)ci_dtor }, { CI_VT + 0xd8, (void*)ci_init }, { CI_VT + 0x188, (void*)ci_decide },
    { CI_VT + 0x190, (void*)ci_cancel },
  };
  for (unsigned i = 0; i < sizeof NEWVT / sizeof NEWVT[0]; i++)
    if (!put_qword(VA(NEWVT[i].slot), (uint64_t)(uintptr_t)NEWVT[i].fn)) {
      logf("confgroups: VirtualProtect failed at the vtable 0x%llx", (unsigned long long)NEWVT[i].slot);
      return 4;
    }
  for (int i = 0; i < 3; i++) {
    unsigned char j[16];
    memset(j, 0xcc, sizeof j);
    j[0] = 0xe9;
    *(int32_t*)(j + 1) = (int32_t)((int64_t)(uintptr_t)entry[i] - (int64_t)(VA(HK[i].va) + 5));
    if (!put_bytes((unsigned char*)(uintptr_t)VA(HK[i].va), j, HK[i].len)) {
      logf("confgroups: VirtualProtect failed at 0x%llx", (unsigned long long)HK[i].va);
      return 4;
    }
  }
  const struct { uint64_t va; unsigned char* to; } CALLS[5] = {
    { LABEL_CALL, lab }, { COMPS_CALL, comps }, { EMBLEM_CALL, emb }, { INFO_CALL, info }, { SLOT_CALL, slot } };
  for (int i = 0; i < 5; i++) {
    unsigned char c[5] = { 0xe8 };
    *(int32_t*)(c + 1) = (int32_t)((int64_t)(uintptr_t)CALLS[i].to - (int64_t)(VA(CALLS[i].va) + 5));
    if (!put_bytes((unsigned char*)(uintptr_t)VA(CALLS[i].va), c, 5)) {
      logf("confgroups: VirtualProtect failed at 0x%llx", (unsigned long long)CALLS[i].va);
      return 4;
    }
  }
  g_installed = 1;
  ls_install(exe_base);
  {
    char gl[64] = "";
    for (int g = 0; g < NG; g++)
      if ((gs | gr) & (1 << g)) { strcat(gl, gl[0] ? " " : ""); strcat(gl, GNAME[g]); }
    int nc = 0;
    for (int i = 0; i < 1024; i++) if (g_sctry[i] >= 0) nc++;
    logf("confgroups: ok -- Select Team and Competition Info by confederation, then country (%d slots, %d of them "
         "by country, %d regions: %s)", ns, nc, nr, gl);
  }
  trace("installed: %d slots, %d regions", ns, nr);
  return 0;
}

__declspec(dllexport) void fl26_confgroups_slot(int slot, int g)
{
  tables_init();
  if (slot >= 0 && slot < 1024 && g >= -1 && g < NG) g_slot[slot] = (int8_t)g;
}
__declspec(dllexport) void fl26_confgroups_region(int region, int g)
{
  tables_init();
  if (region >= 0 && region < 256 && g >= -1 && g < NG) g_reg[region] = (int8_t)g;
}

__declspec(dllexport) void fl26_confgroups_country(int slot, int c)
{
  tables_init();
  if (slot >= 0 && slot < 1024 && c >= -1 && c < NCTRY) g_sctry[slot] = (int16_t)c;
}

__declspec(dllexport) void fl26_confgroups_cname(int c, const char* name)
{
  if (c < 0 || c >= NCTRY || !name) return;
  snprintf(g_cname[c], sizeof g_cname[c], "%s", name);
}

__declspec(dllexport) void fl26_confgroups_cname_lang(const char* code, int c, const char* name)
{
  if (!code || !code[0] || strlen(code) > 3 || c < 0 || c >= NCTRY || !name) return;
  int v = 0;
  while (v < g_nv && strcmp(g_vcode[v], code)) v++;
  if (v == NV) return;
  if (v == g_nv) { memcpy(g_vcode[v], code, strlen(code) + 1); g_nv++; }
  snprintf(g_vname[v][c], sizeof g_vname[v][c], "%s", name);
  g_lang_seen = -1000;
}

__declspec(dllexport) void fl26_confgroups_cup(int g, int cid)
{
  if (g >= 0 && g < NG && cid > 0 && cid < 0x10000 && g_ncups[g] < 16) g_cups[g][g_ncups[g]++] = (uint16_t)cid;
}

__declspec(dllexport) void fl26_confgroups_head(int g, int slot)
{
  if (g >= 0 && g < NG && slot >= 0 && slot < 1024) g_head[g] = slot;
}

__declspec(dllexport) void fl26_confgroups_raeview(int slot, const uint32_t* ids, int n, const char* name)
{
  if (g_nview >= NVIEW || slot < 0 || slot >= 1024 || !ids || n <= 0 || n > 4096) return;
  uint32_t* t = (uint32_t*)HeapAlloc(GetProcessHeap(), 0, (uint64_t)n * 4);
  if (!t) return;
  memcpy(t, ids, (uint64_t)n * 4);
  g_view[g_nview].slot = (uint16_t)slot; g_view[g_nview].n = (uint16_t)n; g_view[g_nview].t = t;
  snprintf(g_view[g_nview].name, sizeof g_view[g_nview].name, "%s", name ? name : "");
  g_nview++;
}
__declspec(dllexport) void fl26_confgroups_emblem(int g, int cid)
{
  if (g >= 0 && g < NG && cid > 0 && cid < 0x10000) g_emb[g] = cid;
}

__declspec(dllexport) void fl26_confgroups_trace(int on)
{
  g_trace_on = on;
  HMODULE me = 0;
  if (!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                          (LPCWSTR)(void*)fl26_confgroups_trace, &me)) return;
  DWORD k = GetModuleFileNameW(me, g_trace_path, MAX_PATH);
  while (k > 0 && g_trace_path[k - 1] != L'\\' && g_trace_path[k - 1] != L'/') k--;
  g_trace_path[k] = 0;
  wcscat(g_trace_path, L"fl26confgroups-trace.txt");
}

__declspec(dllexport) int fl26_confgroups_log(char* out, int cap)
{
  int n = g_log_len; if (n > cap - 1) n = cap - 1; if (n < 0) n = 0;
  memcpy(out, g_log, n); out[n] = 0;
  g_log_len = 0;
  return n;
}
