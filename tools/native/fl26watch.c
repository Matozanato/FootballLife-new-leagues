/* fl26watch -- diagnostic only: every few seconds, writes where the busiest threads of the game
 * are executing (instruction pointer and the return addresses found on their stacks). For a
 * freeze that leaves nothing in the logs. Reads, never writes, game memory. */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <windows.h>
#include <tlhelp32.h>

#define MAXT   512
#define TOP    4
#define STACKB 0x6000
#define PERIOD 4000
#define TEAM_OFF   0x51b9a1f0u
#define TEAM_COUNT 0x6b5bd670u
#define TEAM_CAP   24000u

static char g_path[1024];
static struct { DWORD id; uint64_t cpu; } g_prev[MAXT];
static int g_nprev;

static uint64_t cpu_of(HANDLE h)
{
  FILETIME c, e, k, u;
  if (!GetThreadTimes(h, &c, &e, &k, &u)) return 0;
  return (((uint64_t)k.dwHighDateTime << 32) | k.dwLowDateTime)
       + (((uint64_t)u.dwHighDateTime << 32) | u.dwLowDateTime);
}

static void name_of(uint64_t a, char* out, size_t n)
{
  HMODULE m = 0;
  char file[MAX_PATH];
  if (GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                         (LPCSTR)(uintptr_t)a, &m) && GetModuleFileNameA(m, file, sizeof file)) {
    const char* s = strrchr(file, '\\');
    snprintf(out, n, "%s+0x%llx", s ? s + 1 : file, (unsigned long long)(a - (uint64_t)(uintptr_t)m));
  } else
    snprintf(out, n, "0x%llx", (unsigned long long)a);
}

static void sample(void)
{
  struct { DWORD id; uint64_t delta; } top[TOP] = {{0}};
  static struct { DWORD id; uint64_t cpu; } now[MAXT];
  int nnow = 0;
  DWORD pid = GetCurrentProcessId(), me = GetCurrentThreadId();
  HANDLE snap = CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD, 0);
  if (snap == INVALID_HANDLE_VALUE) return;
  THREADENTRY32 te = { sizeof te };
  if (Thread32First(snap, &te)) do {
    if (te.th32OwnerProcessID != pid || te.th32ThreadID == me || nnow >= MAXT) continue;
    HANDLE h = OpenThread(THREAD_QUERY_INFORMATION, FALSE, te.th32ThreadID);
    if (!h) continue;
    uint64_t cpu = cpu_of(h), before = cpu;
    CloseHandle(h);
    for (int i = 0; i < g_nprev; i++) if (g_prev[i].id == te.th32ThreadID) { before = g_prev[i].cpu; break; }
    now[nnow].id = te.th32ThreadID; now[nnow].cpu = cpu; nnow++;
    uint64_t d = cpu - before;
    for (int i = 0; i < TOP; i++)
      if (d > top[i].delta) {
        for (int j = TOP - 1; j > i; j--) top[j] = top[j - 1];
        top[i].id = te.th32ThreadID; top[i].delta = d;
        break;
      }
  } while (Thread32Next(snap, &te));
  CloseHandle(snap);
  memcpy(g_prev, now, sizeof now[0] * nnow);
  g_nprev = nnow;

  static uint64_t stack[STACKB / 8];
  char text[8192];
  SYSTEMTIME st;
  GetLocalTime(&st);
  int len = snprintf(text, sizeof text, "%02d:%02d:%02d threads %d\n", st.wHour, st.wMinute, st.wSecond, nnow);
  for (int i = 0; i < TOP && top[i].delta; i++) {
    HANDLE h = OpenThread(THREAD_SUSPEND_RESUME | THREAD_GET_CONTEXT, FALSE, top[i].id);
    if (!h) continue;
    CONTEXT c;
    memset(&c, 0, sizeof c);
    c.ContextFlags = CONTEXT_CONTROL | CONTEXT_INTEGER;
    SIZE_T got = 0;
    int ok = 0;
    if (SuspendThread(h) != (DWORD)-1) {
      ok = GetThreadContext(h, &c);
      if (ok) ReadProcessMemory(GetCurrentProcess(), (void*)(uintptr_t)c.Rsp, stack, sizeof stack, &got);
      if (ok && !got) ReadProcessMemory(GetCurrentProcess(), (void*)(uintptr_t)c.Rsp, stack, 0x800, &got);
      ResumeThread(h);
    }
    CloseHandle(h);
    if (!ok || len > (int)sizeof text - 1200) continue;
    char at[160];
    name_of(c.Rip, at, sizeof at);
    len += snprintf(text + len, sizeof text - len, "  t%lu %llu ms at %s | stack:",
                    top[i].id, (unsigned long long)(top[i].delta / 10000), at);
    int shown = 0;
    for (SIZE_T k = 0; k < got / 8 && shown < 14; k++)
      if (stack[k] >= 0x140001000ULL && stack[k] < 0x14252e800ULL) {
        len += snprintf(text + len, sizeof text - len, " %llx", (unsigned long long)stack[k]);
        shown++;
      }
    len += snprintf(text + len, sizeof text - len, "\n");
    if (i == 0) {
      void** owner = *(void***)(uintptr_t)(0x140000000ULL + 0x3705e10);
      unsigned char* blk = owner ? (unsigned char*)owner[0x48 / 8] : 0;
      if (blk) {
        uint64_t lo = (uint64_t)(uintptr_t)blk + TEAM_OFF, hi = lo + (uint64_t)TEAM_CAP * 0x690;
        uint64_t regs[16] = { c.Rax, c.Rbx, c.Rcx, c.Rdx, c.Rsi, c.Rdi, c.Rbp, c.R8, c.R9, c.R10, c.R11, c.R12, c.R13, c.R14, c.R15, 0 };
        int shown = 0;
        len += snprintf(text + len, sizeof text - len, "    teams:");
        for (SIZE_T k = 0; k < got / 8 + 15 && shown < 8; k++) {
          uint64_t v = k < 15 ? regs[k] : stack[k - 15];
          if (v < lo || v >= hi) continue;
          uint64_t row = (v - lo) / 0x690;
          uint32_t h = *(const uint32_t*)(uintptr_t)(lo + row * 0x690);
          len += snprintf(text + len, sizeof text - len, " %s%llu:id%u/r%u", k < 15 ? "R" : "", (unsigned long long)row, h >> 14, h & 0x3fff);
          shown++;
        }
        len += snprintf(text + len, sizeof text - len, " n=%u\n", *(const uint32_t*)(blk + TEAM_COUNT));
      }
    }
  }
  FILE* f = fopen(g_path, "a");
  if (f) { fputs(text, f); fclose(f); }
}

static DWORD WINAPI loop(LPVOID unused)
{
  (void)unused;
  for (;;) { Sleep(PERIOD); sample(); }
  return 0;
}

__declspec(dllexport) int fl26_watch_start(const char* log_path)
{
  snprintf(g_path, sizeof g_path, "%s", log_path);
  FILE* f = fopen(g_path, "w");
  if (!f) return 1;
  fputs("fl26watch started\n", f);
  fclose(f);
  HANDLE t = CreateThread(0, 0, loop, 0, 0, 0);
  if (!t) return 2;
  CloseHandle(t);
  return 0;
}
