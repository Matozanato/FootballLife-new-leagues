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
typedef struct { uint16_t reg; uint8_t quota; } brreg_quota_t;

#define BRREG_GROUPS 4
#define BRREG_GROUP_SIZE 32
static uint32_t (*br_registered_team)(uint32_t);
static int brreg_pick_block(const brreg_states_t* st, const brreg_quota_t* spec, unsigned nspec,
                            const uint32_t* excluded, unsigned nexcl,
                            uint32_t* picked, unsigned* total_picked, unsigned want,
                            int check_registered, uint32_t* out_block)
{
  unsigned got = 0;
  /* Pass 1: state quotas in exact Estadual merit order, skipping continental clubs. */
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
  /* Pass 2: cascade within the same regional block if any state exhausted eligible clubs. */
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
static int brreg_build_renewed_field(uint16_t league, const brreg_states_t* st,
                                     const uint32_t* excluded, unsigned nexcl,
                                     int check_registered, uint32_t out[BRREG_GROUPS][BRREG_GROUP_SIZE])
{
  memset(out, 0, sizeof(uint32_t) * BRREG_GROUPS * BRREG_GROUP_SIZE);
  uint32_t picked[BRREG_GROUP_SIZE];
  unsigned npicked = 0;
  if (league == 716) {
    static const brreg_quota_t ne[] = {{701,3},{702,3},{703,2},{704,2},{705,2},{706,2},{707,2},{708,2},{709,2}};
    uint32_t b[20];
    if (!brreg_pick_block(st, ne, 9, excluded, nexcl, picked, &npicked, 20, check_registered, b))
      return 0;
    for (unsigned k = 0; k < 20; k++) out[k & 3][k >> 2] = b[k];
    return 1;
  }
  if (league == 717) {
    static const brreg_quota_t sse[] = {{710,2},{711,2},{712,2},{713,2},{714,2},{715,2}};
    uint32_t b[12];
    if (!brreg_pick_block(st, sse, 6, excluded, nexcl, picked, &npicked, 12, check_registered, b))
      return 0;
    for (unsigned k = 0; k < 12; k++) out[k & 1][k >> 1] = b[k];
    return 1;
  }
  return 0;
}
