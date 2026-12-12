#include "fl26swiss.c"
#include <assert.h>

static const char missing[] = "NoString";

static const char* mock_lookup(void* manager, uint32_t id)
{
  const char* const* values = manager;
  return values[id == PHASE_MARKER ? 0 : 1];
}

int main(void)
{
  const char* values[] = {"ModStudio phase labels v1", "Fase de liga"};
  assert(!strcmp(phase_lookup(mock_lookup, values, PHASE_LEAGUE, missing), "Fase de liga"));
  values[1] = "\xe8\x81\x94\xe8\xb5\x9b\xe9\x98\xb6\xe6\xae\xb5";
  assert(phase_inline_length(phase_lookup(mock_lookup, values, PHASE_LEAGUE, missing)) == 12);
  values[1] = missing;
  assert(!phase_lookup(mock_lookup, values, PHASE_LEAGUE, missing));
  values[0] = "Existing mod";
  values[1] = "Unrelated string";
  assert(!phase_lookup(mock_lookup, values, PHASE_LEAGUE, missing));
  assert(!phase_game_text(PHASE_LEAGUE)); /* unrecognized executable */
  assert(phase_inline_length("123456789012345") == 15);
  assert(!phase_inline_length("1234567890123456"));
  assert(phase_localized_id((uint16_t)QR3_TEXT) == PHASE_TEXT(0x4606));
  assert(!phase_localized_id((uint16_t)LC_RULES_TEXT));
  assert(!phase_localized_id((uint16_t)KCT_TEXT));
  const uint32_t phases[] = {15, 0x4700, 16, 42};
  assert(fl26_swiss_phase_items(phases, 4) == 1 && g_phase_items[16] == 0);
  assert(fl26_swiss_lphase_name(30, "Explicit identity") == 1);
  assert(fl26_swiss_phase_binding(30, 0x4640));
  assert(!strcmp(zn_name(30), "Explicit identity"));
  assert(lpn_text(30) == LPN_TEXT0);
  assert(fl26_swiss_lphase_name(30, "Replacement name") == 1 && !g_znn[0].phase);
  puts("Phase lookup, language reload, storage bounds, fallback and identity checks passed");
  return 0;
}
