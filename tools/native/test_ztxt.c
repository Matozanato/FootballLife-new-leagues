/* test_ztxt (lab 15/12/2026, the user: "la tabla de la LPF como la gráfica oficial"): fl26zonas.txt as fl26swiss.c reads
   it (zt_line, zt_load_file) and the colour, legend text and legend each place of a table gets (zt_resolve,
   zt_legend_items, zt_pts).

     zig cc -O2 -fno-sanitize=undefined -w test_ztxt.c -o test_ztxt.exe
     test_ztxt.exe <fl26world.txt> <fl26zonas.txt>

   Part 1 checks the reader and the precedence on lines of its own. Part 2 loads the world's zpaint and lhalf lines,
   the LPF (the l27 line's league) and the given file, and prints, for 2026 and 2027, every league with a zpaint line and
   the LPF's Apertura, Clausura and Promedios views: a table a line, its places as letters (B blue 70, T teal 34, V green
   62, A amber 67, R red 72, N orange 3, . none; lower case: the place number goes red) and its legend. Exit code 1 on a
   failed check or a refused line of the file. */
#define FL26_RCAL_TEST
#define FL26_ZONE_TEST
#define FL26_ZT_TEST
#include "fl26swiss.c"
#include <stdio.h>
#include <stdlib.h>

int rcal_test_today(void) { return 1; }
int rcal_test_invites(int k, uint16_t id) { (void)k; (void)id; return 0; }
int rcal_test_recday(uint16_t id) { (void)id; return -1; }
int rcal_test_dayload(int d) { (void)d; return 0; }
int rcal_test_round(uint16_t id) { (void)id; return 0; }
unsigned char* zone_test_comp(uint16_t reg) { (void)reg; return NULL; }   /* no game: no counts of its own */

static int g_clubs[0x10000];
static int g_year = 2027;
unsigned zt_test_rows(uint16_t reg) { return (unsigned)g_clubs[reg]; }
int zt_test_year(void) { return g_year; }
static unsigned char g_tpal[0x50 * 4];            /* the game's palette as FL_2027.exe has it (the entries zt_pal_check reads) */
unsigned char* zt_test_pal(void) { return g_tpal; }
static void tpal_game(void)
{
  memset(g_tpal, 0x55, sizeof g_tpal);
  for (size_t k = 0; k < sizeof ZT_PAL_SEEN / sizeof *ZT_PAL_SEEN; k++) memcpy(g_tpal + 4 * ZT_PAL_SEEN[k].i, ZT_PAL_SEEN[k].c, 4);
  for (int k = 0; k < ZT_NSLOT; k++) memcpy(g_tpal + 4 * ZT_SLOT[k], ZT_SLOT_RGBA[k], 4);
  g_zt_pal_ok = -1; g_zt_pal_dirty = 0; g_zt_nslot = 0;
}
static int tpal_is(int i, unsigned rgb) { unsigned char* e = g_tpal + 4 * i; return e[0] == (rgb >> 16 & 255) && e[1] == (rgb >> 8 & 255) && e[2] == (rgb & 255) && e[3] == 255; }

static int fails = 0;
static void check(int ok, const char* what) { printf("  %s %s\n", ok ? "ok  " : "FAIL", what); if (!ok) fails++; }
static int L(const char* s) { static char b[1024]; snprintf(b, sizeof b, "%s", s); return zt_line(b, 0); }
static char letter(int col)
{
  switch (col) { case 70: return 'B'; case 34: return 'T'; case 62: return 'V'; case 67: return 'A'; case 72: return 'R'; case 3: return 'N'; }
  switch (col) {                                  /* the LPF's exact colours */
    case ZT_RGB | 0x3B8BE0: return 'B'; case ZT_RGB | 0x1FB58F: return 'T'; case ZT_RGB | 0xE8A23A: return 'A'; case ZT_RGB | 0xE04848: return 'R'; }
  return col < 0 ? '.' : col >= ZT_RGB ? '*' : '?';
}
/* a table's places and legend, as the screen would show them */
static void show(const char* what, uint16_t reg, int16_t view, int year, unsigned rows, int* bad)
{
  char s[64]; unsigned i;
  for (i = 0; i < rows && i < 48; i++) {
    zres_t r; zt_resolve(reg, view, year, i, rows, &r);
    char c = letter(r.col);
    if (r.down && c >= 'A' && c <= 'Z') c = (char)(c + 32);
    s[i] = c;
    if (r.col >= 0 && !r.txt[0]) (*bad)++;          /* a coloured place with no legend text */
    if (strchr(r.txt, '#')) (*bad)++;               /* a comment left in a text */
  }
  s[i] = 0;
  int col[LEG_N]; const char* txt[LEG_N];
  int n = zt_legend_items(reg, view, year, rows, col, txt);
  printf("  %-34s %4d  %-30s |", what, year, s);
  for (int k = 0; k < n; k++) printf(" %c %s |", letter(col[k]), txt[k]);
  printf("\n");
}

static void part1(void)
{
  printf("Part 1: the reader and the precedence\n");
  zt_reset();
  check(!strcmp(g_zt_band, "\xe2\x96\x88\xe2\x96\x88") && g_zt_band_scale == ZONE_SCALE && !strcmp(g_zt_glyph, "\xe2\x96\x8c")
        && g_zt_legend == 1 && g_zt_red == 1 && g_zt_text_col == 1, "defaults: band of two full blocks at 1.85, half block chip, legend and red on, white text");
  int c; const char* t;
  zt_kind(5, ZT_ANUAL, ZONE_CL, ZF_NONE, &c, &t);
  check(c == 70 && !strcmp(t, "Copa principal"), "no file: the kind's colour and built-in text");
  zt_kind(5, ZT_ANUAL, ZONE_CL, ZF_LIBERTADORES, &c, &t);
  check(c == 70 && !strcmp(t, "Libertadores"), "no file: a Libertadores place says Libertadores");
  zt_kind(5, ZT_ANUAL, ZONE_EL, ZF_EUROPA, &c, &t);
  check(c == 3 && !strcmp(t, "Europa League"), "no file: a Europa League place, orange");
  zt_kind(5, ZT_ANUAL, ZONE_CL, ZF_LIBPRE, &c, &t);
  check(c == 70 && !strcmp(t, "Libertadores"), "no file: a Libertadores pre-round place is blue Libertadores, as before");

  check(!L("tipo ; * ; copa1 ; azul ; X"), "tipo for all leagues taken");
  check(!L("tipo ; 5 ; copa1 ; rojo ; Y"), "tipo for reg 5 taken");
  check(!L("tipo ; 5:anual ; copa1 ; verde ; Z"), "tipo for reg 5's own table taken");
  check(!L("tipo ; * ; libertadores ; turquesa ; Lib"), "tipo for a cup taken");
  zt_kind(6, ZT_ANUAL, ZONE_CL, ZF_NONE, &c, &t);   check(c == 70 && !strcmp(t, "X"), "reg 6: the * line");
  zt_kind(5, 3, ZONE_CL, ZF_NONE, &c, &t);          check(c == 72 && !strcmp(t, "Y"), "reg 5, half 3: the reg line over *");
  zt_kind(5, ZT_ANUAL, ZONE_CL, ZF_NONE, &c, &t);   check(c == 62 && !strcmp(t, "Z"), "reg 5's own table: the view line over the reg line");
  zt_kind(6, ZT_ANUAL, ZONE_CL, ZF_LIBERTADORES, &c, &t); check(c == 34 && !strcmp(t, "Lib"), "reg 6, a Libertadores place: the cup over the kind");
  zt_kind(5, ZT_ANUAL, ZONE_CL, ZF_LIBERTADORES, &c, &t); check(c == 62 && !strcmp(t, "Z"), "reg 5's own table: its view line over a * cup line");
  zt_kind(6, ZT_ANUAL, ZONE_CL, ZF_LIBPRE, &c, &t); check(c == 34 && !strcmp(t, "Lib"), "a pre-round place, no line of its own: the libertadores line");
  check(!L("tipo ; 6 ; prelibertadores ; #5EC3F0 ; Prelibertadores"), "a prelibertadores line taken");
  zt_kind(6, ZT_ANUAL, ZONE_CL, ZF_LIBPRE, &c, &t); check(c == (ZT_RGB | 0x5EC3F0) && !strcmp(t, "Prelibertadores"), "... its own line over the libertadores one");
  zt_kind(6, ZT_ANUAL, ZONE_CL, ZF_LIBERTADORES, &c, &t); check(c == 34 && !strcmp(t, "Lib"), "... a group-stage place keeps the libertadores line");
  check(!L("tipo ; 6 ; copa2 ; naranja ; "), "a colour with no text taken");
  check(!L("tipo ; 6 ; descenso ; - ; Baja"), "a text with no colour taken");
  zt_kind(6, ZT_ANUAL, ZONE_EL, ZF_NONE, &c, &t);   check(c == 3 && !strcmp(t, "Copa secundaria"), "colour only: the built-in text stays");
  zt_kind(6, ZT_ANUAL, ZONE_DOWN, ZF_NONE, &c, &t); check(c == 72 && !strcmp(t, "Baja"), "text only: the built-in colour stays");
  L("tipo ; 6 ; descenso ; 59 ; Baja2");
  zt_kind(6, ZT_ANUAL, ZONE_DOWN, ZF_NONE, &c, &t); check(c == 59 && !strcmp(t, "Baja2"), "a later line over an earlier one; a colour by number");

  check(L("tipo ; 5 ; copa1 ; fucsia ; A") == 1, "refused: not a colour");
  check(L("tipo ; 5 ; copa1 ; 80 ; A") == 1, "refused: a palette index past 79");
  check(L("tipo ; x5 ; copa1 ; azul ; A") == 1, "refused: not a competition");
  check(L("tipo ; 5 ; copa9 ; azul ; A") == 1, "refused: not a kind");
  check(L("zona ; * ; 1 ; azul ; A") == 1, "refused: a fixed zone on all leagues");
  check(L("zona ; 5 ; 0 ; azul ; A") == 1, "refused: place 0");
  check(L("zona ; 5 ; 1..4 ; azul ; A ; 2027..2026") == 1, "refused: years the wrong way");
  check(L("zona ; 5 ; 1..4 ; - ; A") == 1, "refused: a fixed zone with no colour");
  check(L("puntos ; 5 ; azul") == 1, "refused: puntos with no number colour");
  check(L("ajuste ; banda ; X ; 9") == 1, "refused: a scale past 6");
  check(L("ajuste ; leyenda ; quizas") == 1, "refused: not si/no");
  check(L("colores ; 5 ; azul") == 1, "refused: an unknown first word");
  uint16_t r; int16_t v;
  check(zt_comp("30:promedios", &r, &v) && r == 30 && v == PROM_HID, "30:promedios");
  check(zt_comp("30:11", &r, &v) && r == 30 && v == 11, "30:11, a half");
  check(zt_comp("30:grupo", &r, &v) && v == ZT_GROUP && zt_comp("30:ANUAL", &r, &v) && v == ZT_ANUAL, "30:grupo, 30:ANUAL");
  check(!zt_comp("30:60", &r, &v) && !zt_comp("30:9999", &r, &v) && !zt_comp("0", &r, &v), "refused: 30:60 (the promedios' id), 30:9999, 0");

  check(!L("zona ; 7 ; 1..2 ; azul ; Lib ; 2027..") && !L("zona ; 7 ; -2..-1 ; rojo ; Desc") && !L("zona ; 7 ; 3 ; turquesa ; Sud"),
        "fixed zones of reg 7 taken");
  char s[16]; int downs = 0; zres_t z;
  for (unsigned i = 0; i < 10; i++) { zt_resolve(7, ZT_ANUAL, 2027, i, 10, &z); s[i] = letter(z.col); downs += z.down; }
  s[10] = 0; check(!strcmp(s, "BBT.....RR") && downs == 2, "2027: 1-2 blue, 3 teal, the last two red and down");
  for (unsigned i = 0; i < 10; i++) { zt_resolve(7, ZT_ANUAL, 2026, i, 10, &z); s[i] = letter(z.col); }
  s[10] = 0; check(!strcmp(s, "..T.....RR"), "2026: no blue (from 2027)");
  for (unsigned i = 0; i < 6; i++) { zt_resolve(7, ZT_ANUAL, 2027, i, 6, &z); s[i] = letter(z.col); }
  s[6] = 0; check(!strcmp(s, "BBT.RR"), "6 clubs: the last two counted from the bottom");
  int col[LEG_N]; const char* txt[LEG_N];
  int n = zt_legend_items(7, ZT_ANUAL, 2027, 10, col, txt);
  check(n == 3 && col[0] == 70 && !strcmp(txt[0], "Lib") && col[1] == 34 && !strcmp(txt[1], "Sud") && col[2] == 72 && !strcmp(txt[2], "Desc"),
        "legend: Lib, Sud, Desc -- top to bottom, each once");
  for (int k = 1; k <= 7; k++) { char b[80]; snprintf(b, sizeof b, "zona ; 8 ; %d ; %d ; Z%d", k, k, k); L(b); }
  check(zt_legend_items(8, ZT_ANUAL, 2027, 10, col, txt) == LEG_N, "legend: 7 zones, 5 shown");

  char cut[ZT_TXT];
  check(zt_text(cut, "Clasificaci\xc3\xb3n a la Libertadores") && strlen(cut) == 15 && !strcmp(cut, "Clasificaci\xc3\xb3n "), "a long text cut to 15 bytes");
  check(zt_text(cut, "aaaaaaaaaaaaaa\xc3\xa1") && !strcmp(cut, "aaaaaaaaaaaaaa"), "... never inside a character (14 a + a-acute: the 14 a)");
  check(!zt_text(cut, "Desafiliaci\xc3\xb3n") && !strcmp(cut, "Desafiliaci\xc3\xb3n"), "Desafiliación (14 bytes) whole");

  check(!L("ajuste ; banda ; \xe2\x96\x88\xe2\x96\x88\xe2\x96\x88 ; 1.5") && !strcmp(g_zt_band, "\xe2\x96\x88\xe2\x96\x88\xe2\x96\x88") && g_zt_band_scale == 1.5f,
        "ajuste banda: three blocks at 1.5");
  check(!L("ajuste ; leyenda ; no") && !g_zt_legend && !L("ajuste ; rojo ; NO") && !g_zt_red, "ajuste leyenda / rojo: no");
  check(!L("ajuste ; texto ; negro ; 1.2") && g_zt_text_col == 0 && g_zt_text_scale == 1.2f, "ajuste texto: black at 1.2");
  check(!L("puntos ; 9 ; azul ; negro") && !L("puntos ; 9:promedios ; turquesa ; blanco"), "puntos lines taken");
  const ztp_t* p = zt_pts(9, ZT_ANUAL);
  check(p && p->band == 70 && p->num == 0, "points of reg 9's own table: blue band, black number");
  p = zt_pts(9, PROM_HID);
  check(p && p->band == 34 && p->num == 1, "... its promedios: the view's line");
  check(!zt_pts(10, ZT_ANUAL), "no points band elsewhere");
  zt_reset();

  printf("Part 1b: the exact colours (#RRGGBB, the palette's free entries)\n");
  check(zt_col("#3B8BE0") == (ZT_RGB | 0x3B8BE0) && zt_col("#e04848") == (ZT_RGB | 0xE04848), "#3B8BE0 and #e04848 read");
  check(zt_col("#12345") == -2 && zt_col("#GG0000") == -2 && zt_col("#1234567") == -2 && zt_col("#") == -2, "refused: #12345, #GG0000, #1234567, #");
  check(!L("tipo ; 30 ; descenso ; #E04848 ; Descenso"), "a tipo line with #E04848 taken");
  zt_kind(30, ZT_ANUAL, ZONE_DOWN, ZF_NONE, &c, &t); check(c == (ZT_RGB | 0xE04848), "... its colour kept whole");
  zt_reset();
  tpal_game();
  int i1 = zt_idx(ZT_RGB | 0x3B8BE0), i2 = zt_idx(ZT_RGB | 0xE04848), i3 = zt_idx(ZT_RGB | 0x3B8BE0);
  check(g_zt_pal_ok == 1, "the palette as FL_2027.exe has it: known");
  check(i1 == 59 && i2 == 60 && i3 == 59 && tpal_is(59, 0x3B8BE0) && tpal_is(60, 0xE04848), "#3B8BE0 in entry 59, #E04848 in 60, the same colour the same entry");
  check(zt_idx(72) == 72 && zt_idx(0) == 0, "a palette index stays itself");
  zt_idx(ZT_RGB | 0x1FB58F); zt_idx(ZT_RGB | 0xE8A23A); zt_idx(ZT_RGB | 0x111111);
  int i6 = zt_idx(ZT_RGB | 0x222222), i7 = zt_idx(ZT_RGB | 0xD01010);
  check(i6 == 66 && tpal_is(63, 0x1FB58F) && tpal_is(64, 0xE8A23A) && tpal_is(65, 0x111111) && tpal_is(66, 0x222222), "six colours: entries 59 60 63 64 65 66");
  check(i7 == 72, "a seventh (#D01010): the nearest of the game's, 72 red");
  check(tpal_is(61, 0x555555) == 0 && !memcmp(g_tpal + 4 * 61, "\x55\x55\x55\x55", 4) && !memcmp(g_tpal + 4 * 62, "\x55\x55\x55\x55", 4)
        && !memcmp(g_tpal + 4 * 70, ZT_PAL_SEEN[3].c, 4), "61, 62 and 70 untouched");
  g_zt_exact = 0;
  check(zt_idx(ZT_RGB | 0x3B8BE0) == 70 && zt_idx(ZT_RGB | 0xE8A23A) == 67 && zt_idx(ZT_RGB | 0x1FB58F) == 34 && zt_idx(ZT_RGB | 0xE04848) == 72,
        "exactos no: the nearest (Libertadores 70, Playoffs 67, Sudamericana 34, Descenso 72)");
  zt_pal_restore();
  int back = 1; for (int k = 0; k < ZT_NSLOT; k++) back &= !memcmp(g_tpal + 4 * ZT_SLOT[k], ZT_SLOT_RGBA[k], 4);
  check(back && !g_zt_pal_dirty, "exactos no: the six entries as the game had them");
  g_zt_exact = 1;
  check(zt_idx(ZT_RGB | 0x3B8BE0) == 59 && tpal_is(59, 0x3B8BE0), "exactos si again: the same entry, written again");
  tpal_game(); g_tpal[4 * 72] = 0;
  check(zt_idx(ZT_RGB | 0x3B8BE0) == 70 && g_zt_pal_ok == 0 && !memcmp(g_tpal + 4 * 59, ZT_SLOT_RGBA[0], 4), "a palette not the known one: nearest, nothing written");
  tpal_game();
  FILE* tf = fopen("test_ztxt_tmp.txt", "wb");
  fputs("# a comment line\n  # another, after blanks\ntipo ; 7 ; descenso ; #E04848 ; Baja   # a comment after the line\n"
        "tipo ; 7 ; copa1 ; #3B8BE0 ; Lib#1\nzona ; 8 ; 1 ; #1FB58F ; Uno # cut\n", tf);
  fclose(tf);
  int bad = zt_load_file("test_ztxt_tmp.txt"); remove("test_ztxt_tmp.txt");
  zt_kind(7, ZT_ANUAL, ZONE_DOWN, ZF_NONE, &c, &t);
  int ok1 = c == (ZT_RGB | 0xE04848) && !strcmp(t, "Baja");
  zt_kind(7, ZT_ANUAL, ZONE_CL, ZF_NONE, &c, &t);
  zres_t zr; zt_resolve(8, ZT_ANUAL, 2027, 0, 10, &zr);
  check(!bad && ok1 && c == (ZT_RGB | 0x3B8BE0) && !strcmp(t, "Lib#1") && zr.col == (ZT_RGB | 0x1FB58F) && !strcmp(zr.txt, "Uno"),
        "the file: comment lines, \" # ...\" cut, #RRGGBB and Lib#1 kept");
  zt_reset();
}

int main(int argc, char** argv)
{
  if (argc < 3) { printf("test_ztxt.exe <fl26world.txt> <fl26zonas.txt>\n"); return 2; }
  part1();

  printf("\nPart 2: %s with %s\n", argv[1], argv[2]);
  FILE* f = fopen(argv[1], "rb");
  if (!f) { printf("no %s\n", argv[1]); return 2; }
  static char line[65536], name[0x10000][64];
  static uint16_t zregs[256]; int nz = 0, lpf = 0, halves[8], nh = 0;
  while (fgets(line, sizeof line, f)) {
    static uint32_t v[256]; int n = 0; char* p;
    if (!strncmp(line, "sline fl26_swiss_zpaint ", 24) || !strncmp(line, "sline fl26_swiss_lhalf ", 23)) {
      int zp = line[17] == 'z';
      for (p = line + (zp ? 24 : 23); n < 256; ) { char* e; unsigned long x = strtoul(p, &e, 10); if (e == p) break; v[n++] = (uint32_t)x; p = e; }
      if (zp) {
        fl26_swiss_zpaint(v, n);
        int k = 0; while (k < nz && zregs[k] != v[0]) k++;
        if (k == nz && nz < 256) zregs[nz++] = (uint16_t)v[0];
      } else fl26_swiss_lhalf(v, n);
    } else if (!strncmp(line, "sline fl26_swiss_l27 ", 21) && !lpf) {
      lpf = atoi(line + 21);
    } else if (!strncmp(line, "league ", 7)) {
      unsigned id = (unsigned)atoi(line + 7);
      if (id < 0x10000) {
        if ((p = strstr(line, " clubs="))) g_clubs[id] = atoi(p + 7);
        if ((p = strstr(line, " name="))) { snprintf(name[id], sizeof name[id], "%s", p + 6); name[id][strcspn(name[id], "\r\n")] = 0; }
      }
    }
  }
  fclose(f);
  int refused = zt_load_file(argv[2]);
  check(refused == 0, "the file: no line refused");
  int bad = 0;
  for (g_year = 2026; g_year <= 2027; g_year++)
    for (int k = 0; k < nz; k++) {
      uint16_t reg = zregs[k];
      char what[64]; snprintf(what, sizeof what, "%u %.28s", (unsigned)reg, name[reg]);
      if (g_clubs[reg] < 1) { printf("  %s: no size\n", what); bad++; continue; }
      show(what, reg, ZT_ANUAL, g_year, (unsigned)g_clubs[reg], &bad);
    }
  check(!bad, "every coloured place has a legend text, none with a comment in it");

  if (lpf) {
    memset(&g_l27[0], 0, sizeof g_l27[0]); g_l27[0].reg = (uint16_t)lpf; g_nl27 = 1;
    for (int h = 0; h < g_nlh && nh < 8; h++) if (g_lh[h].reg == lpf) halves[nh++] = h;
    g_lhv_on = 1; g_lhv_reg = (uint16_t)lpf;
    for (int k = 0; k < nh; k++) {
      g_lhv_hid = halves[k];
      char what[64]; snprintf(what, sizeof what, "LPF %d, half %d", lpf, halves[k]);
      show(what, (uint16_t)lpf, zt_view((uint16_t)lpf), 2027, 30, &bad);
      int col[LEG_N]; const char* txt[LEG_N];
      int n = zt_legend_items((uint16_t)lpf, zt_view((uint16_t)lpf), 2027, 30, col, txt);
      zres_t z15, z16; zt_resolve((uint16_t)lpf, zt_view((uint16_t)lpf), 2027, 15, 30, &z15); zt_resolve((uint16_t)lpf, zt_view((uint16_t)lpf), 2027, 16, 30, &z16);
      check(n == 1 && col[0] == (ZT_RGB | 0xE8A23A) && !strcmp(txt[0], "Playoffs") && z15.col == (ZT_RGB | 0xE8A23A) && z16.col < 0,
            "... places 1-16 #E8A23A, legend Playoffs");
    }
    g_lhv_hid = PROM_HID; g_prom_red = 29;
    show("LPF promedios (the 30th the worst)", (uint16_t)lpf, zt_view((uint16_t)lpf), 2027, 30, &bad);
    zres_t z; zt_resolve((uint16_t)lpf, zt_view((uint16_t)lpf), 2027, 29, 30, &z);
    check(z.col == (ZT_RGB | 0xE04848) && z.down && !strcmp(z.txt, "Descenso"), "... the worst #E04848, down, Descenso");
    int nob = !zt_pts((uint16_t)lpf, ZT_ANUAL) && !zt_pts((uint16_t)lpf, PROM_HID);
    for (int k = 0; k < nh; k++) nob &= !zt_pts((uint16_t)lpf, (int16_t)halves[k]);
    check(nob, "LPF: no points band in any view (anual, halves, promedios)");
    check(!zt_pts(490, ZT_ANUAL), "no points band on the Primera Nacional");
    g_lhv_on = 0;
    int c; const char* t;
    zt_kind((uint16_t)lpf, ZT_ANUAL, ZONE_CL, ZF_LIBERTADORES, &c, &t); check(c == (ZT_RGB | 0x3B8BE0) && !strcmp(t, "Libertadores"), "LPF table: Libertadores #3B8BE0");
    zt_kind((uint16_t)lpf, ZT_ANUAL, ZONE_CL, ZF_LIBPRE, &c, &t); check(c == (ZT_RGB | 0x5EC3F0) && !strcmp(t, "Prelibertadores"), "LPF table: the pre-round place #5EC3F0 Prelibertadores");
    zt_kind(76, ZT_ANUAL, ZONE_CL, ZF_LIBPRE, &c, &t); check(c == 70 && !strcmp(t, "Libertadores"), "another league's pre-round place: blue Libertadores, as before");
    zt_kind((uint16_t)lpf, ZT_ANUAL, ZONE_EL, ZF_SUDAMERICANA, &c, &t); check(c == (ZT_RGB | 0x1FB58F) && !strcmp(t, "Sudamericana"), "LPF table: Sudamericana #1FB58F");
    zt_kind((uint16_t)lpf, ZT_ANUAL, ZONE_DOWN, ZF_NONE, &c, &t); check(c == (ZT_RGB | 0xE04848) && !strcmp(t, "Descenso"), "LPF table: Descenso #E04848");
    check(g_zt_exact == 1, "the file: exactos si");
    zt_kind(49, ZT_ANUAL, ZONE_EL, ZF_SUDAMERICANA, &c, &t); check(c == 3 && !strcmp(t, "Sudamericana"), "another league's Sudamericana keeps its colour");
  } else { printf("  no l27 line in the world\n"); fails++; }

  printf(fails ? "\n%d check(s) FAILED\n" : "\nall checks passed\n", fails);
  return fails ? 1 : 0;
}
