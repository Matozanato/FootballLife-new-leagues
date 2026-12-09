/* zig cc -target x86_64-windows-gnu -O2 test_entrysort.c -o test_entrysort.exe
 * test_entrysort.exe <CompetitionEntry.bin unpacked> */
#include <stdio.h>
#include "fl26entrysort.c"

int main(int argc, char** argv)
{
  FILE* f = argc > 1 ? fopen(argv[1], "rb") : 0;
  if (!f) { printf("no entry file\n"); return 2; }
  fseek(f, 0, SEEK_END);
  long size = ftell(f);
  rewind(f);
  unsigned char* data = malloc(size);
  if (fread(data, 1, size, f) != (size_t)size) return 2;
  fclose(f);
  size_t n = size / 12;
  Item* items = calloc(n, sizeof *items);
  for (size_t i = 0; i < n; i++) { items[i].row = data + i * 12; items[i].rest = i; }
  fl26_entry_sort(items, items + n);

  static unsigned char seen[65536];
  uint32_t prev = 0xffffffffu, order = 0;
  size_t comps = 0, split = 0, unordered = 0, damaged = 0;
  for (size_t i = 0; i < n; i++) {
    const unsigned char* r = items[i].row;
    uint32_t cid = r[8] | (uint32_t)r[0xb] << 8;
    if (items[i].rest != (uint64_t)((r - data) / 12)) damaged++;
    if (cid != prev) {
      if (seen[cid]) split++;
      seen[cid] = 1;
      comps++;
    } else if ((uint16_t)(r[9] - 1) < order) unordered++;
    prev = cid;
    order = (uint16_t)(r[9] - 1);
  }
  printf("%zu rows, %zu competitions, split %zu, out of order %zu, damaged %zu\n", n, comps, split, unordered, damaged);
  return split || unordered || damaged;
}
