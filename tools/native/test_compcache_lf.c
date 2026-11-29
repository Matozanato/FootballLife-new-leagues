/* fl26compcache's loading speed-ups based on LoadingFix by BobZ96 (Megapack Brasil), against the
 * game's own code: the sections of FL_2027.exe are mapped at the exe's own base (0x140000000), the
 * parts are installed on that image, and where a part replaces the game's code the game's code and
 * ours run on the same made-up data, every answer compared.
 *
 *   OPT_DB_NOSLEEP   both Sleep(1) become nops; any other bytes at either site and neither is touched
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

int main(int argc, char** argv)
{
  if (argc < 2) { printf("usage: test_compcache_lf <FL_2027.exe>\n"); return 2; }
  g_path = argv[1];
  int m = map_exe(argv[1]);
  if (m <= 0) { printf("cannot read %s\n", argv[1]); return 2; }
  g_base = IMG;
  t_nosleep();
  printf("%d checks, %d differences;\n", checks, diffs);
  return diffs ? 1 : 0;
}
