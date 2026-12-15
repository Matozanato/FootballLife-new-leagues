/* Exact ordered pairings for a league phase. Team IDs are resolved against
   the builder's actual list so reordering the database cannot change the draw. */
#define BRGRID_REGS 512
#define BRGRID_PAIRS 552
#define BRGRID_CLUBS 32
#define BRGRID_REPLACE 0x100u
#define BRGRID_RETURN 0x200u
#define BRGRID_TRAILING_BYE 0x400u
#define BRGRID_FOUR 0x800u
/* Synthetic regulation defaults. Set extra_reg for additional phase keys. */
static int (*extra_reg)(uint32_t);
enum {RID_DOUBLE_GROUP=1901, RID_FOUR_TWELVE=801, RID_FOUR_SEVENTEEN=802};
typedef struct { uint16_t md; uint8_t leg, home, away; } brgrid_pair_t;
typedef struct {
  uint16_t reg, clubs, rounds, count;
  unsigned flags;
  uint32_t ids[BRGRID_CLUBS];
  brgrid_pair_t pairs[BRGRID_PAIRS];
} brgrid_t;
static brgrid_t brgrid[BRGRID_REGS];
static int brgrid_count;
/* HOM-01-12 r12: os clubes de cada grade como a receita os deu. Uma grade refeita para os clubes de um ano
   (pe_group_remap) troca os ids, mas a configuração da edição seguinte (brregional <ano+1>) ainda cita os da
   receita; com esta cópia o slot de cada um continua achável (a mesma ideia do sp_base_grid das adesões). */
static uint32_t brgrid_base[BRGRID_REGS][BRGRID_CLUBS];

#include "regulamentos.h"
#define BR_BEZ_GROUP 1024u
#define BR_BEZ_CUP 2048u
#define BR_STATS_REG_CAP FL27_REG_SLOTS

static int br_fixture_reg(uint32_t value)
{
  return (value >= 1 && value <= 1022) || fl27_new_league(value) || (value <= 65535 && extra_reg && extra_reg(value));
}

/* reg, club count | flags, rounds, pair count, then (round, home ID, away ID). */
__declspec(dllexport) int fl26_swiss_brgrid(const uint32_t* v, int n)
{
  if (!v || n < 4 || (!br_fixture_reg(v[0]) && !(v[0]==RID_DOUBLE_GROUP && v[1]==(BRGRID_RETURN|8u) && v[2]==6 && v[3]==24)) || (v[1] & 255) < 2 ||
      (v[1] & 255) > BRGRID_CLUBS || (v[1] & ~(255u | BRGRID_REPLACE | BRGRID_RETURN | BRGRID_TRAILING_BYE | BRGRID_FOUR)) ||
      !v[2] || v[2] > 58 || !v[3] || v[3] > BRGRID_PAIRS || n != 4 + 3 * v[3]) return 0;
  const int four = (v[1] & BRGRID_FOUR) != 0;
  if (four && !(v[0]==RID_FOUR_TWELVE && v[1]==(12u|BRGRID_REPLACE|BRGRID_RETURN|BRGRID_FOUR) && v[2]==44 && v[3]==264) && (v[0] != RID_FOUR_SEVENTEEN || v[1] != (17u | BRGRID_REPLACE | BRGRID_RETURN | BRGRID_TRAILING_BYE | BRGRID_FOUR) ||
               v[2] != 36 || v[3] != 256)) return 0;
  brgrid_t next = {0};
  next.reg = v[0]; next.clubs = v[1] & 255; next.flags = v[1] & ~255u;
  next.rounds = v[2]; next.count = v[3];
  uint32_t occupied[58] = {0};
  unsigned found = 0;
  for (unsigned i = 0; i < next.count; i++) {
    uint32_t round = v[4 + 3 * i], home = v[5 + 3 * i], away = v[6 + 3 * i];
    if (!round || round > next.rounds || !home || home > 0x3ffffu ||
        !away || away > 0x3ffffu || home == away) return 0;
    uint32_t ids[] = {home, away};
    uint8_t slots[2];
    for (int j = 0; j < 2; j++) {
      unsigned k = 0;
      while (k < found && next.ids[k] != ids[j]) k++;
      if (k == next.clubs || occupied[round - 1] & (1u << k)) return 0;
      if (k == found) next.ids[found++] = ids[j];
      occupied[round - 1] |= 1u << k;
      slots[j] = (uint8_t)k;
    }
    brgrid_pair_t pair = {(uint16_t)(round - 1), 0, slots[0], slots[1]};
    for (unsigned j = 0; j < i; j++) {
      const brgrid_pair_t* p = &next.pairs[j];
      if (four && ((p->home == pair.home && p->away == pair.away) || (p->home == pair.away && p->away == pair.home))) {
        if (p->md >= pair.md || ++pair.leg > 3) return 0;
        continue;
      }
      if (p->home == pair.home && p->away == pair.away) return 0;
      if (p->home == pair.away && p->away == pair.home) {
        if (!(next.flags & BRGRID_RETURN) || p->md >= pair.md) return 0;
        pair.leg = 1;
      }
    }
    next.pairs[i] = pair;
  }
  if (found != next.clubs) return 0;
  if (four) {
    unsigned meetings[4]={0};
    unsigned mandos[2][32][32]={0};
    for (unsigned i=0;i<next.count;i++) meetings[next.pairs[i].leg]++;
    for (unsigned i=0;i<4;i++) if (meetings[i]!=(next.reg==RID_FOUR_TWELVE?66:64)) return 0;
    if (next.reg==RID_FOUR_TWELVE) for (unsigned i=0;i<next.count;i++) {
      brgrid_pair_t* p=next.pairs+i;
      if ((p->leg>=2)!=(p->md>=22) || ++mandos[p->md>=22][p->home][p->away]!=1) return 0;
    }
  }
  for (unsigned day = 0; day < next.rounds; day++) if (!occupied[day]) return 0;
  for (int i = 0; i < brgrid_count; i++) {
    if (brgrid[i].reg != next.reg || brgrid[i].clubs != next.clubs) continue;
    brgrid[i] = next;
    return next.count;
  }
  if (brgrid_count == BRGRID_REGS) return 0;
  memcpy(brgrid_base[brgrid_count], next.ids, sizeof next.ids);
  brgrid[brgrid_count++] = next;
  return next.count;
}

static int brgrid_slots(const brgrid_t* plan, const uint32_t* handles, unsigned* slots)
{
  unsigned n = plan->clubs;
  uint32_t used = 0;
  for (unsigned i = 0; i < n; i++) {
    uint32_t id = handles[i] >> 14;
    if (!id) return 0;
    for (unsigned j = 0; j < i; j++) if ((handles[j] >> 14) == id) return 0;
  }
  for (unsigned i = 0; i < n; i++) {
    unsigned j = 0;
    while (j < n && (handles[j] >> 14) != plan->ids[i]) j++;
    slots[i] = j;
    if (j < n) used |= 1u << j;
    else if (!(plan->flags & BRGRID_REPLACE)) return 0;
  }
  for (unsigned i = 0; i < n; i++) {
    if (slots[i] < n) continue;
    unsigned best = n;
    for (unsigned j = 0; j < n; j++)
      if (!(used & (1u << j)) && (best == n || handles[j] < handles[best])) best = j;
    if (best == n) return 0;
    slots[i] = best;
    used |= 1u << best;
  }
  return 1;
}
