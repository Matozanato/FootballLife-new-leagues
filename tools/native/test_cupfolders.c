#include "fl26cup.c"
#define CHECK(x) do { if (!(x)) { fprintf(stderr, "failed line %d\n", __LINE__); exit(1); } } while (0)

static unsigned visited[65536], leaves;
static cup_item items[1];

static void walk(cup_vector* v)
{
  build_view(v);
  int n = visible;
  CHECK(n && v->end == v->begin + n);
  for (int i = 0; i < n; i++) {
    int key = view[i];
    if (!is_cup_folder(i)) {
      unsigned cid = v->begin[i].cid;
      CHECK(level == (cid == 37 ? 0 : entries[key].nkey));
      if (visited[cid]++ || cid != entries[key].item.cid) abort();
      leaves++;
      continue;
    }
    unsigned before = leaves, expected = folder_count[key];
    path_index[level++] = key;
    walk(v);
    CHECK(leaves - before == expected);
    level--;
    build_view(v);
    CHECK(visible == n && view[i] == key);
    CHECK(folder_count[key] == expected);
  }
}

int main(int argc, char** argv)
{
  CHECK(argc == 2);
  snprintf(g_catalog_path, sizeof g_catalog_path, "%s\\fl26cups.txt", argv[1]);
  int n = load_catalog();
  if (n <= 0) return 2;
  SYSTEM_INFO info;
  GetSystemInfo(&info);
  size_t page = info.dwPageSize;
  unsigned char* mem = VirtualAlloc(NULL, page * 2, MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE);
  CHECK(mem);
  cup_item* rows = (cup_item*)(mem + page - 10 * sizeof(cup_item));
  for (int i = 0; i < 10; i++) rows[i].cid = i ? g_cids[i-1] : 37;
  DWORD old;
  CHECK(VirtualProtect(mem + page, page, PAGE_NOACCESS, &old));
  cup_vector split = {rows, rows + 11, rows + 13};
  CHECK(append_cups(&split) == -1);
  split.end = rows + 10;
  CHECK(append_cups(&split) == n - 9);
  CHECK(split.begin[0].cid == 37 && split.end - split.begin == n + 1);
  CHECK(VirtualFree(mem, 0, MEM_RELEASE));
  items[0] = (cup_item){37, 0xffff};
  cup_vector v = {items, items + 1, items + 1};
  int added = append_cups(&v);
  printf("added=%d expected=%d\n", added, n);
  if (added != n) return 3;
  folders_ready = 1;
  open_folders(&v, &v);
  CHECK(folder_menu == &v && visible == 4);
  CHECK(v.begin[3].cid == 37 && !is_cup_folder(3));
  CHECK(!strcmp(entries[view[3]].name, "Cup Custom"));
  walk(&v);
  CHECK(leaves == g_count + 1 && visited[37]);
  for (int i = 0; i < total; i++) {
    const folder_entry* e = entries + i;
    /* a national cup: Nacional | confederation | country | age */
    int c = strcmp(e->key[0], "Nacional") ? 1 : 2;
    if (c == 2) CHECK(e->nkey == 4);
    if (e->item.cid == 1184) CHECK(!strcmp(e->key[c], "Colombia") && (c == 1 || !strcmp(e->key[1], "CONMEBOL")));
    if (e->item.cid == 4074) CHECK(!strcmp(e->key[c], "Inglaterra") && (c == 1 || !strcmp(e->key[1], "UEFA")));
    if (e->item.cid == 24 || e->item.cid == 3148) CHECK(!strcmp(e->key[c], "Brasil"));
    if (e->item.cid == 1 || e->item.cid == 3161)
      CHECK(!strcmp(e->key[0], "Clubes") && !strcmp(e->key[1], "Global"));
  }
  v.end = v.begin + total;
  g_regs[0] ^= 1;
  open_folders(&v, &v);
  CHECK(!folder_menu);
  printf("%d leaves, full traversal and stale catalog fallback OK\n", leaves);
  return 0;
}
