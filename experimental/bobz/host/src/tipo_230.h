#ifndef TIPO_230_H
#define TIPO_230_H

static unsigned reg230_fix_table(unsigned char* tab, unsigned n)
{
  unsigned fixed = 0;
  for (unsigned i = 0; i < n; i++) {
    unsigned char* r = tab + (size_t)i * 0x314;
    uint32_t v = *(uint32_t*)(r + 0x230), cid = *(uint32_t*)(r + 0x80), kind = *(uint32_t*)(r + 0x84), nv = 0xffffffffu;
    if (v <= 1 || v == 4) continue;
    uint32_t cnt = (*(uint32_t*)(r + 0x308) >> 16) & 0x7f;
    if (cnt > 48) {
      static unsigned acima;
      if (acima++ < 16) logf("fl26swiss: reg230 -- reg %u (cid %u): count %u past 48, participant type %08x left (HI-REG-230 ALT-A)",
                             (unsigned)*(uint16_t*)r, (unsigned)cid, (unsigned)cnt, (unsigned)v);
      continue;
    }
    for (unsigned j = 0; j < n && nv == 0xffffffffu; j++) {
      uint32_t w = *(uint32_t*)(tab + (size_t)j * 0x314 + 0x230);
      if (j != i && *(uint32_t*)(tab + (size_t)j * 0x314 + 0x80) == cid && (w <= 1 || w == 4)) nv = w;
    }
    if (nv == 0xffffffffu && (kind == 1 || kind == 5 || kind == 6)) nv = 0;
    if (nv == 0xffffffffu) {
      static unsigned avisos;
      if (avisos++ < 16) logf("fl26swiss: reg230 -- reg %u (cid %u, kind %u): participant type %08x left (no rule) (HI-REG-230 ALT-A)",
                              (unsigned)*(uint16_t*)r, (unsigned)cid, (unsigned)kind, (unsigned)v);
      continue;
    }
    *(uint32_t*)(r + 0x230) = nv;
    fixed++;
    logf("fl26swiss: reg230 -- reg %u (cid %u): participant type %08x -> %u (HI-REG-230 ALT-A)",
         (unsigned)*(uint16_t*)r, (unsigned)cid, (unsigned)v, (unsigned)nv);
  }
  return fixed;
}

#ifndef RC_TEST
static void reg230_repair(void)
{
  const unsigned char* f = (const unsigned char*)(uintptr_t)(g_base + GETREC_RVA);
  if (!g_base || f[0x70] != 0x8b || f[0x71] != 0x81 || f[0x76] != 0x48 || f[0x77] != 0x8d || f[0x78] != 0x93) return;
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  unsigned char* blk = o ? *(unsigned char**)(o + 0x48) : 0;
  if (!blk) return;
  uint32_t n = *(uint32_t*)(blk + *(int32_t*)(f + 0x72));
  if (n && n <= 4000) reg230_fix_table(blk + *(int32_t*)(f + 0x79), n);
}
#endif
#endif
