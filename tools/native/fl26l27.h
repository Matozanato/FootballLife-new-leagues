/* fl26l27.h -- the Liga Profesional 2027 format (lab 02/12/2026): thirty clubs, one round robin split into the
 * Apertura (matchdays 0..14) and the Clausura (15..29), and a second meeting of each clasico pair. Pure logic, no
 * game: fl26swiss.c writes the grid from it, test_l27.c checks it season after season.
 *
 * The year: 29 rounds of a round robin of thirty + the clasicos' rematch = 30 matchdays of fifteen matches, 450 in
 * all. One round of the round robin is the fifteen clasico pairs themselves (the "fecha de clasicos"): it is drawn
 * onto Apertura date k, and the rematch is Clausura date k, home and away the other way round. The other 28 rounds
 * fill the other dates, the Apertura's first. Every club plays every other once, its clasico rival twice.
 *
 * The rounds are the circle method on 29 places and a fixed one (place 29): round r is 29 v r and (r+i) v (r-i),
 * i = 1..14; round 0 is (29, 0), (1, 28), (2, 27) ... (14, 15) -- the places of the clasico pairs, so the pairs ARE
 * round 0 whatever clubs hold them. Home: 29 when r is even, else r; (r+i) when i is odd, else (r-i) -- every club
 * home and away in turn, one break each (de Werra's canonical pattern). Round 0's own sides are chosen pair by pair
 * so that nobody plays three at home or three away in a row, which gives every club 15 home matches of 30 and 7 or 8
 * of each half (test_l27.c: 3000 draws).
 *
 * The draw (l27_draw, a new one every season): which pair holds which places of round 0 and which of its two clubs
 * which place, and the Apertura date of the clasicos (k, dates 4..13). Same clubs and same draw, same fixture.
 *
 * A new season (l27_resolve): the clubs that stayed keep their pairs; a promoted club takes the place of a relegated
 * one, so it inherits that club's clasico rival (two relegated clubs of one pair: the two promoted clubs play each
 * other). Clubs are compared by team id (value >> 14 for club values). */
#ifndef FL26L27_H
#define FL26L27_H
#include <stdint.h>
#include <string.h>

#define L27_CLUBS 30
#define L27_PAIRS 15
#define L27_HALF  15                  /* matchdays a half */
#define L27_MDS   (2 * L27_HALF)
#define L27_CIRC  (L27_CLUBS - 1)     /* the circle's places; place 29 is the fixed one */
#define L27_K0    3                   /* the clasicos' Apertura date is drawn from k0..k1 (0-based: dates 4..13) */
#define L27_K1    12

typedef struct { uint32_t a[L27_PAIRS], b[L27_PAIRS]; } l27_pairs_t;           /* the clasico pairs (team ids) */
typedef struct { int departed, promoted, orphans; } l27_info_t;
typedef struct { uint8_t k; uint8_t order[L27_PAIRS]; uint8_t flip[L27_PAIRS]; uint32_t seed; } l27_draw_t;
typedef struct {                                                               /* the season, matchday by matchday */
  uint32_t home[L27_MDS][L27_PAIRS], away[L27_MDS][L27_PAIRS];
  int k;                                                                       /* the Apertura date of the clasicos */
  int maxrun;                                                                  /* the longest home or away run */
} l27_season_t;

static int l27_has(const uint32_t* v, int n, uint32_t t) { for (int i = 0; i < n; i++) if (v[i] == t) return 1; return 0; }

/* thirty different clubs, none 0 */
static int l27_valid(const l27_pairs_t* P)
{
  uint32_t all[L27_CLUBS];
  for (int p = 0; p < L27_PAIRS; p++) { all[2 * p] = P->a[p]; all[2 * p + 1] = P->b[p]; }
  for (int i = 0; i < L27_CLUBS; i++) {
    if (!all[i]) return 0;
    for (int j = 0; j < i; j++) if (all[i] == all[j]) return 0;
  }
  return 1;
}

/* n clubs (team ids), none 0, none twice: 1 when they are a league of thirty */
static int l27_list_ok(const uint32_t* now, int n)
{
  if (!now || n != L27_CLUBS) return 0;
  for (int i = 0; i < n; i++) { if (!now[i]) return 0; for (int j = 0; j < i; j++) if (now[i] == now[j]) return 0; }
  return 1;
}

/* this season's pairs from last season's (prev) and the league's clubs now; 0 when they do not fit (not thirty, a club
   twice) -- the caller leaves the league to the game then and says so */
static int l27_resolve(const l27_pairs_t* prev, const uint32_t* now, int n, l27_pairs_t* out, l27_info_t* info)
{
  l27_info_t inf; memset(&inf, 0, sizeof inf);
  if (info) *info = inf;
  if (!prev || !l27_valid(prev) || !l27_list_ok(now, n)) return 0;
  l27_pairs_t P = *prev;
  uint32_t old[L27_CLUBS];
  for (int p = 0; p < L27_PAIRS; p++) { old[2 * p] = prev->a[p]; old[2 * p + 1] = prev->b[p]; }
  uint32_t up[L27_CLUBS]; int nu = 0;              /* the promoted, by team id: the order the game lists them in does not matter */
  for (int i = 0; i < n; i++) if (!l27_has(old, L27_CLUBS, now[i])) up[nu++] = now[i];
  for (int i = 1; i < nu; i++) for (int j = i; j > 0 && up[j] < up[j - 1]; j--) { uint32_t t = up[j]; up[j] = up[j - 1]; up[j - 1] = t; }
  int ng = 0;
  for (int s = 0; s < L27_CLUBS; s++) {
    if (l27_has(now, n, old[s])) continue;
    if (ng >= nu) return 0;
    uint32_t* slot = (s & 1) ? &P.b[s / 2] : &P.a[s / 2];
    int other_stays = l27_has(now, n, old[s ^ 1]);   /* its rival of last season still in: an orphan */
    *slot = up[ng++];
    inf.orphans += other_stays;
  }
  if (ng != nu || !l27_valid(&P)) return 0;
  inf.departed = ng; inf.promoted = nu;
  *out = P;
  if (info) *info = inf;
  return 1;
}

/* xorshift32, never 0 */
static uint32_t l27_rand(uint32_t* s) { uint32_t x = *s ? *s : 0x9e3779b9u; x ^= x << 13; x ^= x >> 17; x ^= x << 5; *s = x; return x; }

static void l27_draw(uint32_t seed, l27_draw_t* d)
{
  uint32_t s = seed ^ 0x5bd1e995u;
  for (int i = 0; i < 4; i++) l27_rand(&s);
  for (int p = 0; p < L27_PAIRS; p++) d->order[p] = (uint8_t)p;
  for (int p = L27_PAIRS - 1; p > 0; p--) { int q = (int)(l27_rand(&s) % (uint32_t)(p + 1)); uint8_t t = d->order[p]; d->order[p] = d->order[q]; d->order[q] = t; }
  for (int p = 0; p < L27_PAIRS; p++) d->flip[p] = (uint8_t)(l27_rand(&s) & 1);
  d->k = (uint8_t)(L27_K0 + l27_rand(&s) % (uint32_t)(L27_K1 - L27_K0 + 1));
  d->seed = seed;
}

/* the circle's place v -> its club */
static void l27_places(const l27_pairs_t* P, const l27_draw_t* d, uint32_t place[L27_CLUBS])
{
  for (int j = 0; j < L27_PAIRS; j++) {
    int p = d->order[j];
    uint32_t a = d->flip[j] ? P->b[p] : P->a[p], b = d->flip[j] ? P->a[p] : P->b[p];
    int x = j ? j : L27_CIRC, y = j ? L27_CIRC - j : 0;      /* round 0: (29, 0), (j, 29 - j) */
    place[x] = a; place[y] = b;
  }
}

/* the matchday of round r (1..28) when the clasicos are on Apertura date k */
static int l27_md_of(int r, int k)
{
  int t = r - 1;                                   /* the t-th date that is not a clasicos date */
  return t < L27_HALF - 1 ? (t < k ? t : t + 1) : L27_HALF + ((t - (L27_HALF - 1)) < k ? t - (L27_HALF - 1) : t - (L27_HALF - 1) + 1);
}

static int l27_run(const signed char* s, int n)   /* the longest run of one sign in s (0 = not set, a break) */
{
  int best = 0, cur = 0;
  for (int i = 0; i < n; i++) {
    if (!s[i]) { cur = 0; continue; }
    cur = i && s[i] == s[i - 1] ? cur + 1 : 1;
    if (cur > best) best = cur;
  }
  return best;
}

/* the whole season for clasicos on Apertura date k: the home and away clubs of every match, the clasicos' sides chosen
   to keep the runs short; returns the longest run */
static int l27_build_k(const l27_pairs_t* P, const l27_draw_t* d, int k, l27_season_t* S)
{
  uint32_t place[L27_CLUBS];
  l27_places(P, d, place);
  memset(S, 0, sizeof *S);
  S->k = k;
  static signed char seq[L27_CLUBS][L27_MDS];      /* by place: +1 home, -1 away */
  memset(seq, 0, sizeof seq);
  for (int r = 1; r < L27_CIRC; r++) {
    int md = l27_md_of(r, k), m = 0;
    int fh = (r % 2) == 0;                          /* 29 at home when r is even */
    int h = fh ? L27_CIRC : r, a = fh ? r : L27_CIRC;
    S->home[md][m] = place[h]; S->away[md][m] = place[a]; m++;
    seq[h][md] = 1; seq[a][md] = -1;
    for (int i = 1; i <= L27_PAIRS - 1; i++) {
      int x = (r + i) % L27_CIRC, y = (r - i + L27_CIRC) % L27_CIRC;
      int hx = (i & 1) != 0;
      h = hx ? x : y; a = hx ? y : x;
      S->home[md][m] = place[h]; S->away[md][m] = place[a]; m++;
      seq[h][md] = 1; seq[a][md] = -1;
    }
  }
  for (int j = 0; j < L27_PAIRS; j++) {             /* round 0, pair by pair */
    int x = j ? j : L27_CIRC, y = j ? L27_CIRC - j : 0;
    int best = 99, bh = 0;
    for (int t = 0; t < 2; t++) {
      int h = t ? y : x, a = t ? x : y;
      seq[h][k] = 1; seq[a][k] = -1; seq[h][L27_HALF + k] = -1; seq[a][L27_HALF + k] = 1;
      int run = l27_run(seq[h], L27_MDS), ra = l27_run(seq[a], L27_MDS);
      if (ra > run) run = ra;
      if (run < best || (run == best && t == (d->flip[j] ^ (d->order[j] & 1)))) { best = run; bh = t; }
    }
    int h = bh ? y : x, a = bh ? x : y;
    seq[h][k] = 1; seq[a][k] = -1; seq[h][L27_HALF + k] = -1; seq[a][L27_HALF + k] = 1;
    S->home[k][j] = place[h]; S->away[k][j] = place[a];
    S->home[L27_HALF + k][j] = place[a]; S->away[L27_HALF + k][j] = place[h];
  }
  int run = 0;
  for (int v = 0; v < L27_CLUBS; v++) { int r = l27_run(seq[v], L27_MDS); if (r > run) run = r; }
  S->maxrun = run;
  return run;
}

/* the season of the draw: its own clasicos date when nobody gets three in a row there, else the next one that gives
   that (the drawn k is changed in d then); 1 when a season was built */
static int l27_season(const l27_pairs_t* P, l27_draw_t* d, l27_season_t* S)
{
  if (!l27_valid(P) || d->k >= L27_HALF) return 0;
  int span = L27_K1 - L27_K0 + 1;
  for (int t = 0; t < span; t++) {
    int k = L27_K0 + (d->k - L27_K0 + t) % span;
    if (l27_build_k(P, d, k, S) <= 2) { d->k = (uint8_t)k; return 1; }
  }
  l27_build_k(P, d, d->k, S);                      /* none: the drawn one (never seen; the checks say it) */
  return 1;
}

/* the season's own checks: 0 when sound, else a code -- 1 a club twice (or missing) on a matchday, 2 a pair not met
   once (twice for a clasico pair), 3 a clasico not on date k / k + 15 with its sides swapped, 4 a club not 15 home,
   5 a club not 7 or 8 home in a half */
static int l27_check(const l27_pairs_t* P, const l27_season_t* S)
{
  uint32_t club[L27_CLUBS];
  for (int p = 0; p < L27_PAIRS; p++) { club[2 * p] = P->a[p]; club[2 * p + 1] = P->b[p]; }
  int idx[L27_MDS][L27_PAIRS][2];
  for (int md = 0; md < L27_MDS; md++) {
    int seen[L27_CLUBS] = { 0 };
    for (int m = 0; m < L27_PAIRS; m++)
      for (int z = 0; z < 2; z++) {
        uint32_t t = z ? S->away[md][m] : S->home[md][m];
        int c = -1;
        for (int i = 0; i < L27_CLUBS; i++) if (club[i] == t) c = i;
        if (c < 0 || seen[c]++) return 1;
        idx[md][m][z] = c;
      }
  }
  static uint8_t met[L27_CLUBS][L27_CLUBS];
  memset(met, 0, sizeof met);
  int homes[L27_CLUBS] = { 0 }, half[2][L27_CLUBS] = { { 0 } };
  for (int md = 0; md < L27_MDS; md++)
    for (int m = 0; m < L27_PAIRS; m++) {
      int h = idx[md][m][0], a = idx[md][m][1];
      met[h][a]++; met[a][h]++; homes[h]++; half[md / L27_HALF][h]++;
    }
  for (int i = 0; i < L27_CLUBS; i++)
    for (int j = i + 1; j < L27_CLUBS; j++) {
      int pair = (i ^ 1) == j;                     /* club 2p and 2p + 1: pair p */
      if (met[i][j] != (pair ? 2 : 1)) return 2;
    }
  for (int m = 0; m < L27_PAIRS; m++) {
    int h = idx[S->k][m][0], a = idx[S->k][m][1];
    if ((h ^ 1) != a) return 3;
    int found = 0;
    for (int n2 = 0; n2 < L27_PAIRS; n2++) if (idx[L27_HALF + S->k][n2][0] == a && idx[L27_HALF + S->k][n2][1] == h) found = 1;
    if (!found) return 3;
  }
  for (int i = 0; i < L27_CLUBS; i++) {
    if (homes[i] != L27_HALF) return 4;
    if (half[0][i] < 7 || half[0][i] > 8 || half[1][i] < 7 || half[1][i] > 8) return 5;
  }
  return 0;
}

/* the world file's line: `sline fl26_swiss_l27 <reg> (<club> <its clasico rival>) x 15`, team ids */
#define L27_LINE (1 + L27_CLUBS)
static int l27_parse(const uint32_t* v, int n, uint16_t* reg, l27_pairs_t* P)
{
  if (!v || n != L27_LINE || !v[0] || v[0] > 0xffff) return 0;
  memset(P, 0, sizeof *P);
  for (int p = 0; p < L27_PAIRS; p++) { P->a[p] = v[1 + 2 * p]; P->b[p] = v[2 + 2 * p]; }
  if (!l27_valid(P)) return 0;
  *reg = (uint16_t)v[0];
  return 1;
}

/* ---- a season's fixture given by the world file (22/12/2026, the user: "que la primera temporada use estos partidos y
 * localías por fecha; desde la segunda, sorteo normal"): `sline fl26_swiss_l27fx <reg> <year> (<home> <away>) x 450`, team
 * ids, the thirty matchdays in order. A real fixture spreads the clasicos over the dates (one a date in 2027), so l27_check
 * does not fit it: l27_fx_check asks what the grid and the tables need. */
#define L27_FX_LINE (2 + 2 * L27_MDS * L27_PAIRS)
typedef struct { uint16_t reg, year; l27_season_t S; } l27_fx_t;

static int l27_fx_parse(const uint32_t* v, int n, l27_fx_t* F)
{
  if (!v || n != L27_FX_LINE || !v[0] || v[0] > 0xffff || !v[1] || v[1] > 0xffff) return 0;
  memset(F, 0, sizeof *F);
  F->reg = (uint16_t)v[0]; F->year = (uint16_t)v[1];
  for (int k = 0; k < L27_MDS * L27_PAIRS; k++) {
    F->S.home[k / L27_PAIRS][k % L27_PAIRS] = v[2 + 2 * k];
    F->S.away[k / L27_PAIRS][k % L27_PAIRS] = v[3 + 2 * k];
  }
  return 1;
}

/* the given fixture against the clubs of the clasico pairs P: 0 when sound -- 1 a club twice, missing or not of P on a
   matchday, 2 a pair not met once (a clasico pair twice), 3 a clasico twice in one half or with the same home club, 4 a
   club not 15 home. A half has one cell a pair, so no pair may meet twice in it */
static int l27_fx_check(const l27_pairs_t* P, const l27_season_t* S)
{
  static uint8_t met[2][L27_CLUBS][L27_CLUBS];                                /* [half][home][away] */
  int homes[L27_CLUBS] = { 0 };
  memset(met, 0, sizeof met);
  for (int md = 0; md < L27_MDS; md++) {
    int seen[L27_CLUBS] = { 0 };
    for (int m = 0; m < L27_PAIRS; m++) {
      int h = -1, a = -1;
      for (int p = 0; p < L27_PAIRS; p++) {
        if (P->a[p] == S->home[md][m]) h = 2 * p; if (P->b[p] == S->home[md][m]) h = 2 * p + 1;
        if (P->a[p] == S->away[md][m]) a = 2 * p; if (P->b[p] == S->away[md][m]) a = 2 * p + 1;
      }
      if (h < 0 || a < 0 || h == a || seen[h]++ || seen[a]++) return 1;
      met[md / L27_HALF][h][a]++; homes[h]++;
    }
  }
  for (int i = 0; i < L27_CLUBS; i++) {
    for (int j = i + 1; j < L27_CLUBS; j++) {
      int x0 = met[0][i][j], y0 = met[0][j][i], x1 = met[1][i][j], y1 = met[1][j][i], pair = (i ^ 1) == j;
      if (x0 + y0 + x1 + y1 != (pair ? 2 : 1)) return 2;
      if (pair && (x0 + y0 != 1 || x0 + x1 != 1)) return 3;
    }
    if (homes[i] != L27_HALF) return 4;
  }
  return 0;
}

/* 25/12/2026 (the user: "un clásico por fecha en todas las temporadas"): a later season in the shape of the given fixture F.
 * base are F's pairs, P this season's: l27_resolve keeps a pair's place, so the club at a place of P plays the matches of
 * the club at that place of base. The rest changes: home and away swap every other year (a pair that meets once a year
 * takes turns), and by the seed the dates of the two halves turn together, may run backwards, and the halves may trade
 * places. Of those 60 forms, from the seed's on, the first whose longest home or away run is no longer than F's own.
 * 1 when a sound season was built (l27_fx_check). */
static int l27_fx_run(const l27_pairs_t* P, const l27_season_t* S)
{
  int best = 0;
  for (int c = 0; c < L27_CLUBS; c++) {
    uint32_t t = c & 1 ? P->b[c / 2] : P->a[c / 2];
    signed char q[L27_MDS];
    for (int md = 0; md < L27_MDS; md++) q[md] = l27_has(S->home[md], L27_PAIRS, t) ? 1 : -1;
    int r = l27_run(q, L27_MDS);
    if (r > best) best = r;
  }
  return best;
}
static int l27_fx_next(const l27_pairs_t* base, const l27_fx_t* F, const l27_pairs_t* P, int year, uint32_t seed, l27_season_t* S)
{
  if (!l27_valid(base) || !l27_valid(P) || l27_fx_check(base, &F->S)) return 0;
  int most = l27_fx_run(base, &F->S), swap = (year - F->year) & 1;
  uint32_t s = seed ^ 0x5bd1e995u;
  for (int i = 0; i < 4; i++) l27_rand(&s);
  int first = (int)(l27_rand(&s) % (4 * L27_HALF));
  for (int v = 0; v < 4 * L27_HALF; v++) {
    int form = (first + v) % (4 * L27_HALF), turn = form / 4, back = form & 1, halves = form >> 1 & 1;
    memset(S, 0, sizeof *S);
    for (int md = 0; md < L27_MDS; md++) {
      int d = (md % L27_HALF + turn) % L27_HALF, h = (md / L27_HALF) ^ halves;
      int from = h * L27_HALF + (back ? L27_HALF - 1 - d : d);
      for (int m = 0; m < L27_PAIRS; m++) {
        uint32_t x[2] = { F->S.home[from][m], F->S.away[from][m] }, y[2] = { 0, 0 };
        for (int z = 0; z < 2; z++)
          for (int p = 0; p < L27_PAIRS; p++) { if (base->a[p] == x[z]) y[z] = P->a[p]; if (base->b[p] == x[z]) y[z] = P->b[p]; }
        S->home[md][m] = y[swap]; S->away[md][m] = y[!swap];
      }
    }
    S->maxrun = l27_fx_run(P, S);
    if (S->maxrun <= most) return !l27_fx_check(P, S);
  }
  return 0;                                          /* never: the fixture's own form is one of them */
}
#endif
