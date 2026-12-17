#ifndef FL26TEAMINDEX_H
#define FL26TEAMINDEX_H

#include <stdint.h>

static uint32_t team_index(const unsigned char* a, uint32_t n, uint32_t club)
{
  for (uint32_t i = club & 0x3fff; i < n; i += 0x4000)
    if (*(const uint32_t*)(a + i * TEAM_STRIDE) == club) return i;
  return n;
}

#endif
