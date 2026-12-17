/* fl26wrap -- take ef0's cleanup exit at once past team record 16384.
 *
 * During load, the caller at 0x1414ff0e0 walks every team record and calls the
 * 0x141504580 trio. The third scanner 0x141500ef0 builds a uint32 vector on its
 * stack, then runs a processing loop whose inner scan compares the index ebx
 * against the vector count r13 at 0x141502484 and, when the scan is exhausted
 * (cmp r13,rax / jb at 0x14150248c), exits through the cleanup block at
 * 0x141502851 into the done phase at 0x14150287b. Past record 16384 the
 * lookups that go by the low 14 bits of a handle return another record, the
 * vector contents/bounds come out garbage, the scan index never reaches the
 * count, and the loop spins at 0x14150246e..0x1415024a5 effectively forever:
 * the game freezes right after uniparam (measured with fl26scanlog and
 * external thread sampling: tid pinned at exe+0x1502482; the trio hook's
 * record index passes 16384 and then stalls around record 17883).
 *
 * Earlier attempts: skipping the whole trio stalls the loader (it polls for
 * per-record work); aliasing the record pointer does not help (the bounds come
 * from the trio's display struct); clamping the vector count does not help
 * (the scan index/count are rederived per iteration); jumping to done from
 * the loop head crashes in ucrtbase (body state not yet set); incrementing
 * the progress counter at the head or the bottom compare never engages (the
 * back-edges bypass both compares on the looping path).
 *
 * This build leaves the trio fully running. A pass-through hook on the trio
 * caller sets a flag byte inside the cave while the current record index is
 * >= 16384. The cave, stolen over the inner scan compare (0x141502482, 16
 * bytes), jumps straight to ef0's epilogue (0x1415029ff) while the flag is
 * set; otherwise it replays the compare/jump byte-for-byte. Records below
 * the wrap take the untouched path.
 *
 * STATUS (09/12 night, UNRESOLVED): the trio hook does see idx pass 16384
 * and advance to ~17883, then stalls on a record in (17883, 18383]. The cave
 * is sampled only rarely and reads the flag as 0 there, so the epilogue jump
 * never engages; suspected causes are concurrent trio calls clearing the
 * global flag or a back-edge that bypasses this compare. The likely proper
 * fix is patching ef0's row dispatchers to the modulo-16384 model (like
 * fl26teamrows) instead of forcing exits. Game left stopped at user request. */
#include <stdint.h>
#include <string.h>
#include <windows.h>

typedef void* (*fn_t)(void*, void*, void*, void*, void*);
static fn_t g_orig2;
static uintptr_t g_cbase;
static volatile long g_wraps;
static volatile unsigned char* g_flag;   /* points inside the RWX cave */

static void* hookfn2(void* a1, void* a2, void* a3, void* a4, void* a5)
{
  if (!g_cbase) g_cbase = (uintptr_t)a2;
  long idx = -1;
  if ((uintptr_t)a2 >= g_cbase) idx = (long)(((uintptr_t)a2 - g_cbase) / 0x690);
  if (g_flag) *g_flag = (idx >= 16384) ? 1 : 0;
  if (idx >= 16384) InterlockedIncrement(&g_wraps);
  void* r = g_orig2(a1, a2, a3, a4, a5);
  if (g_flag) *g_flag = 0;
  return r;
}

static void write_jmp64(unsigned char* at, const void* to)
{
  static const unsigned char op[6] = { 0xff, 0x25, 0, 0, 0, 0 };
  uint64_t a = (uint64_t)(uintptr_t)to;
  memcpy(at, op, 6);
  memcpy(at + 6, &a, 8);
}

static const unsigned char SIG19B[19] = { 0x40,0x55,0x53,0x56,0x57,0x41,0x54,0x41,0x56,0x41,0x57,
                                         0x48,0x8d,0xac,0x24,0x90,0xc4,0xff,0xff };
static const unsigned char EXPECTED16[16] = { 0x8b,0xc3, 0x49,0x3b,0xc5, 0x73,0x10,
                                              0x4c,0x3b,0xe8, 0x0f,0x86,0xbf,0x03,0x00,0x00 };

static int hook_at(unsigned char* target, const void* fn, fn_t* orig, size_t steal)
{
  unsigned char* t = (unsigned char*)VirtualAlloc(0, 64, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
  if (!t) return 2;
  memcpy(t, target, steal);
  write_jmp64(t + steal, target + steal);
  FlushInstructionCache(GetCurrentProcess(), t, 64);
  *orig = (fn_t)t;
  DWORD old;
  if (!VirtualProtect(target, 14, PAGE_EXECUTE_READWRITE, &old)) return 3;
  write_jmp64(target, fn);
  VirtualProtect(target, 14, old, &old);
  FlushInstructionCache(GetCurrentProcess(), target, 14);
  return 0;
}

__declspec(dllexport) int fl26_wrap_install(uint64_t base)
{
  /* ef0 inner-scan cave first (allocates the flag byte the trio hook writes) */
  unsigned char* target = (unsigned char*)(uintptr_t)(base + 0x1502482);
  if (memcmp(target, EXPECTED16, sizeof EXPECTED16)) return 4;
  unsigned char* cave = (unsigned char*)VirtualAlloc(0, 128, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
  if (!cave) return 5;
  static const unsigned char hdr[] = {
    0x80,0x3d,0x46,0x00,0x00,0x00,0x00, /* cmp byte ptr [rip+0x46], 0  -> flag at cave+77 */
    0x75,0x0e,                         /* jne replay */
  };
  memcpy(cave, hdr, sizeof hdr);
  write_jmp64(cave + sizeof hdr, (unsigned char*)(uintptr_t)(base + 0x15029ff)); /* epilogue */
  static const unsigned char replay[] = {
    0x8b,0xc3,                         /* mov eax, ebx */
    0x49,0x3b,0xc5,                    /* cmp rax, r13 */
    0x73,0x13,                         /* jae backstub */
    0x4c,0x3b,0xe8,                    /* cmp r13, rax */
  };
  memcpy(cave + 23, replay, sizeof replay);
  cave[33] = 0x72; cave[34] = 0x1c;    /* jb cleanupstub */
  write_jmp64(cave + 35, target + sizeof EXPECTED16);                            /* back to 0x1502492 */
  write_jmp64(cave + 49, (unsigned char*)(uintptr_t)(base + 0x1502499));          /* jae target */
  write_jmp64(cave + 63, (unsigned char*)(uintptr_t)(base + 0x1502851));          /* cleanup stub */
  cave[77] = 0;
  g_flag = (volatile unsigned char*)(cave + 77);
  FlushInstructionCache(GetCurrentProcess(), cave, 128);
  DWORD old;
  if (!VirtualProtect(target, sizeof EXPECTED16, PAGE_EXECUTE_READWRITE, &old)) return 6;
  write_jmp64(target, cave);
  target[14] = 0x90; target[15] = 0x90;
  VirtualProtect(target, sizeof EXPECTED16, old, &old);
  FlushInstructionCache(GetCurrentProcess(), target, sizeof EXPECTED16);

  /* trio caller hook (flag setter) */
  unsigned char* t2 = (unsigned char*)(uintptr_t)(base + 0x1504580);
  if (memcmp(t2, SIG19B, sizeof SIG19B)) return 1;
  int rc = hook_at(t2, hookfn2, &g_orig2, sizeof SIG19B);
  if (rc) return rc + 10;
  return 0;
}

__declspec(dllexport) long fl26_wrap_skipped(void) { return g_wraps; }
