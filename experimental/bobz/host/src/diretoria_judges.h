#define DJ_LEAGUE_RVA 0x1510280
#define DJ_D1_CALL    0x21a09f5
#define DJ_D3_CALL    0x21a140f
#define DJ_D3_CMP     0x21a142c
#define DJ_D3_YES     0x21a1436
#define DJ_D3_NO      0x21a1443
static const unsigned char DJ_D3_OLD[10] = { 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 };
typedef uint32_t (*dj_league_fn)(void* club, int* kind);
typedef int (*dj_slot_fn)(void* ctx, uint32_t club);

__declspec(dllexport) int fl26_brasil_dj_stub(unsigned char* t, uint64_t at, uint64_t yes, uint64_t no)
{
  int k = 0;
  t[k++] = 0x8b; t[k++] = 0x48; t[k++] = 0x04;
  t[k++] = 0x8d; t[k++] = 0x41; t[k++] = 0x01;
  t[k++] = 0xa9; *(uint32_t*)(t + k) = 0xfffffffeu; k += 4;
  t[k++] = 0x0f; t[k++] = 0x84; *(int32_t*)(t + k) = (int32_t)(no - (at + k + 4)); k += 4;
  t[k++] = 0x8d; t[k++] = 0x43; t[k++] = 0x05;
  t[k++] = 0x3b; t[k++] = 0xc8;
  t[k++] = 0x0f; t[k++] = 0x86; *(int32_t*)(t + k) = (int32_t)(no - (at + k + 4)); k += 4;
  t[k++] = 0xe9; *(int32_t*)(t + k) = (int32_t)(yes - (at + k + 4)); k += 4;
  return k;
}

static int dj_fmt_liga(const unsigned char* rec)
{
  uint32_t f = (*(const uint32_t*)(rec + 0x308) >> 23) & 0x3f;
  return f == 1 || f == 6 || f == 11 || f == 49;
}
static int dj_lista(const unsigned char* rec, uint32_t club)
{
  const uint32_t* c = (const uint32_t*)(rec + 0x170);
  for (uint32_t j = 0, n = *(const uint16_t*)(rec + 0x30a) & 0x7f; j < n; j++) if (c[j] == club) return 1;
  return 0;
}

static int dj_do_slot(const unsigned char* rec, int s, dj_slot_fn slot, void* ctx)
{
  const uint32_t* c = (const uint32_t*)(rec + 0x170);
  uint32_t n = 0, hits = 0;
  for (uint32_t j = 0, m = *(const uint16_t*)(rec + 0x30a) & 0x7f; j < m; j++) {
    if (c[j] == 0xffffffffu) continue;
    n++; hits += slot(ctx, c[j]) == s;
  }
  return n >= 2 && hits * 4 >= n * 3;
}

static uint16_t dj_pick(const unsigned char* regs, uint32_t n, uint32_t stride, uint32_t club, uint16_t first,
                        dj_slot_fn slot, void* ctx)
{
  if (!regs || first == 0xffff) return first;
  int s = slot(ctx, club);
  if (s <= 6 || s == 123 || s == 69 || s == 70 || s == 73) return first;
  const unsigned char* f = 0;
  for (uint32_t i = 0; i < n && !f; i++) if (*(const uint16_t*)(regs + (size_t)i * stride) == first) f = regs + (size_t)i * stride;
  if (f && dj_do_slot(f, s, slot, ctx)) return first;
  for (uint32_t i = 0; i < n; i++) {
    const unsigned char* rec = regs + (size_t)i * stride;
    if (rec == f || *(const uint16_t*)rec == 0xffff || !dj_fmt_liga(rec) || !dj_lista(rec, club)) continue;
    if (dj_do_slot(rec, s, slot, ctx)) return *(const uint16_t*)rec;
  }
  return first;
}

typedef struct { const uint32_t* v; int n; } dj_pares_t;
static int dj_slot_pares(void* ctx, uint32_t club)
{
  const dj_pares_t* p = (const dj_pares_t*)ctx;
  for (int i = 0; i < p->n; i++) if (p->v[2 * i] == club) return (int)p->v[2 * i + 1];
  return -1;
}
__declspec(dllexport) uint32_t fl26_brasil_dj_pick(const unsigned char* regs, uint32_t n, uint32_t stride, uint32_t club,
                                                   uint32_t first, const uint32_t* pares, int npares)
{
  dj_pares_t p = { pares, npares };
  return dj_pick(regs, n, stride, club, (uint16_t)first, dj_slot_pares, &p);
}

static const unsigned char* dj_regs(uint32_t* n)
{
  const unsigned char* code = (const unsigned char*)(uintptr_t)(g_base + 0x14bb070);
  if (code[0] != 0 /* offline */ || code[1] != 0 /* offline */ || code[6] != 0 /* offline */ || code[7] != 0 /* offline */ || code[8] != 0 /* offline */) return 0;
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  unsigned char* blk = o ? *(unsigned char**)(o + 0x48) : 0;
  if (!blk) return 0;
  *n = *(const uint32_t*)(blk + *(const int32_t*)(code + 2));
  return *n && *n <= 4096 ? blk + *(const int32_t*)(code + 9) : 0;
}
static int dj_slot_vivo(void* blk, uint32_t club) { return club_slot(blk, club); }
static uint32_t dj_league(void* club, int* kind)
{
  uint32_t r = ((dj_league_fn)(uintptr_t)(g_base + DJ_LEAGUE_RVA))(club, kind);
  if (!club || !kind || *kind) return r;
  static uint32_t cc, cf, cr; static int cd = -1;
  uint32_t c = *(uint32_t*)club; int d = today();
  if (c == cc && d == cd && (r & 0xffff) == cf) return cr;
  uint32_t n = 0;
  const unsigned char* regs = dj_regs(&n);
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  void* blk = o ? *(void**)(o + 0x48) : 0;
  uint16_t p = regs && blk ? dj_pick(regs, n, 0x314, c, (uint16_t)r, dj_slot_vivo, blk) : (uint16_t)r;
  static int said = 0;
  if (p != (uint16_t)r && said < 20) {
    said++;
    logf("fl26brasil: diretoria -- clube %08x julgado pela liga %u (o jogo dava %u)", c, (unsigned)p, (unsigned)(r & 0xffff));
  }
  cc = c; cd = d; cf = r & 0xffff; cr = (r & ~0xffffu) | p;
  return cr;
}

static int dj_install(uint64_t base)
{
  int bad = 0;
  unsigned char* s = (unsigned char*)(uintptr_t)(base + DJ_D3_CMP);
  unsigned char* t = memcmp(s, DJ_D3_OLD, sizeof DJ_D3_OLD) ? 0 : near_alloc(base);
  DWORD old;
  if (!t || !VirtualProtect(s, 10, PAGE_EXECUTE_READWRITE, &old)) bad |= 1;
  else {
    int k = fl26_brasil_dj_stub(t, (uint64_t)(uintptr_t)t, base + DJ_D3_YES, base + DJ_D3_NO);
    FlushInstructionCache(GetCurrentProcess(), t, (SIZE_T)k);
    s[0] = 0xe9; *(int32_t*)(s + 1) = (int32_t)((int64_t)(uintptr_t)t - (int64_t)(uintptr_t)(s + 5));
    for (int i = 5; i < 10; i++) s[i] = 0x90;
    VirtualProtect(s, 10, old, &old);
    FlushInstructionCache(GetCurrentProcess(), s, 10);
  }
  if (call_retarget(base, DJ_D1_CALL, DJ_LEAGUE_RVA, (void*)dj_league)) bad |= 2;
  if (call_retarget(base, DJ_D3_CALL, DJ_LEAGUE_RVA, (void*)dj_league)) bad |= 4;
  return bad;
}
