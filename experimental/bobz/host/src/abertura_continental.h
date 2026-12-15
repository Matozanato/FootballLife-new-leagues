#define FE_MAX 8
#define FE_N   48
#define FE_LIBGROUP 9
typedef struct { uint16_t year, reg, n, named; uint32_t team[FE_N]; uint32_t club[FE_N]; uint8_t said[FE_N]; } fe_t;
static fe_t g_fe[FE_MAX]; static int g_nfe = 0;

__declspec(dllexport) int fl26_swiss_first_entry(const uint32_t* v, int n)
{
  if (!v || n < 3 || n - 2 > FE_N || v[0] < 2000 || v[0] > 2999 || !v[1] || v[1] > 0xffff) return -1;
  int named = 0;
  for (int i = 2; i < n; i++) {
    if (v[i] >= 0x40000) return -1;
    for (int j = 2; j < i; j++) if (v[i] && v[i] == v[j]) return -1;
    named += v[i] != 0;
  }
  if (!named) return -1;
  int k = 0;
  while (k < g_nfe && !(g_fe[k].reg == v[1] && g_fe[k].year == v[0])) k++;
  if (k == FE_MAX) return -1;
  if (k == g_nfe) g_nfe++;
  memset(&g_fe[k], 0, sizeof g_fe[k]);
  g_fe[k].year = (uint16_t)v[0]; g_fe[k].reg = (uint16_t)v[1]; g_fe[k].n = (uint16_t)(n - 2); g_fe[k].named = (uint16_t)named;
  for (int i = 2; i < n; i++) g_fe[k].team[i - 2] = v[i];
  logf("fl26swiss: opening list -- %u reg %u: %d of %d entries named", (unsigned)v[0], (unsigned)v[1], named, n - 2);
  return named;
}

static fe_t* fe_on(uint16_t reg)
{
  if (!g_nfe) return 0;
  int y = orc_cal_year();
  for (int k = 0; k < g_nfe; k++)
    if (g_fe[k].reg == reg && g_fe[k].year == y) return &g_fe[k];
  return 0;
}

static uint32_t fe_value(fe_t* f, unsigned i)
{
  uint32_t t = f->team[i], c = f->club[i], na = 0;
  if (!t) return 0;
  unsigned char* a = team_array(&na);
  int ok = c && (!a || ((c & 0x3fff) < na && team_at(a, c & 0x3fff) == c));
  if (!ok) {
    c = full_club(t);
    uint32_t v = canon_club(c ? c : t << 14);
    ok = (v >> 14) == t && (a ? (v & 0x3fff) < na && team_at(a, v & 0x3fff) == v : c != 0);
    c = ok ? v : 0;
    f->club[i] = c;
  }
  if (!c && !f->said[i]++)
    logf("fl26swiss: opening list -- reg %u entry %u: team %u is in no league of this career; left to its source",
         (unsigned)f->reg, i + 1, (unsigned)t);
  return c;
}
static uint32_t fe_club(uint16_t reg, unsigned i)
{
  fe_t* f = fe_on(reg);
  return f && i < f->n ? fe_value(f, i) : 0;
}

static unsigned fe_lib_places(uint32_t* out, unsigned cap)
{
  fe_t* f = fe_on(FE_LIBGROUP);
  unsigned m = 0;
  for (unsigned i = 0; f && i < f->n && m < cap; i++) {
    uint32_t c = fe_value(f, i);
    if (c && !has_club(out, m, c)) out[m++] = c;
  }
  return m;
}

static uint32_t fe_f3_winner(unsigned k)
{
  uint16_t id = (uint16_t)(8 + 1024 * (k + 1));
  unsigned char* t = get_rec(id);
  uint32_t w = 0;
  if (!t || rec_count(t) != 2) return 0;
  ((winner_fn)(uintptr_t)(g_base + WINNER_RVA))(&w, id);
  if (!(w >> 14)) return 0;
  return same_club(w, rec_clubs(t)[0]) ? rec_clubs(t)[0] : same_club(w, rec_clubs(t)[1]) ? rec_clubs(t)[1] : 0;
}
static int fe_lib9_ex(u32vec* list, const uint32_t* nat, size_t nn)
{
  fe_t* f = fe_on(FE_LIBGROUP);
  if (!f || !list || !list->b || list->e <= list->b || list->e - list->b > 64) return 0;
  uint32_t* l = list->b;
  size_t n = (size_t)(list->e - l);
  uint32_t want[FE_N]; unsigned nw = fe_lib_places(want, FE_N);
  if (!nw) return 0;
  unsigned char* r8 = n > nw ? get_rec(8) : 0;
  const uint32_t* q = r8 ? rec_clubs(r8) : 0; unsigned nq = r8 ? rec_count(r8) & ~1u : 0;
  unsigned char keep[64] = {0};
  for (size_t i = 0; i < n; i++) {
    uint32_t c = l[i];
    if (!(c >> 14)) continue;
    int dup = 0;
    for (size_t p = 0; p < i; p++) dup |= keep[p] && same_club(l[p], c);
    if (dup) continue;
    if (has_club(want, nw, c)) { keep[i] = 1; continue; }
    unsigned j = 0;
    while (j < nq && !same_club(q[j], c)) j++;
    if (j == nq) continue;
    uint32_t fw = fe_f3_winner(j / 2), o = q[j ^ 1];
    if (fw) { keep[i] = same_club(c, fw); continue; }
    int other = 0, later = 0;
    for (size_t p = 0; p < n; p++)
      if (same_club(l[p], o)) { if (p < i) other |= keep[p]; else later = 1; }
    if (other) continue;
    if (later && nat && has_club(nat, nn, o) && !has_club(nat, nn, c)) continue;
    keep[i] = 1;
  }
  int changed = 0; unsigned w = 0, t = 0;
  for (size_t i = 0; i < n; i++) {
    if (keep[i]) continue;
    uint32_t c = l[i], v = 0;
    while (w < nw && has_club(l, n, want[w])) w++;
    if (w < nw) v = want[w++];
    while (!v && t < nq / 2) {
      uint32_t a = q[2 * t], b = q[2 * t + 1], fw = fe_f3_winner(t);
      int held = 0;
      for (size_t p = 0; p < n; p++) held |= keep[p] && (same_club(l[p], a) || same_club(l[p], b));
      t++;
      if (held) continue;
      v = fw ? fw : !nat ? 0 : has_club(nat, nn, a) ? a : has_club(nat, nn, b) ? b : 0;
    }
    if (!v) continue;
    logf("fl26swiss: Libertadores group stage -- %u opening list: place %u %08x -> %08x",
         (unsigned)f->year, (unsigned)i + 1, c, v);
    l[i] = v; keep[i] = 1;
    changed++;
  }
  unsigned miss = 0, left = 0;
  for (unsigned j = 0; j < nw; j++) miss += !has_club(l, n, want[j]);
  for (size_t i = 0; i < n; i++) left += !keep[i];
  if (miss || left)
    logf("fl26swiss: Libertadores group stage -- %u opening list: %u named club(s) found no place, %u place(s) left as "
         "they were (list of %u)", (unsigned)f->year, miss, left, (unsigned)n);
  return changed;
}
static int fe_lib9(u32vec* list) { return fe_lib9_ex(list, 0, 0); }

#define FE_SULA     621
#define FE_SULA_PRE 614
static uint32_t g_fe9_old[FE_N], g_fe9_new[FE_N]; static unsigned g_fe9_n;
static uint32_t g_fe9_used[32]; static unsigned g_fe9_nused;

static int fe_place(fe_t* f, uint32_t* l, unsigned n, unsigned j)
{
  uint32_t v = fe_value(f, j);
  if (!v || same_club(l[j], v)) return 0;
  for (unsigned p = 0; p < n; p++)
    if (p != j && same_club(l[p], v) && (p >= f->n || !f->team[p])) {
      logf("fl26brasil: opening list -- %u reg %u entry %u: %08x already at dynamic place %u; left", (unsigned)f->year,
           (unsigned)f->reg, j + 1, v, p + 1);
      return 0;
    }
  l[j] = v;
  return 1;
}

static setclr_fn g_sw_setcl;
static char fe_sw_setcl(uint64_t reg, u32vec* field, uint64_t flags)
{
  uint16_t rid = (uint16_t)reg;
  fe_t* f = rid != FE_LIBGROUP ? fe_on(rid) : 0;
  if (f && field && field->b && field->e - field->b == f->n) {
    int named = 0, changed = 0;
    for (unsigned j = 0; j < f->n; j++) {
      changed += fe_place(f, field->b, f->n, j);
      named += f->team[j] && same_club(field->b[j], fe_value(f, j));
    }
    logf("fl26brasil: opening list -- %u pre-round %u: %d entries named at the swiss's write (%d changed)",
         (unsigned)f->year, (unsigned)rid, named, changed);
  }
  return g_sw_setcl(reg, field, flags);
}

static int fe_sw_install(unsigned char* s)
{
  static const unsigned char at_write[10] = {0, 0, 0, 0, 0, 0, 0, 0, 0, 0};
  static const unsigned char at_hook[7] = {0, 0, 0, 0, 0, 0, 0};
  setclr_fn* slot = s ? (setclr_fn*)(s + 0x7b7b8) : 0;
  if (!s || memcmp(s + 0x17f39, at_write, sizeof at_write) || memcmp(s + 0x357be, at_hook, sizeof at_hook) || !*slot) {
    logf("fl26brasil: opening list -- swiss build not recognised; pre-rounds NOT named");
    return 0;
  }
  if (*slot != fe_sw_setcl) { g_sw_setcl = *slot; *slot = fe_sw_setcl; }
  logf("fl26brasil: opening list -- swiss 0.4.1b set_clubs pointer interposed (pre-rounds named at its write)");
  return 1;
}

static int fe_cup_list(fe_t* f, uint32_t* l, unsigned n)
{
  if (n != f->n) return 0;
  int changed = 0;
  for (unsigned j = 0; j < n; j++) changed += fe_place(f, l, n, j);
  uint32_t w[16]; unsigned nw = 0;
  for (unsigned k = 0; k < 16; k++) {
    uint16_t id = (uint16_t)(FE_SULA_PRE + 1024 * (k + 1));
    unsigned char* t = get_rec(id);
    uint32_t x = 0;
    if (!t || rec_count(t) != 2) continue;
    ((winner_fn)(uintptr_t)(g_base + WINNER_RVA))(&x, id);
    if ((x >> 14) && (same_club(x, rec_clubs(t)[0]) || same_club(x, rec_clubs(t)[1])))
      w[nw++] = same_club(x, rec_clubs(t)[0]) ? rec_clubs(t)[0] : rec_clubs(t)[1];
  }
  unsigned k = 0;
  for (unsigned j = 0; j < n; j++) {
    if (f->team[j] || has_club(w, nw, l[j])) continue;
    int f3 = 0;
    for (unsigned q = 1; q <= 4 && !f3; q++) {
      unsigned char* t = get_rec((uint16_t)(8 + 1024 * q));
      f3 = t && rec_count(t) == 2 && has_club(rec_clubs(t), 2, l[j]);
    }
    if (f3) continue;
    while (k < nw && has_club(l, n, w[k])) k++;
    if (k == nw) break;
    logf("fl26brasil: opening list -- %u cup %u entry %u: %08x -> 614 winner %08x", (unsigned)f->year,
         (unsigned)f->reg, j + 1, l[j], w[k]);
    l[j] = w[k++];
    changed++;
  }
  if (changed)
    logf("fl26brasil: opening list -- %u cup %u: %d entr%s named over the swiss's picks", (unsigned)f->year,
         (unsigned)f->reg, changed, changed == 1 ? "y" : "ies");
  return changed;
}

static int fe_lib9_stored(const uint32_t* nat, size_t nn)
{
  if (!fe_on(FE_LIBGROUP)) return 0;
  unsigned char* r = get_rec(FE_LIBGROUP);
  unsigned n = r ? rec_count(r) : 0;
  if (!n || n > 32) return 0;
  uint32_t* s = rec_clubs(r), was[32];
  memcpy(was, s, n * sizeof *s);
  u32vec v = { s, s + n, s + n };
  int changed = fe_lib9_ex(&v, nat, nn);
  g_fe9_n = 0; g_fe9_nused = 0;
  for (unsigned i = 0; i < n; i++)
    if (!same_club(was[i], s[i])) { g_fe9_old[g_fe9_n] = was[i]; g_fe9_new[g_fe9_n++] = s[i]; }
  return changed;
}

static int fe_lib9_group(uint32_t* l, unsigned n)
{
  if (!fe_on(FE_LIBGROUP)) return 0;
  unsigned char* r = get_rec(FE_LIBGROUP);
  unsigned np = r ? rec_count(r) : 0;
  if (np != 32 || n > 8) return 0;
  const uint32_t* p = rec_clubs(r);
  int changed = 0;
  for (unsigned i = 0; i < n; i++) {
    uint32_t c = l[i], want = 0;
    if (has_club(p, np, c) && !has_club(l, i, c) && !has_club(g_fe9_used, g_fe9_nused, c)) want = c;
    for (unsigned k = 0; !want && k < g_fe9_n; k++)
      if (same_club(g_fe9_old[k], c) && !has_club(l, n, g_fe9_new[k]) && !has_club(g_fe9_used, g_fe9_nused, g_fe9_new[k]))
        want = g_fe9_new[k];
    for (unsigned k = 0; !want && k < g_fe9_n; k++)
      if (!has_club(l, n, g_fe9_new[k]) && !has_club(g_fe9_used, g_fe9_nused, g_fe9_new[k])) want = g_fe9_new[k];
    for (unsigned k = 0; !want && k < np; k++)
      if (!has_club(l, n, p[k]) && !has_club(g_fe9_used, g_fe9_nused, p[k])) want = p[k];
    if (!want) continue;
    if (want != c) {
      logf("fl26brasil: opening list -- Libertadores group: %08x -> %08x (the record's place)", c, want);
      l[i] = want;
      changed++;
    }
    if (g_fe9_nused < 32) g_fe9_used[g_fe9_nused++] = want;
  }
  return changed;
}
