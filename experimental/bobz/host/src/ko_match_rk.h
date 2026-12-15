#ifndef KO_MATCH_RK_H
#define KO_MATCH_RK_H
#ifndef KO_LOOKUP

static unsigned char* ko_lookup_raw(uint32_t id)
{
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  void* blk = o ? *(void**)(o + 0x48) : 0;
  return blk ? ((match_fn)(uintptr_t)(g_base + MATCH_RVA))(blk, id) : 0;
}
#define KO_LOOKUP(id) ko_lookup_raw(id)
#endif
static int ko_da_rodada(const unsigned char* m, uint16_t reg, uint32_t kind)
{
  return m && *(const uint16_t*)(m + 4) == reg && m[6] == (uint8_t)kind;
}
static unsigned char* ko_match_rk(uint16_t id, uint16_t reg, uint32_t kind)
{
  if (id == 0xffff) return 0;
  unsigned char* m = ko_match(id);
  if (ko_da_rodada(m, reg, kind)) return m;
  unsigned char* h = KO_LOOKUP((uint32_t)id + 0x10000u);
  if (h && (*(const uint32_t*)h & 0x1ffffu) == (uint32_t)id + 0x10000u && ko_da_rodada(h, reg, kind)) return h;
  return 0;
}
static unsigned char* ko_slot_match(unsigned char* rnd, int s, int leg)
{
  if (!rnd || s < 0 || s >= ko_slots(rnd) || leg < 0 || leg > 1) return 0;
  const uint16_t* ids = (const uint16_t*)(ko_slot(rnd, s) + 2);
  return ko_match_rk(ids[leg], *(const uint16_t*)rnd, *(const uint32_t*)(rnd + 0x204) >> 26);
}
#endif
