#include "fl26swiss.c"

static unsigned char regulation[0x314];

static int emitted;

static void* acle_test_reg(void* block, uint16_t reg)
{
  return reg == *(uint16_t*)regulation ? regulation : NULL;
}

static void acle_test_emitted(void) { emitted++; }

static void acle_test_allocate(void* ctx)
{
  static cell_t cells[16][16];
  static vec_t rows[16], leg;
  memset(cells, 0xff, sizeof cells);
  for (int i = 0; i < 16; i++)
    rows[i] = (vec_t){(void*)cells[i], (void*)(cells[i]+16), (void*)(cells[i]+16)};
  leg = (vec_t){(void*)rows, (void*)(rows+16), (void*)(rows+16)};
  *(vec_t*)((unsigned char*)ctx + OFF_GRID) = (vec_t){(void*)&leg, (void*)(&leg+1), (void*)(&leg+1)};
}

__declspec(dllexport) int test_acle_emit(uint64_t base)
{
  g_base = base;
  g_acle = 1;
  emitted = 0;
  libq_abs_jmp((void*)(base+GETREC_RVA), (uintptr_t)acle_test_reg);
  libq_abs_jmp((void*)(base+FINDREC_RVA), (uintptr_t)acle_test_reg);
  libq_abs_jmp((void*)(base+GRID_RVA), (uintptr_t)acle_test_allocate);
  libq_abs_jmp((void*)(base+0x13f4430), (uintptr_t)acle_test_emitted);
  if (acle_install_emit(base)) return 1;
  uintptr_t site = base + 0x13f38ca;
  int32_t rel = *(int32_t*)site;
  if ((uint64_t)(base + 0x13f38ce + rel) == base + 0x13f4430) return 6;
  for (unsigned z = 0; z < 2; z++) {
    uint16_t reg = 1039 + 1024*z;
    *(uint16_t*)regulation = reg;
    regulation[0x30a] = 16;
    unsigned char ctx[256];
    memset(ctx, 0, sizeof ctx);
    uint32_t list[16];
    for (unsigned i = 0; i < 16; i++) {
      uint32_t club = (ACLE_OPEN[16*z+i] << 14) | (16*z + i);
      rec_clubs(regulation)[i] = list[15-i] = club;
    }
    *(vec_t*)(ctx+OFF_CLUBS) = (vec_t){(void*)list, (void*)(list+16), (void*)(list+16)};
    *(uint32_t*)(ctx+OFF_MATCHDAYS) = 15;
    *(uint32_t*)(ctx+OFF_LEGS) = 1;
    *(uint32_t*)(ctx+OFF_PADDED) = 16;
    acle_test_allocate(ctx);
    int before = emitted;
    ((void (*)(void*,uint16_t))(uintptr_t)(base + 0x13f38ce + rel))(ctx, reg);
    if (emitted - before != 1 || *(uint32_t*)(ctx+OFF_MATCHDAYS) != 8) return 2;
    unsigned used[8] = {0}, home[16] = {0}, played[16] = {0}, pairs = 0;
    for (unsigned i = 0; i < 16; i++) for (unsigned j = 0; j < 16; j++) {
      cell_t* c = cell_at(ctx, 0, i, j);
      if (!c || c->md >= 8) continue;
      if (ACLE_SOURCE[16*z+i] == ACLE_SOURCE[16*z+j]) return 3;
      used[c->md] |= (1u<<i) | (1u<<j);
      played[i]++;
      if (!c->side) home[i]++;
      pairs++;
    }
    if (pairs != 128) return 4;
    for (int i = 0; i < 8; i++) if (used[i] != 65535) return 4;
    for (int i = 0; i < 16; i++) if (home[i] != 4 || played[i] != 8) return 5;
  }
  return 0;
}