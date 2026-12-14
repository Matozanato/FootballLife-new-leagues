/* fl26cupfolders.txt: folder <key>|...|<key>|<kind>|<cid>|<reg>|<name>. The keys are the folders, one
   level each (Nacional|UEFA|Rumanía|Mayores: four; Selecciones|UEFA|Mayores: three), <kind> (Copa,
   Supercopa ...) is not shown. A line's depth is its own, so folders of different depths mix. */
#define MAXKEY 6

typedef struct {
  cup_item item;
  char key[MAXKEY][96];
  int nkey;
  char name[256];
} folder_entry;

static folder_entry entries[MAX_CUPS];
static unsigned folder_count[MAX_CUPS];
static int total, level, visible, path_index[MAXKEY], view[MAX_CUPS], folders_ready;

/* one line's keys, cid, reg and name; 0 when it is not a folder line */
static int parse_folder(char* line, folder_entry* e, unsigned* cid, unsigned* reg)
{
  if (strncmp(line, "folder ", 7)) return 0;
  line[strcspn(line, "\r\n")] = 0;
  char* field[MAXKEY + 4];
  int n = 0;
  for (char* p = line + 7; n < MAXKEY + 4; ) {
    field[n++] = p;
    char* bar = strchr(p, '|');
    if (!bar) break;
    *bar = 0;
    p = bar + 1;
  }
  if (n < 5 || n > MAXKEY + 4 || strchr(field[n - 1], '|')) return 0;
  char* end;
  unsigned long c = strtoul(field[n - 3], &end, 10);
  if (end == field[n - 3] || *end) return 0;
  unsigned long r = strtoul(field[n - 2], &end, 10);
  if (end == field[n - 2] || *end) return 0;
  e->nkey = n - 4;
  for (int k = 0; k < e->nkey; k++) {
    if (!field[k][0] || strlen(field[k]) >= sizeof e->key[k]) return 0;
    strcpy(e->key[k], field[k]);
  }
  snprintf(e->name, sizeof e->name, "%s", field[n - 1]);
  *cid = (unsigned)c;
  *reg = (unsigned)r;
  return 1;
}
static void* folder_menu;

static int load_folders(const char* file, const cup_vector* v)
{
  FILE* fp = fopen(file, "rb");
  if (!fp) return 0;
  static int index[65536];
  memset(index, -1, sizeof index);
  total = 0;
  char line[1024];
  while (fgets(line, sizeof line, fp)) {
    if (total >= MAX_CUPS) goto invalid;
    folder_entry* e = &entries[total];
    unsigned cid, reg;
    memset(e, 0, sizeof *e);
    if (!parse_folder(line, e, &cid, &reg) || cid > 65535 || index[cid] >= 0 || reg >= 65535) goto invalid;
    e->item = (cup_item){cid, (uint16_t)reg};
    index[cid] = total++;
  }
  if (ferror(fp) || total != (int)g_count) goto invalid;
  for (size_t i = 0; i < g_count; i++) {
    int k = index[g_cids[i]];
    if (k < 0 || entries[k].item.reg != g_regs[i]) goto invalid;
  }
  for (cup_item* row = v->begin; row != v->end; row++) {
    if (row->cid > 65535) goto invalid;
    int k = index[row->cid];
    if (k < 0) {
      if (row->cid != 37 || total >= MAX_CUPS) goto invalid;
      k = index[37] = total++;
      entries[k] = (folder_entry){.item = *row, .name = "Cup Custom"};
    }
    entries[k].item = *row;
    index[row->cid] = -1;
  }
  if (v->end - v->begin != total) goto invalid;
  fclose(fp);
  return 1;
invalid:
  fclose(fp);
  return 0;
}

static int compare_view(const void* a, const void* b)
{
  const folder_entry* x = &entries[*(const int*)a];
  const folder_entry* y = &entries[*(const int*)b];
  int xf = level < x->nkey, yf = level < y->nkey;
  if (xf != yf) return yf - xf;                      /* folders before cups */
  if (!xf) return strcmp(x->name, y->name);
  /* the age level, a line's last folder: Mayores, then Sub 23, Sub 20 ... (one letter, reversed) */
  if (level == x->nkey - 1 && level == y->nkey - 1 && x->key[level][0] == y->key[level][0])
    return strcmp(y->key[level], x->key[level]);
  return strcmp(x->key[level], y->key[level]);
}

static void build_view(cup_vector* v)
{
  int custom = -1;
  visible = 0;
  for (int i = 0; i < total; i++) {
    if (entries[i].item.cid == 37) {
      custom = i;
      continue;
    }
    int j = 0;
    while (j < level && !strcmp(entries[i].key[j], entries[path_index[j]].key[j])) j++;
    if (j != level) continue;
    if (level < entries[i].nkey) {
      int k = 0;
      while (k < visible && strcmp(entries[i].key[level], entries[view[k]].key[level])) k++;
      if (k < visible) {
        folder_count[view[k]]++;
        continue;
      }
      folder_count[i] = 1;
    }
    view[visible++] = i;
  }
  qsort(view, visible, sizeof view[0], compare_view);
  if (!level && custom >= 0) view[visible++] = custom;
  for (int i = 0; i < visible; i++) v->begin[i] = entries[view[i]].item;
  v->end = v->begin + visible;
}

static int is_cup_folder(unsigned i)
{
  return level < entries[view[i]].nkey && entries[view[i]].item.cid != 37;
}

static void* folder_label(void* out, const char* text, void* menu, unsigned i)
{
  char label[128];
  if (folder_menu && menu == folder_menu && i < (unsigned)visible) {
    const folder_entry* e = &entries[view[i]];
    if (is_cup_folder(i)) {
      snprintf(label, sizeof label, "+ %s (%u)", e->key[level], folder_count[view[i]]);
      text = label;
    } else if (e->name[0] && !strchr(e->name, '?')) text = e->name;
  }
  return ((void* (*)(void*, const char*, size_t))(g_base + 0x402370))(out, text, strlen(text));
}

static void open_folders(void* self, cup_vector* v)
{
  folder_menu = NULL;
  if (!folders_ready || g_menu_mask != 1) return;
  char file[MAX_PATH + 32];
  strcpy(file, g_catalog_path);
  char* tail = strrchr(file, '\\');
  if (!tail) return;
  strcpy(tail + 1, "fl26cupfolders.txt");
  if (!load_folders(file, v)) {
    log_line("folders: missing or mismatched catalog, flat menu");
    return;
  }
  folder_menu = self;
  level = 0;
  build_view(v);
  log_line("folders: %d items, %d roots", total, visible);
}

static void redraw_folders(void* self)
{
  cup_vector* v = (cup_vector*)((char*)self + 0x90);
  cup_vector* info = (cup_vector*)((char*)self + 0xb8);
  build_view(v);
  info->end = info->begin;
  ((void (*)(void*))(g_base + 0xb1cc60))(self);
  ((void (*)(void*, void*))(g_base + 0xb1ca20))(self, info);
  ((void (*)(void*))(g_base + 0xc6bc30))(self);
  ((void (*)(void*, int, int, int, int))(g_base + 0xe41fe0))(self, 0, visible, 1, 0);
  ((void (*)(void*, int))(g_base + 0xb1cf00))(self, 0);
  log_line("folders: level=%d rows=%d", level, visible);
}

static uint64_t folder_decide(void* self, uint64_t a, uint64_t b, uint64_t c)
{
  if (self == folder_menu) {
    int i = ((int (*)(void*))(g_base + 0xe3d140))(self);
    if (i < 0 || i >= visible) return 0;
    if (is_cup_folder(i)) {
      log_line("folders: enter %s", entries[view[i]].key[level]);
      if (level >= MAXKEY) return 0;
      path_index[level++] = view[i];
      redraw_folders(self);
      return 0;
    }
    log_line("folders: open cid=%u", entries[view[i]].item.cid);
  }
  return ((uint64_t (*)(void*,uint64_t,uint64_t,uint64_t))(g_base + 0xc6bdd0))(self,a,b,c);
}

static uint64_t folder_cancel(void* self, uint64_t a, uint64_t b, uint64_t c)
{
  if (self == folder_menu && level) {
    level--;
    redraw_folders(self);
    return 0;
  }
  return ((uint64_t (*)(void*,uint64_t,uint64_t,uint64_t))(g_base + 0xca7010))(self,a,b,c);
}

static int install_folders(uintptr_t* actions, unsigned char* stub)
{
  unsigned char* site = (unsigned char*)(g_base + 0xc6c770);
  if (actions[0] != g_base + 0xc6bdd0 || actions[1] != g_base + 0xca7010 ||
      *site != 0xe8 || site + 5 + *(int32_t*)(site+1) != (unsigned char*)(g_base + 0x402370)) return 0;
  /* Painter keeps CupSelect in r14 and row index in r15d. */
  unsigned char code[] = {0x4d,0x89,0xf0,0x45,0x89,0xf9,0x48,0xb8,0,0,0,0,0,0,0,0,0xff,0xe0};
  uintptr_t target = (uintptr_t)folder_label;
  memcpy(code + 8, &target, sizeof target);
  memcpy(stub, code, sizeof code);
  DWORD old, vt;
  if (!VirtualProtect(actions, 16, PAGE_READWRITE, &vt)) return 0;
  if (!VirtualProtect(site, 5, PAGE_EXECUTE_READWRITE, &old)) {
    VirtualProtect(actions, 16, vt, &vt);
    return 0;
  }
  *(int32_t*)(site + 1) = (int32_t)(stub - (site + 5));
  actions[0] = (uintptr_t)folder_decide;
  actions[1] = (uintptr_t)folder_cancel;
  VirtualProtect(site, 5, old, &old);
  VirtualProtect(actions, 16, vt, &vt);
  FlushInstructionCache(GetCurrentProcess(), stub, sizeof code);
  FlushInstructionCache(GetCurrentProcess(), site, 5);
  return 1;
}
