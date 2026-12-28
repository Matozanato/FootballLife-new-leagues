/* lab 03/12/2026: the play-off routing stub (single_popage_patch) on a mock image -- its extra slot for a tcup's Match
   Results (g_mr_tc_slot); the stub is written out for a disassembler.  zig cc -O2 -w test_mrslot.c -lkernel32 */
#define FL26_RCAL_TEST
#include "fl26swiss.c"
#include <stdio.h>
int rcal_test_today(void) { return 0; }
int rcal_test_invites(int k, uint16_t id) { (void)k; (void)id; return 0; }
int rcal_test_recday(uint16_t id) { (void)id; return -1; }
int rcal_test_dayload(int d) { (void)d; return 0; }
int rcal_test_round(uint16_t id) { (void)id; return 0; }
int main(int argc, char** argv)
{
  unsigned char* img = (unsigned char*)VirtualAlloc(0, 0xb00000, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
  memcpy(img + SINGLE_POPAGE_RVA, SIG_SINGLE_POPAGE, 16);
  int r = single_popage_patch((uint64_t)(uintptr_t)img);
  unsigned char* site = img + SINGLE_POPAGE_RVA;
  unsigned char* st = *(unsigned char**)(site + 6);
  printf("rc %d, site %02x %02x, stub %p, slot base %p, tc slot %p (index %d), tc slot value %04x\n", r, site[0], site[1],
         (void*)st, (void*)g_single_po_slots, (void*)g_mr_tc_slot, (int)(g_mr_tc_slot - g_single_po_slots), *g_mr_tc_slot);
  FILE* f = fopen(argv[1], "wb"); fwrite(st, 1, 0x200, f); fclose(f);
  printf("img %p no %p yes %p\n", (void*)img, (void*)(img + SINGLE_POPAGE_NO), (void*)(img + SINGLE_POPAGE_YES));
  return r;
}
