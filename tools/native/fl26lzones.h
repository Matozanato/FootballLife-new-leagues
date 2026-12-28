/* fl26lzones.h -- a league of two zones of fifteen, played as Apertura + Clausura (the Liga Profesional
 * 2026: lab 02/12/2026). Pure logic, no game: fl26swiss.c writes the grid from it, test_lzones.c checks it.
 *
 * The format (sorteo LPF 10/12/2025; the Apertura 2026's fixture): each half is sixteen matchdays of fifteen
 * matches. Fifteen of them are a single round robin inside each zone of fifteen, so one club of each zone is
 * free on each of them -- and those two play their clasico (or the pair the AFA gave them), so the clasico
 * pairs are the zones' byes, one pair a matchday. The sixteenth (`imd`, the 6th date in 2026) is the
 * interzonal day: every club against its drawn rival of the other zone. 14 zone matches + the clasico + the
 * interzonal = 16. The Clausura is the Apertura again, home and away swapped.
 *
 * Slots: zone A's slot k and zone B's slot k are clasico pair k, free on zone round k. A slot's zone round
 * robin is the circle method on fifteen (round r: r+i v r-i, i = 1..7, r free), the side at home the one
 * that alternates (r+i at home when i is odd): every club 7 at home and 7 away, never two in a row.
 *
 * A new season (lz_resolve): the clubs that stayed keep their slots; a promoted club takes the slot of a
 * relegated one, so it plays in that zone; a club whose clasico rival went down is paired with another one
 * left without its pair, as the AFA does (one of each zone: the pair of zone A's slot k is zone B's slot k,
 * so the B side moves to the slot of its new pair), then with a promoted club, the promoted clubs last.
 * The interzonal rivals go by slot. Clubs are compared by team id (value >> 14 for club values). */
#ifndef FL26LZONES_H
#define FL26LZONES_H
#include <stdint.h>
#include <string.h>

#define LZ_N     15                 /* clubs a zone */
#define LZ_CLUBS (2 * LZ_N)
#define LZ_HALF  (LZ_N + 1)         /* matchdays a half */
#define LZ_MDS   (2 * LZ_HALF)

typedef struct {
  uint32_t a[LZ_N], b[LZ_N];        /* the clubs by slot, zone A and zone B (team ids) */
  uint8_t chome[LZ_N];              /* clasico k in the Apertura: 0 a[k] at home, 1 b[k] */
  uint8_t iz[LZ_N];                 /* the interzonal: zone A's slot k v zone B's slot iz[k] */
  uint8_t ihome[LZ_N];              /* ... in the Apertura: 0 A at home, 1 B */
} lz_lay_t;

typedef struct { int departed, promoted, orphans, repaired; } lz_info_t;

/* the layout's own checks: thirty different clubs, iz a permutation without a clasico pair in it */
static int lz_valid(const lz_lay_t* L)
{
  uint32_t all[LZ_CLUBS];
  for (int k = 0; k < LZ_N; k++) { all[k] = L->a[k]; all[LZ_N + k] = L->b[k]; }
  for (int i = 0; i < LZ_CLUBS; i++) {
    if (!all[i]) return 0;
    for (int j = 0; j < i; j++) if (all[i] == all[j]) return 0;
  }
  int seen[LZ_N] = { 0 };
  for (int k = 0; k < LZ_N; k++) {
    if (L->iz[k] >= LZ_N || seen[L->iz[k]] || L->iz[k] == k || L->chome[k] > 1 || L->ihome[k] > 1) return 0;
    seen[L->iz[k]] = 1;
  }
  return 1;
}

static int lz_has(const uint32_t* v, int n, uint32_t t) { for (int i = 0; i < n; i++) if (v[i] == t) return 1; return 0; }

/* this season's layout from last season's (prev) and the league's clubs now (team ids, n of them); 0 when they
   do not fit (not thirty, a club twice, more promoted than relegated) -- the caller leaves the league to the
   game then */
static int lz_resolve(const lz_lay_t* prev, const uint32_t* now, int n, lz_lay_t* out, lz_info_t* info)
{
  lz_info_t inf; memset(&inf, 0, sizeof inf);
  if (info) *info = inf;
  if (!prev || !now || n != LZ_CLUBS || !lz_valid(prev)) return 0;
  for (int i = 0; i < n; i++) { if (!now[i]) return 0; for (int j = 0; j < i; j++) if (now[i] == now[j]) return 0; }
  lz_lay_t L = *prev;
  uint32_t old[LZ_CLUBS];
  for (int k = 0; k < LZ_N; k++) { old[k] = prev->a[k]; old[LZ_N + k] = prev->b[k]; }
  /* the promoted, by team id: the same clubs give the same layout whatever order the game lists them in */
  uint32_t up[LZ_CLUBS]; int nu = 0;
  for (int i = 0; i < n; i++) if (!lz_has(old, LZ_CLUBS, now[i])) up[nu++] = now[i];
  for (int i = 1; i < nu; i++) for (int j = i; j > 0 && up[j] < up[j - 1]; j--) { uint32_t t = up[j]; up[j] = up[j - 1]; up[j - 1] = t; }
  int gone[LZ_CLUBS], ng = 0;                      /* departed places: 0..14 zone A's slots, 15..29 zone B's */
  for (int s = 0; s < LZ_CLUBS; s++) if (!lz_has(now, n, old[s])) gone[ng++] = s;
  if (ng != nu) return 0;
  inf.departed = ng; inf.promoted = nu;
  uint8_t isnew[LZ_CLUBS] = { 0 };
  for (int i = 0; i < ng; i++) {
    int s = gone[i];
    if (s < LZ_N) L.a[s] = up[i]; else L.b[s - LZ_N] = up[i];
    isnew[s] = 1;
  }
  /* the broken pairs: their A sides keep their slots; their B sides are dealt out again -- the orphans of
     both zones together first, then an orphan with a promoted club, the promoted clubs last */
  int Aside[LZ_N], na = 0, Bside[LZ_N], nb = 0;
  for (int pass = 0; pass < 2; pass++)             /* the orphans, then the promoted */
    for (int k = 0; k < LZ_N; k++) {
      if (!isnew[k] && !isnew[LZ_N + k]) continue;
      if (isnew[k] == pass) Aside[na++] = k;
      if (isnew[LZ_N + k] == pass) Bside[nb++] = k;
      if (!pass) inf.orphans += !isnew[k] + !isnew[LZ_N + k];
    }
  if (na != nb) return 0;
  uint32_t bclub[LZ_N];
  for (int i = 0; i < nb; i++) bclub[i] = L.b[Bside[i]];
  for (int i = 0; i < na; i++) {
    if (L.b[Aside[i]] != bclub[i]) inf.repaired++;
    L.b[Aside[i]] = bclub[i];
  }
  if (!lz_valid(&L)) return 0;
  *out = L;
  if (info) *info = inf;
  return 1;
}

/* the matchday (0..31) of half h's zone round r and of its interzonal day */
static int lz_md(int h, int r, int imd) { return h * LZ_HALF + (r < imd ? r : r + 1); }

/* every match of the year: put(ctx, md, home, away) with team ids; LZ_MDS * LZ_N calls */
typedef void (*lz_put_fn)(void* ctx, int md, uint32_t home, uint32_t away);
static void lz_fixture(const lz_lay_t* L, int imd, lz_put_fn put, void* ctx)
{
  for (int h = 0; h < 2; h++) {
    for (int r = 0; r < LZ_N; r++) {
      int md = lz_md(h, r, imd);
      for (int z = 0; z < 2; z++) {
        const uint32_t* c = z ? L->b : L->a;
        for (int i = 1; i <= LZ_N / 2; i++) {
          int x = (r + i) % LZ_N, y = (r - i + LZ_N) % LZ_N;
          int xh = (i & 1) ^ h;                    /* the Clausura: the other way round */
          put(ctx, md, xh ? c[x] : c[y], xh ? c[y] : c[x]);
        }
      }
      int bh = L->chome[r] ^ h;                    /* the two free clubs: the clasico */
      put(ctx, md, bh ? L->b[r] : L->a[r], bh ? L->a[r] : L->b[r]);
    }
    for (int k = 0; k < LZ_N; k++) {              /* the interzonal day */
      int bh = L->ihome[k] ^ h;
      uint32_t A = L->a[k], B = L->b[L->iz[k]];
      put(ctx, h * LZ_HALF + imd, bh ? B : A, bh ? A : B);
    }
  }
}

/* the world file's line: `sline fl26_swiss_lzones <reg> <imd> (<A team> <B team> <B at home>) x 15 (<iz> <B at
   home>) x 15` -- the clasico pairs in the order of the zone rounds, then zone A's slots' interzonal rivals (zone B
   slots) and who is at home there, all as the Apertura of the first season plays them. 1 when it reads. */
#define LZ_LINE (2 + 3 * LZ_N + 2 * LZ_N)
static int lz_parse(const uint32_t* v, int n, uint16_t* reg, int* imd, lz_lay_t* L)
{
  if (!v || n != LZ_LINE || !v[0] || v[0] > 0xffff || v[1] >= LZ_HALF) return 0;
  memset(L, 0, sizeof *L);
  const uint32_t* p = v + 2;
  for (int k = 0; k < LZ_N; k++, p += 3) { L->a[k] = p[0]; L->b[k] = p[1]; if (p[2] > 1) return 0; L->chome[k] = (uint8_t)p[2]; }
  for (int k = 0; k < LZ_N; k++, p += 2) {
    if (p[0] >= LZ_N || p[1] > 1) return 0;
    L->iz[k] = (uint8_t)p[0]; L->ihome[k] = (uint8_t)p[1];
  }
  if (!lz_valid(L)) return 0;
  *reg = (uint16_t)v[0]; *imd = (int)v[1];
  return 1;
}

/* 1 zone A, 2 zone B, 0 neither */
static int lz_zone(const lz_lay_t* L, uint32_t t)
{
  if (lz_has(L->a, LZ_N, t)) return 1;
  if (lz_has(L->b, LZ_N, t)) return 2;
  return 0;
}
#endif
