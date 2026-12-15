#define ID16_ALLOC_RVA 0x14bc710
#define ID16_RUIM 4096
typedef unsigned char* (*id16_alloc_fn)(unsigned char*);
static const uint32_t ID16_SITES[4] = { 0x13f4592, 0x13f56a6, 0x13f5a17, 0x13f6560 };
static int g_id16_on = 0;
static uint32_t g_id16_reg = 0xffffffffu;
static uint32_t g_id16_ruim[ID16_RUIM]; static unsigned g_id16_nruim;
static unsigned char* g_id16_fora[ID16_RUIM];
static uint32_t g_id16_postas, g_id16_feitas, g_id16_pedidos, g_id16_disse_postas, g_id16_disse_feitas;

static int id16_gemea(const unsigned char* mt, uint32_t cap, uint32_t i, uint32_t reg)
{
  uint32_t g = i ^ 0x10000u;
  if (g >= cap) return 0;
  const unsigned char* m = mt + (size_t)g * MATCH_STRIDE;
  return *(const uint32_t*)m == g && *(const uint16_t*)(m + 4) == reg;
}
unsigned char* id16_alloc(unsigned char* blk, uint64_t ret, const unsigned char* r15, const unsigned char* rsi,
                          uint64_t rbx, const unsigned char* sp)
{
  id16_alloc_fn orig = (id16_alloc_fn)(uintptr_t)(g_base + ID16_ALLOC_RVA);
  uint32_t reg = 0xffff;
  switch ((uint32_t)(ret - g_base)) {
    case 0x13f4597: reg = *(const uint16_t*)(sp + 0xb8); break;
    case 0x13f56ab: reg = *(const uint16_t*)r15; break;
    case 0x13f5a1c: reg = *(const uint16_t*)rsi; break;
    case 0x13f6565: reg = (uint16_t)rbx; break;
  }
  uint32_t cap = 0;
  unsigned char* mt = g_id16_on && reg != 0xffff ? br_matches(&cap) : 0;
  if (!mt) return orig(blk);
  g_id16_pedidos++;
  if (reg != g_id16_reg) { g_id16_reg = reg; g_id16_nruim = 0; }
  unsigned n = 0, k = 0;
  for (unsigned j = 0; j < g_id16_nruim; j++) {
    uint32_t i = g_id16_ruim[j];
    unsigned char* m = mt + (size_t)i * MATCH_STRIDE;
    if (*(const uint16_t*)m != 0xffff || !id16_gemea(mt, cap, i, reg)) continue;
    g_id16_ruim[k++] = i;
    *(uint32_t*)m = i;
    g_id16_fora[n++] = m;
  }
  g_id16_nruim = k;
  unsigned char* r;
  for (;;) {
    r = orig(blk);
    if (!r) break;
    uint32_t id = *(const uint32_t*)r;
    if (id >= cap || r != mt + (size_t)id * MATCH_STRIDE || !id16_gemea(mt, cap, id, reg)) break;
    if (n == ID16_RUIM) { g_id16_feitas++; break; }
    g_id16_fora[n++] = r;
    g_id16_postas++;
    if (g_id16_nruim < ID16_RUIM) g_id16_ruim[g_id16_nruim++] = id;
  }
  if (!r && n) { r = g_id16_fora[--n]; g_id16_feitas++; }
  for (unsigned j = 0; j < n; j++) *(uint32_t*)g_id16_fora[j] = 0xffff;
  return r;
}
__attribute__((naked)) void id16_alloc_handler(void)
{
  __asm__ volatile(
    "mov  (%rsp), %rdx\n"
    "mov  %r15, %r8\n"
    "mov  %rsi, %r9\n"
    "sub  $0x38, %rsp\n"
    "mov  %rbx, 0x20(%rsp)\n"
    "lea  0x40(%rsp), %rax\n"
    "mov  %rax, 0x28(%rsp)\n"
    "call id16_alloc\n"
    "add  $0x38, %rsp\n"
    "ret\n");
}

static void id16_log(void)
{
  if (g_id16_postas == g_id16_disse_postas && g_id16_feitas == g_id16_disse_feitas) return;
  logf("fl26swiss: ID16 -- %u new row(s) whose twin lives in the regulation not used; %u left as made (%u guarded "
       "allocation(s) in all)", g_id16_postas - g_id16_disse_postas, g_id16_feitas - g_id16_disse_feitas, g_id16_pedidos);
  g_id16_disse_postas = g_id16_postas; g_id16_disse_feitas = g_id16_feitas;
}
static void id16_install(uint64_t base)
{
  HMODULE me = 0;
  wchar_t p[MAX_PATH + 32];
  if (GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                         (LPCWSTR)(void*)id16_install, &me) && GetModuleFileNameW(me, p, MAX_PATH)) {
    wchar_t* barra = wcsrchr(p, L'\\');
    if (barra) {
      wcscpy(barra + 1, L"fl26brasil-id16.off");
      if (GetFileAttributesW(p) != INVALID_FILE_ATTRIBUTES) {
        logf("fl26brasil: ID16 -- allocation guard switched off (fl26brasil-id16.off)");
        return;
      }
    }
  }
  int rc[4], ok = 0;
  for (int k = 0; k < 4; k++) ok += (rc[k] = call_retarget(base, ID16_SITES[k], ID16_ALLOC_RVA, (void*)id16_alloc_handler)) == 0;
  g_id16_on = ok > 0;
  logf("fl26brasil: ID16 -- allocation guard on %d of 4 site(s) (%d %d %d %d)", ok, rc[0], rc[1], rc[2], rc[3]);
}
