/* fl26compcache's loading speed-ups based on LoadingFix by BobZ96 (Megapack Brasil), against the
 * game's own code: the sections of FL_2027.exe are mapped at the exe's own base (0x140000000), the
 * parts are installed on that image, and where a part replaces the game's code the game's code and
 * ours run on the same made-up data, every answer compared.
 *
 *   OPT_DB_NOSLEEP   both Sleep(1) become nops; any other bytes at either site and neither is touched
 *   OPT_TACTICS_BSEARCH  the game's std::sort on made-up vectors, then the cave run (its exits on two
 *                    pads) against the game's walk: sorted, few keys, one key, a vector the sort did
 *                    not see, a row whose key is not the one its element carries
 *
 *     zig cc -target x86_64-windows-gnu -O2 -Wl,--image-base=0x7ff500000000 -o test_compcache_lf.exe test_compcache_lf.c
 *     test_compcache_lf.exe <FL_2027.exe>     -> "... 0 differences", exit 0
 *
 * tools/test_compcache_lf.py builds and runs it.
 */
#include "fl26compcache.c"
#include <stdlib.h>
#include <stddef.h>

#define IMG     0x140000000ULL
#define SPAN    0x3d14000ULL             /* .trace, .rdata, .data (the code and the globals used) */
#define VA(x)   ((uint8_t*)(uintptr_t)(x))

static uint64_t rs = 0x9e3779b97f4a7c15ULL;
static uint32_t rnd(void) { rs ^= rs << 13; rs ^= rs >> 7; rs ^= rs << 17; return (uint32_t)(rs >> 11); }
static int diffs, checks;
#define CHECK(c, ...) do { checks++; if (!(c)) { diffs++; if (diffs < 40) { printf("DIFF %s:%d: ", __FILE__, __LINE__); printf(__VA_ARGS__); printf("\n"); } } } while (0)

static IMAGE_SECTION_HEADER g_sh[96];
static int g_ns;
static char* g_path;

static int map_exe(const char* path)
{
  FILE* f = fopen(path, "rb");
  if (!f) return 0;
  IMAGE_DOS_HEADER dos; IMAGE_NT_HEADERS64 nt;
  if (fread(&dos, sizeof dos, 1, f) != 1) return 0;
  fseek(f, dos.e_lfanew, SEEK_SET);
  if (fread(&nt, sizeof nt, 1, f) != 1 || nt.OptionalHeader.ImageBase != IMG) return 0;
  g_ns = nt.FileHeader.NumberOfSections;
  if (g_ns > 96) return 0;
  fseek(f, dos.e_lfanew + offsetof(IMAGE_NT_HEADERS64, OptionalHeader) + nt.FileHeader.SizeOfOptionalHeader, SEEK_SET);
  if (fread(g_sh, sizeof g_sh[0], g_ns, f) != (size_t)g_ns) return 0;
  uint8_t* m = VirtualAlloc((void*)(uintptr_t)IMG, SPAN, MEM_RESERVE | MEM_COMMIT, PAGE_EXECUTE_READWRITE);
  if (m != VA(IMG)) { printf("cannot map at 0x140000000 (%p)\n", m); return -1; }
  fclose(f);
  return 1;
}

/* the sections again, as the file has them: every part starts from the game's own bytes */
static void load_sections(void)
{
  FILE* f = fopen(g_path, "rb");
  uint8_t* m = VA(IMG);
  for (int i = 0; i < g_ns; i++) {
    uint64_t va = g_sh[i].VirtualAddress, vs = g_sh[i].Misc.VirtualSize, raw = g_sh[i].SizeOfRawData;
    if (va + (vs > raw ? vs : raw) > SPAN) continue;
    memset(m + va, 0, vs > raw ? vs : raw);
    fseek(f, g_sh[i].PointerToRawData, SEEK_SET);
    if (fread(m + va, 1, raw < vs ? raw : vs, f) != (raw < vs ? raw : vs)) { printf("read failed\n"); exit(3); }
  }
  fclose(f);
  /* the exe is packed: its import slots are filled when the game starts.  The one the game's code
     run here calls, memmove of std::sort's insertion sort (call [rip] at 0x1414e7119), is set here */
  uint8_t* c = VA(0x1414e7119);
  if (c[0] == 0xff && c[1] == 0x15) *(void**)(c + 6 + *(int32_t*)(c + 2)) = (void*)memmove;
}

static int log_has(const char* want)
{
  return strstr(g_log, want) != 0;
}

/* ---- OPT_DB_NOSLEEP ---- */
static void t_nosleep(void)
{
  static const unsigned char NOP11[11] = { 0x66, 0x0f, 0x1f, 0x84, 0x00, 0x00, 0x00, 0x00, 0x00, 0x66, 0x90 };
  load_sections();
  CHECK(!memcmp(VA(IMG + NOSLEEP1), NOSLEEP1_B, 11) && !memcmp(VA(IMG + NOSLEEP2), NOSLEEP2_B, 11),
        "nosleep: the exe's bytes are not the two Sleep(1) calls LoadingFix found");
  g_log_len = 0; g_log[0] = 0;
  g_opts = OPT_DB_NOSLEEP;
  lf_install(IMG);
  CHECK(!memcmp(VA(IMG + NOSLEEP1), NOP11, 11) && !memcmp(VA(IMG + NOSLEEP2), NOP11, 11), "nosleep: the sites are not nops");
  CHECK(log_has("OPT_DB_NOSLEEP: the two Sleep(1)"), "nosleep: no log line");
  /* the bytes around them untouched */
  load_sections();
  unsigned char before[64], after[64];
  memcpy(before, VA(IMG + NOSLEEP1 - 32), 64);
  lf_install(IMG);
  memcpy(after, VA(IMG + NOSLEEP1 - 32), 64);
  CHECK(!memcmp(before, after, 32) && !memcmp(before + 43, after + 43, 21), "nosleep: bytes beside 0x1414f6213 changed");
  /* another sleep length / another slot at either site: nothing written at either */
  for (int k = 0; k < 2; k++) {
    load_sections();
    VA(IMG + (k ? NOSLEEP2 : NOSLEEP1))[k ? 1 : 7] ^= 0x02;
    memcpy(before, VA(IMG + NOSLEEP1), 11); memcpy(before + 11, VA(IMG + NOSLEEP2), 11);
    g_log_len = 0; g_log[0] = 0;
    lf_install(IMG);
    CHECK(!memcmp(before, VA(IMG + NOSLEEP1), 11) && !memcmp(before + 11, VA(IMG + NOSLEEP2), 11),
          "nosleep: site %d changed, yet bytes were written", k);
    CHECK(log_has("OPT_DB_NOSLEEP left as the game has it (not the bytes expected)"), "nosleep: no refusal line");
  }
  /* off: nothing */
  load_sections();
  g_opts = 0;
  lf_install(IMG);
  CHECK(!memcmp(VA(IMG + NOSLEEP1), NOSLEEP1_B, 11), "nosleep: written while off");
  g_opts = OPT_ALL;
}

/* ---- running a cave: the registers in, the game's code it jumps back to replaced by two pads ----
 * cave_run(s, cave): the callee-saved registers kept, rsp as a game function body has it (16-byte
 * aligned), dword [rsp+50h] = s->r14in, the registers from s, then jmp cave.  pad_back / pad_empty
 * write every register to s and return. */
typedef struct {
  uint64_t rdi, r13, r12, r9, r10, r11, r8, rdx, rcx, r14in;      /* 0 .. 72 */
  uint8_t xin[96];                                                /* 80: xmm0-5 */
  uint64_t rbx, r14, ocx, odx, o8, o9, o10, o11, rsp, which;      /* 176 .. 248 */
  uint8_t xout[96];                                               /* 256 */
  uint64_t rsp_in;                                                /* 352 */
  uint64_t rbp, orbp;                                             /* 360, 368 */
  uint64_t orsi, key70, rsi, r14w;                                /* 376: out rsi; in: [rsp+70h], rsi, r14 */
  uint64_t key68, raxin;                                          /* 408: in [rsp+68h], rax */
  uint64_t r15in, q60;                                            /* 424: in r15, [rsp+60h] */
} regs_t;
void cave_run(regs_t* s, void* cave);
void pad_back(void);
void pad_empty(void);
__attribute__((used)) regs_t* volatile g_rs;
__attribute__((used)) uint64_t volatile g_jt, g_orax;
__asm__(
  ".intel_syntax noprefix\n"
  ".globl cave_run\n"
  "cave_run:\n"
  "  push rbx\n push rbp\n push rdi\n push rsi\n push r12\n push r13\n push r14\n push r15\n"
  "  sub rsp, 0xa8\n"
  "  mov [rcx + 352], rsp\n"
  "  mov eax, [rcx + 72]\n mov [rsp + 0x50], eax\n"
  "  mov rax, [rcx + 384]\n mov [rsp + 0x70], rax\n"
  "  mov rax, [rcx + 408]\n mov [rsp + 0x68], rax\n"
  "  mov rax, [rcx + 432]\n mov [rsp + 0x60], rax\n mov r15, [rcx + 424]\n"
  "  mov rbp, [rcx + 360]\n mov rsi, [rcx + 392]\n mov r14, [rcx + 400]\n"
  "  movdqu xmm0, [rcx + 80]\n movdqu xmm1, [rcx + 96]\n movdqu xmm2, [rcx + 112]\n"
  "  movdqu xmm3, [rcx + 128]\n movdqu xmm4, [rcx + 144]\n movdqu xmm5, [rcx + 160]\n"
  "  mov rdi, [rcx]\n mov r13, [rcx + 8]\n mov r12, [rcx + 16]\n mov r9, [rcx + 24]\n mov r10, [rcx + 32]\n"
  "  mov r11, [rcx + 40]\n mov r8, [rcx + 48]\n mov [rip + g_jt], rdx\n mov rdx, [rcx + 56]\n mov rax, [rcx + 416]\n"
  "  mov [rip + g_rs], rcx\n"
  "  mov rcx, [rcx + 64]\n"
  "  jmp qword ptr [rip + g_jt]\n"
  ".globl pad_back\n"
  "pad_back:\n"
  "  push 1\n jmp pad_common\n"
  ".globl pad_empty\n"
  "pad_empty:\n"
  "  push 2\n"
  "pad_common:\n"
  "  mov [rip + g_orax], rax\n"
  "  mov rax, [rip + g_rs]\n"
  "  pop qword ptr [rax + 248]\n"
  "  mov [rax + 176], rbx\n mov [rax + 184], r14\n mov [rax + 192], rcx\n mov [rax + 200], rdx\n"
  "  mov [rax + 208], r8\n mov [rax + 216], r9\n mov [rax + 224], r10\n mov [rax + 232], r11\n mov [rax + 240], rsp\n"
  "  mov [rax + 368], rbp\n mov [rax + 376], rsi\n"
  "  movdqu [rax + 256], xmm0\n movdqu [rax + 272], xmm1\n movdqu [rax + 288], xmm2\n"
  "  movdqu [rax + 304], xmm3\n movdqu [rax + 320], xmm4\n movdqu [rax + 336], xmm5\n"
  "  mov rsp, [rax + 352]\n"
  "  add rsp, 0xa8\n"
  "  pop r15\n pop r14\n pop r13\n pop r12\n pop rsi\n pop rdi\n pop rbp\n pop rbx\n"
  "  ret\n"
  ".att_syntax\n");

static void regs_fill(regs_t* s)
{
  memset(s, 0, sizeof *s);
  s->r9 = 0x9999000000000009ULL ^ rnd(); s->r10 = 0x1010101010101010ULL ^ rnd(); s->r11 = 0x1111000000000011ULL ^ rnd();
  s->r8 = 0x8888000000000008ULL ^ rnd(); s->rdx = 0xdddd00000000000dULL ^ rnd(); s->rcx = 0xcccc00000000000cULL ^ rnd();
  s->r14in = rnd();
  for (int i = 0; i < 96; i++) s->xin[i] = (uint8_t)rnd();
}

/* the volatile registers the cave must keep */
static int regs_kept(const regs_t* s)
{
  return s->ocx == s->rcx && s->odx == s->rdx && s->o8 == s->r8 && s->o9 == s->r9 && s->o10 == s->r10 &&
         s->o11 == s->r11 && !memcmp(s->xin, s->xout, 96) && s->rsp == s->rsp_in;
}

/* ---- OPT_TACTICS_BSEARCH ---- */
typedef struct { uint32_t key, b4, b8; } trec_t;               /* the 12-byte records */
static trec_t trecs[4096];
static uint8_t* tvec;                                          /* 16-byte elements */

/* the vector as 0x1414f5850 builds it from n records */
static void tac_build(int n)
{
  for (int i = 0; i < n; i++) {
    trec_t* r = &trecs[i];
    uint8_t* el = tvec + (uint64_t)i * 16;
    *(trec_t**)el = r;
    uint64_t packed = ((uint64_t)r->key << 32) | ((uint64_t)((r->b8 >> 20) & 3) << 16) | ((r->b8 >> 16) & 0xf);
    *(uint64_t*)(el + 8) = packed;
  }
}

static uint64_t tac_model(uint8_t* b, uint8_t* e, uint32_t key)   /* where the game's walk stops */
{
  uint8_t* p = b;
  for (; p < e; p += 16) if (**(uint32_t**)p >= key) return (uint64_t)(uintptr_t)p;
  return (uint64_t)(uintptr_t)(e - 16);
}

static uint64_t tac_n_q, tac_n_vec;
static void tac_ask(unsigned char* cave, uint8_t* b, uint8_t* e, uint32_t key, const char* what)
{
  regs_t s; regs_fill(&s);
  s.rdi = (uint64_t)(uintptr_t)b; s.r13 = (uint64_t)(uintptr_t)e; s.r12 = 0xabcd000000000000ULL | key;
  cave_run(&s, cave);
  tac_n_q++;
  CHECK(regs_kept(&s), "tactics %s: a volatile register or rsp not kept", what);
  CHECK(s.r14 == (uint32_t)s.r14in || b == e, "tactics %s: r14d is not [rsp+50h]", what);
  if (b == e) {
    CHECK(s.which == 2 && s.rbx == s.rdi, "tactics %s: the empty vector does not take the game's branch", what);
    return;
  }
  CHECK(s.which == 1, "tactics %s: not back at the loop", what);
  uint64_t want = tac_model(b, e, key);
  CHECK(s.rbx == want, "tactics %s: n %lld key %u: element %lld, the game's walk %lld", what, (long long)((e - b) / 16), key,
        (long long)((s.rbx - (uint64_t)(uintptr_t)b) / 16), (long long)((want - (uint64_t)(uintptr_t)b) / 16));
}

static void tac_round(unsigned char* cave, int n, int kind)
{
  /* kind 0 random keys, 1 few distinct keys, 2 all equal, 3 keys rising by gaps */
  for (int i = 0; i < n; i++) {
    trecs[i].key = kind == 0 ? rnd() % 5000 : kind == 1 ? rnd() % 7 * 100 : kind == 2 ? 42 : (uint32_t)i * 3 + rnd() % 2;
    trecs[i].b4 = rnd(); trecs[i].b8 = rnd();
  }
  tac_build(n);
  uint8_t pred = 0;
  uint8_t* b = tvec, * e = tvec + (uint64_t)n * 16;
  tac_sorted((uint64_t)(uintptr_t)b, (uint64_t)(uintptr_t)e, (uint64_t)n, (uint64_t)(uintptr_t)&pred);   /* the game's sort */
  tac_n_vec++;
  for (int i = 1; i < n; i++)
    CHECK(*(uint64_t*)(b + i * 16 + 8) >= *(uint64_t*)(b + (i - 1) * 16 + 8), "tactics: the game's sort left the vector unsorted");
  uint32_t maxk = 0;
  for (int i = 0; i < n; i++) if (trecs[i].key > maxk) maxk = trecs[i].key;
  for (int q = 0; q < 40; q++) {
    uint32_t key = q == 0 ? 0 : q == 1 ? maxk : q == 2 ? maxk + 1 : q == 3 ? 0xffffffffu :
                   q < 20 && n ? **(uint32_t**)(b + (rnd() % n) * 16) : rnd() % (maxk + 2);
    tac_ask(cave, b, e, key, "sorted by the game");
  }
  if (n < 2) return;
  /* The game writes neither the vector nor the rows between its sort and the walk (after
     0x1414f59af the vector's fields are only read until it is freed, and the rows are the
     database's table 0x18 from 0x14125f290), so a vector changed after the sort is not a case
     here.  Cases that are: a vector the sort did not see, and a vector whose rows' keys are not
     the keys its elements carry when the sort runs (the check after the sort sends it to the walk). */
  for (int q = 0; q < 10; q++) tac_ask(cave, b + 16, e, rnd() % (maxk + 2), "a vector the sort did not see");
  for (int q = 0; q < 10; q++) tac_ask(cave, b, e - 16, rnd() % (maxk + 2), "a vector the sort did not see (end)");
  LONG64 uns = g_tac_unsorted;
  tac_build(n);
  trec_t* r = &trecs[rnd() % n];
  r->key = r->key + 1 + rnd() % 50;                          /* the row no longer the key its element carries */
  tac_sorted((uint64_t)(uintptr_t)b, (uint64_t)(uintptr_t)e, (uint64_t)n, (uint64_t)(uintptr_t)&pred);
  CHECK(g_tac_unsorted == uns + 1, "tactics: a row's key unlike its element's not noticed after the sort");
  for (int q = 0; q < 20; q++) tac_ask(cave, b, e, q < 5 ? r->key : rnd() % (maxk + 60), "a row's key unlike its element's");
  g_tac_unsorted = uns;
}

static void t_tactics(void)
{
  load_sections();
  g_log_len = 0; g_log[0] = 0;
  /* the install on the game's code */
  g_opts = OPT_TACTICS_BSEARCH;
  lf_install(IMG);
  CHECK(log_has("OPT_TACTICS_BSEARCH: the walk"), "tactics: not installed:\n%s", g_log);
  uint8_t* site = VA(IMG + TAC_SITE);
  CHECK(site[0] == 0xe9 && site[5] == 0x90 && site[16] == 0x90 && !memcmp(site + 17, TAC_B + 17, 12), "tactics: the site is not our jump");
  unsigned char* gc = (unsigned char*)(uintptr_t)(IMG + TAC_SITE + 5 + *(int32_t*)(site + 1));
  CHECK(VA(IMG + TAC_SORT_AT)[0] == 0xe8 && !is_call_to(IMG + TAC_SORT_AT, IMG + TAC_SORT), "tactics: the sort's call not redirected");
  unsigned char ref[192]; int rn = tac_cave(ref, IMG + TAC_LOOP, IMG + TAC_EMPTY);
  CHECK(!memcmp(gc, ref, rn), "tactics: the cave written is not tac_cave's");
  /* the cave against the game's walk, with the exits on the two pads */
  unsigned char* cave = VirtualAlloc(0, 0x1000, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
  tac_cave(cave, (uint64_t)(uintptr_t)pad_back, (uint64_t)(uintptr_t)pad_empty);
  tvec = malloc(4096 * 16);
  for (int k = 0; k < 4; k++) tac_ask(cave, tvec, tvec, rnd(), "empty");
  printf("tactics: the empty vector through the cave\n");
  static const int NS[] = { 1, 2, 3, 16, 17, 100, 1000, 4096 };
  for (int w = 0; w < 160; w++) tac_round(cave, NS[w % 8], (w / 8) % 4);
  CHECK(g_tac_bs > 0 && g_tac_unsorted == 0, "tactics: %lld binary searches, %lld vectors not in order after the game's sort",
        (long long)g_tac_bs, (long long)g_tac_unsorted);
  /* another thread: its own verdict, none -> the walk */
  printf("tactics: %llu vectors sorted by the game's std::sort, %llu questions through the cave, %lld by binary search\n",
         (unsigned long long)tac_n_vec, (unsigned long long)tac_n_q, (long long)g_tac_bs);
  /* refusals: any byte of the checked ones */
  static const uint64_t BAD[] = { TAC_SITE + 3, TAC_SITE + 13, TAC_LOOP + 9, TAC_EMPTY, TAC_SORT_AT + 2, TAC_SORT_AT - 6 };
  for (size_t k = 0; k < sizeof BAD / sizeof BAD[0]; k++) {
    load_sections();
    VA(IMG + BAD[k])[0] ^= 0x10;
    unsigned char b1[29], b2[5];
    memcpy(b1, VA(IMG + TAC_SITE), 29); memcpy(b2, VA(IMG + TAC_SORT_AT), 5);
    g_log_len = 0; g_log[0] = 0;
    lf_install(IMG);
    CHECK(!memcmp(b1, VA(IMG + TAC_SITE), 29) && !memcmp(b2, VA(IMG + TAC_SORT_AT), 5), "tactics: 0x%llx changed, yet written",
          (unsigned long long)(IMG + BAD[k]));
    CHECK(log_has("OPT_TACTICS_BSEARCH left as the game has it (not the bytes expected)"), "tactics: no refusal line");
  }
  g_opts = OPT_ALL;
}

/* ---- OPT_PLAYER_LOOP_PREINDEX ----
 * The walk 0x141568f1d .. 0x141569056 runs for real on a made-up block; the three functions it
 * calls are stand-ins (entries jumping to C): the lookup (id -> made-up competition or none), the
 * list (the competition's qwords for the tag asked) and the game's free.  The same three serve our
 * index, so both answer from the same lists. */
#define P_BLK     0x1c00000
#define PN 160
typedef struct { uint32_t n; uint32_t tag[PN]; uint64_t key[PN]; } pcomp_t;
static uint8_t* pblk, * pblk2;
static pcomp_t* pobj[65536];
static pcomp_t* pcomps;
static uint64_t p_looks, p_lists, p_frees, p_bad_free, p_mem;
static uint64_t pool[48];
static uint64_t st_look(uint64_t id) { p_looks++; return (uint64_t)(uintptr_t)pobj[(uint16_t)id]; }
static void st_list(uint64_t obj, uint32_t* tag, plb_vec_t* v)
{
  p_lists++;
  pcomp_t* c = (pcomp_t*)(uintptr_t)obj;
  uint64_t* b = malloc(8 * PN + 8), * e = b;
  for (uint32_t j = 0; j < c->n; j++) if (c->tag[j] == *tag) *e++ = c->key[j];
  if (e == b) { free(b); b = e = 0; } else p_mem++;     /* an empty list: no memory, nothing to free */
  v->b = b; v->e = e; v->cap = e;
}
static void st_free(uint32_t* two, void* p) { p_frees++; if (*two != 2) p_bad_free++; free(p); }

static void put_abs(uint64_t va, void* to) { jmp_abs(VA(va), 0, (uint64_t)(uintptr_t)to); }

static int32_t P_COUNT = 0xd0bcf4, P_REGS = 0xc12e9c, P_BLANK = 0xd0b77c;
static uint32_t P_CAP = 0x12c;
static uint8_t* prec(uint8_t* blk, uint32_t i) { return i < P_CAP ? blk + P_REGS + (uint64_t)i * REC : blk + P_BLANK; }

static uint64_t pkey(void)
{
  uint64_t k = pool[rnd() % 48];
  if (rnd() % 3 == 0) k ^= (uint64_t)(rnd() & 0xffff) << 16;   /* bits the comparison does not look at */
  return k;
}

static void pworld(uint8_t* blk, uint32_t count, int distinct)
{
  *(uint32_t*)(blk + P_COUNT) = count;
  memset(pobj, 0, sizeof pobj);
  uint32_t nc = 0;
  for (uint32_t i = 0; i <= P_CAP && i <= count; i++) {
    uint8_t* r = i < P_CAP ? prec(blk, i) : blk + P_BLANK;
    uint16_t id = distinct ? (uint16_t)(1 + i) : rnd() % 9 == 0 ? 0xffff : (uint16_t)(1 + rnd() % 4000);
    uint32_t kinds[6] = { 1, 1, 5, 5, 2, 0 };
    *(uint16_t*)r = id;
    *(uint32_t*)(r + 0x84) = distinct ? 5 : kinds[rnd() % 6];
    *(uint16_t*)(r + 0x76) = rnd() % 3 ? 0xffff : (uint16_t)rnd();
    if (id != 0xffff && !pobj[id] && (distinct || rnd() % 5)) {
      pcomp_t* c = &pcomps[nc++];
      c->n = distinct ? PN : rnd() % 93;
      for (uint32_t j = 0; j < c->n; j++) {
        c->tag[j] = rnd() % 4 ? 0 : 1 + rnd() % 3;
        c->key[j] = distinct ? ((uint64_t)(1 + nc) << 32) | j | ((uint64_t)rnd() << 48) : pkey();
        if (distinct) c->tag[j] = 0;
      }
      pobj[id] = c;
    }
  }
}

static unsigned char plb_orig[15], plb_ours[15];
static uint64_t p_q;
static uint32_t pscore(uint8_t* blk, uint64_t key, uint32_t esi, int ours, uint64_t r14)
{
  memcpy(VA(IMG + PLB_SITE), ours ? plb_ours : plb_orig, 15);
  regs_t s; regs_fill(&s);
  s.rbp = (uint64_t)(uintptr_t)blk; s.key70 = key; s.rsi = esi; s.r14w = r14;
  cave_run(&s, VA(IMG + PLB_SITE));
  CHECK(s.which == 1 && s.rsp == s.rsp_in && s.orbp == s.rbp, "preindex: the walk did not end at the score's tail");
  return (uint32_t)s.orsi;
}

static void pask(uint8_t* blk, uint64_t key, const char* what)
{
  uint32_t esi = rnd() % 4 ? 0 : rnd();
  uint64_t lists = p_mem, frees = p_frees;
  uint32_t g = pscore(blk, key, esi, 0, 0);
  uint64_t f0 = g_plb_fast;
  uint32_t o = pscore(blk, key, esi, 1, 0);
  p_q++;
  CHECK(o == g, "preindex %s: key %016llx: score %u, the game's %u", what, (unsigned long long)key, o, g);
  CHECK(p_mem - lists == p_frees - frees, "preindex %s: %llu lists with memory, %llu frees", what,
        (unsigned long long)(p_mem - lists), (unsigned long long)(p_frees - frees));
  (void)f0;
}

static void t_preindex(void)
{
  load_sections();
  pblk = VirtualAlloc(0, P_BLK, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
  pblk2 = VirtualAlloc(0, P_BLK, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
  pcomps = calloc(4000, sizeof(pcomp_t));
  for (int i = 0; i < 48; i++)
    pool[i] = i < 8 ? (uint64_t)(rnd() & 0xffff) : ((uint64_t)(1 + rnd() % 6) << 32) | (rnd() % 5);
  memcpy(plb_orig, VA(IMG + PLB_SITE), 15);
  g_log_len = 0; g_log[0] = 0;
  g_opts = OPT_PLAYER_LOOP_PREINDEX;
  int r = fl26_compcache_install(IMG);
  CHECK(r == 0 && log_has("OPT_PLAYER_LOOP_PREINDEX: in the player loop"), "preindex: not installed (%d):\n%s", r, g_log);
  memcpy(plb_ours, VA(IMG + PLB_SITE), 15);
  CHECK(plb_ours[0] == 0xe9 && plb_ours[14] == 0x90, "preindex: the site is not our jump");
  /* the three calls to stand-ins, the score's tail to the pad */
  put_abs(IMG + LOOKUP_FN, (void*)st_look);
  put_abs(IMG + PLB_LIST, (void*)st_list);
  put_abs(IMG + LOT_FREE, (void*)st_free);
  put_abs(IMG + PLB_END, (void*)pad_back);
  /* the lookup's call goes through cached_lookup (installed above): in the loop's scope it keeps answers */
  for (int w = 0; w < 120; w++) {
    uint32_t count = w % 6 == 0 ? 0 : w % 6 == 1 ? P_CAP + 1 + rnd() % 5 : rnd() % (P_CAP + 1);
    pworld(pblk, count, 0);
    memset(g_ok, 0, sizeof g_ok);
    /* in the loop's scope, a new loop */
    g_scope = GetCurrentThreadId();
    InterlockedIncrement(&g_plb_gen);
    uint64_t fast0 = g_plb_fast;
    for (int q = 0; q < 30; q++) pask(pblk, q < 25 ? pkey() : ((uint64_t)rnd() << 32) | rnd(), "in the loop");
    CHECK(g_plb_fast - fast0 == 30, "preindex: %llu of 30 scores from the index", (unsigned long long)(g_plb_fast - fast0));
    /* the count changed in the loop, another block: the game's walk (r14 is the function's 0 throughout; the walk breaks without it) */
    fast0 = g_plb_fast;
    if (count) {
      *(uint32_t*)(pblk + P_COUNT) = count - 1;
      for (int q = 0; q < 5; q++) pask(pblk, pkey(), "the count changed in the loop");
      *(uint32_t*)(pblk + P_COUNT) = count;
    }
    memcpy(pblk2 + P_COUNT, pblk + P_COUNT, 4);
    for (uint32_t i = 0; i <= P_CAP; i++) memcpy(prec(pblk2, i), prec(pblk, i), REC);
    *(uint16_t*)prec(pblk2, 0) = 0xffff;
    for (int q = 0; q < 5; q++) pask(pblk2, pkey(), "another block in the loop");
    CHECK(g_plb_fast == fast0, "preindex: answered from the index for another block or count");
    /* outside the loop: the game's walk */
    g_scope = 0;
    for (int q = 0; q < 5; q++) pask(pblk, pkey(), "outside the loop");
    CHECK(g_plb_fast == fast0, "preindex: answered from the index outside the loop");
    /* the world changes between two loops: the next loop has its own index */
    pworld(pblk, count, 0);
    memset(g_ok, 0, sizeof g_ok);
    g_scope = GetCurrentThreadId();
    InterlockedIncrement(&g_plb_gen);
    for (int q = 0; q < 10; q++) pask(pblk, pkey(), "the next loop, another world");
    g_scope = 0;
  }
  /* the layout fl26caps leaves: COUNT, CAP, the blank record and REGS elsewhere (before the install, as in the pack) */
  load_sections();
  {
    uint8_t* e = VA(IMG);
    P_COUNT = 0x1b00000; P_REGS = 0x100; P_BLANK = 0x1a00000; P_CAP = 2000;
    *(int32_t*)(e + PLB_SITE + 5) = P_COUNT; *(int32_t*)(e + PLB_SITE + PLB_RECNT) = P_COUNT;
    *(uint32_t*)(e + 0x1568f34) = P_CAP; *(int32_t*)(e + 0x1568f3d) = P_BLANK; *(int32_t*)(e + 0x1568f4f) = P_REGS;
    memcpy(plb_orig, VA(IMG + PLB_SITE), 15);
    g_log_len = 0; g_log[0] = 0;
    r = fl26_compcache_install(IMG);
    CHECK(r == 0 && log_has("OPT_PLAYER_LOOP_PREINDEX: in the player loop"), "preindex: not installed on the caps layout:\n%s", g_log);
    memcpy(plb_ours, VA(IMG + PLB_SITE), 15);
    put_abs(IMG + LOOKUP_FN, (void*)st_look); put_abs(IMG + PLB_LIST, (void*)st_list);
    put_abs(IMG + LOT_FREE, (void*)st_free); put_abs(IMG + PLB_END, (void*)pad_back);
    for (int w = 0; w < 12; w++) {
      uint32_t count = w % 3 == 0 ? P_CAP + 3 : 1 + rnd() % P_CAP;
      pworld(pblk, count, 0);
      memset(g_ok, 0, sizeof g_ok);
      g_scope = GetCurrentThreadId();
      InterlockedIncrement(&g_plb_gen);
      uint64_t fast0 = g_plb_fast;
      for (int q = 0; q < 20; q++) pask(pblk, pkey(), "caps layout");
      CHECK(g_plb_fast - fast0 == 20, "preindex: caps layout, %llu of 20 from the index", (unsigned long long)(g_plb_fast - fast0));
      g_scope = 0;
    }
    /* more keys than the index holds: 2000 competitions of 160 different keys and the blank one -> the game's walk */
    pworld(pblk, P_CAP, 1);
    memset(g_ok, 0, sizeof g_ok);
    g_scope = GetCurrentThreadId();
    InterlockedIncrement(&g_plb_gen);
    uint64_t fast0 = g_plb_fast;
    for (int q = 0; q < 4; q++) pask(pblk, pcomps[rnd() % 100].key[rnd() % PN], "more keys than the index holds");
    printf("preindex: %u keys in 2000 lists, %s\n", g_plb_used, g_plb_ok ? "the index used" : "too many for the index: the game's walk");
    CHECK(!g_plb_ok && g_plb_fast == fast0, "preindex: an index past its size used");
    g_scope = 0;
    P_COUNT = 0xd0bcf4; P_REGS = 0xc12e9c; P_BLANK = 0xd0b77c; P_CAP = 0x12c;
  }
  CHECK(p_bad_free == 0, "preindex: a vector freed without the game's pool number 2");
  printf("preindex: %llu club scores compared (the game's walk and ours), lookups %llu, lists %llu, frees %llu\n",
         (unsigned long long)p_q, (unsigned long long)p_looks, (unsigned long long)p_lists, (unsigned long long)p_frees);
  /* refusals */
  static const uint32_t BAD[] = { 0x00, 0x0b, 0x40, 0x6e, 0x98, 0xd0, 0x110, 0x139 };
  for (size_t k = 0; k < sizeof BAD / sizeof BAD[0]; k++) {
    load_sections();
    VA(IMG + PLB_SITE + BAD[k])[0] ^= 0x01;
    memcpy(plb_orig, VA(IMG + PLB_SITE), 15);
    g_log_len = 0; g_log[0] = 0;
    fl26_compcache_install(IMG);
    CHECK(!memcmp(plb_orig, VA(IMG + PLB_SITE), 15), "preindex: +0x%x changed, yet written", BAD[k]);
    CHECK(log_has("OPT_PLAYER_LOOP_PREINDEX left as the game has it (not the bytes expected)"), "preindex: no refusal line for +0x%x", BAD[k]);
  }
  g_opts = OPT_ALL;
}

/* ---- OPT_ML_CREATE_HASH ----
 * The walk from 0x14126e162 runs for real (its two ends, 0x14126e1a1 and 0x14126e2eb, are pads) on
 * made-up vectors and keys, with our cave and without; the registers the code after it can read
 * (rdx, r8, rax, r9-r11, xmm0-5, rsp) must be the game's. */
static uint64_t m_inits;
static uint64_t st_init(uint64_t a) { m_inits++; return a; }
static unsigned char mlc_orig[8], mlc_ours[8];
static uint64_t m_q, m_yes;

static uint64_t mkey(void)
{
  uint64_t k = pool[rnd() % 48];
  if (rnd() % 3 == 0) k ^= (uint64_t)(rnd() & 0xffff) << 16;
  return k;
}

static regs_t m_base;
static void mrun(regs_t* s, const uint64_t* b, const uint64_t* e, uint64_t key, int ours)
{
  memcpy(VA(IMG + MLC_SITE), ours ? mlc_ours : mlc_orig, 8);
  *s = m_base;                                          /* the same registers in, both runs */
  s->r12 = (uint64_t)(uintptr_t)b; s->rdi = (uint64_t)(uintptr_t)e; s->raxin = key; s->key68 = key;
  cave_run(s, VA(IMG + MLC_SITE));
  s->raxin = g_orax;                                    /* rax as the walk left it */
}

static void mask(const uint64_t* b, const uint64_t* e, uint64_t key, const char* what)
{
  regs_t g, o;
  regs_fill(&m_base);
  mrun(&g, b, e, key, 0);
  mrun(&o, b, e, key, 1);
  m_q++; m_yes += g.which == 1;
  CHECK(g.which == o.which && g.odx == o.odx && g.o8 == o.o8 && g.raxin == o.raxin, "ml create %s: key %016llx: %s at %+lld, r8 %llx, rax %llx; the game's %s at %+lld, r8 %llx, rax %llx",
        what, (unsigned long long)key, o.which == 1 ? "found" : "not found", (long long)((const uint64_t*)(uintptr_t)o.odx - b),
        (unsigned long long)o.o8, (unsigned long long)o.raxin, g.which == 1 ? "found" : "not found",
        (long long)((const uint64_t*)(uintptr_t)g.odx - b), (unsigned long long)g.o8, (unsigned long long)g.raxin);
  CHECK(g.o9 == o.o9 && g.o10 == o.o10 && g.o11 == o.o11 && !memcmp(g.xout, o.xout, 96) && o.rsp == o.rsp_in && o.orbp == o.rbp &&
        o.rbx == g.rbx && o.r14 == g.r14 && o.orsi == g.orsi,
        "ml create %s: a register the game keeps is not kept", what);
}

static DWORD WINAPI mlc_other(void* p)
{
  uint64_t** v = (uint64_t**)p;
  uint64_t f0 = g_mlc_fast;
  mask(v[0], v[1], mkey(), "on another thread");
  CHECK(g_mlc_fast == f0, "ml create: the index answered on a thread that did not start the loop");
  return 0;
}

static void t_mlc(void)
{
  load_sections();
  for (int i = 0; i < 48; i++)
    pool[i] = i < 8 ? (uint64_t)(rnd() & 0xffff) : ((uint64_t)(1 + rnd() % 900) << 32) | (rnd() % 7);
  memcpy(mlc_orig, VA(IMG + MLC_SITE), 8);
  unsigned char init_orig[5];
  memcpy(init_orig, VA(IMG + MLC_INIT), 5);
  g_log_len = 0; g_log[0] = 0;
  g_opts = OPT_ML_CREATE_HASH;
  int r = fl26_compcache_install(IMG);
  CHECK(log_has("OPT_ML_CREATE_HASH: a new Master League"), "ml create: not installed (%d):\n%s", r, g_log);
  memcpy(mlc_ours, VA(IMG + MLC_SITE), 8);
  CHECK(mlc_ours[0] == 0xe9 && mlc_ours[5] == 0x90 && mlc_ours[7] == 0x90, "ml create: the site is not our jump");
  {
    uint8_t* c = VA(IMG + MLC_INIT);
    uint8_t* s = c + 5 + *(int32_t*)(c + 1);
    CHECK(c[0] == 0xe8 && s[0] == 0xff && s[1] == 0x25 && *(uint64_t*)(s + 6) == (uint64_t)(uintptr_t)mlc_begin,
          "ml create: the call at 0x14126e123 does not go to the loop's start");
  }
  put_abs(IMG + MLC_INIT_FN, (void*)st_init);
  put_abs(IMG + MLC_MISS, (void*)pad_empty);
  put_abs(IMG + MLC_FOUND, (void*)pad_back);
  uint64_t* v = malloc(8 * 320000);
  uint64_t f0 = g_mlc_fast;
  mask(v, v, mkey(), "an empty vector, before any loop");
  for (int w = 0; w < 150; w++) {
    uint32_t n = w % 10 == 0 ? 0 : w % 10 == 1 ? 1 : rnd() % 3000;
    for (uint32_t i = 0; i < n; i++) v[i] = mkey();
    /* before the loop's start on this thread: the game's walk */
    if (w == 0) { mask(v, v + n, mkey(), "before the loop's start"); CHECK(g_mlc_fast == f0, "ml create: the index used before the loop's start"); }
    uint64_t i0 = m_inits;
    mlc_begin(0x1234, 0, 0, 0);
    CHECK(m_inits == i0 + 1, "ml create: the loop's start did not call the game's 0x1414d9a60");
    f0 = g_mlc_fast;
    for (int q = 0; q < 40; q++) mask(v, v + n, q < 36 ? mkey() : ((uint64_t)rnd() << 32) | rnd(), "in the loop");
    CHECK(g_mlc_fast - f0 == (n ? 40 : 0), "ml create: %llu of 40 from the index", (unsigned long long)(g_mlc_fast - f0));
    /* other bounds in the same loop: a new index */
    if (n > 2) {
      uint64_t b0 = g_mlc_builds;
      for (int q = 0; q < 5; q++) mask(v + 1, v + n - 1, mkey(), "other bounds");
      CHECK(g_mlc_builds == b0 + 1, "ml create: other bounds, %llu builds", (unsigned long long)(g_mlc_builds - b0));
    }
    if (w == 7) {
      uint64_t* a[2] = { v, v + n };
      HANDLE h = CreateThread(0, 0, mlc_other, a, 0, 0);
      WaitForSingleObject(h, INFINITE);
      CloseHandle(h);
    }
  }
  /* more keys than the index holds: the game's walk */
  {
    uint32_t n = 300000;
    for (uint32_t i = 0; i < n; i++) v[i] = ((uint64_t)(1 + i) << 32) | (rnd() & 0xffff);
    mlc_begin(0, 0, 0, 0);
    f0 = g_mlc_fast;
    for (int q = 0; q < 3; q++) mask(v, v + n, v[rnd() % n], "more keys than the index holds");
    mask(v, v + n, 5, "more keys than the index holds, a key of high dword 0");
    CHECK(g_mlc_fast == f0, "ml create: an index past its size used");
    /* the GigaPack size: 180000 players, the index holds them */
    n = 180000;
    mlc_begin(0, 0, 0, 0);
    f0 = g_mlc_fast;
    for (int q = 0; q < 20; q++) mask(v, v + n, q & 1 ? v[rnd() % n] : ((uint64_t)(1 + rnd() % 200000) << 32) | rnd(), "GigaPack size");
    CHECK(g_mlc_fast - f0 == 20, "ml create: GigaPack size, %llu of 20 from the index", (unsigned long long)(g_mlc_fast - f0));
  }
  free(v);
  printf("ml create: %llu questions compared (the game's walk and ours), %llu in the vector, %llu index builds, %llu loop starts\n",
         (unsigned long long)m_q, (unsigned long long)m_yes, (unsigned long long)g_mlc_builds, (unsigned long long)g_mlc_loops);
  /* refusals */
  static const uint32_t BAD[] = { 0x00, 0x05, 0x0b, 0x13, 0x22, 0x31, 0x3e, 0x44, 0x48 };
  for (size_t k = 0; k < sizeof BAD / sizeof BAD[0] + 2; k++) {
    load_sections();
    uint64_t at = k < sizeof BAD / sizeof BAD[0] ? IMG + MLC_CHECK + BAD[k] : k == sizeof BAD / sizeof BAD[0] ? IMG + MLC_FOUND + 1 : IMG + MLC_INIT + 2;
    VA(at)[0] ^= 0x01;
    memcpy(mlc_orig, VA(IMG + MLC_SITE), 8);
    memcpy(init_orig, VA(IMG + MLC_INIT), 5);
    g_log_len = 0; g_log[0] = 0;
    fl26_compcache_install(IMG);
    CHECK(!memcmp(mlc_orig, VA(IMG + MLC_SITE), 8) && !memcmp(init_orig, VA(IMG + MLC_INIT), 5), "ml create: 0x%llx changed, yet written", (unsigned long long)at);
    CHECK(log_has("OPT_ML_CREATE_HASH left as the game has it (not the bytes expected)"), "ml create: no refusal line for 0x%llx", (unsigned long long)at);
  }
  g_opts = OPT_ALL;
}

/* ---- OPT_ML_CREATE_DUP_HASH ----
 * The game's 0x1412646d0 and ours on made-up teams; the owner (0x1414b6a60 reads 0x143705e10) is
 * a made-up one, the player lookup 0x1414bb2a0 a stand-in. */
#define D_OWNER_VA  0x143705e10ULL
static uint8_t d_owner[0x60], d_blk[16];
static uint8_t d_prec[64][0x17c];
static uint64_t d_calls, d_badblk;
static uint64_t st_player(uint64_t blk, uint64_t key)
{
  d_calls++;
  if (blk != (uint64_t)(uintptr_t)d_blk) d_badblk++;
  return (uint64_t)(uintptr_t)d_prec[(key >> 32) % 64];
}
typedef uint64_t (*dupf_t)(void*, const uint64_t*, const uint8_t*);
static unsigned char dup_orig[5], dup_ours[5];
static uint64_t d_q, d_yes;

static uint32_t dhi(void)
{
  uint32_t h = 1 + rnd() % 40;
  if (rnd() % 3 == 0) h |= 1u << 18;
  if (rnd() % 4 == 0) h |= (rnd() % 8) << 28;       /* bits 28-30: 0x8fffffff drops them */
  if (rnd() % 5 == 0) h |= 0x80000000u;
  return h;
}

static void dask(uint8_t* team, uint64_t key, uint8_t flag)
{
  dupf_t f = (dupf_t)(uintptr_t)VA(IMG + DUP_FN);
  memcpy(VA(IMG + DUP_FN), dup_orig, 5);
  uint64_t c0 = d_calls;
  uint8_t g = (uint8_t)f(team, &key, &flag);
  uint64_t gc = d_calls - c0;
  memcpy(VA(IMG + DUP_FN), dup_ours, 5);
  c0 = d_calls;
  uint8_t o = (uint8_t)f(team, &key, &flag);
  uint64_t oc = d_calls - c0;
  d_q++; d_yes += g;
  CHECK(o == g, "dup: key %016llx flag %u: %u, the game's %u", (unsigned long long)key, flag, o, g);
  CHECK((gc == 0) == (oc == 0) && oc <= 1, "dup: the player lookup asked %llu times, the game %llu", (unsigned long long)oc, (unsigned long long)gc);
}

static void t_dup(void)
{
  load_sections();
  memcpy(dup_orig, VA(IMG + DUP_FN), 5);
  g_log_len = 0; g_log[0] = 0;
  g_opts = OPT_ML_CREATE_DUP_HASH;
  fl26_compcache_install(IMG);
  CHECK(log_has("OPT_ML_CREATE_DUP_HASH: 0x1412646d0 walks"), "dup: not installed:\n%s", g_log);
  memcpy(dup_ours, VA(IMG + DUP_FN), 5);
  CHECK(dup_ours[0] == 0xe9, "dup: the entry is not our jump");
  put_abs(IMG + DUP_PLAYER, (void*)st_player);
  *(uint64_t*)VA(D_OWNER_VA) = (uint64_t)(uintptr_t)d_owner;
  *(uint64_t*)(d_owner + 0x48) = (uint64_t)(uintptr_t)d_blk;
  for (int i = 0; i < 64; i++) *(uint16_t*)(d_prec[i] + 0x144) = (uint16_t)(rnd() % 3);
  uint8_t* recs = malloc((size_t)0x17c * 4000);
  uint8_t team[0x40];
  for (int w = 0; w < 400; w++) {
    uint32_t n = w % 8 == 0 ? 0 : w % 8 == 1 ? 1 : rnd() % 1500;
    for (uint32_t i = 0; i < n; i++) {
      uint8_t* p = recs + (size_t)i * 0x17c;
      *(uint64_t*)(p + 0x2c) = ((uint64_t)dhi() << 32) | rnd();
      *(uint16_t*)(p + 0x144) = (uint16_t)(rnd() % 3);
    }
    memset(team, 0, sizeof team);
    *(uint8_t**)(team + 0x30) = recs;
    *(uint8_t**)(team + 0x38) = recs + (size_t)n * 0x17c;
    for (int q = 0; q < 12; q++) {
      uint64_t key = ((uint64_t)dhi() << 32) | rnd();
      if (n && q % 3 == 0) key = *(uint64_t*)(recs + (size_t)(rnd() % n) * 0x17c + 0x2c) ^ ((uint64_t)(rnd() % 2) << 50);
      dask(team, key, (uint8_t)(q % 4 == 0 ? 1 + rnd() % 255 : 0));
    }
  }
  free(recs);
  CHECK(d_badblk == 0, "dup: the player lookup asked with another block");
  printf("dup: %llu questions compared (the game's 0x1412646d0 and ours), %llu in the list\n", (unsigned long long)d_q, (unsigned long long)d_yes);
  /* refusals: the function and each of the three it calls */
  static const uint64_t BAD[] = { DUP_FN, DUP_FN + 0x20, DUP_FN + 0x9b, DUP_FN + 0xa4, DUP_FN + 0xdc, DUP_MASKID + 2, DUP_BIT18 + 2, DUP_CLR18 + 3 };
  for (size_t k = 0; k < sizeof BAD / sizeof BAD[0]; k++) {
    load_sections();
    VA(IMG + BAD[k])[0] ^= 0x01;
    memcpy(dup_orig, VA(IMG + DUP_FN), 5);
    g_log_len = 0; g_log[0] = 0;
    fl26_compcache_install(IMG);
    CHECK(!memcmp(dup_orig, VA(IMG + DUP_FN), 5), "dup: +0x%llx changed, yet written", (unsigned long long)BAD[k]);
    CHECK(log_has("OPT_ML_CREATE_DUP_HASH left as the game has it (not the bytes expected)"), "dup: no refusal line for 0x%llx", (unsigned long long)BAD[k]);
  }
  g_opts = OPT_ALL;
}

/* ---- OPT_REG_O1 ----
 * A made-up regulation array (REGS, COUNT of the block, as 0x1414bb000 reads them); has_reg runs
 * whole, the two walks from their first instruction to their two ends (pads), with our code and
 * without.  The index is filled the way the game fills it: through 0x1414bb000 (reg_of). */
static unsigned char hr_orig[6], hr_ours[6], cb_orig[9], cb_ours[9], ca_orig[9], ca_ours[9];
static uint64_t r_q, r_yes;
static uint16_t r_ids[4000];
static uint32_t r_n;

static void rworld(uint8_t* blk, uint32_t count, int rising)
{
  *(uint32_t*)(blk + P_COUNT) = count;
  uint16_t id = (uint16_t)(rnd() % 50);
  for (uint32_t i = 0; i < count && i < 3000; i++) {
    id = rising ? (uint16_t)(id + 1 + rnd() % 20) : (uint16_t)(rnd() % 600);
    if (id == 0xffff) id = 0xfffe;
    *(uint16_t*)(blk + P_REGS + (uint64_t)i * REC) = id;
    r_ids[i] = id;
  }
  r_n = count < 3000 ? count : 3000;
}

static uint16_t rid(void)
{
  if (r_n && rnd() % 3) return r_ids[rnd() % r_n];
  return rnd() % 8 == 0 ? 0xffff : (uint16_t)(rnd() % 70000);
}

static void rask(uint8_t* blk, uint16_t id, const char* what)
{
  typedef uint64_t (*hr_t)(uint64_t);
  hr_t f = (hr_t)(uintptr_t)VA(IMG + HR_FN);
  memcpy(VA(IMG + HR_FN), hr_orig, 6);
  uint8_t g = (uint8_t)f(id);
  memcpy(VA(IMG + HR_FN), hr_ours, 6);
  uint8_t o = (uint8_t)f(id);
  CHECK(o == g, "reg o1 %s: has_reg(%u) %u, the game's %u", what, id, o, g);
  r_q++; r_yes += g;
  /* the walk in 0x1414cb660: element i of a vector of 0x108 */
  {
    static uint8_t vec[4 * 0x108];
    uint32_t i = rnd() % 4;
    *(uint16_t*)(vec + i * 0x108) = id;
    regs_t base, gs, os;
    regs_fill(&base);
    base.rcx = i; base.r9 = (uint64_t)(uintptr_t)vec; base.rsi = (uint64_t)(uintptr_t)blk;
    gs = base; memcpy(VA(IMG + CB_SITE), cb_orig, 9); cave_run(&gs, VA(IMG + CB_SITE));
    /* the game walks rows 0, 1, ... of one call over an array that does not change meanwhile:
       row 0 of the same call comes first (it builds the bitmap of that call) */
    { regs_t pr = base; pr.rcx = 0; memcpy(VA(IMG + CB_SITE), cb_ours, 9); cave_run(&pr, VA(IMG + CB_SITE)); }
    os = base; memcpy(VA(IMG + CB_SITE), cb_ours, 9); cave_run(&os, VA(IMG + CB_SITE));
    int found = gs.which == 1;
    CHECK(gs.which == os.which && (!found || (gs.rbx == os.rbx && gs.o11 == os.o11)) && os.o9 == gs.o9 && os.rsp == os.rsp_in,
          "reg o1 %s: cb660 walk for %u: %s rbx %llx r11 %llx r9 %llx; the game's %s rbx %llx r11 %llx r9 %llx", what, id,
          os.which == 1 ? "found" : "not found", (unsigned long long)os.rbx, (unsigned long long)os.o11, (unsigned long long)os.o9,
          found ? "found" : "not found", (unsigned long long)gs.rbx, (unsigned long long)gs.o11, (unsigned long long)gs.o9);
    CHECK(found == g, "reg o1 %s: the cb660 walk and has_reg disagree for %u", what, id);
  }
  /* the walk in 0x1414cac20: the id at [rsp+60h], the base in r15 */
  {
    regs_t base, gs, os;
    regs_fill(&base);
    base.q60 = 0x5555000000000000ULL | ((uint64_t)rnd() << 16) | id; base.r15in = (uint64_t)(uintptr_t)blk;
    gs = base; memcpy(VA(IMG + CA_SITE), ca_orig, 9); cave_run(&gs, VA(IMG + CA_SITE));
    os = base; memcpy(VA(IMG + CA_SITE), ca_ours, 9); cave_run(&os, VA(IMG + CA_SITE));
    int found = gs.which == 1;
    CHECK(gs.which == os.which && (!found || os.o9 == gs.o9) && os.rsp == os.rsp_in,
          "reg o1 %s: cac20 walk for %u: %s r9 %llx; the game's %s r9 %llx", what, id, os.which == 1 ? "found" : "not found",
          (unsigned long long)os.o9, found ? "found" : "not found", (unsigned long long)gs.o9);
    CHECK(found == g, "reg o1 %s: the cac20 walk and has_reg disagree for %u", what, id);
  }
}

/* caps: 0 the game's layout; 1 the one fl26caps leaves (REGS, COUNT and CAP moved in 0x1414bb000 and
   in all three walks); 2 only the three walks moved, 0x1414bb000 not (the index must stay out) */
static void ro1_layout(int caps)
{
  load_sections();
  if (caps) {
    uint8_t* e = VA(IMG);
    P_COUNT = 0x1b00000; P_REGS = 0x100;
    if (caps == 1) {
      static const uint32_t RG[] = { 0x14bb02f + 3, 0x14bb060 + 3, 0x14bb076 + 3, 0x14bb087 + 3 };
      static const uint32_t DM[] = { 0x14bb017 + 3, 0x14bb04c + 3, 0x14bb098 + 3 };
      for (int k = 0; k < 4; k++) *(int32_t*)(e + RG[k]) = P_REGS;
      for (int k = 0; k < 3; k++) *(int32_t*)(e + DM[k]) = 0x1a00000;
      *(int32_t*)(e + REG_COUNT + 2) = P_COUNT;
      *(uint32_t*)(e + REG_CAP + 1) = 2000;
    }
    *(int32_t*)(e + HR_REGS + 2) = P_REGS; *(int32_t*)(e + HR_COUNT + 3) = P_COUNT;
    *(int32_t*)(e + CB_REGS + 5) = P_REGS; *(int32_t*)(e + CB_COUNT + 3) = P_COUNT;
    *(int32_t*)(e + CA_REGS + 5) = P_REGS; *(int32_t*)(e + CA_COUNT + 3) = P_COUNT;
  }
  const char* lay = caps == 0 ? "the game's layout" : caps == 1 ? "the caps layout" : "walks moved, 0x1414bb000 not";
  memcpy(hr_orig, VA(IMG + HR_FN), 6); memcpy(cb_orig, VA(IMG + CB_SITE), 9); memcpy(ca_orig, VA(IMG + CA_SITE), 9);
  g_log_len = 0; g_log[0] = 0;
  g_opts = OPT_REG_O1;
  int r = fl26_compcache_install(IMG);
  CHECK(log_has("OPT_REG_O1: has_reg 0x14151d190 asks") && log_has("OPT_REG_O1: the walk in 0x1414cb660 asks") &&
        log_has("OPT_REG_O1: the walk in 0x1414cac20 asks"), "reg o1 %s: not installed (%d):\n%s", lay, r, g_log);
  CHECK(g_reg_game != 0, "reg o1: reg_of is not in, the index is never used");
  memcpy(hr_ours, VA(IMG + HR_FN), 6); memcpy(cb_ours, VA(IMG + CB_SITE), 9); memcpy(ca_ours, VA(IMG + CA_SITE), 9);
  put_abs(IMG + CB_FOUND, (void*)pad_back); put_abs(IMG + CB_SKIP, (void*)pad_empty);
  put_abs(IMG + CA_FOUND, (void*)pad_back); put_abs(IMG + CA_SKIP, (void*)pad_empty);
  memset(pblk, 0, P_BLK);
  *(uint64_t*)VA(D_OWNER_VA) = (uint64_t)(uintptr_t)d_owner;
  *(uint64_t*)(d_owner + 0x48) = (uint64_t)(uintptr_t)pblk;
  typedef uint8_t* (*rf_t)(uint8_t*, uint64_t);
  rf_t reg = (rf_t)(uintptr_t)VA(IMG + REG_FN);
  uint32_t most = caps ? 2000 : (uint32_t)((P_COUNT - P_REGS) / REC);
  uint64_t h0 = g_rin_hits, q0 = r_q;
  char what[96];
  for (int w = 0; w < 160; w++) {
    uint32_t count = w % 9 == 0 ? 0 : w % 9 == 1 ? 1 : 1 + rnd() % most;
    int rising = w % 4 != 3;
    rworld(pblk, count, rising);
    snprintf(what, sizeof what, "%s, ids %s", lay, rising ? "rising" : "not rising");
    for (int q = 0; q < 30; q++) {
      uint16_t id = rid();
      if (q % 3 == 0) reg(pblk, id);                      /* the game asks 0x1414bb000: the index learns */
      rask(pblk, id, what);
    }
    /* a record changed in place (same count): an index entry for it no longer holds */
    if (r_n) {
      uint32_t i = rnd() % r_n;
      uint16_t old = r_ids[i];
      snprintf(what, sizeof what, "%s, a record changed in place", lay);
      *(uint16_t*)(pblk + P_REGS + (uint64_t)i * REC) = (uint16_t)(old ^ 0x4000);
      rask(pblk, old, what);
      rask(pblk, (uint16_t)(old ^ 0x4000), what);
      *(uint16_t*)(pblk + P_REGS + (uint64_t)i * REC) = old;
    }
  }
  printf("reg o1, %s: %llu ids compared in has_reg and both walks, %llu answered from the index\n", lay,
         (unsigned long long)(r_q - q0), (unsigned long long)(g_rin_hits - h0));
  if (caps < 2) CHECK(g_rin_hits > h0, "reg o1 %s: the index never answered", lay);
  else CHECK(g_rin_hits == h0, "reg o1 %s: the index answered for an array 0x1414bb000 does not read", lay);
  P_COUNT = 0xd0bcf4; P_REGS = 0xc12e9c;
}

static void t_ro1(void)
{
  for (int caps = 0; caps < 3; caps++) ro1_layout(caps);
  printf("reg o1: %llu ids in all, %llu of them there\n", (unsigned long long)r_q, (unsigned long long)r_yes);
  /* refusals: a byte of each function, each one alone */
  static const uint64_t BAD[] = { HR_FN, HR_FN + 0x10, HR_FN + 0x40, CB_FN + 3, CB_FN + 0x80, CB_FN + 0xd8, CB_FN + 0x1c0,
                                  CA_FN + 5, CA_FN + 0xe0, CA_FN + 0x200, CA_FN + 0x3c0 };
  for (size_t k = 0; k < sizeof BAD / sizeof BAD[0]; k++) {
    load_sections();
    VA(IMG + BAD[k])[0] ^= 0x01;
    memcpy(hr_orig, VA(IMG + HR_FN), 6); memcpy(cb_orig, VA(IMG + CB_SITE), 9); memcpy(ca_orig, VA(IMG + CA_SITE), 9);
    g_log_len = 0; g_log[0] = 0;
    fl26_compcache_install(IMG);
    const char* what = BAD[k] < CB_FN + CB_N && BAD[k] >= CB_FN ? "the walk in 0x1414cb660" : BAD[k] >= CA_FN && BAD[k] < CA_FN + CA_N ? "the walk in 0x1414cac20" : "has_reg 0x14151d190";
    char want[160];
    snprintf(want, sizeof want, "OPT_REG_O1: %s left as the game has it (not the bytes expected)", what);
    int kept = !strcmp(what, "has_reg 0x14151d190") ? !memcmp(hr_orig, VA(IMG + HR_FN), 6)
             : !strcmp(what, "the walk in 0x1414cb660") ? !memcmp(cb_orig, VA(IMG + CB_SITE), 9) : !memcmp(ca_orig, VA(IMG + CA_SITE), 9);
    CHECK(kept && log_has(want), "reg o1: 0x%llx changed: %s\n%s", (unsigned long long)BAD[k], kept ? "no refusal line" : "written anyway", g_log);
  }
  g_opts = OPT_ALL;
}

/* ---- OPT_OVR_CACHE ----
 * 0x1414e2120 run whole with and without our jump, on players made of random bytes (a pool of
 * them, bits flipped as it goes: read and unread ones), every position 0..15 and some others,
 * forms 0..7 and two past 255; the none player both ways; then four threads at once against the
 * game's answers; then fl26nullguard5's form of the getter; then refusals. */
#define OVR_NP 48
static uint8_t o_pool[OVR_NP][0x40];
static unsigned char ovr_orig[6], ovr_ours[6];
typedef uint64_t (*ovr_t)(const uint8_t*, const uint32_t*, int);
static uint64_t o_q, o_none;

static void o_player(uint8_t* p)
{
  for (int i = 0; i < 0x40; i++) p[i] = (uint8_t)rnd();
  if (rnd() % 6 == 0) *(uint32_t*)(p + 0x30) = 0;                /* key's id 0: the none player while 0x14351ae34 is 0 */
}

static uint32_t o_pos(void) { return rnd() % 8 ? rnd() % 16 : rnd(); }
static int o_form(void) { uint32_t r = rnd() % 10; return r < 8 ? (int)r : r == 8 ? 0x100 : 0x12345; }

static void oask(const uint8_t* p, uint32_t pos, int form, const char* what)
{
  ovr_t f = (ovr_t)(uintptr_t)VA(IMG + OVR_FN);
  memcpy(VA(IMG + OVR_FN), ovr_orig, 6);
  uint64_t g = f(p, &pos, form);
  memcpy(VA(IMG + OVR_FN), ovr_ours, 6);
  uint64_t o = f(p, &pos, form);
  uint64_t o2 = f(p, &pos, form);
  CHECK(o == g && o2 == g, "ovr %s: pos %u form %d: %llx then %llx, the game's %llx", what, pos, form,
        (unsigned long long)o, (unsigned long long)o2, (unsigned long long)g);
  o_q++;
}

static uint64_t o_want[OVR_NP][16][8];   /* full rax: the none player's carries 0x14351ae34 above 0x46 */
static volatile LONG o_bad;
static DWORD WINAPI ovr_thread(void* a)
{
  uint64_t s = 0x9e3779b97f4a7c15ULL * (uintptr_t)a + 1;
  ovr_t f = (ovr_t)(uintptr_t)VA(IMG + OVR_FN);
  for (int n = 0; n < 200000; n++) {
    s ^= s << 13; s ^= s >> 7; s ^= s << 17;
    uint32_t k = (uint32_t)(s >> 11) % OVR_NP, pos = (uint32_t)(s >> 20) % 16;
    int form = (int)((s >> 30) % 8);
    if (f(o_pool[k], &pos, form) != o_want[k][pos][form]) InterlockedIncrement(&o_bad);
  }
  return 0;
}

static void ovr_layout(int nullguard)
{
  load_sections();
  if (nullguard) {
    static const unsigned char T[] = { 0x48, 0x85, 0xc9, 0x0f, 0x84, 0x6f, 0x84, 0xf9, 0xfe, 0x83, 0xfa, 0x6b, 0x0f, 0x87,
                                       0x66, 0x84, 0xf9, 0xfe, 0xe9, 0x52, 0x7e, 0xf9, 0xfe };   /* fl26nullguard5's bytes */
    static const unsigned char E[] = { 0xe9, 0x9b, 0x81, 0x06, 0x01, 0x90, 0x90, 0x90, 0x90 };
    memcpy(VA(IMG + 0x252e860), T, sizeof T);
    memcpy(VA(IMG + 0x14c66c0), E, sizeof E);
  }
  const char* lay = nullguard ? "behind fl26nullguard5" : "the game's getter";
  memcpy(ovr_orig, VA(IMG + OVR_FN), 6);
  g_log_len = 0; g_log[0] = 0;
  g_opts = OPT_OVR_CACHE;
  int r = fl26_compcache_install(IMG);
  CHECK(log_has("OPT_OVR_CACHE: 0x1414e2120 keeps"), "ovr %s: not installed (%d):\n%s", lay, r, g_log);
  memcpy(ovr_ours, VA(IMG + OVR_FN), 6);
  uint64_t c0 = g_ovr_calls, h0 = g_ovr_hits, q0 = o_q;
  for (int k = 0; k < OVR_NP; k++) o_player(o_pool[k]);
  for (int round = 0; round < 3; round++) {
    /* the none player: 0x14351ae34 = 0 (id 0 is none), then a set key */
    if (round == 0) { *(uint32_t*)VA(IMG + 0x351ae34) = 0; *(uint16_t*)VA(IMG + 0x351ae30) = 0; }
    else {
      *(uint32_t*)VA(IMG + 0x351ae34) = 0x1234567; *(uint16_t*)VA(IMG + 0x351ae30) = 0x77;
      uint8_t* p = o_pool[round];
      *(uint16_t*)(p + 0x2c) = 0x77; *(uint32_t*)(p + 0x30) = 0x1234567;
      if (round == 2) *(uint16_t*)(p + 0x2c) = 0x78;            /* index differs: not the none player */
    }
    for (int q = 0; q < 6000; q++) {
      int k = rnd() % OVR_NP;
      uint8_t* p = o_pool[k];
      oask(p, o_pos(), o_form(), lay);
      if (q % 5 == 0) {                                           /* a bit of the player changes */
        int bit = rnd() % (0x40 * 8);
        if (bit / 8 >= 0x2c && bit / 8 < 0x34) continue;          /* its key stays */
        p[bit / 8] ^= (uint8_t)(1 << (bit % 8));
        oask(p, o_pos(), o_form(), lay);
      }
    }
    for (int k = 0; k < OVR_NP; k++)
      for (uint32_t pos = 0; pos < 16; pos++) oask(o_pool[k], pos, 2, lay);
  }
  printf("ovr, %s: %llu questions compared, %llu through the cache, %llu from it\n", lay, (unsigned long long)(o_q - q0),
         (unsigned long long)(g_ovr_calls - c0), (unsigned long long)(g_ovr_hits - h0));
  CHECK(g_ovr_hits > h0, "ovr %s: the cache never answered", lay);
  /* four threads at once against the game's answers */
  ovr_t f = (ovr_t)(uintptr_t)VA(IMG + OVR_FN);
  memcpy(VA(IMG + OVR_FN), ovr_orig, 6);
  for (int k = 0; k < OVR_NP; k++)
    for (uint32_t pos = 0; pos < 16; pos++)
      for (int form = 0; form < 8; form++) { uint32_t pp = pos; o_want[k][pos][form] = f(o_pool[k], &pp, form); }
  memcpy(VA(IMG + OVR_FN), ovr_ours, 6);
  o_bad = 0;
  HANDLE th[4];
  for (int t = 0; t < 4; t++) th[t] = CreateThread(0, 0, ovr_thread, (void*)(uintptr_t)(t + 1), 0, 0);
  WaitForMultipleObjects(4, th, TRUE, INFINITE);
  for (int t = 0; t < 4; t++) CloseHandle(th[t]);
  CHECK(o_bad == 0, "ovr %s: four threads, %ld answers differ from the game's", lay, o_bad);
}

static void t_ovr(void)
{
  ovr_layout(0);
  ovr_layout(1);
  /* refusals: a byte of the function, of what it calls, of the tables; the getter's entry */
  static const uint64_t BAD[] = { OVR_FN, OVR_FN + 0x100, OVR_FN + 0x237, 0x14e2080, 0x14e20e4, 0x14c6700, 0x14c6ce0, 0x14c6e88,
                                  0x1e5b600, 0x1e5b50c, 0x297bd18, 0x297be54, 0x2588201, 0x2b47b80, 0x2b482b0, 0x14c66c2 };
  for (size_t k = 0; k < sizeof BAD / sizeof BAD[0]; k++) {
    load_sections();
    VA(IMG + BAD[k])[0] ^= 0x01;
    memcpy(ovr_orig, VA(IMG + OVR_FN), 6);
    g_log_len = 0; g_log[0] = 0;
    fl26_compcache_install(IMG);
    int kept = !memcmp(ovr_orig, VA(IMG + OVR_FN), 6);
    CHECK(kept && log_has("OPT_OVR_CACHE left as the game has it (not the bytes expected)"), "ovr: 0x%llx changed: %s\n%s",
          (unsigned long long)BAD[k], kept ? "no refusal line" : "written anyway", g_log);
  }
  /* a jump on the getter that is not fl26nullguard5's */
  load_sections();
  {
    static const unsigned char E[] = { 0xe9, 0x9b, 0x81, 0x06, 0x01, 0x90, 0x90, 0x90, 0x90 };
    static const unsigned char T[] = { 0x48, 0x85, 0xc9, 0x0f, 0x84, 0x6f, 0x84, 0xf9, 0xfe, 0x83, 0xfa, 0x6b, 0x0f, 0x87,
                                       0x66, 0x84, 0xf9, 0xfe, 0xe9, 0x53, 0x7e, 0xf9, 0xfe };   /* back one byte further */
    memcpy(VA(IMG + 0x252e860), T, sizeof T);
    memcpy(VA(IMG + 0x14c66c0), E, sizeof E);
    memcpy(ovr_orig, VA(IMG + OVR_FN), 6);
    g_log_len = 0; g_log[0] = 0;
    fl26_compcache_install(IMG);
    CHECK(!memcmp(ovr_orig, VA(IMG + OVR_FN), 6) && log_has("OPT_OVR_CACHE left as the game has it (not the bytes expected)"),
          "ovr: another jump on the getter accepted:\n%s", g_log);
  }
  g_opts = OPT_ALL;
}

static LONG WINAPI on_fault(EXCEPTION_POINTERS* x)
{
  printf("FAULT 0x%08lx at %p (rbx %llx rdi %llx rsp %llx) after %d checks\n", (unsigned long)x->ExceptionRecord->ExceptionCode,
         x->ExceptionRecord->ExceptionAddress, (unsigned long long)x->ContextRecord->Rbx, (unsigned long long)x->ContextRecord->Rdi,
         (unsigned long long)x->ContextRecord->Rsp, checks);
  { MEMORY_BASIC_INFORMATION mb; VirtualQuery(x->ExceptionRecord->ExceptionAddress, &mb, sizeof mb);
    printf("  in %p (alloc %p), rax %llx rcx %llx rdx %llx r8 %llx addr %llx, test exe %p\n", mb.BaseAddress, mb.AllocationBase,
      (unsigned long long)x->ContextRecord->Rax, (unsigned long long)x->ContextRecord->Rcx, (unsigned long long)x->ContextRecord->Rdx,
      (unsigned long long)x->ContextRecord->R8, (unsigned long long)x->ExceptionRecord->ExceptionInformation[1], (void*)GetModuleHandleA(0)); }
  ExitProcess(5);
  return 0;
}

int main(int argc, char** argv)
{
  if (argc < 2) { printf("usage: test_compcache_lf <FL_2027.exe>\n"); return 2; }
  setvbuf(stdout, 0, _IONBF, 0);
  AddVectoredExceptionHandler(1, on_fault);
  g_path = argv[1];
  int m = map_exe(argv[1]);
  if (m <= 0) { printf("cannot read %s\n", argv[1]); return 2; }
  g_base = IMG;
  t_nosleep();
  t_tactics();
  t_preindex();
  t_mlc();
  t_dup();
  t_ro1();
  t_ovr();
  printf("%d checks, %d differences;\n", checks, diffs);
  return diffs ? 1 : 0;
}
