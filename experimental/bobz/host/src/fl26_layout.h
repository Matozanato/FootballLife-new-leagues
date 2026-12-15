#ifndef FL26_LAYOUT_H
#define FL26_LAYOUT_H

#include <stdint.h>
#include <string.h>

static inline unsigned fl26_slot_mask(const unsigned char* reader)
{
  static const unsigned char nine[] = {0,0,0,0,0,0,0,0,0,0,0,0,0};
  if (!memcmp(reader, nine, sizeof nine)) return 511;
  static const unsigned char legacy[] = {0,0,0,0,0,0,0,0,0};
  if (memcmp(reader, legacy, sizeof legacy)) return 0;
  return reader[9] == 0 /* offline */ ? 255 : reader[9] == 0 /* offline */ ? 127 : 0;
}

static inline unsigned fl26_club_slot(const unsigned char* team, unsigned mask)
{
  unsigned value = team[0x41c];
  if (mask == 511) value |= (unsigned)team[0x41b] << 8;
  return value & mask;
}

static inline void fl26_assign_slot(unsigned char* team, unsigned mask, unsigned slot)
{
  team[0x41c] = (unsigned char)((team[0x41c] & ~mask) | (slot & mask));
  if (mask == 511) team[0x41b] = (unsigned char)((slot >> 8) & 1);
}

static inline uint32_t fl26_layout_u32(uint64_t image, uint32_t rva)
{
  uint32_t value;
  memcpy(&value, (const void*)(uintptr_t)(image + rva), sizeof value);
  return value;
}

static inline uint32_t fl26_date_offset(uint64_t image, uint32_t fallback)
{
  if (!image) return fallback;
  uint32_t value = fl26_layout_u32(image, 0xed4e21);
  if (value >= 0x1000 && value < 0x8000000 &&
      value == fl26_layout_u32(image, 0xfd79f4) &&
      value == fl26_layout_u32(image, 0x126961d)) return value;
  return fallback;
}

static inline uint32_t fl26_regulation_rows(uint64_t image)
{
  if (!image) return 300;
  const unsigned char* init = (const unsigned char*)(uintptr_t)(image + 0x14b87dd);
  static const unsigned char mov_r14d[] = {0, 0};
  if (memcmp(init, mov_r14d, sizeof mov_r14d)) return 300;
  uint32_t value = fl26_layout_u32(image, 0x14b87df);
  return value >= 300 && value <= 2000 ? value : 300;
}

static inline int fl26_standings_dimensions(uint64_t image, uint32_t offset,
                                           unsigned* headers, unsigned* tables)
{
  if (offset == 0x3a2ef0) {
    static const unsigned char header_limit[] = {0,0,0,0,0,0};
    static const unsigned char table_limit[] = {0,0,0,0,0};
    if (!image || memcmp((const void*)(uintptr_t)(image + 0x14fd4e3), header_limit, sizeof header_limit) ||
        memcmp((const void*)(uintptr_t)(image + 0x158df83), table_limit, sizeof table_limit)) return 0;
    *headers = 1024;
    *tables = 3600;
    return 1;
  }
  if (offset < 100 * 0xb4 || offset > 255 * 0xb4 || offset % 0xb4) return 0;
  *headers = offset / 0xb4;
  unsigned available = (0x39a8f0 - offset) / 0x187c;
  *tables = available < 600 ? available : 600;
  return 1;
}

#endif
