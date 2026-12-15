#include "brasil_movimentos.h"

static br_movements br_panel_moves;
static void* br_panel_screen;
static int br_panel_page;

static void br_panel_text(void* cell, const char* text)
{
  if (!cell) return;

  struct { union { char buf[16]; const char* ptr; } data; size_t size, cap; } s = {0};
  s.size = strlen(text);
  s.cap = s.size < 16 ? 15 : s.size;
  if (s.size < 16) memcpy(s.data.buf, text, s.size);
  else s.data.ptr = text;
  ((mptxt_fn)(uintptr_t)(g_base + MPTXT_RVA))(cell, &s, 0, 0);
}

static void* br_panel_group(void* root, const char* name)
{
  return ((mpchild_fn)(uintptr_t)(g_base + 0xe4cd10))((unsigned char*)root + 0x98, name);
}

static void br_panel_team(void* group, void* db, uint32_t club)
{
  if (!group) return;
  void* badge = mp_child(group, "teamEmblem");
  unsigned char* rec = club ? ((teamget_fn)(uintptr_t)(g_base + 0x14bb580))(db, club) : 0;
  const char* name = rec ? ((const char*(*)(void*))(uintptr_t)(g_base + 0xa73e20))(rec) : "";
  br_panel_text(mp_child(group, "teamName"), name ? name : "");
  if (!badge) return;
  if (rec) {
    unsigned char* icon = badge;
    *(int*)(icon + 0x9c) = 0;
    ((void(*)(void*,uint32_t*,int,int,int,int))(uintptr_t)(g_base + 0xe5cda0))(
      badge, &club, *(int*)(icon + 0x1cc) != 0, 5, 0, *(int*)(icon + 0x1d0) == 1);
  }
  ((void(*)(void*,int,int))(uintptr_t)(g_base + 0xe4c240))(badge, rec != 0, 2);
}

static void br_panel_paint(void* screen)
{
  void* root = ((void*(*)(void*))(uintptr_t)(g_base + 0xe3dc90))(screen);
  void* db = orc_blk();
  if (!root || !db) return;
  int pair = br_panel_page > 2 ? 2 : br_panel_page;
  int first = br_panel_page == 3 ? 4 : 0;
  for (int side = 0; side < 2; side++) {
    void* header = br_panel_group(root, side ? "league_d2" : "league_d1");
    if (header) {
      char title[80];
      snprintf(title, sizeof title, "%s Série %c   |   L1/R1   %d/4",
               side ? "Queda para a" : "Acesso à", 'A' + pair + side, br_panel_page + 1);
      br_panel_text(mp_child(header, "side"), title);
      void* badge = mp_child(header, "emblemCompe");
      unsigned char* rec = get_rec(g_br_catalog[pair + side]);
      if (badge && rec) {
        uint32_t comp = *(uint32_t*)(rec + 0x80);
        int style = ((int(*)(void*,uint32_t*))(uintptr_t)(g_base + 0xe77290))(badge, &comp);
        ((void(*)(void*,uint32_t,int,int))(uintptr_t)(g_base + 0xe5cb30))(badge, comp, style, 0);
      }
    }
    for (int i = 0; i < 4; i++) {
      char row[32];
      if (side) snprintf(row, sizeof row, "team_d1_bottom%d", 4-i);
      else snprintf(row, sizeof row, "team_d2_top%d", i+1);
      unsigned idx = (unsigned)(first + i);
      uint32_t club = idx < br_panel_moves.count[pair][side] ? br_panel_moves.clubs[pair][side][idx] : 0;
      br_panel_team(br_panel_group(root, row), db, club);
    }
  }
}

static char br_panel_init(void* screen)
{
  br_panel_screen = 0;
  br_panel_page = 0;
  char result = ((char(*)(void*))(uintptr_t)(g_base + 0xafe3c0))(screen);
  HMODULE join = GetModuleHandleA("fl26join.dll");
  typedef int (*preview_fn)(uint32_t, br_movements*, unsigned);
  preview_fn preview = join ? (preview_fn)(void*)GetProcAddress(join, "fl26_join_br_movements") : 0;
  uint32_t managed = user_club(orc_blk());
  if (g_br_catalog_count >= 4 && preview && preview(managed, &br_panel_moves, sizeof br_panel_moves)) {
    br_panel_screen = screen;
    br_panel_paint(screen);
    logf("Brazil: exchange screen for club %u, completed season %u", managed >> 14, br_panel_moves.season);
  } else logf("Brazil: native exchange screen retained for club %u", managed >> 14);
  return result;
}

static void br_panel_prev(void* screen)
{
  if (screen != br_panel_screen) return;
  br_panel_page = (br_panel_page + 3) % 4;
  br_panel_paint(screen);
}
static void br_panel_next(void* screen)
{
  if (screen != br_panel_screen) return;
  br_panel_page = (br_panel_page + 1) % 4;
  br_panel_paint(screen);
}
static char br_panel_query(void* screen, void* pad, int button)
{
  if (screen == br_panel_screen && pad && button >= 6 && button <= 9) {
    const int* codes = (const int*)(uintptr_t)(g_base + 0x27b3090);
    return (*(br_pad_state_fn**)pad)[9](pad, codes[button]);
  }
  return ((br_button_query_fn)(uintptr_t)(g_base + 0xe46b50))(screen,pad,button);
}

static int br_panel_install(uint64_t base)
{
  uintptr_t* init = (uintptr_t*)(uintptr_t)(base + 0x2689220);
  uintptr_t* buttons = (uintptr_t*)(uintptr_t)(base + 0x26892f0);
  if (*init != base + 0xafe3c0 || buttons[17] != base + 0xe46b50) return 2;
  for (int i = 0; i < 4; i++) if (buttons[i] != base + 0x1794410) return 2;
  size_t length = (unsigned char*)(buttons + 18) - (unsigned char*)init;
  DWORD previous;
  if (!VirtualProtect(init, length, PAGE_READWRITE, &previous)) return 4;
  *init = (uintptr_t)br_panel_init;
  buttons[0] = buttons[2] = (uintptr_t)br_panel_prev;
  buttons[1] = buttons[3] = (uintptr_t)br_panel_next;
  buttons[17] = (uintptr_t)br_panel_query;
  DWORD ignored;
  VirtualProtect(init, length, previous, &ignored);
  return 0;
}
