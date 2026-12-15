#ifndef BRASIL_GRAO_PARA_H
#define BRASIL_GRAO_PARA_H

enum { BR_GRAO = 14, BR_GRAO_CID = 816, BR_PARA = 1001, BR_PARA_CID = 911,
       BR_PARA_FINALS = 824, BR_PARA_FINALS_CID = 960 };

static uint16_t br_grao_u16(const unsigned char* row)
{
  uint16_t value;
  memcpy(&value, row, sizeof value);
  return value;
}

static uint32_t br_grao_u32(const unsigned char* row)
{
  uint32_t value;
  memcpy(&value, row, sizeof value);
  return value;
}

static void br_grao_blank(unsigned char* out)
{
  static const char name[] = "Copa Gr\xc3\xa3o-Par\xc3\xa1";
  static const unsigned char tail[32] = {0};
  const uint16_t id = BR_GRAO;
  const uint32_t cid = BR_GRAO_CID, type = 3;
  memset(out, 0, REG_STRIDE);
  memcpy(out, &id, sizeof id);
  memcpy(out + 2, name, sizeof name);
  memset(out + 0x76, 0xff, 10);
  memcpy(out + 0x80, &cid, sizeof cid);
  memcpy(out + 0x84, &type, sizeof type);
  memset(out + 0x88, 0xff, 0x1a8);
  memset(out + 0x234, 0xff, 0xc0);
  memcpy(out + 0x2f4, tail, sizeof tail);
}

static int br_grao_insert(unsigned char* rows, uint32_t capacity)
{
  uint32_t pos = capacity, used = 0;
  int para = 0, finals = 0;
  uint16_t last = 0;
  for (uint32_t i = 0; i < capacity; i++) {
    const unsigned char* row = rows + (size_t)i * REG_STRIDE;
    uint16_t id = br_grao_u16(row);
    if (id == UINT16_MAX) continue;
    if (i != used || id <= last) return 0;
    if (id == BR_GRAO) return 0;
    if (id == BR_PARA || id == BR_PARA_FINALS) {
      unsigned region = (br_grao_u32(row + 0x30c) >> 7) & 63;
      uint32_t cid = br_grao_u32(row + 0x80);
      para |= id == BR_PARA && cid == BR_PARA_CID && region == 16;
      finals |= id == BR_PARA_FINALS && cid == BR_PARA_FINALS_CID && region == 16;
    }
    if (pos == capacity && id > BR_GRAO) pos = i;
    last = id;
    used++;
  }
  if (!para || !finals || used == capacity || pos >= used) return 0;
  unsigned char* row = rows + (size_t)pos * REG_STRIDE;
  memmove(row + REG_STRIDE, row, (size_t)(used - pos) * REG_STRIDE);
  br_grao_blank(row);
  return 1;
}

static int br_grao_legacy_enabled;

__declspec(dllexport) int fl26_join_br_grao_legacy(int enabled)
{
  if (enabled != 0) return -1;
  br_grao_legacy_enabled = enabled;
  return enabled;
}

static void br_grao_recount(unsigned char* block)
{
  if (!br_grao_legacy_enabled || !block || !g_live_date ||
      fl26_regulation_rows(g_base) != 2000 || !reg128_live()) return;
  const unsigned char* date = block + g_live_date;
  unsigned year = br_grao_u16(date);
  if (year < 2026 || year > 2100 || !date[2] || date[2] > 12 || !date[3] || date[3] > 31) return;

  const unsigned char* lookup = (const unsigned char*)(uintptr_t)(g_base + 0x14bb070);
  static const unsigned char lea[] = {@GAME_3192745_3@};
  static const unsigned char stride[] = {@GAME_11118969_7@};
  uint32_t offset = reg_off();
  if (memcmp(lookup, (unsigned char[]){@GAME_26468_2@}, 2) || memcmp(lookup + 6, lea, sizeof lea) ||
      br_grao_u32(lookup + 9) != offset || memcmp(lookup + 13, stride, sizeof stride)) return;
  if (br_grao_insert(block + offset, 2000))
    logf("Brazil: restored missing Grao-Para regulation 14 (competition 816) to the loaded career");
}

#endif
