#pragma once
#include <stdint.h>

/* BobZ96 calendar helpers. Supply a total predicate, including out-of-year days. */
#ifndef JANELA_FIM
#error Define JANELA_FIM(day) before including this header
#endif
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
    if (JANELA_FIM(before)) before = -1;   /* HI-JANELA-DIA: never onto the transfer window's last day */
    if (JANELA_FIM(after)) after = -1;
    if (before >= earliest && before <= latest && brreg_day_available(busy, before, gap))
      return before;
    if (offset && after >= earliest && after <= latest && brreg_day_available(busy, after, gap))
      return after;
  }
  return -1;
}


typedef struct { uint16_t reg; uint32_t done_key; } draw_key;
static int draws_changed(uint64_t *seen, const draw_key *draws, int n, int capacity)
{
  if (!seen || !draws || n < 0 || n > capacity) return 0;
  uint64_t h = 0xcbf29ce484222325ull ^ (uint64_t)n;
  for (int i = 0; i < n; i++) {
    const draw_key* c = draws + i;
    h = (h ^ ((uint64_t)c->reg << 32 | c->done_key)) * 0x100000001b3ull;
  }

  if (h == *seen) return 0;
  *seen = h;
  return 1;
}
