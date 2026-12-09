/* fl26regen.dll -- regens that are new players: a new name from their own country, a new
 * potential, and the game's own growth on top.
 *
 * What the game does (measured 2026-09-30, docs/findings.md "regens"): nobody leaves the
 * database. At the New Year (day 364 -> 0) every player first ages by one, then a retiring
 * player is handed to 0x141534cc0(rec), which turns him back into a 16-year-old IN PLACE: same
 * id, same array slot, same name, same face. It pulls each of the 25 abilities back by the
 * growth from 16 to his age, then nudges them twice toward a target taken from the player's
 * side-table dword (block + 0x1676324 + index*4, bits 17..23 -- call it p; the target is
 * 0.5*p + 30), and keeps p. So a regenerated Messi is a 16-year-old Messi with Messi's
 * potential: the same star again, under the same name.
 *
 * The save does not keep names. On a load, 0x1412e5eb0 merges each saved player (0x9c-byte
 * record, id at +0x24) with the database record of the same id and copies the database name
 * back in; the saved age stays. So a name we give a regen is gone after every load unless we
 * give it again.
 *
 * What this does, with two wrapped functions:
 *
 *   0x141534cc0 regen(rec)  before: write a new p into the side table (a bell curve around
 *                           the database's middle, a rare high one), so the game's own two
 *                           passes pull the new 16-year-old toward HIS level, not the old
 *                           player's. after: a new name.
 *   0x1412e5eb0 unpack()    before: while the edit block still holds the database, remember
 *                           every id's database age. after: the saved ages are in; a real
 *                           player is exactly k years older than in the database (k = years
 *                           played, the same for all -- taken as the most common difference),
 *                           a regen is younger than that. Each regen gets its name again.
 *
 * The name is a pure function of the id and the database: the family name of one player of
 * the same nationality and the given name of another, in that nationality's own order
 * ("Sui Weijie" stays family-first), with the family name's own shirt spelling. The pools are
 * built once from the database, sorted, so their order never depends on array order: a thread
 * reads it while it sits in the block at the title screen (a load reads it from there too).
 * Not the block before the first regen: by then a new career has dropped retired players
 * (FL27: 25866 of 26395), and every regen would get another name at its first load.
 * The same id always gets the same name, so a regen keeps it across saves and loads. A world
 * built again with other players can change a regen's name; nothing else can.
 *
 * The face: the game loads a real face (Asset\model\character\face\real\<id>\...) and a
 * portrait (common\render\symbol\player\<id>.dds) by the id alone -- no flag in
 * PlayerAppearance.bin tells it to (checked 2026-09-30 against the 14,487 players that have one).
 * So a regen shows the old player's face. fl26_regen_is(id) lets the Lua loader send those file
 * requests to a name that does not exist, and the game draws the generic face from the
 * player's appearance data instead.
 *
 * Nothing else is touched: no ability is written by us, the growth type is still the game's
 * own random pick, and a player the game does not regenerate is never looked at twice.
 *
 * Built with `zig cc` (tools/native/build-regen.sh). Our own code, no third-party binaries.
 */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdint.h>
#include <string.h>
#include <stdlib.h>
#include <stdio.h>
#include <stdarg.h>

#define REGEN_RVA   0x1534cc0
#define UNPACK_RVA  0x12e5eb0
#define OWNER_RVA   0x3705e10          /* block = [[exe + OWNER_RVA] + 0x48]                  */
#define COUNT_INSN  0x14bc9c8          /* mov eax, [rcx + disp32] -- the player count         */
#define SIDE_INSN   0x1534d19          /* lea r13, [rax + disp32] -- the side table (in regen)*/
#define SLIM_INSN   0x1534d28          /* mov ecx, imm32          -- side table size          */
#define BH1_INSN    0x12e5f0c          /* mov r13, [rip + disp32] -- saved players (unpack)   */
#define PH1_INSN    0x12e5f13          /* mov r12d, [rip + disp32] -- saved player count      */
#define APP_CNT_INSN 0x14bd16f         /* movzx eax, word [rcx + disp32] -- appearance count  */
#define APP_CAP_INSN 0x14bd17f         /* mov ecx, imm32                 -- appearance capacity */
#define APP_TAB_INSN 0x14bd1bd         /* lea rcx, [rdx + disp32]        -- appearance records */
#define APP_LKC     0x14bd160          /* lookup by id, copy out (obj, out, key) -> al        */
#define APP_LKP     0x14bd220          /* lookup by id, pointer (obj, key) -> record or 0     */
#define APP_LOAD    0x14bd7ad          /* the loader of PlayerAppearance.bin: count = size / 60 */
#define APP_OWNER   0x60              /* appearance object = [[exe + OWNER_RVA] + 0x60]      */
#define APP_STRIDE  0x48               /* u32 id, 8 zero bytes, 56 appearance bytes, u32 zero */
#define APP_DATA    0x0c
#define APP_LEN     56

#define STRIDE    0x17c
#define R_AGE     0x1c                 /* & 0x3f, years                                       */
#define R_INDEX   0x2c                 /* u16, index into the side table                      */
#define R_ID      0x30
#define R_NAME    0x38
#define R_SHIRT   0x75
#define R_SHIRT2  0xb2
#define NAME_LEN  0x3d
#define R_NAT     0x144                /* & 0x1ff                                             */
#define SAVE_REC  0x9c
#define SAVE_ID   0x24

#define MAX_PLAYERS 200000
#define MAP_BITS  18
#define MIN_POOL  8

/* the first bytes of each function, as this build has them; both are position-free */
static const unsigned char SIG_REGEN[15]  = { 0x48,0x8b,0xc4, 0x55, 0x53, 0x56, 0x57, 0x41,0x54, 0x41,0x55, 0x41,0x56, 0x41,0x57 };
/* the loader's head, 0x1414bd7ad .. 0x1414bd7c9: rbp = size / 60 with no cap (see app_guard) */
static const unsigned char SIG_APPLOAD[28] = { 0x48,0xb8,0x89,0x88,0x88,0x88,0x88,0x88,0x88,0x88, 0x48,0x8b,0xfa,
                                               0x49,0xf7,0xe0, 0x33,0xdb, 0x4c,0x8b,0xf1, 0x48,0x8b,0xea,
                                               0x48,0xc1,0xed,0x05 };
static const unsigned char SIG_LKC[15] = { 0x48,0x89,0x5c,0x24,0x20, 0x4c,0x89,0x44,0x24,0x18, 0x56, 0x48,0x83,0xec,0x20 };
static const unsigned char SIG_LKP[17] = { 0x48,0x89,0x54,0x24,0x10, 0x53, 0x48,0x83,0xec,0x20, 0x0f,0xb7,0x81,0,0,0,0 };
static const unsigned char SIG_UNPACK[19] ={ 0x48,0x8b,0xc4, 0x55, 0x41,0x54, 0x41,0x55, 0x41,0x56, 0x41,0x57,
                                              0x48,0x8d,0xa8,0xa8,0xfb,0xff,0xff };

static uint64_t g_base;
static int      g_flags;               /* 1 = names, 2 = potential                            */
static uint32_t g_count_disp, g_side_disp, g_side_lim;
static uint64_t g_bh1, g_ph1;          /* addresses of the two unpack globals                 */
typedef void     (*regen_fn)(unsigned char*);
typedef uint64_t (*unpack_fn)(void*);
static regen_fn  g_regen;
static unpack_fn g_unpack;
static uint32_t  g_stat[8];            /* regens, named at regen, loads, named at load, k, pool size, potentials, skipped */
static uint64_t  g_rng;

/* ---- log the loader drains into sider.log ---- */
static char g_log[4096];
static volatile long g_log_len;
static void logf(const char* fmt, ...)
{
  char line[256];
  va_list ap; va_start(ap, fmt);
  int n = vsnprintf(line, sizeof line - 1, fmt, ap);
  va_end(ap);
  if (n < 0) return;
  if (n > (int)sizeof line - 2) n = (int)sizeof line - 2;
  line[n++] = '\n';
  long len = g_log_len;
  if (len + n >= (long)sizeof g_log) return;
  memcpy(g_log + len, line, n);
  g_log_len = len + n;
}

static unsigned char* block(void)
{
  unsigned char* owner = *(unsigned char**)(uintptr_t)(g_base + OWNER_RVA);
  return owner ? *(unsigned char**)(owner + 0x48) : 0;
}
static uint32_t player_count(unsigned char* blk)
{
  uint32_t n = *(uint32_t*)(blk + g_count_disp);
  return n > MAX_PLAYERS ? 0 : n;
}
static uint64_t mix(uint64_t x)
{
  x += 0x9e3779b97f4a7c15ull;
  x = (x ^ (x >> 30)) * 0xbf58476d1ce4e5b9ull;
  x = (x ^ (x >> 27)) * 0x94d049bb133111ebull;
  return x ^ (x >> 31);
}

/* ---- folding: "Nenê" -> "NENE", so a name can be matched against its shirt spelling ---- */
static const char* const FOLD[192] = {
"A","A","A","A","A","A","AE","C","E","E","E","E","I","I","I","I","D","N","O","O","O","O","O","","O","U","U","U","U","Y","TH","SS","A","A","A","A","A","A","AE","C","E","E","E","E","I","I","I","I","D","N","O","O","O","O","O","","O","U","U","U","U","Y","TH","Y","A","A","A","A","A","A","C","C","C","C","C","C","C","C","D","D","D","D","E","E","E","E","E","E","E","E","E","E","G","G","G","G","G","G","G","G","H","H","H","H","I","I","I","I","I","I","I","I","I","I","IJ","IJ","J","J","K","K","K","L","L","L","L","L","L","L","L","L","L","N","N","N","N","N","N","N","N","N","O","O","O","O","O","O","OE","OE","R","R","R","R","R","R","S","S","S","S","S","S","S","S","T","T","T","T","T","T","U","U","U","U","U","U","U","U","U","U","U","U","W","W","Y","Y","Y","Z","Z","Z","Z","Z","Z","S",};

/* A-Z and single spaces only; anything else is dropped */
static void fold(const char* s, char* out, int cap)
{
  int n = 0;
  const unsigned char* p = (const unsigned char*)s;
  while (*p && n < cap - 3) {
    unsigned c = *p;
    if (c < 0x80) {
      p++;
      if (c >= 'a' && c <= 'z') c -= 32;
      if ((c >= 'A' && c <= 'Z')) out[n++] = (char)c;
      else if (c == ' ' && n && out[n - 1] != ' ') out[n++] = ' ';
    } else if ((c & 0xe0) == 0xc0 && p[1]) {
      unsigned cp = ((c & 0x1f) << 6) | (p[1] & 0x3f);
      p += 2;
      if (cp >= 0xc0 && cp < 0x180) for (const char* f = FOLD[cp - 0xc0]; *f && n < cap - 1; f++) out[n++] = *f;
    } else {
      p++;
      while ((*p & 0xc0) == 0x80) p++;
    }
  }
  while (n && out[n - 1] == ' ') n--;
  out[n] = 0;
}

/* ---- name pools ---- */
typedef struct { uint16_t nat; uint8_t order; char given[NAME_LEN]; char family[NAME_LEN]; char shirt[NAME_LEN]; } entry_t;
static entry_t* g_pool;
static int      g_npool;
static int      g_nat_start[513], g_nat_end[513];

static int entry_cmp(const void* a, const void* b)
{
  const entry_t *x = a, *y = b;
  if (x->nat != y->nat) return x->nat < y->nat ? -1 : 1;
  if (x->order != y->order) return x->order < y->order ? -1 : 1;
  int c = strcmp(x->family, y->family);
  return c ? c : strcmp(x->given, y->given);
}

static void copy_field(char* dst, const char* src, int n)
{
  int len = 0;
  while (len < n - 1 && src[len]) len++;
  memcpy(dst, src, len); dst[len] = 0;
}

/* A player's name split into given and family parts, using the shirt name to tell which is
   which. 0 = given first ("Roque Santa Cruz", shirt SANTA CRUZ), 1 = family first ("Sui Weijie",
   shirt SUI), -1 = no clean split (one word, an initial, a shirt nickname). */
static int split(const char* name, const char* shirt, char* given, char* family, int* whole)
{
  *whole = 0;
  const char* sp = strchr(name, ' ');
  if (!sp || !shirt[0]) return -1;
  char fs[80], ft[80], fh[80], head[NAME_LEN];
  fold(shirt, fs, sizeof fs);
  if (!fs[0]) return -1;
  int hl = (int)(sp - name); if (hl >= NAME_LEN) return -1;
  memcpy(head, name, hl); head[hl] = 0;
  fold(sp + 1, ft, sizeof ft);
  fold(head, fh, sizeof fh);
  if (strchr(head, '.') || strchr(sp + 1, '.')) return -1;
  if (!ft[0] || !fh[0]) return -1;             /* "Tahj ": a trailing space is no family name */
  /* "Duje Čop" in the shirt slot too, letter for letter: a player a world wrote (Mod Studio
     before 0.1.8 put the whole name in all four slots). The game's own shirts are capitals, so
     this is no family-first shirt; read it given-first, or 431 such Croats tip Croatia over and
     every Croatian regen comes out "Ivan Duje". The shirt we keep is the family name. */
  if (!strcmp(name, shirt)) {
    copy_field(given, head, NAME_LEN); copy_field(family, sp + 1, NAME_LEN);
    *whole = 2;
    return 0;
  }
  if (!strcmp(ft, fs)) { copy_field(given, head, NAME_LEN); copy_field(family, sp + 1, NAME_LEN); return 0; }
  if (!strcmp(fh, fs)) { copy_field(family, head, NAME_LEN); copy_field(given, sp + 1, NAME_LEN); return 1; }
  /* "Wu Lei", shirt WU LEI: the whole name on the shirt. In China and Korea that is the rule,
     and the name is family first; build_pools decides per country whether to believe it. */
  char fn[80]; fold(name, fn, sizeof fn);
  if (!strcmp(fn, fs) && !strchr(sp + 1, ' ')) {
    copy_field(family, head, NAME_LEN); copy_field(given, sp + 1, NAME_LEN); *whole = 1;
  }
  return -1;
}

static SRWLOCK g_pool_lock = SRWLOCK_INIT;
static void build_pools_locked(unsigned char* blk, uint32_t n, const char* from);
static void build_pools(unsigned char* blk, uint32_t n, const char* from)
{
  if (g_pool || !blk || !n) return;
  AcquireSRWLockExclusive(&g_pool_lock);       /* the start thread and the game's hooks */
  if (!g_pool) build_pools_locked(blk, n, from);
  ReleaseSRWLockExclusive(&g_pool_lock);
}
static void build_pools_locked(unsigned char* blk, uint32_t n, const char* from)
{
  entry_t* e = (entry_t*)malloc((size_t)n * sizeof(entry_t));
  if (!e) return;
  /* two passes. The first counts per country the given-first names, the family-first names and
     the whole-name shirts (those vote family-first). The second keeps only the country's own
     order: a family-first name in Spain or Brazil is almost always a first-name shirt ("Rodrigo
     Bondoso", shirt RODRIGO), and a given-first name in China the odd western spelling. */
  static int first[513], last[513];
  memset(first, 0, sizeof first); memset(last, 0, sizeof last);
  int k = 0;
  for (int pass = 0; pass < 2; pass++)
  for (uint32_t i = 0; i < n; i++) {
    unsigned char* r = blk + (size_t)i * STRIDE;
    if (!*(uint32_t*)(r + R_ID)) continue;
    char name[NAME_LEN + 1], shirt[NAME_LEN + 1];
    memcpy(name, r + R_NAME, NAME_LEN); name[NAME_LEN] = 0;
    memcpy(shirt, r + R_SHIRT, NAME_LEN); shirt[NAME_LEN] = 0;
    unsigned nat = *(uint16_t*)(r + R_NAT) & 0x1ff;
    int w1;
    int o = split(name, shirt, e[k].given, e[k].family, &w1);
    if (pass == 0) { if (o == 0) first[nat]++; else if (o == 1 || w1) last[nat]++; continue; }
    if (w1 == 2) fold(e[k].family, shirt, NAME_LEN);   /* KOVACIC, as the game spells a shirt */
    int own = last[nat] > first[nat];
    if (o < 0) {
      if (!w1 || !own) continue;
      o = 1;
      fold(e[k].family, shirt, NAME_LEN);      /* the family name alone on the shirt */
    }
    if (o != own) continue;
    copy_field(e[k].shirt, shirt, NAME_LEN);
    e[k].order = (uint8_t)o;
    e[k].nat = (uint16_t)nat;
    k++;
  }
  qsort(e, k, sizeof *e, entry_cmp);
  int w = 0;                                   /* the same name twice counts once */
  for (int i = 0; i < k; i++) if (!w || entry_cmp(&e[w - 1], &e[i])) e[w++] = e[i];
  for (int i = 0; i < 513; i++) g_nat_start[i] = g_nat_end[i] = 0;
  for (int i = 0; i < w; i++) {
    if (i == 0 || e[i].nat != e[i - 1].nat) g_nat_start[e[i].nat] = i;
    g_nat_end[e[i].nat] = i + 1;
  }
  g_npool = w; g_stat[5] = (uint32_t)w;
  MemoryBarrier();
  g_pool = e;
  logf("name pools: %d names from %u players (%s)", w, n, from);
}

/* the database at the title screen: the block holds it from the start until a career is made
   or loaded. Taken once it has stood still for eight seconds -- never mid-load. */
static int readable(const void* p, size_t len)
{
  const unsigned char* a = (const unsigned char*)p;
  while (len) {
    MEMORY_BASIC_INFORMATION mi;
    if (!VirtualQuery(a, &mi, sizeof mi) || mi.State != MEM_COMMIT ||
        (mi.Protect & (PAGE_NOACCESS | PAGE_GUARD)) ||
        !(mi.Protect & (PAGE_READONLY | PAGE_READWRITE | PAGE_WRITECOPY |
                        PAGE_EXECUTE_READ | PAGE_EXECUTE_READWRITE | PAGE_EXECUTE_WRITECOPY))) return 0;
    size_t left = (size_t)((const unsigned char*)mi.BaseAddress + mi.RegionSize - a);
    if (left >= len) return 1;
    a += left; len -= left;
  }
  return 1;
}
static uint64_t db_hash(unsigned char** pblk, uint32_t* pn)
{
  unsigned char* owner = *(unsigned char* volatile*)(uintptr_t)(g_base + OWNER_RVA);
  unsigned char* blk = owner && readable(owner + 0x48, 8) ? *(unsigned char* volatile*)(owner + 0x48) : 0;
  uint32_t n = blk && readable(blk + g_count_disp, 4) ? player_count(blk) : 0;
  *pblk = blk; *pn = n;
  if (!n || !readable(blk, (size_t)n * STRIDE)) return 0;
  uint64_t h = mix((uint64_t)n);
  for (uint32_t i = 0; i < n; i++) {
    const unsigned char* r = blk + (size_t)i * STRIDE;
    uint64_t nm; memcpy(&nm, r + R_NAME, 8);
    h = mix(h ^ *(const uint32_t*)(r + R_ID) ^ ((uint64_t)(*(const uint16_t*)(r + R_NAT) & 0x1ff) << 32) ^ nm);
  }
  return h;
}
/* Only reads. (A career created with this running crashed twice at 0x141fea5ba -- the stock
   null bug fl26nullguard.lua fixes; the build before this one, no thread, crashed there too.) */
static uint64_t g_db_hash;                     /* the database the pools came from */
static void db_ages(const unsigned char* blk, uint32_t n);
static DWORD WINAPI pool_thread(LPVOID unused)
{
  (void)unused;
  uint64_t last = 0; int still = 0;
  for (int t = 0; t < 3600 && !g_pool; t++) {  /* an hour at most; then the hooks build them */
    Sleep(1000);
    unsigned char* blk; uint32_t n;
    uint64_t h = db_hash(&blk, &n);
    if (!h || h != last) { last = h; still = 0; continue; }
    if (++still >= 8) { g_db_hash = h; db_ages(blk, n); build_pools(blk, n, "the database at the start"); }
  }
  return 0;
}

static void put_name(unsigned char* dst, const char* s)
{
  int len = (int)strlen(s);
  if (len > NAME_LEN - 1) {                    /* never cut a UTF-8 letter in half */
    len = NAME_LEN - 1;
    while (len && ((unsigned char)s[len] & 0xc0) == 0x80) len--;
  }
  memset(dst, 0, NAME_LEN);
  memcpy(dst, s, len);
}

/* the new name of player `id`: 1 if written */
static int rename_player(unsigned char* r)
{
  if (!g_pool || !g_npool) return 0;
  uint32_t id = *(uint32_t*)(r + R_ID);
  unsigned nat = *(uint16_t*)(r + R_NAT) & 0x1ff;
  int s = g_nat_start[nat], e = g_nat_end[nat];
  if (e - s < MIN_POOL) { s = 0; e = g_npool; }  /* too few names of that country: any */
  int n = e - s;
  char old[NAME_LEN + 1]; memcpy(old, r + R_NAME, NAME_LEN); old[NAME_LEN] = 0;
  uint64_t h = mix((uint64_t)id * 0x2545f4914f6cdd1dull + 0xf126e6);
  for (int t = 0; t < 16; t++, h = mix(h)) {
    const entry_t* fam = &g_pool[s + (int)(h % (uint64_t)n)];
    const entry_t* giv = 0;
    uint64_t g = mix(h ^ 0x51ed);
    for (int u = 0; u < n && !giv; u++) {
      const entry_t* c = &g_pool[s + (int)((g + (uint64_t)u) % (uint64_t)n)];
      if (c->order == fam->order && strcmp(c->given, fam->given)) giv = c;
    }
    if (!giv) continue;
    char name[2 * NAME_LEN + 2];
    if (fam->order == 0) snprintf(name, sizeof name, "%s %s", giv->given, fam->family);
    else                 snprintf(name, sizeof name, "%s %s", fam->family, giv->given);
    if (!strcmp(name, old)) continue;
    put_name(r + R_NAME, name);
    put_name(r + R_SHIRT, fam->shirt);
    put_name(r + R_SHIRT2, fam->shirt);
    return 1;
  }
  return 0;
}

/* ---- potential: a bell curve 58..88 around 73, and one in thirty a gem up to 97 ---- */
static unsigned draw_potential(uint32_t id)
{
  g_rng = mix(g_rng ^ id ^ GetTickCount64());
  uint64_t r = g_rng;
  unsigned p = 58 + (unsigned)(r % 11) + (unsigned)((r >> 8) % 11) + (unsigned)((r >> 16) % 11);
  if (((r >> 24) % 30) == 0) p += 5 + (unsigned)((r >> 32) % 5);
  return p > 99 ? 99 : p;
}

/* ---- which ids are regens: the loader asks, so it can hide their real face ---- */
#define SET_BITS 20                            /* ids below 1,048,576 (NewLife goes to 999,999) */
static uint8_t g_regen_set[(1u << SET_BITS) / 8];
static void set_regen(uint32_t id) { if (id < (1u << SET_BITS)) g_regen_set[id >> 3] |= (uint8_t)(1u << (id & 7)); }
/* B599 (antonimus_, 07.12.2026, beta 2 with GigaPack: Arturo Vidal and Marcelo Diaz, 39 and 40, wore
   a generated face with Regen on, their own with it off; their names were their own). The list of
   regens was cleared only when a save was loaded, so the regens of one career stayed regens in the
   next one started in the same run of the game (and in Edit, Exhibition): their real face hidden,
   their appearance record a pack face. Each faces pass now checks the list against the block the
   game holds: a regen who there is not younger than the database says (another career, or no career
   at all) is a regen no more, and his record gets back what it held before the pack face. The
   database's ages by id (+1, 0 = unknown), from the start thread and every load */
static uint8_t g_dbage[1u << SET_BITS];
static uint8_t g_curage[1u << SET_BITS];       /* the regens' ages in the block of one check (+1) */
static volatile LONG g_dbage_ok;
static void db_ages(const unsigned char* blk, uint32_t n)
{
  for (uint32_t i = 0; i < n; i++) {
    const unsigned char* r = blk + (size_t)i * STRIDE;
    uint32_t id = *(const uint32_t*)(r + R_ID);
    if (id && id < (1u << SET_BITS)) g_dbage[id] = (uint8_t)((r[R_AGE] & 0x3f) + 1);
  }
  if (n) InterlockedExchange(&g_dbage_ok, 1);
}

/* ---- faces: a regen gets one of the pack's faces of his part of the world ----
 *
 * The game draws a player from a sorted table of 72-byte records at [[exe + 0x3705e10] + 0x60]
 * + 0x50910 (count u16 at + 0x260552), filled from PlayerAppearance.bin: u32 id, 8 zero bytes,
 * the 56 bytes of that file's record after the id. Writing other bytes into a record (keeping
 * the id) changes the 3D face the game renders for that id. The pack file (fl26regen_faces.bin,
 * shipped with the portraits, not with this code) holds a nationality -> group map and a list of
 * faces, each a group, a portrait number and the 56 bytes. A regen gets face mix(id) of his
 * group, so the same regen always gets the same face and the same portrait
 * (common\render\symbol\player\regen\<number>.dds, the loader rewrites the request). The
 * records are written again every so often (the loader calls fl26_regen_faces), so a table the
 * game builds again gets them back. The version 2 pack is the face pool (tools/facepool.py):
 * 32,000 faces made from numbers in two blocks, none a real player's, and without portraits
 * (the game shows its own picture for a player without one). */
typedef struct { uint8_t group, block; uint16_t key; uint8_t data[APP_LEN]; } face_t;
static uint8_t  g_nat_group[512];
static face_t*  g_faces;
static int      g_nfaces;
static uint32_t g_app_cnt_disp, g_app_cap, g_app_tab_disp;
#define MAX_RLIST 65536
static uint32_t g_rlist_id[MAX_RLIST];
static int16_t  g_rlist_face[MAX_RLIST];
static int      g_nrlist;
/* B599: what the regen's appearance record held before his pack face went over it (has = 0: he
   had no record then), given back when he stops being a regen (regen_unwear) */
static unsigned char g_rlist_orig[MAX_RLIST][APP_LEN];
static uint8_t  g_rlist_has[MAX_RLIST];

/* the faces of each group, in the pack's order (made at the load): a pool of 20,000 faces is
   not walked twice for every player of a 100,000-player world. A version 2 face's second byte
   is its block (tools/facepool.py BLOCKS): the faces of block 0 come first in a group's index,
   the later blocks' after them, each in the pack's order; g_all_idx is the same for the whole
   pack (a nationality the pack does not place). */
static int32_t* g_grp_idx;
static int32_t* g_all_idx;
static int      g_grp_start[256], g_grp_cnt[256], g_grp_cnt0[256], g_nfaces0;
/* face k of n, of which the first n0 are block 0. One block (a version 1 pack, the 06.11. pool):
   k mod n, the face as before the blocks. With later blocks the pick stays the old one for n0 of
   n players: a second number of the id says whether he takes one of block 0 (the face he had
   with a pack of block 0 alone) or one of the faces added after it, so a bigger pool keeps most
   of a career's faces and every face is still worn as often */
static int pick_of(uint32_t id, uint64_t k, int n, int n0)
{
  if (n0 <= 0 || n0 >= n) return (int)(k % (uint64_t)n);
  if (mix(id ^ 0xb10c5eedull) % (uint64_t)n < (uint64_t)n0) return (int)(k % (uint64_t)n0);
  return n0 + (int)(k % (uint64_t)(n - n0));
}
/* a face of the pool named for a player (mato 22.11.2026, the face by his miniface: skin, hair,
   beard): fl26world.txt's "poolface <id>:<k>" lines, k the face's place in the pack -- facepool.py
   keeps every face at its place, so k is the same face with every pack of the pool. It goes over
   the id's own pick; a k the loaded pack does not have is left out (the id's own pick). Open
   addressing, written at the load before the faces pass reads it: no sort, nothing to seal */
#define PICK_BITS 18                           /* 262,144 slots: every player id is under 2^18 */
#define MAX_PICK  ((1u << PICK_BITS) / 2)      /* half full at most, short probes */
static uint32_t g_pick_id[1u << PICK_BITS];
static int32_t  g_pick_face[1u << PICK_BITS];
static int      g_npick;
static int picked_face(uint32_t id)
{
  if (!g_npick) return -1;
  uint32_t m = (1u << PICK_BITS) - 1, i = (uint32_t)mix(id ^ 0x9f1cull) & m;
  while (g_pick_id[i]) { if (g_pick_id[i] == id) return g_pick_face[i]; i = (i + 1) & m; }
  return -1;
}
static int face_of(uint32_t id, unsigned nat)
{
  if (!g_nfaces) return -1;
  int p = picked_face(id);
  if (p >= 0 && p < g_nfaces) return p;
  /* a nationality the pack does not place, or a group without faces: any face of the pack.
     The k-th face of the group in the pack's order, as before the index (the same face for
     the same id with a version 1 pack) */
  int g = nat < 512 ? g_nat_group[nat] : 0xff, n = g_grp_cnt[g];
  uint64_t k = mix(id ^ 0x5eedfaceull);
  if (!n || !g_grp_idx) return g_all_idx ? g_all_idx[pick_of(id, k, g_nfaces, g_nfaces0)] : (int)(k % (uint64_t)g_nfaces);
  return g_grp_idx[g_grp_start[g] + pick_of(id, k, n, g_grp_cnt0[g])];
}
static unsigned char* app_record(uint32_t id)
{
  unsigned char* owner = *(unsigned char**)(uintptr_t)(g_base + OWNER_RVA);
  unsigned char* obj = owner ? *(unsigned char**)(owner + APP_OWNER) : 0;
  if (!obj || !g_app_tab_disp) return 0;
  unsigned n = *(uint16_t*)(obj + g_app_cnt_disp);
  if (n > g_app_cap) return 0;
  unsigned char* t = obj + g_app_tab_disp;
  unsigned lo = 0, hi = n;                     /* the game's own order: unsigned ids, 0 last */
  while (lo < hi) {
    unsigned mid = (lo + hi) / 2;
    uint32_t v = *(uint32_t*)(t + (size_t)mid * APP_STRIDE);
    if (v - 1 < id - 1) lo = mid + 1; else hi = mid;
  }
  return lo < n && *(uint32_t*)(t + (size_t)lo * APP_STRIDE) == id ? t + (size_t)lo * APP_STRIDE : 0;
}
static unsigned g_written;                     /* face records written since the last pass */
static unsigned char* app_insert(uint32_t id);
static int apply_face(uint32_t id, int f, int add)
{
  unsigned char* r = f < 0 ? 0 : add ? app_insert(id) : app_record(id);
  if (!r) return 0;
  if (memcmp(r + APP_DATA, g_faces[f].data, APP_LEN)) { memcpy(r + APP_DATA, g_faces[f].data, APP_LEN); g_written++; }
  return 1;
}
/* f57 (david83, 01.12.2026: a skin colour set in Edit was gone in a new Master League) --
   diagnostics only, the face written is the same: a new player's face written over a record the
   table already held (his own, *own = 1), and that record's skin (bits 0-2 of byte 33 of the 56)
   when it was not the pack face's (*differed = 1) */
#define APP_SKIN 33
static void note_regen(unsigned char* rec)
{
  uint32_t id = *(uint32_t*)(rec + R_ID);
  if (id >= (1u << SET_BITS) || (g_regen_set[id >> 3] >> (id & 7) & 1)) return;
  set_regen(id);
  if (g_nrlist >= MAX_RLIST) return;
  int f = face_of(id, *(uint16_t*)(rec + R_NAT) & 0x1ff);
  unsigned char* ar = app_record(id);
  g_rlist_has[g_nrlist] = ar != 0;
  if (ar) memcpy(g_rlist_orig[g_nrlist], ar + APP_DATA, APP_LEN);
  g_rlist_id[g_nrlist] = id; g_rlist_face[g_nrlist] = (int16_t)f; g_nrlist++;
  apply_face(id, f, 0);
}
/* B599: regen i is a regen no more -- his record back as it was, if it still holds his pack face
   (a table the game built again holds the game's own: left alone) */
static int regen_unwear(int i)
{
  int f = g_rlist_face[i];
  if (!g_rlist_has[i] || f < 0 || f >= g_nfaces) return 0;
  unsigned char* r = app_record(g_rlist_id[i]);
  if (!r || memcmp(r + APP_DATA, g_faces[f].data, APP_LEN)) return 0;
  memcpy(r + APP_DATA, g_rlist_orig[i], APP_LEN);
  return 1;
}
static void regens_forget(void)                 /* before the list is made again (a load) */
{
  for (int i = 0; i < g_nrlist; i++) regen_unwear(i);
  memset(g_regen_set, 0, sizeof g_regen_set);
  g_nrlist = 0;
}
/* B599: the regens checked against the block (a faces pass). k = years played there, the most
   common difference to the database's age, as at a load. A regen whose age there is not below the
   database's + k is no regen of this block: dropped. One not in the block, or of an id the
   database does not know, stays as he is. Returns how many were dropped */
static unsigned g_check_ms = 2000;              /* at most one check in this long: a walk of the block (~2 ms GigaPack) */
static int regens_check(unsigned char* blk)
{
  if (!g_nrlist || !blk || !g_dbage_ok) return 0;
  static ULONGLONG last;
  ULONGLONG now = GetTickCount64();
  if (g_check_ms && last && now - last < g_check_ms) return 0;
  last = now;
  uint32_t n = player_count(blk), hist[128] = {0}, seen = 0;
  for (int i = 0; i < g_nrlist; i++) g_curage[g_rlist_id[i]] = 0;
  for (uint32_t i = 0; i < n; i++) {
    const unsigned char* r = blk + (size_t)i * STRIDE;
    uint32_t id = *(const uint32_t*)(r + R_ID);
    if (!id || id >= (1u << SET_BITS) || !g_dbage[id]) continue;
    int age = r[R_AGE] & 0x3f;
    hist[(age - (g_dbage[id] - 1) + 64) & 127]++; seen++;
    if (g_regen_set[id >> 3] >> (id & 7) & 1) g_curage[id] = (uint8_t)(age + 1);
  }
  if (seen < 64) return 0;                     /* not a database: nothing to tell by */
  int k = 0;
  for (int d = 1; d < 128; d++) if (hist[d] > hist[k]) k = d;
  k -= 64;
  int dropped = 0, j = 0;
  uint32_t ids[8];
  for (int i = 0; i < g_nrlist; i++) {
    uint32_t id = g_rlist_id[i];
    int a = g_curage[id], db = g_dbage[id];
    if (a && db && (a - 1) >= (db - 1) + k) {
      regen_unwear(i);
      g_regen_set[id >> 3] &= (uint8_t)~(1u << (id & 7));
      if (dropped < 8) ids[dropped] = id;
      dropped++;
      continue;
    }
    if (j != i) {
      g_rlist_id[j] = id; g_rlist_face[j] = g_rlist_face[i]; g_rlist_has[j] = g_rlist_has[i];
      memcpy(g_rlist_orig[j], g_rlist_orig[i], APP_LEN);
    }
    j++;
  }
  g_nrlist = j;
  if (dropped) {
    static int told;
    if (told++ < 20) {
      char s[8 * 12 + 1]; int o = 0; s[0] = 0;
      for (int i = 0; i < dropped && i < 8; i++) o += snprintf(s + o, sizeof s - o, i ? " %u" : "%u", ids[i]);
      logf("regens: %d no longer younger than the database here (%d year(s) played in this block): "
           "own face back (%s%s); %d regens stay", dropped, k, s, dropped > 8 ? " ..." : "", g_nrlist);
    }
  }
  return dropped;
}

/* ---- new players: the world's own players get a pack face too (GitHub #52) ----
 *
 * A player the builder made (a new club's squad, an imported one) has no face of his own: the
 * game gives every one of them the same default look. The loader passes the ids the world file
 * lists (fl26_regen_new), and each of those players the database holds gets a face of his part
 * of the world, by nationality, as a regen does. A player with his own face or portrait is left
 * out of the list by the builder; "keep" marks one with only his own portrait, who gets the 3D
 * face but keeps his picture. The list is found again whenever the database block changes. */
/* ranges; a 86-league world lists 4759 (4096 left 663 without faces). 24.11.2026 (t2_ecom, GigaPack
   made editable and built again): 108,699 new players in more than 32,768 ranges, and the 38,876
   of the highest ids (all of Ligue 3) kept the game's one default head. Every id is under
   262,144, so the list never holds more than 131,072 ranges (every other id). 1.2 MB */
#define MAX_NEW 131072
static uint32_t g_new_lo[MAX_NEW], g_new_hi[MAX_NEW];
static uint8_t  g_new_keep[MAX_NEW];
static int      g_nnew;
static uint32_t g_new_min = 0xffffffffu, g_new_max;   /* all the ranges lie between these */
/* st/orig: what the faces pass knows of his table record since the list was made (new_scan) --
   0 not looked at yet, 1 no record of his own, 2 orig is the record as it was found (the game's or
   the world file's, before the pack face went over it), 3 kept as Edit left it (see keep_*) */
typedef struct { uint32_t id; int16_t face; uint8_t keep, st; uint64_t orig; } newp_t;
static newp_t*  g_nlist;
static int      g_nnlist;
/* the appearance record each of them is drawn from when the table has none (see app_lookup) */
static unsigned char* g_syn;
/* how many the two hold: as many as the world lists, not a fixed 65,536 (the Megapack lists
   86,400 and the 20,864 of the highest ids -- 241,280 on, a whole league of new clubs -- kept the
   default look, 06.11.2026). 80 bytes a player: 7 MB for the Megapack, 21 MB at the id bound */
static int      g_ncap;
#define NEW_SLACK 4096
static unsigned char* g_new_blk;
static uint32_t g_new_n;

static int newp_cmp(const void* a, const void* b)
{
  uint32_t x = ((const newp_t*)a)->id, y = ((const newp_t*)b)->id;
  return x < y ? -1 : x > y;
}
static const newp_t* new_find(uint32_t id)
{
  int lo = 0, hi = g_nnlist;
  while (lo < hi) {
    int mid = (lo + hi) / 2;
    if (g_nlist[mid].id < id) lo = mid + 1; else hi = mid;
  }
  return lo < g_nnlist && g_nlist[lo].id == id ? &g_nlist[lo] : 0;
}
/* the range holding id, or -1: the ranges are sorted by their start the first time it is asked
   (the world file lists them in order already, so this is mostly a check) */
static int g_new_sorted;
static int new_range(uint32_t id)
{
  if (!g_new_sorted) {
    for (int i = 1; i < g_nnew; i++) {            /* insertion sort: nearly sorted input */
      uint32_t lo = g_new_lo[i], hi = g_new_hi[i]; uint8_t k = g_new_keep[i]; int j = i - 1;
      while (j >= 0 && g_new_lo[j] > lo) {
        g_new_lo[j + 1] = g_new_lo[j]; g_new_hi[j + 1] = g_new_hi[j]; g_new_keep[j + 1] = g_new_keep[j]; j--;
      }
      g_new_lo[j + 1] = lo; g_new_hi[j + 1] = hi; g_new_keep[j + 1] = k;
    }
    g_new_sorted = 1;
  }
  int lo = 0, hi = g_nnew;                       /* the last range starting at or before id */
  while (lo < hi) {
    int mid = (lo + hi) / 2;
    if (g_new_lo[mid] <= id) lo = mid + 1; else hi = mid;
  }
  for (int j = lo - 1; j >= 0 && j >= lo - 8; j--)  /* overlapping lists: look a few back */
    if (id <= g_new_hi[j]) return j;
  return -1;
}
static void syn_settle(void);                  /* f57b, below with the kept looks */
static const unsigned char* syn_want(const newp_t* e);
static void new_scan(void)
{
  unsigned char* blk = block();
  uint32_t n = blk ? player_count(blk) : 0;
  if (!g_nnew || !g_nfaces || !n || (blk == g_new_blk && n == g_new_n)) return;
  syn_settle();                                  /* a look Edit wrote into the list about to go: kept */
  int want = 0;                                 /* first how many: room for every one of them */
  for (uint32_t i = 0; i < n; i++) {
    uint32_t id = *(uint32_t*)(blk + (size_t)i * STRIDE + R_ID);
    if (id >= g_new_min && id <= g_new_max && new_range(id) >= 0) want++;
  }
  if (want > g_ncap) {
    /* bigger ones; the old two stay allocated (never freed: a lookup may still hold a pointer
       into g_syn), and the count goes to 0 before the lists change hands */
    int cap = want + NEW_SLACK;
    newp_t* nl = (newp_t*)calloc((size_t)cap, sizeof(newp_t));
    unsigned char* sy = (unsigned char*)calloc((size_t)cap, APP_STRIDE);
    if (nl && sy) { g_nnlist = 0; g_nlist = nl; g_syn = sy; g_ncap = cap; }
    else {
      free(nl); free(sy);
      logf("new players: no memory for %d of them, %d get a pack face", want, g_ncap);
      if (!g_ncap) return;
    }
  }
  g_new_blk = blk; g_new_n = n; g_nnlist = 0;
  for (uint32_t i = 0; i < n && g_nnlist < g_ncap; i++) {
    unsigned char* r = blk + (size_t)i * STRIDE;
    uint32_t id = *(uint32_t*)(r + R_ID);
    if (id < g_new_min || id > g_new_max) continue;  /* most players: no range to look through */
    int j = new_range(id);
    if (j >= 0) {
      newp_t* e = &g_nlist[g_nnlist++];
      e->id = id; e->face = (int16_t)face_of(id, *(uint16_t*)(r + R_NAT) & 0x1ff); e->keep = g_new_keep[j];
      e->st = 0; e->orig = 0;
    }
  }
  qsort(g_nlist, g_nnlist, sizeof(newp_t), newp_cmp);
  for (int i = 0; g_syn && i < g_nnlist; i++) {
    unsigned char* r = g_syn + (size_t)i * APP_STRIDE;
    memset(r, 0, APP_STRIDE);
    *(uint32_t*)r = g_nlist[i].id;
    if (g_nlist[i].face >= 0) memcpy(r + APP_DATA, syn_want(&g_nlist[i]), APP_LEN);
  }
  logf("new players: %d of the world's ids in the database get a pack face (%d listed in it)", g_nnlist, want);
}

/* ---- the appearance lookups: a new player the table has no room for ----
 *
 * The table holds 30,024 records and FL26 fills 29,960 of them (the 07.10. modpack world: 16,372
 * new players, 64 put in, every other one the same default face -- "both teams have the same
 * face"). Growing it means moving a 2.4 MB object the game made before us. Instead the game's two
 * lookups by id are wrapped: 0x1414bd160 (obj, out, key) copies the record out and returns 1,
 * 0x1414bd220 (obj, key) returns a pointer to it; the id is (key >> 32) & 0xf00fffff in both.
 * When the table has no record and the id is one of the world's new players with a face, the
 * answer is that player's record from g_syn instead. The table itself is never touched. */
typedef uint8_t (*lkc_fn)(void*, void*, uint64_t);
typedef void*   (*lkp_fn)(void*, uint64_t);
static lkc_fn g_lkc;
static lkp_fn g_lkp;
static uint32_t g_syn_hits;

/* ---- capture mode: one chosen player wears pack face k, so the game renders that face ----
 *
 * For the portraits of the face pool (tools/facemini.py makes them from screenshots of Edit's
 * player screen). Off unless modules\fl26regen_capture.txt is there when the game starts: the
 * loader then calls fl26_regen_capture_watch, and a thread reads that file every 100 ms:
 *   player <id> face <k>   player <id> is drawn with pack face k: both appearance lookups answer
 *                          for him with it, before the table and the new players' records, and
 *                          his own table record (if he has one) is written at every faces pass
 *   faces <lo>-<hi>        the answer lists the database's players of those ids: the pack face
 *                          each one gets and his name (to pick a pilot's faces)
 *   off, an empty file, no file: nobody
 * The answer is modules\fl26regen_capture.ack (written whole, then renamed over the old one):
 *   seq <n>                         one more for every new content of the file
 *   player <id> face <k> served <n>  n = the game's appearance lookups of him since k was set
 * A lookup after k was set is what tells that the game read the new face; Edit's player screen
 * builds the head again when the player is opened again. */
#define CAP_BUFS 4
static volatile uint32_t g_cap_id;               /* 0 = nobody */
static volatile int      g_cap_face = -1;
static unsigned char     g_cap_rec[CAP_BUFS][APP_STRIDE];
static volatile long     g_cap_cur;
static volatile long     g_cap_served;
static uint32_t          g_cap_lo, g_cap_hi;     /* the "faces" range, 0 = none */

static int cap_num(const char* t, uint32_t max, uint32_t* out)
{
  uint64_t v = 0; int n = 0;
  for (; *t >= '0' && *t <= '9'; t++, n++) { v = v * 10 + (uint64_t)(*t - '0'); if (n > 9) return 0; }
  if (!n || *t || v > max) return 0;
  *out = (uint32_t)v;
  return 1;
}
/* the capture file: 1 = a player and his face, 2 = a "faces" range (both may be set; the last
   line of a kind wins); 0 = nobody. Ids below 1,048,576, faces up to MAX_FACES */
#define CAP_MAX_FACE 32767
static int cap_parse(const char* s, uint32_t* id, int* face, uint32_t* lo, uint32_t* hi)
{
  int got = 0;
  *id = 0; *face = -1; *lo = *hi = 0;
  while (*s) {
    const char* e = s;
    while (*e && *e != '\n') e++;
    char line[160]; int n = (int)(e - s); if (n > (int)sizeof line - 1) n = sizeof line - 1;
    memcpy(line, s, n); line[n] = 0;
    s = *e ? e + 1 : e;
    char* h = strchr(line, '#'); if (h) *h = 0;
    char* tok[6]; int nt = 0;
    for (char* p = line; *p && nt < 6; ) {
      while (*p == ' ' || *p == '\t' || *p == '\r') *p++ = 0;
      if (!*p) break;
      tok[nt++] = p;
      while (*p && *p != ' ' && *p != '\t' && *p != '\r') { if (*p >= 'A' && *p <= 'Z') *p += 32; p++; }
    }
    if (!nt) continue;
    uint32_t a, b;
    if (nt == 4 && !strcmp(tok[0], "player") && !strcmp(tok[2], "face") &&
        cap_num(tok[1], (1u << SET_BITS) - 1, &a) && a && cap_num(tok[3], CAP_MAX_FACE, &b)) {
      *id = a; *face = (int)b; got |= 1;
    } else if (nt == 2 && !strcmp(tok[0], "faces")) {
      char* d = strchr(tok[1], '-');
      if (d) *d = 0;
      if (cap_num(tok[1], (1u << SET_BITS) - 1, &a) && (d ? cap_num(d + 1, (1u << SET_BITS) - 1, &b) : (b = a, 1)) &&
          a && a <= b && b - a < 4096) { *lo = a; *hi = b; got |= 2; }
    } else if (nt == 1 && !strcmp(tok[0], "off")) {
      *id = 0; *face = -1; got &= ~1;
    }
  }
  return got;
}
/* the file's new content: 0 nobody, 1 player <id> wears face k, -1 k is not a face of the pack */
static int cap_apply(const char* text)
{
  uint32_t id, lo, hi; int face;
  int got = cap_parse(text, &id, &face, &lo, &hi);
  g_cap_lo = (got & 2) ? lo : 0; g_cap_hi = (got & 2) ? hi : 0;
  if (!(got & 1)) { g_cap_id = 0; g_cap_face = -1; return 0; }
  if (!g_faces || face >= g_nfaces) { g_cap_id = 0; g_cap_face = face; return -1; }
  long next = (g_cap_cur + 1) % CAP_BUFS;        /* a buffer nobody was handed lately */
  unsigned char* r = g_cap_rec[next];
  memset(r, 0, APP_STRIDE);
  *(uint32_t*)r = id;
  memcpy(r + APP_DATA, g_faces[face].data, APP_LEN);
  MemoryBarrier();
  g_cap_cur = next; g_cap_face = face; g_cap_served = 0;
  MemoryBarrier();
  g_cap_id = id;
  return 1;
}
static unsigned char* cap_find(uint64_t key)
{
  uint32_t c = g_cap_id;
  if (!c || ((uint32_t)(key >> 32) & 0xf00fffffu) != c) return 0;
  InterlockedIncrement(&g_cap_served);
  return g_cap_rec[g_cap_cur];
}
static unsigned char* syn_find(uint64_t key)
{
  if (!g_syn || !g_nnlist) return 0;
  uint32_t id = (uint32_t)(key >> 32) & 0xf00fffffu;
  if (id < g_new_min || id > g_new_max) return 0;
  const newp_t* e = new_find(id);
  if (!e || e->face < 0) return 0;
  g_syn_hits++;
  return g_syn + (size_t)(e - g_nlist) * APP_STRIDE;
}
static uint8_t lkc_hook(void* obj, void* out, uint64_t key)
{
  unsigned char* c = g_cap_id ? cap_find(key) : 0;
  if (c && out) { memcpy(out, c, APP_STRIDE); return 1; }
  uint8_t ok = g_lkc(obj, out, key);
  if (ok & 1) return ok;
  unsigned char* r = syn_find(key);
  if (!r || !out) return ok;
  memcpy(out, r, APP_STRIDE);
  return 1;
}
static void* lkp_hook(void* obj, uint64_t key)
{
  unsigned char* c = g_cap_id ? cap_find(key) : 0;
  if (c) return c;
  void* r = g_lkp(obj, key);
  return r ? r : (void*)syn_find(key);
}

/* ---- youth leagues (09.12.2026) ----
 *
 * A youth league (Mod Studio: a league with an age limit, world file "youth" lines) keeps its
 * squads young. Measured in FL27 over a whole season of a county U19 league (8 clubs of 30,
 * 40-45 rated): nobody joined or left in either window, and at the July change every
 * 19-year-old was still there. The game never moves a player out for his age, so this does.
 *
 * It needs no transfer: the game's own New Year retirement pass (0x140fd1a30, found
 * 09.12.2026 in FL_2027.exe; the only caller of the regen wrapper 0x140eeaad0 that walks every
 * player) regenerates IN PLACE each player whose status nibble (+0x13c bits 0-3) is 4,
 * "retiring", once the countdown in bits 29-30 is 0 -- same slot, same club. The ages went up
 * before it runs. So before the pass runs, a player
 *   - whose club (+0x164, a team handle: id << 14 | slot) is a youth club of the world,
 *   - who is older than its league's "max",
 *   - whose id the world put into that club ("youthids" lines; a regen keeps his id, so the list
 *     holds every season, and a Become a Legend player who joined is never on it),
 *   - and whose status nibble is 0 (ordinary) or 2 (a regen of an earlier year),
 * is marked retiring now, and the pass does the rest: the game's regen, then this module's new
 * name, face, and a potential drawn for a youth player (YOUTH_P_*: the game pulls a regen toward
 * 0.5 * p + 30, so 20-30 makes a 40-45 player, not one of the database's middle).
 * Anything unexpected is left alone and counted in the log. */
#define RETIRE_RVA 0xfd1a30
#define R_STATUS   0x13c
#define R_TEAM     0x164
#define RET_ON_INSN 0xfd1a65            /* cmp byte [r13 + disp32], 0 -- the pass runs at all   */
#define MAX_YOUTH  4096
#define YOUTH_P_LO 20
#define YOUTH_P_HI 30
#define YOUTH_WALK 180017           /* fl26caps' players cap (the game's own: 30001) */
static const unsigned char SIG_RETIRE[17] = { 0x48,0x89,0x4c,0x24,0x08, 0x55, 0x53, 0x56, 0x57,
                                              0x41,0x54, 0x41,0x55, 0x41,0x56, 0x41,0x57 };
typedef uint64_t (*retire_fn)(void*);
static retire_fn g_retire;
static uint32_t  g_ret_on_disp;
static uint32_t  g_ytid[MAX_YOUTH];
static uint8_t   g_ymax[MAX_YOUTH];
static int       g_ny;
static uint8_t   g_youth_ids[(1u << SET_BITS) / 8];
static uint8_t   g_youth_due[(1u << SET_BITS) / 8];
static uint16_t  g_yrid[256];          /* youth leagues: their clubs are read from the regulation */
static uint8_t   g_yrmax[256];
static int       g_nyr;
static int       g_yall;                /* no "youthids" in the world: every player of a youth club counts */
#define REG_RVA   0x14bb000             /* void* regulation(void* block, unsigned id) (fl26clubs) */
#define REG_CLUBS 0x170                 /* up to 48 club handles, 0xffffffff-terminated; id = h >> 14 */
typedef void* (*reg_fn)(void*, unsigned);
static uint32_t  g_ystat[6];            /* passes, marked, youth potentials, too old but not listed, too old but other status, players at youth clubs */

static int bit_get(const uint8_t* s, uint32_t id) { return id < (1u << SET_BITS) && (s[id >> 3] >> (id & 7) & 1); }
static void bit_set(uint8_t* s, uint32_t id, int on)
{
  if (id >= (1u << SET_BITS)) return;
  if (on) s[id >> 3] |= (uint8_t)(1u << (id & 7)); else s[id >> 3] &= (uint8_t)~(1u << (id & 7));
}
static int youth_max(uint32_t tid)
{
  for (int i = 0; i < g_ny; i++) if (g_ytid[i] == tid) return g_ymax[i];
  return -1;
}

/* the clubs each youth league has this season, from its regulation (a miss gives the game's
   dummy record, which carries another id) */
static void youth_league_clubs(unsigned char* blk)
{
  static const unsigned char SIG_REG[7] = { 0x40,0x53, 0x48,0x83,0xec,0x20, 0xb8 };
  if (!g_nyr || memcmp((void*)(uintptr_t)(g_base + REG_RVA), SIG_REG, sizeof SIG_REG)) return;
  for (int i = 0; i < g_nyr; i++) {
    unsigned char* reg = (unsigned char*)((reg_fn)(uintptr_t)(g_base + REG_RVA))(blk, g_yrid[i]);
    if (!reg || *(uint16_t*)reg != g_yrid[i]) continue;
    uint32_t* h = (uint32_t*)(reg + REG_CLUBS);
    for (int k = 0; k < 48 && h[k] && h[k] != 0xffffffffu; k++) {
      uint32_t tid = h[k] >> 14;
      int j = 0;
      while (j < g_ny && g_ytid[j] != tid) j++;
      if (j < g_ny) { if (g_ymax[j] > g_yrmax[i]) g_ymax[j] = g_yrmax[i]; continue; }
      if (g_ny >= MAX_YOUTH) return;
      g_ytid[g_ny] = tid; g_ymax[g_ny] = g_yrmax[i]; g_ny++;
    }
  }
}

static void youth_pass(unsigned char* blk)
{
  youth_league_clubs(blk);
  /* every player the game's retirement pass walks: fl26caps widens its bound (0x140fd1a90, cmp edx,
     0x7531) and the array to 180017 records, the game's own is 30001. kb4 D4 (09.12.2026, the
     GigaPack): with 30001 here the clubs Build made, whose players lie past 30001, were never
     seen -- "0 players at 10 youth clubs", the 19-year-olds kept */
  uint32_t n = player_count(blk);
  if (n > YOUTH_WALK) n = YOUTH_WALK;
  uint32_t marked = 0, unlisted = 0, other = 0, seen = 0, hist[8] = {0};
  for (uint32_t i = 0; i < n; i++) {
    unsigned char* r = blk + (size_t)i * STRIDE;
    uint32_t id = *(uint32_t*)(r + R_ID);
    if (!id) continue;                         /* no player in this slot (the handle +0x2c is index | id << 32) */
    int max = youth_max(*(uint32_t*)(r + R_TEAM) >> 14);
    if (max < 0) continue;
    seen++;
    int age = r[R_AGE] & 0x3f;
    if (age <= max) continue;
    if (!g_yall && !bit_get(g_youth_ids, id)) { unlisted++; continue; }
    uint32_t st = *(uint32_t*)(r + R_STATUS);
    hist[(st & 0xf) < 7 ? (st & 0xf) : 7]++;
    if ((st & 0xf) != 0 && (st & 0xf) != 2) { other++; continue; }
    *(uint32_t*)(r + R_STATUS) = (st & ~0x6000000fu) | 4u;
    bit_set(g_youth_due, id, 1);
    marked++;
    if (marked <= 12) {
      char nm[NAME_LEN + 1]; memcpy(nm, r + R_NAME, NAME_LEN); nm[NAME_LEN] = 0;
      logf("youth: %u \"%s\" (%d, club %u) is replaced",
           id, nm, age, *(uint32_t*)(r + R_TEAM) >> 14);
    }
  }
  g_ystat[0]++; g_ystat[1] += marked; g_ystat[3] += unlisted; g_ystat[4] += other; g_ystat[5] = seen;
  logf("youth: New Year: %u players at %d youth clubs (%u walked); too old: %u replaced, %u not the world's, %u other status",
       seen, g_ny, n, marked, unlisted, other);
  logf("youth: status of the too old listed ones, 0..7+: %u %u %u %u %u %u %u %u",
       hist[0], hist[1], hist[2], hist[3], hist[4], hist[5], hist[6], hist[7]);
}

static uint64_t retire_hook(void* self)
{
  unsigned char* blk = block();
  if (blk && (g_ny || g_nyr) && (!g_ret_on_disp || blk[g_ret_on_disp])) youth_pass(blk);
  return g_retire(self);
}

/* the youth potential for a marked player: 20..30, so the game's two passes make him 40-45 */
static unsigned youth_potential(uint32_t id)
{
  g_rng = mix(g_rng ^ id ^ GetTickCount64());
  return YOUTH_P_LO + (unsigned)(g_rng % (YOUTH_P_HI - YOUTH_P_LO + 1));
}

/* ---- the two wrappers ---- */
static void regen_hook(unsigned char* rec)
{
  unsigned char* blk = block();
  if (rec && blk) {
    g_stat[0]++;
    if (g_flags & 1) build_pools(blk, player_count(blk), "the block at the first regen");  /* only if the start thread never got the database */
    uint32_t yid = *(uint32_t*)(rec + R_ID);
    int youth = bit_get(g_youth_due, yid);
    if ((g_flags & 2) || youth) {
      unsigned idx = *(uint16_t*)(rec + R_INDEX);
      if (idx < g_side_lim) {                  /* the game itself writes entry 0 otherwise */
        uint32_t* side = (uint32_t*)(blk + g_side_disp) + idx;
        unsigned p = youth ? youth_potential(yid) : draw_potential(yid);
        *side = (*side & ~(0x7fu << 17)) | (p << 17);
        g_stat[6]++;
        if (youth) g_ystat[2]++;
      } else g_stat[7]++;
    }
    if (youth) bit_set(g_youth_due, yid, 0);
  }
  uint32_t id = rec ? *(uint32_t*)(rec + R_ID) : 0;
  int again = rec && id < (1u << SET_BITS) && (g_regen_set[id >> 3] >> (id & 7) & 1);
  g_regen(rec);
  if (rec) note_regen(rec);
  /* The game can regen a player twice in one off-season (FL26: 11 of 1874). Named again, his
     own new name would count as the "old" one and he would get the next -- and the load, which
     names him from the database, the first. He keeps the first. */
  if (again) {
    static int told;
    if (told++ < 20) {
      char nm[NAME_LEN + 1]; memcpy(nm, rec + R_NAME, NAME_LEN); nm[NAME_LEN] = 0;
      logf("regen again: %u \"%s\" keeps his name", id, nm);
    }
    return;
  }
  if (rec && (g_flags & 1) && rename_player(rec)) g_stat[1]++;
}

/* id -> database age and name, for one load */
static uint32_t* g_map_id;
static uint8_t*  g_map_age;
static uint64_t* g_map_name;
static uint64_t name_hash(const unsigned char* r)
{
  uint64_t h = 0, w;
  for (int i = 0; i + 8 <= NAME_LEN; i += 8) { memcpy(&w, r + R_NAME + i, 8); h = mix(h ^ w); }
  return h;
}
static void map_put(uint32_t id, uint8_t age, uint64_t name)
{
  uint32_t m = (1u << MAP_BITS) - 1, i = (uint32_t)mix(id) & m;
  while (g_map_id[i] && g_map_id[i] != id) i = (i + 1) & m;
  g_map_id[i] = id; g_map_age[i] = age; g_map_name[i] = name;
}
static int map_get(uint32_t id, uint64_t* name)
{
  uint32_t m = (1u << MAP_BITS) - 1, i = (uint32_t)mix(id) & m;
  while (g_map_id[i]) { if (g_map_id[i] == id) { if (name) *name = g_map_name[i]; return g_map_age[i]; } i = (i + 1) & m; }
  return -1;
}

static uint64_t unpack_hook(void* a)
{
  unsigned char* blk = (g_flags & 1) ? block() : 0;
  int have = 0;
  if (blk && *(uint64_t*)(uintptr_t)g_bh1 && g_map_id) {   /* a save is being read, block = database */
    uint32_t n = player_count(blk);
    build_pools(blk, n, "the database at a load");
    if (g_db_hash) {                           /* a regen's name holds only if this is the same */
      unsigned char* b2; uint32_t n2;
      logf(db_hash(&b2, &n2) == g_db_hash ? "load: the database is the one the names came from"
                                          : "load: the database differs from the one at the start (%u players)", n2);
    }
    memset(g_map_id, 0, sizeof(uint32_t) << MAP_BITS);
    for (uint32_t i = 0; i < n; i++) {
      unsigned char* r = blk + (size_t)i * STRIDE;
      uint32_t id = *(uint32_t*)(r + R_ID);
      if (id) map_put(id, r[R_AGE] & 0x3f, name_hash(r));
    }
    db_ages(blk, n);
    have = n > 0;
  }
  uint64_t ret = g_unpack(a);
  if (have && (blk = block())) {
    g_stat[2]++;
    uint32_t n = player_count(blk), hist[128] = {0};
    for (uint32_t i = 0; i < n; i++) {
      unsigned char* r = blk + (size_t)i * STRIDE;
      int db = map_get(*(uint32_t*)(r + R_ID), 0);
      if (db >= 0) hist[((r[R_AGE] & 0x3f) - db + 64) & 127]++;
    }
    int k = 0;
    for (int d = 1; d < 128; d++) if (hist[d] > hist[k]) k = d;
    k -= 64;
    g_stat[4] = (uint32_t)(k < 0 ? 0 : k);
    uint32_t named = 0, kept = 0, gone = 0;
    regens_forget();                             /* another save: other regens (B599: their records back) */
    for (uint32_t i = 0; i < n; i++) {
      unsigned char* r = blk + (size_t)i * STRIDE;
      uint64_t dbname;
      int db = map_get(*(uint32_t*)(r + R_ID), &dbname);
      if (db < 0) {
        /* B496: the save holds a player whose id the world no longer has (a pack update merged
           two copies of one player and dropped an id). The game finds no name for him and shows
           "Players". He gets a name from the pool, the same one at every load (it follows his id). */
        if (!memcmp(r + R_NAME, "Players", 8) && rename_player(r)) gone++;
        continue;
      }
      int age = r[R_AGE] & 0x3f;
      if (age - db != k && age < db + k) {
        note_regen(r);
        /* The save keeps the name of a few players (FL26: 11 of 1874 regens). Such a regen comes
           back with the name he was given, not the database's; naming him again would skip that
           name as his "old" one and give him the next. */
        if (name_hash(r) != dbname) { kept++; continue; }
        if (rename_player(r)) named++;
      }
    }
    g_stat[3] += named + kept + gone;
    logf("load: %u players, %d year(s) played, %u regens named again, %u kept the name the save holds, %u named whose id the world no longer has",
         n, k, named, kept, gone);
  }
  return ret;
}

/* ---- install ---- */
static void* wrap(unsigned char* target, int stolen, void* handler)
{
  unsigned char* t = (unsigned char*)VirtualAlloc(0, 64, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
  if (!t) return 0;
  memcpy(t, target, stolen);
  t[stolen] = 0xFF; t[stolen + 1] = 0x25; *(uint32_t*)(t + stolen + 2) = 0;
  *(uint64_t*)(t + stolen + 6) = (uint64_t)(uintptr_t)(target + stolen);
  DWORD old;
  if (!VirtualProtect(target, stolen, PAGE_EXECUTE_READWRITE, &old)) return 0;
  target[0] = 0xFF; target[1] = 0x25; *(uint32_t*)(target + 2) = 0;
  *(uint64_t*)(target + 6) = (uint64_t)(uintptr_t)handler;
  for (int i = 14; i < stolen; i++) target[i] = 0xCC;
  VirtualProtect(target, stolen, old, &old);
  FlushInstructionCache(GetCurrentProcess(), target, stolen);
  return t;
}

/* The game copies every record of PlayerAppearance.bin into a table of g_app_cap records
   without a check, so a file with more (a face pack that adds records) writes past the end,
   over the counters and the object after it -- and Edit crashes later (GitHub #65, 0x1ef8010 /
   0x1405b0a; reproduced 06.10. with 30,100 records). The loader's head is rewritten, same 28
   bytes, to take at most cap - 1 of them (one less, or the lookup refuses every id):
     mov r14,rcx / mov rdi,rdx / xor ebx,ebx / mov eax,(cap-1)*60 / cmp r8,rax / cmovb rax,r8 /
     cdq / push 60 / pop rcx / div ecx / mov ebp,eax
   The rest of the file is left out, the highest ids. Only on this build's bytes. The cap is
   read from the code: 30,024 shipped, 65,000 with fl26appcap.lua (which must load first). */
static int app_guard(uint64_t exe_base)
{
  unsigned char* t = (unsigned char*)(uintptr_t)(exe_base + APP_LOAD);
  const unsigned char* lea = t + 0x37;          /* lea rax, [rax + table/8] */
  if (!g_app_cap || memcmp(t, SIG_APPLOAD, sizeof SIG_APPLOAD) ||
      lea[0] != 0x48 || lea[1] != 0x8d || lea[2] != 0x80 || *(uint32_t*)(lea + 3) * 8 != g_app_tab_disp)
    return 0;
  unsigned char p[28] = { 0x4c,0x8b,0xf1, 0x48,0x8b,0xfa, 0x33,0xdb, 0xb8,0,0,0,0, 0x4c,0x3b,0xc0,
                          0x49,0x0f,0x42,0xc0, 0x99, 0x6a,0x3c, 0x59, 0xf7,0xf1, 0x8b,0xe8 };
  *(uint32_t*)(p + 9) = (g_app_cap - 1) * 60;
  DWORD old;
  if (!VirtualProtect(t, sizeof p, PAGE_EXECUTE_READWRITE, &old)) return 0;
  memcpy(t, p, sizeof p);
  VirtualProtect(t, sizeof p, old, &old);
  FlushInstructionCache(GetCurrentProcess(), t, sizeof p);
  return 1;
}

static uint64_t rip_target(uint64_t insn, int len)
{
  return insn + len + (uint64_t)(int64_t)*(int32_t*)(uintptr_t)(insn + len - 4);
}

/* 0 ok; 2 regen signature; 3 unpack signature; 4 an operand is not what it should be;
   5 memory; 6 wrap failed */
__declspec(dllexport) int fl26_regen_install(uint64_t exe_base, int flags)
{
  g_base = exe_base; g_flags = flags;
  unsigned char* regen  = (unsigned char*)(uintptr_t)(exe_base + REGEN_RVA);
  unsigned char* unpack = (unsigned char*)(uintptr_t)(exe_base + UNPACK_RVA);
  if (memcmp(regen, SIG_REGEN, sizeof SIG_REGEN)) return 2;
  if (memcmp(unpack, SIG_UNPACK, sizeof SIG_UNPACK)) return 3;
  const unsigned char* ci = (const unsigned char*)(uintptr_t)(exe_base + COUNT_INSN);
  const unsigned char* si = (const unsigned char*)(uintptr_t)(exe_base + SIDE_INSN);
  const unsigned char* li = (const unsigned char*)(uintptr_t)(exe_base + SLIM_INSN);
  const unsigned char* bi = (const unsigned char*)(uintptr_t)(exe_base + BH1_INSN);
  const unsigned char* pi = (const unsigned char*)(uintptr_t)(exe_base + PH1_INSN);
  if (ci[0] != 0x8b || ci[1] != 0x81) return 4;
  if (si[0] != 0x4c || si[1] != 0x8d || si[2] != 0xa8) return 4;
  if (li[0] != 0xb9) return 4;
  if (bi[0] != 0x4c || bi[1] != 0x8b || bi[2] != 0x2d) return 4;
  if (pi[0] != 0x44 || pi[1] != 0x8b || pi[2] != 0x25) return 4;
  g_count_disp = *(uint32_t*)(ci + 2);         /* a patch set may have moved the count */
  g_side_disp  = *(uint32_t*)(si + 3);
  g_side_lim   = *(uint32_t*)(li + 1);
  g_bh1 = rip_target(exe_base + BH1_INSN, 7);
  g_ph1 = rip_target(exe_base + PH1_INSN, 7);
  g_map_id  = (uint32_t*)calloc((size_t)1 << MAP_BITS, sizeof(uint32_t));
  g_map_age = (uint8_t*)calloc((size_t)1 << MAP_BITS, 1);
  g_map_name = (uint64_t*)calloc((size_t)1 << MAP_BITS, sizeof(uint64_t));
  if (!g_map_id || !g_map_age || !g_map_name) return 5;
  const unsigned char* ai = (const unsigned char*)(uintptr_t)(exe_base + APP_CNT_INSN);
  const unsigned char* ak = (const unsigned char*)(uintptr_t)(exe_base + APP_CAP_INSN);
  const unsigned char* at = (const unsigned char*)(uintptr_t)(exe_base + APP_TAB_INSN);
  if (ai[0] == 0x0f && ai[1] == 0xb7 && ai[2] == 0x81 && ak[0] == 0xb9 &&
      at[0] == 0x48 && at[1] == 0x8d && at[2] == 0x8a) {  /* faces are optional: no table, no faces */
    g_app_cnt_disp = *(uint32_t*)(ai + 3);
    g_app_cap      = *(uint32_t*)(ak + 1);
    g_app_tab_disp = *(uint32_t*)(at + 3);
    /* fl26appcap.lua (loaded before this) grows the table in place: the counts sit right
       behind it, +cap*0x48 then +2, shipped or grown. Anything else is not a layout we know. */
    if (g_app_cap >= 65536 || g_app_tab_disp + g_app_cap * APP_STRIDE + 2 != g_app_cnt_disp) {
      logf("appearance table layout not recognised (cap %u, table +%#x, count +%#x): faces off",
           g_app_cap, g_app_tab_disp, g_app_cnt_disp);
      g_app_cnt_disp = g_app_cap = g_app_tab_disp = 0;
    } else
      logf(app_guard(exe_base) ? "appearance table %u records, loader capped at %u" :
           "appearance table %u records, loader not capped (not this build's bytes; %u)",
           g_app_cap, g_app_cap - 1);
  }
  memset(g_nat_group, 0xff, sizeof g_nat_group);
  g_rng = mix(GetTickCount64());
  if (g_app_tab_disp) {                        /* new players past the table: see app_lookup */
    unsigned char* lc = (unsigned char*)(uintptr_t)(exe_base + APP_LKC);
    unsigned char* lp = (unsigned char*)(uintptr_t)(exe_base + APP_LKP);
    unsigned char sp[17]; memcpy(sp, SIG_LKP, 13); memcpy(sp + 13, &g_app_cnt_disp, 4);
    if (!memcmp(lc, SIG_LKC, sizeof SIG_LKC) && !memcmp(lp, sp, sizeof sp)) {
      g_lkc = (lkc_fn)wrap(lc, sizeof SIG_LKC, (void*)lkc_hook);
      g_lkp = g_lkc ? (lkp_fn)wrap(lp, sizeof sp, (void*)lkp_hook) : 0;
    }
    logf(g_lkp ? "appearance lookups wrapped: new players past the table get their face" :
         "appearance lookups not wrapped (not this build's bytes): new players past the table keep the default look");
  }
  if (!(g_regen = (regen_fn)wrap(regen, sizeof SIG_REGEN, (void*)regen_hook))) return 6;
  if (!(g_unpack = (unpack_fn)wrap(unpack, sizeof SIG_UNPACK, (void*)unpack_hook))) return 6;
  if (flags & 1) {
    HANDLE th = CreateThread(0, 0, pool_thread, 0, 0, 0);
    if (th) CloseHandle(th);
  }
  logf("regen@%llx and load@%llx wrapped; names %s, potential %s; count at block+%#x, side table +%#x (%u)",
       (unsigned long long)(exe_base + REGEN_RVA), (unsigned long long)(exe_base + UNPACK_RVA),
       (flags & 1) ? "on" : "off", (flags & 2) ? "on" : "off", g_count_disp, g_side_disp, g_side_lim);
  return 0;
}

/* youth leagues: the loader hands over the world's "youth" clubs and "youthids" players, then
   installs. Returns the number of clubs / id ranges held so far, -1 when full. */
__declspec(dllexport) int fl26_regen_youth_club(uint32_t tid, int max)
{
  if (!tid || max < 15 || max > 63) return g_ny;
  for (int i = 0; i < g_ny; i++) if (g_ytid[i] == tid) { g_ymax[i] = (uint8_t)max; return g_ny; }
  if (g_ny >= MAX_YOUTH) return -1;
  g_ytid[g_ny] = tid; g_ymax[g_ny] = (uint8_t)max;
  return ++g_ny;
}
__declspec(dllexport) int fl26_regen_youth_ids(uint32_t lo, uint32_t hi)
{
  static int ranges;
  if (hi < lo || hi >= (1u << SET_BITS)) return -1;
  for (uint32_t id = lo; id <= hi; id++) bit_set(g_youth_ids, id, 1);
  return ++ranges;
}
__declspec(dllexport) int fl26_regen_youth_league(uint32_t rid, int max)
{
  if (rid >= 0xffff || max < 15 || max > 63) return g_nyr;
  for (int i = 0; i < g_nyr; i++) if (g_yrid[i] == rid) { g_yrmax[i] = (uint8_t)max; return g_nyr; }
  if (g_nyr >= 256) return -1;
  g_yrid[g_nyr] = (uint16_t)rid; g_yrmax[g_nyr] = (uint8_t)max;
  return ++g_nyr;
}
/* with no "youthids" lines (a world built before them): every player of a youth club counts,
   a Become a Legend player in one too */
__declspec(dllexport) void fl26_regen_youth_all(int on) { g_yall = on != 0; }
/* 0 ok (or nothing to do); 2 the retirement pass is not this build's bytes; 6 wrap failed.
   After fl26_regen_install. */
__declspec(dllexport) int fl26_regen_youth_install(void)
{
  if ((!g_ny && !g_nyr) || g_retire) return 0;
  unsigned char* t = (unsigned char*)(uintptr_t)(g_base + RETIRE_RVA);
  if (!g_base || memcmp(t, SIG_RETIRE, sizeof SIG_RETIRE)) return 2;
  const unsigned char* on = (const unsigned char*)(uintptr_t)(g_base + RET_ON_INSN);
  if (on[0] == 0x41 && on[1] == 0x80 && on[2] == 0xbd && on[7] == 0x00) g_ret_on_disp = *(uint32_t*)(on + 3);
  if (!(g_retire = (retire_fn)wrap(t, sizeof SIG_RETIRE, (void*)retire_hook))) return 6;
  logf("youth: retirement pass@%llx wrapped; %d youth leagues, %d clubs listed%s",
       (unsigned long long)(g_base + RETIRE_RVA), g_nyr, g_ny, g_yall ? "; every player of them counts" : "");
  return 0;
}
__declspec(dllexport) void fl26_regen_youth_stats(uint32_t* out6) { memcpy(out6, g_ystat, sizeof g_ystat); }

__declspec(dllexport) int fl26_regen_log(char* out, int cap)
{
  int n = (int)g_log_len; if (n > cap - 1) n = cap - 1; if (n < 0) n = 0;
  memcpy(out, g_log, n); out[n] = 0;
  if (n < g_log_len) { memmove(g_log, g_log + n, g_log_len - n); g_log_len -= n; } else g_log_len = 0;
  return n;
}

/* 1 if the player is a regen of this career (seen at a regen or at the last load) */
__declspec(dllexport) int fl26_regen_is(uint32_t id)
{
  return id < (1u << SET_BITS) && (g_regen_set[id >> 3] >> (id & 7) & 1);
}

/* the face pack: "FL26RF01" or "FL26RF02", 512 bytes nationality -> group (0xff none), u32 n,
   n faces of 60 bytes (u8 group, u8 block (version 2; 0 in version 1), u16 portrait number,
   56 appearance bytes). Version 1 is
   the 30.09. pack of game faces (at most 4,095); version 2 the face pool (tools/facepool.py, up
   to 32,767: face numbers are int16 here) whose faces have no portrait (number 0xffff). The two
   are read alike. Returns the face count (0 while the appearance table is not found). */
#define MAX_FACES 32767
__declspec(dllexport) int fl26_regen_faces_load(const char* path)
{
  FILE* f = fopen(path, "rb");
  if (!f) return 0;
  char magic[8]; uint32_t n = 0; int ok = 0, v2 = 0;
  free(g_faces); g_faces = 0; free(g_grp_idx); g_grp_idx = 0; free(g_all_idx); g_all_idx = 0; g_nfaces = 0;
  if (fread(magic, 1, 8, f) == 8 && (!memcmp(magic, "FL26RF01", 8) || (v2 = !memcmp(magic, "FL26RF02", 8))) &&
      fread(g_nat_group, 1, 512, f) == 512 && fread(&n, 4, 1, f) == 1 && n > 0 && n < (v2 ? MAX_FACES + 1u : 4096u) &&
      (g_faces = (face_t*)calloc(n, sizeof(face_t))) && fread(g_faces, sizeof(face_t), n, f) == n &&
      (g_grp_idx = (int32_t*)calloc(n, sizeof(int32_t))) && (g_all_idx = (int32_t*)calloc(n, sizeof(int32_t)))) ok = 1;
  fclose(f);
  if (!ok) {
    memset(g_nat_group, 0xff, sizeof g_nat_group);
    free(g_faces); g_faces = 0; free(g_grp_idx); g_grp_idx = 0; free(g_all_idx); g_all_idx = 0;
    return 0;
  }
  if (!v2) for (uint32_t i = 0; i < n; i++) g_faces[i].block = 0;     /* a version 1 pack: one block */
  memset(g_grp_cnt, 0, sizeof g_grp_cnt);
  memset(g_grp_cnt0, 0, sizeof g_grp_cnt0);
  g_nfaces0 = 0;
  for (uint32_t i = 0; i < n; i++) {
    g_grp_cnt[g_faces[i].group]++;
    if (!g_faces[i].block) { g_grp_cnt0[g_faces[i].group]++; g_nfaces0++; }
  }
  for (int g = 0, s = 0; g < 256; g++) { g_grp_start[g] = s; s += g_grp_cnt[g]; }
  int fill[256]; memcpy(fill, g_grp_start, sizeof fill);
  int fill0 = 0;
  for (int pass = 0; pass < 2; pass++)          /* block 0 first, then the later blocks */
    for (uint32_t i = 0; i < n; i++)
      if (!g_faces[i].block == !pass) { g_grp_idx[fill[g_faces[i].group]++] = (int32_t)i; g_all_idx[fill0++] = (int32_t)i; }
  g_nfaces = (int)n;
  int groups = 0;
  for (int g = 0; g < 256; g++) groups += g_grp_cnt[g] > 0;
  logf("face pack v%d: %d faces in %d groups (%d of them block 0)%s", v2 ? 2 : 1, g_nfaces, groups, g_nfaces0,
       g_app_tab_disp ? "" : " -- but the appearance table was not found, faces off");
  return g_app_tab_disp ? g_nfaces : 0;
}

/* the face (its number in the pack) player id of nationality nat gets, or -1 without a pack:
   for the tests (tools/test_face_pool.py), the same pick a regen and a new player get */
__declspec(dllexport) int fl26_regen_face_pick(uint32_t id, unsigned nat)
{
  return face_of(id, nat & 0x1ff);
}

/* a face's portrait number, or -1: a pool face has none (0xffff) */
static int portrait(int f) { return g_faces[f].key == 0xffff ? -1 : g_faces[f].key; }
/* the portrait number of a regen's or a new player's face, or -1 (neither, no face for him, a
   face without a portrait, or a new player who keeps his own portrait) */
__declspec(dllexport) int fl26_regen_face(uint32_t id)
{
  if (!fl26_regen_is(id)) {
    const newp_t* e = new_find(id);
    return e && !e->keep && e->face >= 0 ? portrait(e->face) : -1;
  }
  for (int i = 0; i < g_nrlist; i++)
    if (g_rlist_id[i] == id) return g_rlist_face[i] < 0 ? -1 : portrait(g_rlist_face[i]);
  return -1;
}

/* the world's new players: ids from..to (keep = they keep their own portrait); returns how many
   ranges it holds */
__declspec(dllexport) int fl26_regen_new(uint32_t from, uint32_t to, int keep)
{
  if (g_nnew >= MAX_NEW || from > to || !from) return g_nnew;
  g_new_lo[g_nnew] = from; g_new_hi[g_nnew] = to; g_new_keep[g_nnew] = (uint8_t)(keep != 0);
  if (from < g_new_min) g_new_min = from;
  if (to > g_new_max) g_new_max = to;
  g_new_blk = 0; g_new_sorted = 0;             /* scan again */
  return ++g_nnew;
}

#ifdef FL26REGEN_TEST
/* tools/test_face_pool.py only (built with -DFL26REGEN_TEST, never shipped): a database block
   of its own, [[base + OWNER_RVA] + 0x48] with the count at + count_disp, so new_scan runs on it */
__declspec(dllexport) void fl26_regen_test_block(uint64_t base, uint32_t count_disp)
{
  g_base = base; g_count_disp = count_disp; g_new_blk = 0;
}
__declspec(dllexport) int fl26_regen_test_scan(void) { new_scan(); return g_nnlist; }
/* tools/test_youth_walk.py: the New Year youth pass on the test's block (fl26_regen_test_block) */
__declspec(dllexport) void fl26_regen_test_youth(void) { youth_pass(block()); }
#endif

/* a player who was given a face made for another player (Mod Studio's Face, moved to his id at
   Build) takes that player's appearance too: the face model brings the head, but the body --
   arms, legs, the skin colour -- is drawn from the appearance record, so without this a dark
   face sat on white arms (GitHub #102). to <- from; returns how many pairs it holds */
#define MAX_COPY 4096
static uint32_t g_copy_to[MAX_COPY], g_copy_from[MAX_COPY];
static int      g_ncopy;
__declspec(dllexport) int fl26_regen_copy(uint32_t to, uint32_t from)
{
  if (g_ncopy >= MAX_COPY || !to || !from || to == from) return g_ncopy;
  g_copy_to[g_ncopy] = to; g_copy_from[g_ncopy] = from;
  return ++g_ncopy;
}
/* "poolface <id>:<k>": player id wears face k of the pack (picked_face). The same id again: the
   later k. Returns how many players have a named face */
__declspec(dllexport) int fl26_regen_pick(uint32_t id, int face)
{
  if (!id || face < 0) return g_npick;
  uint32_t m = (1u << PICK_BITS) - 1, i = (uint32_t)mix(id ^ 0x9f1cull) & m;
  while (g_pick_id[i] && g_pick_id[i] != id) i = (i + 1) & m;
  if (!g_pick_id[i]) {
    if ((unsigned)g_npick >= MAX_PICK) return g_npick;
    g_pick_id[i] = id;
    g_npick++;
  }
  g_pick_face[i] = face;
  return g_npick;
}
/* a player the builder made has no appearance record at all (the game draws its default look
   for him), so his record is put in, in the table's order, while there is room. The room is
   small: FL26 fills 27,927 of the 30,024 records, and a full table is worse than none -- the
   lookup (0x1414bd160) refuses every id once the count reaches the capacity, so every player
   in the game drops to the default look (measured 06.10.). APP_SPARE records stay free. */
#define APP_SPARE 64
static unsigned char* app_insert(uint32_t id)
{
  unsigned char* r = app_record(id);
  if (r) return r;
  unsigned char* owner = *(unsigned char**)(uintptr_t)(g_base + OWNER_RVA);
  unsigned char* obj = owner ? *(unsigned char**)(owner + APP_OWNER) : 0;
  if (!obj || !g_app_tab_disp || !id) return 0;
  unsigned n = *(uint16_t*)(obj + g_app_cnt_disp);
  if (n + APP_SPARE >= g_app_cap) {
    static int told;
    if (!told++ && !g_lkp) logf("appearance table full (%u of %u): the world's other new players keep the default look", n, g_app_cap);
    return 0;
  }
  unsigned char* t = obj + g_app_tab_disp;
  unsigned lo = 0, hi = n;
  while (lo < hi) {
    unsigned mid = (lo + hi) / 2;
    uint32_t v = *(uint32_t*)(t + (size_t)mid * APP_STRIDE);
    if (v - 1 < id - 1) lo = mid + 1; else hi = mid;
  }
  r = t + (size_t)lo * APP_STRIDE;
  memmove(r + APP_STRIDE, r, (size_t)(n - lo) * APP_STRIDE);
  memset(r, 0, APP_STRIDE);
  *(uint32_t*)r = id;
  *(uint16_t*)(obj + g_app_cnt_disp) = (uint16_t)(n + 1);
  return r;
}
static int apply_copies(void)
{
  int n = 0;
  for (int i = 0; i < g_ncopy; i++) {
    unsigned char* s = app_record(g_copy_from[i]);
    unsigned char* d = s ? app_insert(g_copy_to[i]) : 0;
    if (d && d <= s) s = app_record(g_copy_from[i]);   /* the insert moved it */
    if (!d || !s) continue;
    n++;
    if (memcmp(d + APP_DATA, s + APP_DATA, APP_LEN)) { memcpy(d + APP_DATA, s + APP_DATA, APP_LEN); g_written++; }
  }
  return n;
}

/* write every regen's and new player's face into the appearance table again; returns how many
   records it found, or -1 when the last pass was too recent */
/* ---- f57: a new player's look changed in Edit is kept ----
 *
 * david83 01.12.2026, FL Testovi SKIN 01.12. (notes/test-gp2/k050j/SKIN): Coda 97565's skin set in
 * Edit was gone in a new Master League of the same session with fl26regen, and stayed without it --
 * the faces pass wrote the pack face's 56 bytes over his record again. Now the pass tells the
 * record as it found it (orig: the game's, the world's) from a record changed since: one that is
 * neither the pack face nor orig -- or a record of his own that turns up while the list stands
 * (Edit gives a player looked up past the table one) -- is Edit's and is left alone. Its 56 bytes'
 * hash goes to modules\fl26regen_edits.txt ("<id> <hash>"), so after a restart the record the
 * game loads from the edit data, the same bytes, is left alone too; one saved without the change
 * loads as before and gets the pack face. More than EDIT_MAX such records in one pass is no hand
 * at work (a load, an edit file of someone else's): they get the pack face, as before.
 *
 * f57b (FL Testovi SKIN2 01.12., notes/test-gp2/k050j/EDIT4/rezultati_skin2.md): with the lookups
 * wrapped (FL27, the GigaPack) no new player has a table record ("faces pass (0 records)"): the
 * game draws him from his g_syn record, and Edit writes his new look into that record through the
 * pointer lookup. new_scan made the list again at the new Master League and the pack face went
 * back over it -- no table record ever changed, so nothing above saw it. Now a g_syn record that
 * is not what it was made from (syn_want) is Edit's: kept with its 56 bytes and the pack face it
 * was over, and a g_syn record made later (a new list, a restart) is made from those bytes while
 * the player's pack face is still that one (another world, another face: the pack face). */
#define KEEP_CAP 16384                  /* a power of two; 2 x 12 + 58 bytes each */
#define EDIT_MAX 64
static uint32_t g_keep_id[KEEP_CAP];
static uint64_t g_keep_h[KEEP_CAP];
static unsigned char g_keep_b[KEEP_CAP][APP_LEN];   /* the look, when g_keep_f1 says there is one */
static uint16_t g_keep_f1[KEEP_CAP];                /* the pack face it was over + 1 (0: hash only) */
static int      g_nkeep, g_keep_dirty, g_keep_told;
static char     g_keep_path[MAX_PATH];
static uint64_t app_hash(const unsigned char* d)
{
  uint64_t h = 0xcbf29ce484222325ull;
  for (int i = 0; i < APP_LEN; i++) { h ^= d[i]; h *= 0x100000001b3ull; }
  return h ? h : 1;
}
static int keep_slot(uint32_t id, int make)    /* the slot of id, -1 when none (or no room) */
{
  if (!id) return -1;
  uint32_t i = (uint32_t)(mix(id) & (KEEP_CAP - 1));
  for (int k = 0; k < KEEP_CAP; k++, i = (i + 1) & (KEEP_CAP - 1)) {
    if (g_keep_id[i] == id) return (int)i;
    if (!g_keep_id[i]) {
      if (!make || g_nkeep >= KEEP_CAP * 3 / 4) return -1;
      g_keep_id[i] = id; g_keep_h[i] = 0; g_keep_f1[i] = 0; g_nkeep++;
      return (int)i;
    }
  }
  return -1;
}
static void keep_save(void)
{
  if (!g_keep_dirty || !g_keep_path[0]) return;
  g_keep_dirty = 0;
  char tmp[MAX_PATH + 8];
  snprintf(tmp, sizeof tmp, "%s.tmp", g_keep_path);
  FILE* f = fopen(tmp, "wb");
  if (!f) { logf("faces: %s could not be written: the looks changed in Edit are kept until the game is closed", tmp); return; }
  fprintf(f, "# fl26regen: new players whose look was changed in Edit (id, hash of the 56 bytes, the pack face it was over, the 56 bytes); the pack face is not put over them\n");
  for (int i = 0; i < KEEP_CAP; i++) {
    if (!g_keep_id[i] || !g_keep_h[i]) continue;
    fprintf(f, "%u %016llx", g_keep_id[i], (unsigned long long)g_keep_h[i]);
    if (g_keep_f1[i]) {
      fprintf(f, " %d ", g_keep_f1[i] - 1);
      for (int k = 0; k < APP_LEN; k++) fprintf(f, "%02x", g_keep_b[i][k]);
    }
    fputc('\n', f);
  }
  fclose(f);
  MoveFileExA(tmp, g_keep_path, MOVEFILE_REPLACE_EXISTING);
}
__declspec(dllexport) int fl26_regen_edits_file(const char* path)
{
  if (!path || strlen(path) >= sizeof g_keep_path) return -1;
  strcpy(g_keep_path, path);
  FILE* f = fopen(path, "rb");
  if (!f) return 0;
  char line[512]; int n = 0;
  while (fgets(line, sizeof line, f)) {
    unsigned id; unsigned long long h; int face = -1; char hex[2 * APP_LEN + 3] = "";
    if (line[0] == '#') continue;
    int got = sscanf(line, "%u %llx %d %114s", &id, &h, &face, hex);
    if (got < 2 || !h) continue;
    int s = keep_slot(id, 1);
    if (s < 0) continue;
    g_keep_h[s] = h; n++;
    unsigned char b[APP_LEN]; int good = got == 4 && face >= 0 && face < 0xffff && strlen(hex) == 2 * APP_LEN;
    for (int k = 0; good && k < APP_LEN; k++) {
      unsigned v;
      if (sscanf(hex + 2 * k, "%2x", &v) != 1) good = 0; else b[k] = (unsigned char)v;
    }
    if (good && app_hash(b) == h) { memcpy(g_keep_b[s], b, APP_LEN); g_keep_f1[s] = (uint16_t)(face + 1); }
  }
  fclose(f);
  return n;
}
/* this pass's records changed since they were found: kept at the end of the pass, or given the
   pack face when there are more than EDIT_MAX of them */
static newp_t*        g_ed_e[EDIT_MAX];
static unsigned char* g_ed_r[EDIT_MAX];
static int            g_ned;
static int apply_new_face(newp_t* e, int add, int* own, int* differed, uint8_t* old_skin)
{
  *own = *differed = 0;
  int f = e->face;
  if (f < 0) return 0;
  unsigned char* r = app_record(e->id);
  *own = r != 0;
  if (!r) {
    if (add && (r = app_insert(e->id)) != 0) {
      memcpy(r + APP_DATA, g_faces[f].data, APP_LEN); g_written++;
      e->st = 2; e->orig = app_hash(g_faces[f].data);   /* ours: nothing of the game's in it */
      return 1;
    }
    if (!r) { if (!e->st) e->st = 1; return 0; }
  }
  if (!memcmp(r + APP_DATA, g_faces[f].data, APP_LEN)) {
    if (!e->st || e->st == 1) { e->st = 2; e->orig = app_hash(r + APP_DATA); }
    return 1;
  }
  uint64_t h = app_hash(r + APP_DATA);
  int s = keep_slot(e->id, 0);
  if (s >= 0 && g_keep_h[s] == h) {              /* as Edit left it (now, or before a restart) */
    if (e->st != 2) e->st = 3;
    return 1;
  }
  if (!e->st || (e->st == 2 && h == e->orig)) {  /* as found: the pack face goes over it */
    if (!e->st) { e->st = 2; e->orig = h; }
    *differed = 1; *old_skin = r[APP_DATA + APP_SKIN] & 7;
    memcpy(r + APP_DATA, g_faces[f].data, APP_LEN); g_written++;
    return 1;
  }
  /* changed since it was found (st 2), a kept one changed again (st 3), or a record of his own
     that turned up while the list stood (st 1): Edit's */
  if (g_ned < EDIT_MAX) { g_ed_e[g_ned] = e; g_ed_r[g_ned] = r; }
  else {                                          /* too many: none of them is Edit's */
    *differed = 1; *old_skin = r[APP_DATA + APP_SKIN] & 7;
    memcpy(r + APP_DATA, g_faces[f].data, APP_LEN); g_written++;
    e->st = 2; e->orig = h;
  }
  g_ned++;
  return 1;
}
static void edits_settle(void)                 /* the end of a pass: keep this pass's changed records */
{
  int n = g_ned < EDIT_MAX ? g_ned : EDIT_MAX;
  if (g_ned > EDIT_MAX) {
    for (int i = 0; i < n; i++) {
      unsigned char* r = g_ed_r[i];
      g_ed_e[i]->st = 2; g_ed_e[i]->orig = app_hash(r + APP_DATA);
      memcpy(r + APP_DATA, g_faces[g_ed_e[i]->face].data, APP_LEN); g_written++;
    }
    logf("faces: %d new players' records changed at once -- not Edit (a load?): the pack faces written again", g_ned);
  } else {
    for (int i = 0; i < n; i++) {
      newp_t* e = g_ed_e[i];
      uint64_t h = app_hash(g_ed_r[i] + APP_DATA);
      int s = keep_slot(e->id, 1);
      if (s < 0) {
        if (!g_keep_told++) logf("faces: no room to keep more looks changed in Edit (%d kept)", g_nkeep);
        continue;
      }
      g_keep_h[s] = h; g_keep_dirty = 1; e->st = 3;
      memcpy(g_keep_b[s], g_ed_r[i] + APP_DATA, APP_LEN); g_keep_f1[s] = (uint16_t)(e->face + 1);
      if (g_keep_told < 40) {
        g_keep_told++;
        logf("faces: player %u was changed in Edit (skin %u, the pack face's %u): his look is kept",
             e->id, g_ed_r[i][APP_DATA + APP_SKIN] & 7, g_faces[e->face].data[APP_SKIN] & 7);
      }
    }
  }
  g_ned = 0;
  keep_save();
}
/* f57b: what a player's g_syn record is made from -- the look kept from Edit while his pack face
   is the one it was over, else the pack face */
static const unsigned char* syn_want(const newp_t* e)
{
  if (g_nkeep) {
    int s = keep_slot(e->id, 0);
    if (s >= 0 && g_keep_f1[s] == (uint16_t)(e->face + 1)) return g_keep_b[s];
  }
  return g_faces[e->face].data;
}
/* f57b: g_syn records written since they were made are Edit's: kept (more than EDIT_MAX at once is
   no hand at work: made again) */
static void syn_settle(void)
{
  static int g_syn_i[EDIT_MAX];
  if (!g_lkp || !g_syn || !g_faces) return;
  int nch = 0;
  for (int i = 0; i < g_nnlist; i++) {
    const newp_t* e = &g_nlist[i];
    if (e->face < 0 || e->st >= 2) continue;     /* a table record of his own: that one is drawn */
    if (memcmp(g_syn + (size_t)i * APP_STRIDE + APP_DATA, syn_want(e), APP_LEN)) {
      if (nch < EDIT_MAX) g_syn_i[nch] = i;
      nch++;
    }
  }
  if (!nch) return;
  if (nch > EDIT_MAX) {
    for (int i = 0; i < g_nnlist; i++) {
      const newp_t* e = &g_nlist[i];
      unsigned char* r = g_syn + (size_t)i * APP_STRIDE + APP_DATA;
      if (e->face >= 0 && e->st < 2 && memcmp(r, syn_want(e), APP_LEN)) memcpy(r, syn_want(e), APP_LEN);
    }
    logf("faces: %d new players' looks (past the table) changed at once -- not Edit: made again", nch);
    return;
  }
  for (int k = 0; k < nch; k++) {
    newp_t* e = &g_nlist[g_syn_i[k]];
    const unsigned char* r = g_syn + (size_t)g_syn_i[k] * APP_STRIDE + APP_DATA;
    int s = keep_slot(e->id, 1);
    if (s < 0) {
      if (!g_keep_told++) logf("faces: no room to keep more looks changed in Edit (%d kept)", g_nkeep);
      continue;
    }
    memcpy(g_keep_b[s], r, APP_LEN); g_keep_h[s] = app_hash(g_keep_b[s]);
    g_keep_f1[s] = (uint16_t)(e->face + 1); g_keep_dirty = 1;
    if (g_keep_told < 40) {
      g_keep_told++;
      logf("faces: player %u was changed in Edit (skin %u, the pack face's %u): his look is kept",
           e->id, r[APP_SKIN] & 7, g_faces[e->face].data[APP_SKIN] & 7);
    }
  }
  keep_save();
}

#define FACES_EVERY 250
__declspec(dllexport) int fl26_regen_faces(void)
{
  /* GitHub #64 (Game Plan lags while fl26regen is on): how long a pass takes and how many faces
     it has to write again, logged now and then. A pass that keeps writing means the game put
     the appearance back in between; a slow one means the pass itself is the cost. */
  static unsigned passes, rewrites, logged;
  static double slowest;
  static ULONGLONG last;
  static unsigned char* last_blk;
  /* The loader calls this every 32 file requests, and Game Plan asks for hundreds of files in a
     row (every bench player's picture): at most one pass in FACES_EVERY ms, unless the database
     block moved (a load), when the faces go back at once. */
  ULONGLONG now = GetTickCount64();
  unsigned char* blk = block();
  if (passes && blk == last_blk && now - last < FACES_EVERY) return -1;
  int moved = !passes || blk != last_blk;      /* the first pass after a load / a new career */
  last = now; last_blk = blk;
  LARGE_INTEGER f, t0, t1;
  QueryPerformanceFrequency(&f); QueryPerformanceCounter(&t0);
  int n = 0;
  g_written = 0;
  new_scan();
  syn_settle();                                /* f57b: Edit's looks of players past the table */
  n += apply_copies();                        /* first: the room may not hold everyone */
  regens_check(blk);                           /* B599: the regens of another career are none here */
  uint32_t cap = g_cap_id;                     /* capture mode: his face is the capture face */
  for (int i = 0; i < g_nrlist; i++) if (g_rlist_id[i] != cap) n += apply_face(g_rlist_id[i], g_rlist_face[i], 0);
  /* f57 diagnostics: who of the new players has a table record of his own, whose was not the pack
     face before it was written again (8 ids each, the skin before and after) */
  enum { DIAG = 8 };
  uint32_t own_id[DIAG], dif_id[DIAG]; uint8_t dif_old[DIAG], dif_new[DIAG];
  int nown = 0, ndif = 0;
  for (int i = 0; i < g_nnlist; i++)
    if (g_nlist[i].id != cap && !fl26_regen_is(g_nlist[i].id)) {
      int own, dif, f = g_nlist[i].face; uint8_t old = 0;
      n += apply_new_face(&g_nlist[i], !g_lkp, &own, &dif, &old);
      if (own) { if (nown < DIAG) own_id[nown] = g_nlist[i].id; nown++; }
      if (dif) {
        if (ndif < DIAG) { dif_id[ndif] = g_nlist[i].id; dif_old[ndif] = old; dif_new[ndif] = g_faces[f].data[APP_SKIN] & 7; }
        ndif++;
      }
    }
  edits_settle();
  if (cap) {
    unsigned char* r = g_lkp ? app_record(cap) : app_insert(cap);
    if (r) memcpy(r + APP_DATA, g_cap_rec[g_cap_cur] + APP_DATA, APP_LEN);
  }
  static int told_syn;
  if (g_syn_hits && !told_syn++) logf("appearance: new players past the table now drawn with their face (%u lookups so far)", g_syn_hits);
  QueryPerformanceCounter(&t1);
  double ms = (double)(t1.QuadPart - t0.QuadPart) * 1000.0 / (double)f.QuadPart;
  if (ms > slowest) slowest = ms;
  passes++;
  if (moved && g_nnlist) {
    char ids[DIAG * 12 + 1]; int k = 0;
    ids[0] = 0;
    for (int i = 0; i < nown && i < DIAG; i++) k += snprintf(ids + k, sizeof ids - k, i ? " %u" : "%u", own_id[i]);
    logf("faces: new players with a table record of their own: %d of %d (first ids %s; lookups %s)",
         nown, g_nnlist, nown ? ids : "none", g_lkp ? "wrapped" : "not wrapped, the records are ours");
  }
  static unsigned dif_passes;
  if (ndif && (moved || dif_passes++ < 20 || dif_passes % 200 == 0)) {
    char ids[DIAG * 32 + 1]; int k = 0;
    ids[0] = 0;
    for (int i = 0; i < ndif && i < DIAG; i++)
      k += snprintf(ids + k, sizeof ids - k, "%s%u skin %u->%u", i ? ", " : "", dif_id[i], dif_old[i], dif_new[i]);
    logf("faces: pass %u: %d record(s) differed from the pack face before written again (%s%s)",
         passes, ndif, ids, ndif > DIAG ? ", ..." : "");
  }
  if (g_written && passes > 1) rewrites++;
  if (g_written && passes > 1 && (logged < 20 || rewrites % 200 == 0)) {
    logged++;
    logf("faces: pass %u wrote %u of %d face(s) again (%u such passes so far; slowest pass %.2f ms)",
         passes, g_written, n, rewrites, slowest);
  }
  return n;
}

/* ---- capture mode: the thread that reads the capture file (see cap_parse) ---- */
static char g_cap_txt[MAX_PATH], g_cap_ack[MAX_PATH];
static int face_index_of(uint32_t id)            /* the pack face a regen or new player wears, or -1 */
{
  if (fl26_regen_is(id)) {
    for (int i = 0; i < g_nrlist; i++) if (g_rlist_id[i] == id) return g_rlist_face[i];
    return -1;
  }
  const newp_t* e = g_nlist ? new_find(id) : 0;
  return e ? e->face : -1;
}
static void cap_write_ack(long seq, int status)
{
  char tmp[MAX_PATH + 8];
  snprintf(tmp, sizeof tmp, "%s.tmp", g_cap_ack);
  FILE* f = fopen(tmp, "wb");
  if (!f) return;
  fprintf(f, "seq %ld\n", seq);
  if (status > 0) fprintf(f, "player %u face %d served %ld\n", g_cap_id, g_cap_face, g_cap_served);
  else if (status < 0) fprintf(f, "bad face %d (the pack has %d)\n", g_cap_face, g_nfaces);
  else fprintf(f, "off\n");
  if (g_cap_lo) {
    /* read as the start thread reads it: this thread never trusts a pointer it has not checked */
    unsigned char** po = (unsigned char**)(uintptr_t)(g_base + OWNER_RVA);
    unsigned char* owner = readable(po, 8) ? *po : 0;
    unsigned char* blk = owner && readable(owner + 0x48, 8) ? *(unsigned char**)(owner + 0x48) : 0;
    uint32_t n = blk && readable(blk + g_count_disp, 4) ? player_count(blk) : 0;
    int listed = 0;
    if (n && readable(blk, (size_t)n * STRIDE))
      for (uint32_t i = 0; i < n; i++) {
        unsigned char* r = blk + (size_t)i * STRIDE;
        uint32_t id = *(uint32_t*)(r + R_ID);
        if (id < g_cap_lo || id > g_cap_hi) continue;
        char nm[NAME_LEN + 1]; memcpy(nm, r + R_NAME, NAME_LEN); nm[NAME_LEN] = 0;
        fprintf(f, "id %u face %d name %s\n", id, face_index_of(id), nm);
        listed++;
      }
    fprintf(f, "faces %u-%u: %d player(s) in the database\n", g_cap_lo, g_cap_hi, listed);
  }
  fclose(f);
  MoveFileExA(tmp, g_cap_ack, MOVEFILE_REPLACE_EXISTING);
}
static DWORD WINAPI cap_thread(LPVOID unused)
{
  (void)unused;
  static char cur[4096], last[4096];
  long seq = 0, told = -1; int status = 0, first = 1;
  ULONGLONG listed = 0;
  for (;;) {
    size_t n = 0;
    FILE* f = fopen(g_cap_txt, "rb");
    if (f) { n = fread(cur, 1, sizeof cur - 1, f); fclose(f); }
    cur[n] = 0;
    int changed = first || strcmp(cur, last);
    if (changed) {
      memcpy(last, cur, n + 1); seq++; first = 0;
      status = cap_apply(cur);
      logf("capture: %s", status > 0 ? "a player wears a pack face" : status < 0 ? "not a face of the pack" : "nobody");
    }
    long s = g_cap_served;
    ULONGLONG now = GetTickCount64();
    /* the list again every 2 s while one is asked: the database may come after the file */
    if (changed || s != told || (g_cap_lo && now - listed > 2000)) {
      told = s; listed = now;
      cap_write_ack(seq, status);
    }
    Sleep(100);
  }
  return 0;
}
/* the loader: the capture file is there (paths in the system's code page); 1 = watching */
__declspec(dllexport) int fl26_regen_capture_watch(const char* txt, const char* ack)
{
  static int started;
  if (started || !txt || !ack || strlen(txt) >= MAX_PATH || strlen(ack) + 5 >= MAX_PATH) return started;
  strcpy(g_cap_txt, txt); strcpy(g_cap_ack, ack);
  HANDLE th = CreateThread(0, 0, cap_thread, 0, 0, 0);
  if (!th) return 0;
  CloseHandle(th);
  started = 1;
  logf("capture mode ON: %s (answers in %s)", txt, ack);
  return 1;
}
/* the player drawn with the capture face (0 = nobody) and that face: the loader hides his real
   face and sends his portrait to the face's */
__declspec(dllexport) int fl26_regen_capture_id(void) { return (int)g_cap_id; }
__declspec(dllexport) int fl26_regen_capture_face(void) { return g_cap_id ? g_cap_face : -1; }

#ifdef FL26REGEN_TEST
/* tools/test_facemini.py: the capture file's reading without a game */
__declspec(dllexport) int fl26_regen_test_cap_parse(const char* text, uint32_t* out4)
{
  uint32_t id, lo, hi; int face;
  int got = cap_parse(text, &id, &face, &lo, &hi);
  out4[0] = id; out4[1] = (uint32_t)face; out4[2] = lo; out4[3] = hi;
  return got;
}
__declspec(dllexport) int fl26_regen_test_cap_apply(const char* text) { return cap_apply(text); }
/* what the appearance lookups answer for key (id in bits 32..), 0 = the game's own answer */
__declspec(dllexport) const unsigned char* fl26_regen_test_cap_find(uint64_t key) { return cap_find(key); }
__declspec(dllexport) long fl26_regen_test_cap_served(void) { return g_cap_served; }
#endif

#ifdef FL26REGEN_TEST
/* tools/test_regen_faces_pass.py (MS-GAMEPLAN-LAG): an appearance table of the test's own at
   [[base + OWNER_RVA] + 0x60] (wrapped = the lookups count as hooked, as in FL27; never called
   there), and a regen noted as the regen and load wrappers note one */
__declspec(dllexport) void fl26_regen_test_app(uint32_t cnt_disp, uint32_t cap, uint32_t tab_disp, int wrapped)
{
  g_app_cnt_disp = cnt_disp; g_app_cap = cap; g_app_tab_disp = tab_disp;
  g_lkp = wrapped ? (lkp_fn)(uintptr_t)1 : 0;
}
__declspec(dllexport) void fl26_regen_test_note(unsigned char* rec) { note_regen(rec); }
/* tools/test_b599_regen_other_career.py: the database's ages from a block of the test's own */
__declspec(dllexport) void fl26_regen_test_dbages(const unsigned char* blk, uint32_t n) { db_ages(blk, n); g_check_ms = 0; }
/* tools/test_regen_edit_keep.py (f57b): the record the wrapped lookups answer for a new player
   past the table -- Edit writes into it */
__declspec(dllexport) unsigned char* fl26_regen_test_syn(uint32_t id) { return syn_find((uint64_t)id << 32); }
#endif

/* regens, named at regen, loads, named at load, years played at the last load, pool size,
   new potentials, regens past the side table */
__declspec(dllexport) void fl26_regen_stats(uint32_t* out8)
{
  for (int i = 0; i < 8; i++) out8[i] = g_stat[i];
}

BOOL WINAPI DllMain(HINSTANCE h, DWORD reason, LPVOID r) { (void)h;(void)reason;(void)r; return TRUE; }
