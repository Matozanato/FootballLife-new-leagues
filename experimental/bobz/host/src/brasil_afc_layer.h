#ifndef BRASIL_AFC_LAYER_H
#define BRASIL_AFC_LAYER_H

enum { BR_AFC_REG = 15, BR_AFC_SIZE = 32, BR_AFC_AGE = 330 };
typedef int (*br_afc_table_fn)(uint16_t, int, uint32_t*, int);
typedef uint32_t (*br_afc_winner_fn)(uint16_t, int);

static br_afc_table_fn br_afc_kept_table;
static br_afc_winner_fn br_afc_kept_winner;
static struct {
  uint32_t from, to;
  unsigned seat;
} br_afc_swaps[BR_AFC_SIZE];
static unsigned br_afc_nswaps;
static int br_afc_day;

static uint32_t br_afc_find(void* blk, const uint32_t* field, size_t count,
                            uint16_t league, uint16_t cup, unsigned country)
{
  uint32_t ranked[FINAL_MAX + 1];
  ranked[0] = br_afc_kept_winner ? br_afc_kept_winner(cup, BR_AFC_AGE) : 0;
  if (!ranked[0]) ranked[0] = cup_winner_within(cup, BR_AFC_AGE);
  int n = br_afc_kept_table ? br_afc_kept_table(league, BR_AFC_AGE, ranked + 1, FINAL_MAX) : 0;
  if (n < 0 || n > FINAL_MAX) n = 0;
  for (int i = 0; i <= n; i++) {
    uint32_t next = ranked[i] ? canon_club(ranked[i]) : 0;
    if (next >> 14 && team_country(blk, next) == (int)country && !has_club(field, count, next))
      return next;
  }
  return 0;
}

static void br_afc_prepare(void* blk, uint32_t* field, int day)
{
  static const struct { uint16_t league, cup, country; unsigned places; } rights[] = {
    {120, 127, 7, 4}, {162, 164, 31, 2}, {52, 55, 13, 4}
  };
  br_afc_day = day;
  br_afc_nswaps = 0;
  if (!blk || day <= 0) return;
  for (unsigned i = 0; i < BR_AFC_SIZE; i++) {
    const uint32_t old = field[i];
    if (team_country(blk, old) != 146) continue;
    for (size_t rule = 0; rule < sizeof rights / sizeof rights[0]; rule++) {
      int country = rights[rule].country;
      unsigned present = 0;
      for (unsigned j = 0; j < BR_AFC_SIZE; j++) {
        if (team_country(blk, field[j]) == country) present++;
      }
      if (present >= rights[rule].places) continue;
      uint32_t next = br_afc_find(blk, field, BR_AFC_SIZE,
                                  rights[rule].league, rights[rule].cup, (unsigned)country);
      if (!next) continue;
      unsigned at = br_afc_nswaps++;
      br_afc_swaps[at].from = old;
      br_afc_swaps[at].to = next;
      br_afc_swaps[at].seat = i;
      field[i] = next;
      logf("Brazil: AFC native seat %u, league %u: %08x replaces %08x",
           i + 1, (unsigned)rights[rule].league, next, old);
      break;
    }
    if (field[i] == old)
      logf("Brazil: AFC native seat %u still has %08x; no verified domestic candidate", i + 1, old);
  }
}

static void br_afc_reconcile(void* blk, const uint32_t* field)
{
  for (unsigned i = 0; i < br_afc_nswaps; i++) {
    if (has_club(field, BR_AFC_SIZE, br_afc_swaps[i].to)) continue;
    uint32_t next = field[br_afc_swaps[i].seat];
    int country = team_country(blk, next);
    br_afc_swaps[i].to = country > 0 && country != 146 ? next : 0;
  }
}

static uint32_t br_afc_group_replacement(uint16_t reg, uint32_t club, int day,
                                          const uint32_t* group, size_t n)
{
  if (reg <= BR_AFC_REG || (reg & 0x3ff) != BR_AFC_REG || reg >> 10 > 8 ||
      day < br_afc_day || day - br_afc_day > 30) return 0;
  for (unsigned i = 0; i < br_afc_nswaps; i++) {
    uint32_t next = br_afc_swaps[i].to;
    if (next && same_club(br_afc_swaps[i].from, club) && !has_club(group, n, next)) return next;
  }
  return 0;
}

#endif
