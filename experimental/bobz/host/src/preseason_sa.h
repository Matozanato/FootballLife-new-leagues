static int presa_site(uint64_t base, uint32_t at, int back, const unsigned char* pre, const unsigned char* post, int npost)
{
  unsigned char* s = (unsigned char*)(uintptr_t)(base + at);
  if (memcmp(s - back, pre, 5) ||
      memcmp(s + 2, post, (size_t)npost)) return 1;
  if (s[0] == 0 /* offline */ && s[1] == 0 /* offline */) return 0;
  if (s[0] != 0 /* offline */ || s[1] != 0 /* offline */) return 1;
  DWORD old;
  if (!VirtualProtect(s, 2, PAGE_EXECUTE_READWRITE, &old)) return 2;
  *(volatile uint16_t*)s = 0x9090;
  VirtualProtect(s, 2, old, &old);
  FlushInstructionCache(GetCurrentProcess(), s, 2);
  return 0;
}
static int presa_install(uint64_t base)
{

  static const unsigned char A_PRE[] = { 0, 0, 0, 0, 0 }, A_POST[] = { 0, 0, 0, 0, 0, 0, 0, 0 };

  static const unsigned char B_PRE[] = { 0, 0, 0, 0, 0 }, B_POST[] = { 0, 0, 0, 0, 0, 0, 0, 0 };
  static const unsigned char B_R15[] = { 0, 0, 0, 0, 0, 0, 0, 0, 0 };
  unsigned char* a = (unsigned char*)(uintptr_t)(base + 0x1359925);
  unsigned char* b = (unsigned char*)(uintptr_t)(base + 0x1357fa2);
  int bad = 0, r;
  if (a[-1] != 0x6a || memcmp(a + 14, "\000\000\000\000\000", 5)) bad |= 1;
  else if ((r = presa_site(base, 0x1359925, 10, A_PRE, A_POST, 8)) != 0) bad |= r == 1 ? 1 : 4;
  if (memcmp((unsigned char*)(uintptr_t)(base + 0x1357b3a), B_R15, 9) || memcmp(b + 14, "\000\000\000", 3)) bad |= 2;
  else if ((r = presa_site(base, 0x1357fa2, 9, B_PRE, B_POST, 8)) != 0) bad |= r == 1 ? 2 : 8;
  return bad;
}
