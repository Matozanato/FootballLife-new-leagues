/* A season of two tournaments of the game (Colombia, the MLS) counted as a whole for its places:
   the world file's `seasonsum <total> parts=<half>,<half>` (fl26_swiss_seasonsum, ssum_of).

     zig cc -O2 -fno-sanitize=undefined test_season_sum.c -o test_season_sum.exe && test_season_sum.exe

   (tools/test_season_sum.py builds and runs it.) Exit code 1 on any failure.

   fl26swiss.c without the game (FL26_RCAL_TEST, FL26_STATE_TEST as test_state_keep.c). When the
   table is kept (ssum_keep: the last half's matches all played, read from the game's tables) is
   seen only in the game; here, what holds around it:
     - the sum of the halves' tables (ssum_rows, ssum_order): a row read as the game writes it
       (tools/leaguetable.py), a half under way or not played refused, a club of one half only
       counted, the order by points, goal difference, goals;
     - the lines: a total and its halves taken, a line with no half or the total as its own half
       left out, a total given twice taken once;
     - nothing but ssum_keep keeps a table for the total (keep_final leaves it alone, so the July
       and New Year teardowns cannot put a half's table or the game's own in its place);
     - the total's places: the whole-season table once one is kept -- for a Libertadores place
       (access_club_kept, CONT_KEEP) and for a cup of ours (cwc_club, CONT_KEEP too: a
       February-December league's table of December stands to the next one); with none kept yet,
       the first half's places, as a place of that half had them (a first season);
     - the whole-season table is written to the save folder's file and read back after a restart,
       as every other kept table (B49);
     - a world without the line: the halves' places as they were. */
#define FL26_RCAL_TEST
#define FL26_STATE_TEST
#include "fl26swiss.c"
#include <stdio.h>
#include <stdlib.h>

static int g_today_test = 0, g_year_now = 2026;
static uint32_t g_user_test = 0;
static char g_path_test[MAX_PATH + 64];
int rcal_test_today(void) { return g_today_test; }
int rcal_test_invites(int k, uint16_t id) { (void)k; (void)id; return 0; }
int rcal_test_recday(uint16_t id) { (void)id; return -1; }
int rcal_test_dayload(int d) { (void)d; return 0; }      /* B329: no day load, no league rounds */
int rcal_test_round(uint16_t id) { (void)id; return 0; }
int state_test_date(void) { return g_year_now * 365 + g_today_test; }
uint32_t state_test_user(void) { return g_user_test; }
const char* state_test_path(void) { return g_path_test; }

static int fails = 0;
static void expect(int ok, const char* what)
{
  printf("  %s  %s\n", ok ? "ok  " : "FAIL", what);
  if (!ok) fails++;
}

#define COL 119          /* Liga BetPlay DIMAYOR: the total */
#define COL_I 168        /* its Apertura */
#define COL_II 169       /* its Clausura */
#define MLS 51
#define CLUB(i) ((uint32_t)(i) << 14 | 0x1000)
static const uint32_t USER_A = CLUB(9001);

static int ic_done,ic_mask,ic_seen,ic_bad,ic_early;
static uint32_t ic_records[5][2];

static int ic_test_play(int i,uint32_t* field,uint32_t* winner)
{
  uint32_t* p=field+2*ic_tie(i);
  if((ic_seen&(1<<i)) && i!=ic_early) ic_bad|=memcmp(ic_records[i],p,sizeof ic_records[i])!=0;
  memcpy(ic_records[i],p,sizeof ic_records[i]);
  ic_seen|=1<<i;
  if(ic_done&(1<<i)) *winner=p[(ic_mask>>i)&1];
  return 1;
}

static void ic_test_push(ci_vec_t* v,const ci_item_t* item)
{
  if(v->e<v->c) *v->e++=*item;
}

static unsigned char* ic_test_round(uint16_t reg,uint32_t kind)
{
  static uint32_t round[130];
  if(reg!=1 || (kind!=0x2e && kind!=0x33 && kind!=0x34 && kind!=0x35)) return NULL;
  round[0x204/4]=kind==0x33?2:1;
  return (unsigned char*)round;
}

static void test_ic_debut(const uint32_t* clubs)
{
  int first[]={1,0,0,2,2,4};
  expect(ic_day(0)==62 && ic_day(1)==69 && ic_day(2)==69 && ic_day(3)==76 && ic_day(4)==83,
         "Intercontinental fixed calendar for every entrant");
  for(int slot=0;slot<6;slot++) {
    uint32_t user=clubs[slot]|5;
    ic_bad=ic_debut(clubs,user)!=first[slot];
    ic_early=first[slot] ? first[slot] : -1;
    for(ic_mask=0;ic_mask<32;ic_mask++) {
      ic_seen=0;
      int done[]={0,1,3,7,15,31}, seen[]={5,7,7,15,31,31};
      for(int step=0;step<6;step++) {
        ic_done=done[step];
        for(int pass=0;pass<2;pass++) {
          ic_advance(clubs,user,ic_test_play);
          ic_bad|=ic_seen!=(seen[step]|(first[slot] ? 1<<first[slot] : 0));
        }
        for(int i=0;i<first[slot];i++) if(ic_seen&(1<<i))
          ic_bad|=same_club(user,ic_records[i][0]) || same_club(user,ic_records[i][1]);
      }
      ic_bad|=!same_club(clubs[5],ic_records[4][1]) || !same_club(ic_records[3][(ic_mask>>3)&1],ic_records[4][0]);
    }
    expect(!ic_bad,"Intercontinental waits for played ties, keeps pairs and UEFA debut across 32 outcomes");
  }
  expect(!ic_advance(clubs,CLUB(11),ic_test_play),"absent user rejected");
  uint16_t regs[4]={0};
  struct { uint16_t *b,*e,*c; } pages={regs,regs,regs+4};
  unsigned char matches[40]={0};
  ic_pages_ready=1;
  expect(ic_pages(&pages,ic_test_round) && pages.e==regs+4 && g_kcpg.n==4 &&
         !memcmp(g_kcpg.kind,"\x2e\x33\x34\x35",4) && regs[0]==1 && regs[3]==1,
         "Intercontinental pages include opening, both qualifiers, Challenger and final");
  for(int k=0;k<4;k++)
    expect(kcpg_break(matches+8*k,matches+40)==(k!=1),"only the two qualifiers share a page");
  memset(&g_kcpg,0,sizeof g_kcpg);
  ic_pages_ready=0;
  ci_item_t rows[16]={0};
  ci_vec_t v={rows,rows+1,rows+16};
  rows[0].type=10;
  ic_menu_items(&v,ic_test_push,1,0,0);
  expect(v.e==rows+4 && !rows[0].en && rows[1].en && !rows[2].en && !rows[3].en,
         "Intercontinental results available before rankings, titles stay locked");
  ic_menu_items(&v,ic_test_push,1,4,0);
  expect(v.e==rows+4 && rows[2].en && !rows[3].en,"scorers without assists");
  ic_menu_items(&v,ic_test_push,1,5,2);
  expect(v.e==rows+4 && rows[3].en && !strcmp(rows[3].buf,"assistranking"),"assists without duplicate items");
}

static void go(int year, int day) { g_year_now = year; g_today_test = day; abs_day(); }
static void keep_table(uint16_t reg, int first, int n)
{
  final_t* f = 0;
  for (int i = 0; i < g_nfinal; i++) if (g_final[i].reg == reg) f = &g_final[i];
  if (!f) f = &g_final[g_nfinal++];
  f->reg = reg; f->n = (uint16_t)n; f->day = abs_day();
  for (int k = 0; k < n; k++) f->club[k] = CLUB(first + k);
}
static void restart(void)
{
  memset(g_final, 0, sizeof g_final); g_nfinal = 0;
  memset(g_cupwin, 0, sizeof g_cupwin); g_ncupwin = 0;
  memset(g_seed, 0, sizeof g_seed); g_nseed = 0;
  g_year_off = 0; g_last_day = -1; g_timeline = 0;
  g_new_career = 0; g_day_ticked = 0; g_first_day = -1;
  g_built_gdate = -1; g_built_stored = 0;
  g_st_off = g_st_day = -0x7fffffff; g_st_user = 0; g_st_busy = 0; g_st_read_back = 0;
}
/* places 1..n of reg as the Libertadores reads them: all from a kept table, club first + rank - 1 */
static int lib_places(uint16_t reg, int first, int n)
{
  for (int r = 1; r <= n; r++) {
    int ft = 0;
    uint32_t c = access_club_kept(reg, r, &ft, CONT_KEEP);
    if (!ft || c != CLUB(first + r - 1)) return 0;
  }
  return 1;
}
/* places 1..n of reg as a cup of ours reads them */
static int cup_places(uint16_t reg, int first, int n, const char* want)
{
  for (int r = 1; r <= n; r++) {
    const char* how = "";
    uint32_t c = cwc_club(reg, r, &how);
    if (c != CLUB(first + r - 1) || strcmp(how, want)) return 0;
  }
  return 1;
}

/* a table row as the game has it: club, points, the six-bit counts, matches played */
static void row(unsigned char* t, int k, int club, int pts, int gf, int ga, int mp)
{
  unsigned char* r = t + k * 20;
  memset(r, 0, 20);
  *(uint32_t*)r = CLUB(club);
  *(uint32_t*)(r + 4) = (uint32_t)k + 1;
  uint64_t v = (uint64_t)(pts / 3) | (uint64_t)(gf & 63) << 24 | (uint64_t)(gf >> 6) << 30
             | (uint64_t)(ga & 63) << 36 | (uint64_t)(ga >> 6) << 42;
  r[8] = (unsigned char)pts;
  for (int b = 0; b < 6; b++) r[9 + b] = (unsigned char)(v >> (8 * b));
  r[0x0f] = (unsigned char)mp;
}

static uint64_t classic_template(uint64_t id, void* out)
{
  static date_t dates[38];
  *(vec_t*)out=(vec_t){(void*)dates,(void*)(dates+38),(void*)(dates+38)};
  return id;
}

static void classic_allocate(void* ctx)
{
  static cell_t cells[2][20][20];
  static vec_t legs[2], rows[2][20];
  memset(cells, 0xff, sizeof cells);
  int n = *(uint32_t*)((unsigned char*)ctx + OFF_LEGS);
  *(vec_t*)((unsigned char*)ctx + OFF_GRID) = (vec_t){(void*)legs, (void*)(legs+n), (void*)(legs+n)};
  for (int l=0; l<n; l++) {
    legs[l] = (vec_t){(void*)rows[l], (void*)(rows[l]+20), (void*)(rows[l]+20)};
    for (int i=0;i<20;i++) {
      cell_t* a = cells[l][i];
      rows[l][i] = (vec_t){(void*)a,(void*)(a+20),(void*)(a+20)};
    }
  }
}

static int acle_test_winner(const uint32_t* slot,uint32_t* winner,uint16_t reg)
{
  *winner=slot[0];
  return reg==16;
}

static int festival_games[5], festival_mask;
static int festival_mock(int tier,int round,int start,uint32_t* field,int n,uint32_t* winners)
{
  if (n%2 || n>32 || n<2) return 0;
  festival_games[round]+=n/2;
  for (int i=0;i<n;i+=2) {
    if (!field[i] || !field[i+1] || field[i]==field[i+1]) return 0;
    winners[i/2]=field[i+((festival_mask>>round)&1)];
  }
  return 1;
}

static void test_festival(void)
{
  int ok=1;
  for (int tier=0;tier<6;tier++) {
    for (festival_mask=0;festival_mask<32;festival_mask++) {
      uint32_t clubs[32], next[32];
      unsigned seen=0;
      memset(festival_games,0,sizeof festival_games);
      for (int j=0;j<32;j++) {
        int g=festival_path[tier][j];
        clubs[j]=g==255?0:CLUB(g+1);
      }
      for (int round=0;round<5;round++) {
        ok &= festival_round(tier,round,clubs,next,festival_mock);
        if (tier==5 && !round)
          ok &= next[0]==CLUB(20) && next[4]==CLUB(7) && next[8]==CLUB(6);
        memcpy(clubs,next,sizeof next);
      }
      for (int j=0;j<32;j++) {
        if (j>28 && tier==5) { ok &= clubs[j]==0; continue; }
        int g=(clubs[j]>>14)-1;
        if (g<0 || g>=32 || (seen&(1u<<g))) { ok=0; break; }
        seen|=1u<<g;
      }
      ok &= seen==(tier==5 ? ~(1u<<8 | 1u<<21 | 1u<<26) : 0xffffffffu);
      ok &= festival_games[0]==(tier==5?13:16);
    }
  }
  expect(ok,"U15: all 189 places, 6 brackets, three byes, 32 outcome paths per tier");
}

int main(void)
{
  test_festival();
  {
    uint32_t cap = 600000, last_id = cap-1, low = last_id & 0xffff;
    unsigned char* table = VirtualAlloc(NULL, (size_t)cap* MATCH_STRIDE, MEM_RESERVE|MEM_COMMIT, PAGE_READWRITE);
    if (!table) return 1;
    unsigned char* high = table + (size_t)last_id * MATCH_STRIDE;
    unsigned char* other = table + (size_t)low * MATCH_STRIDE;
    *(uint32_t*)high = last_id;
    *(uint16_t*)(high+4) = 16;
    *(uint32_t*)(high+0x14) = CLUB(80001);
    *(uint32_t*)other = low;
    *(uint16_t*)(other+4) = 1039;
    *(uint32_t*)(other+0x14) = CLUB(9);
    *(uint32_t*)(other+0x18) = CLUB(10);
    expect(match_by_word(table,cap,low,16,0)==high && match_by_word(table,cap-1,low,16,0)==NULL,
           "ACLE: match 599999 and regulation collision");
    *(uint16_t*)(other+4) = 16;
    expect(!match_by_word(table,cap,low,16,0) && match_by_word(table,cap,low,16,CLUB(80001))==high,
           "ACLE: ambiguous tie refused, schedule uses full club identity");
    VirtualFree(table,0,MEM_RELEASE);
  }
  {
    g_test_nteams = 64000;
    g_test_teams = calloc(g_test_nteams, TEAM_STRIDE);
    if (!g_test_teams) return 1;
    for (uint32_t i = 0; i < 64000; i++)
      *(uint32_t*)(g_test_teams + i * TEAM_STRIDE) = ((i+1) << 14) | (i & 0x3fff);
    uint32_t last = team_at(g_test_teams, 63999);
    expect(team_index(g_test_teams,64000,last)==63999 && real_club(last) &&
           canon_club(last ^ 1)==last && !real_club(last ^ 1), "64k: last club, repeated row and stale handle");
    free(g_test_teams);
    g_test_teams = NULL;
    g_test_nteams = 0;
  }
  {
    int valid = 1, varied = 0;
    for (unsigned seed=0; seed<256; seed++) {
      uint32_t order[32];
      for (int i=0; i<32; i++) order[i]=(i+1u)<<14;
      acle_draw(order,seed);
      varied |= order[0] != (1u<<14);
      for (int z=0; z<2; z++) {
        uint32_t clubs[16];
        unsigned char ctx[256]={0};
        unsigned dates[8]={0}, games=0;
        for (unsigned i=0; i<16; i++) clubs[i]=((16*z+16-i)<<14)|i;
        *(vec_t*)(ctx+OFF_CLUBS)=(vec_t){(void*)clubs,(void*)(clubs+16),(void*)(clubs+16)};
        if (!acle_grid(ctx,order+16*z,classic_allocate)) { valid=0; continue; }
        valid &= *(uint32_t*)(ctx+OFF_MATCHDAYS)==8;
        for (unsigned i=0; i<16; i++) {
          unsigned home=0, played=0;
          for (unsigned j=0; j<16; j++) {
            cell_t* c=cell_at(ctx,0,i,j);
            if (!c || c->md>=8) continue;
            valid &= ACLE_SOURCE[(clubs[i]>>14)-1]!=ACLE_SOURCE[(clubs[j]>>14)-1];
            played |= 1u<<c->md;
            if (!c->side) { home++; games++; dates[c->md]++; }
          }
          valid &= home==4 && played==255;
        }
        valid &= games==64;
        for (int d=0; d<8; d++) valid &= dates[d]==8;
      }
    }
    expect(valid && varied,"ACLE: 256 draws, reordered handles, both regions and 128 matches");
    for (int cup=0; cup<=1; cup++) {
      unsigned last=0, record[3];
      int ok=1;
      for (int i=0; i<13; i++) {
        acle_date(cup,i>=8,i<8?i:i-8,record);
        unsigned absolute=record[0]+(!cup && i>=6 ? 365 : 0);
        ok &= absolute>last && record[2]==(i==8?0:i==9?1:2);
        last=absolute;
      }
      expect(ok && last==(cup?119:485),cup?"ACLE: Cup dates to final":"ACLE: ML crosses New Year to final");
    }
  }
  {
    unsigned char tables[2][0x3c4] = {{0}};
    uint32_t out[16];
    for (int g = 0; g < 2; g++) {
      int seen[16][16] = {{0}}, home[16] = {0}, valid = 1;
      for (int d = 0; d < 8; d++) {
        unsigned used = 0;
        for (int i = 0; i < 8; i++) {
          unsigned x, y;
          acle_pair(d, i, &x, &y);
          valid &= x < 16 && y < 16 && !seen[x][y] && !seen[y][x] &&
                   ACLE_SOURCE[16*g+x] != ACLE_SOURCE[16*g+y];
          seen[x][y] = 1;
          home[x]++;
          used |= (1u << x) | (1u << y);
        }
        valid &= used == 65535;
      }
      *(uint32_t*)(tables[g]+0x3c0) = 16;
      for (int j = 0; j < 16; j++) {
        valid &= home[j] == 4;
        *(uint32_t*)(tables[g]+20*j) = (1 + j + 16*g) << 14;
        tables[g][20*j+15] = 8;
      }
      expect(valid, "ACLE: 64 unique fixtures, eight opponents, four home, association separation");
    }
    expect(acle_bracket(tables[0], tables[1], out), "ACLE: complete regional tables");
    for (int cup=0; cup<2; cup++) {
      uint32_t field[16];
      int ok=acle_bracket(tables[0],tables[1],field), total=0;
      unsigned day=cup?90:45, second, first=field[0];
      for (int r=0; r<4; r++) {
        unsigned n=8u>>r;
        uint32_t rnd[132]={0};
        rnd[0x204/4]=n;
        for (unsigned t=0; t<n; t++) {
          uint32_t* slot=ko_slot((unsigned char*)rnd,n-1-t);
          slot[0]=field[2*t]; slot[1]=field[2*t+1]; slot[3]=t<<22;
        }
        unsigned when=acle_round_day(cup,r,day,&second);
        ok &= when>day && (r ? !second : second>when);
        day=second?second:when;
        total+=second?2*n:n;
        ok &= acle_advance((unsigned char*)rnd,n,field,acle_test_winner);
      }
      ok &= acle_round_day(cup,0,105,&second)==106 && second>106;
      expect(ok && total==23 && field[0]==first && day==(cup?119:120),
             cup?"ACLE: Cup through final, reversed slots":"ACLE: ML through final, reversed slots");
    }
    unsigned used = 0;
    for (int i = 0; i < 16; i += 2) {
      unsigned a = (out[i] >> 14)-1, b = (out[i+1] >> 14)-1;
      if (a/16 == b/16 && a%16+b%16 == 7) used |= (1u << a) | (1u << b);
    }
    expect(used == 0xff00ff, "ACLE: top eight in each zone, 1-8 2-7 3-6 4-5");
    tables[1][315] = 7;
    expect(!acle_bracket(tables[0], tables[1], out), "ACLE: incomplete east blocks knockout");
    tables[1][315] = 8;
    *(uint32_t*)tables[1] = *(uint32_t*)tables[0];
    expect(!acle_bracket(tables[0], tables[1], out), "ACLE: reject repeated qualifier");
  }
  {
    unsigned char rows[8][0x3c4] = {{0}};
    const unsigned char* tables[8];
    uint32_t out[16];
    g_nccup = 1;
    for (int i = 0; i < 5; i++) {
      int ko, master = 3831+i, count = i < 3 ? 8 : i == 3 ? 5 : 3;
      g_ccup[0].reg = g_ccup[0].ko = master;
      g_ccup[0].groups = count;
      for (int j = 0; j <= count; j++)
        expect(ccup_of(master+1024*j, &ko)==0 && !ko, "Sub-15 group dispatch");
      expect(ccup_of(master-1024, &ko)<0 && ccup_of(master+1024*(count+1), &ko)<0,
             "Sub-15 leaves unrelated leagues alone");
      expect(!ccup_progress(0, master, NULL), "Sub-15 has no local knockout");
    }
    g_ccup[0].reg = 33790;
    g_ccup[0].ko = 748;
    g_ccup[0].groups = 8;
    for (int g = 0; g < 8; g++) {
      int ko;
      expect(ccup_of(33790 + 1024 * (g + 1), &ko) == 0 && !ko, "Mundial group dispatch");
      tables[g] = rows[g];
      rows[g][0x3c0] = 4;
      for (int j = 0; j < 4; j++) row(rows[g], j, 4*g + j + 1, 7 - 2*j, 3, 3, 3);
    }
    expect(world_round16(tables, out) == 16, "Mundial 32 to 16");
    for (int i = 0; i < 8; i++) {
      int g = (i % 4) * 2 + i / 4;
      expect(out[2*i] == CLUB(4*g+1) && out[2*i+1] == CLUB(4*(g^1)+2), "winner vs other runner-up");
    }
    rows[7][75] = 2;
    expect(!world_round16(tables, out), "Mundial waits for last match");
    g_nccup = 0;
    memset(&g_ccup[0], 0, sizeof g_ccup[0]);
    uint32_t clubs[6] = {CLUB(1), CLUB(2), CLUB(3), CLUB(4), CLUB(5), CLUB(6)};
    test_ic_debut(clubs);
    for (int mask = 0; mask < 32; mask++) {
      uint32_t winners[5] = {0}, pair[2];
      int ok = !ic_pair(4, clubs, winners, pair);
      for (int i = 0; i < 5; i++) {
        ok &= ic_pair(i, clubs, winners, pair);
        if (i == 0) ok &= pair[0] == clubs[2] && pair[1] == clubs[1];
        if (i == 1) ok &= pair[0] == clubs[0] && pair[1] == winners[0];
        if (i == 2) ok &= pair[0] == clubs[3] && pair[1] == clubs[4];
        if (i == 3) ok &= pair[0] == winners[1] && pair[1] == winners[2];
        if (i == 4) ok &= pair[0] == winners[3] && pair[1] == clubs[5];
        winners[i] = pair[(mask >> i) & 1];
      }
      expect(ok, "Intercontinental six champions, five ties, UEFA straight to final");
    }
  }
  {
    uint32_t clubs[20];
    for (int i = 0; i < 20; i++) clubs[i] = CLUB(1000 + i);
    uint32_t pairs[20];
    for (int i = 0; i < 20; i++) pairs[i] = 1000 + i;
    expect(fl26_swiss_classic(168, pairs, 10) == 10, "clasico: 10 derby pairs taken for reg 168");
    expect(fl26_swiss_classic(168, pairs, 10) == 10, "clasico: same reg taken again replaces");
    expect(fl26_swiss_classic(0, pairs, 10) == -1, "clasico: reg 0 refused");
    const classic_t* cc = classic_of(168);
    int idx[20];
    expect(cc && classic_match(clubs, 20, cc, idx), "clasico: pairs cover 20 clubs exactly once");
    int okc = 1;
    for (int i = 0; i < 20; i++) okc &= idx[i] == i;
    expect(okc, "clasico: pairs resolve to their club indexes in order");
    classic_t bc = *cc;
    bc.away[0] = bc.home[0];
    expect(!classic_match(clubs, 20, &bc, idx), "clasico: a repeated club is refused");
    static int rr[20 * 19 * 2];
    classic_rr_pairs(20, rr);
    int seen[20][20] = {{0}};
    int okr = 1;
    for (int p = 0; p < 20 * 19 / 2; p++) {
      int a = rr[2 * p], b = rr[2 * p + 1];
      okr &= a >= 0 && a < 20 && b >= 0 && b < 20 && a != b && !seen[a][b] && !seen[b][a];
      seen[a][b] = seen[b][a] = 1;
    }
    expect(okr, "clasico: round robin meets every pair exactly once");
    unsigned char ctx[128] = {0};
    *(vec_t*)(ctx+OFF_CLUBS) = (vec_t){(void*)clubs,(void*)(clubs+20),(void*)(clubs+20)};
    *(uint32_t*)(ctx+OFF_LEGS) = 1;
    expect(!classic_grid(ctx,169,classic_allocate) && *(uint32_t*)(ctx+OFF_LEGS)==1, "clasico: disabled grid untouched");
    pairs[1] = pairs[2];
    expect(fl26_swiss_classic(168,pairs,10)<0, "clasico: invalid update rejected");
    for (int i=0;i<20;i++) clubs[i]=CLUB(1019-i);
    int valid=classic_grid(ctx,168,classic_allocate) && *(uint32_t*)(ctx+OFF_MATCHDAYS)==20;
    int regular=0, extra=0, played[20][20]={{0}};
    for (int l=0;l<2;l++) for(int i=0;i<20;i++) for(int j=0;j<20;j++) {
      cell_t* h=cell_at(ctx,l,i,j);
      if (!h || h->side!=0) continue;
      cell_t* a=cell_at(ctx,l,j,i);
      valid &= a && a->side==1 && a->md==h->md && i!=j;
      if (h->md>=20) { valid=0; continue; }
      played[h->md][i]++; played[h->md][j]++;
      if (l) { extra++; valid &= h->md==19 && i%2==1 && j==i-1; }
      else { regular++; valid &= h->md<19; }
    }
    for(int d=0;d<20;d++) for(int i=0;i<20;i++) valid &= played[d][i]==1;
    expect(valid && regular==190 && extra==10,"clasico: 190 intact + 10 fixed, every club once per day");
    vec_t v={0}; uint64_t rv=0;
    g_tramp_date=(void*)classic_template;
    valid=classic_dates(168,&v,&rv) && rv==17 && v.e-v.b==20*sizeof(date_t);
    date_t* dd=(date_t*)v.b;
    for(int i=0;i<20 && valid;i++) valid &= dd[i].round==i && (!i || dd[i].day>dd[i-1].day);
    expect(valid && !classic_dates(169,&v,&rv),"clasico: 20 dated rounds only for enabled half");
    g_tramp_date=0;
    expect(classic_of(169) == 0, "clasico: a regulation with no line stays off");
    expect(classic_of(168) != 0, "clasico: the line taken is the one that plays");
    expect(!classic_match(clubs, 19, cc, idx), "clasico: an odd field is refused");
  }
  {
    unsigned char rows[6][80];
    const unsigned char* tables[6];
    uint32_t out[16] = {0};
    int cases = 0;
    for (int a = 0; a < 6; a++) for (int b = a + 1; b < 6; b++) {
      for (int g = 0; g < 6; g++) {
        tables[g] = rows[g];
        for (int k = 0; k < 4; k++) row(rows[g], k, 4 * g + k + 1, 7 - k * 2, 3, 3, 3);
        if (g == a || g == b) row(rows[g], 2, 4 * g + 3, 2, 4, 4, 3);
      }
      int valid = ccup_round16(tables, out) == 16;
      unsigned seen = 0;
      for (int j = 0; valid && j < 16; j++) {
        int idx = (out[j] >> 14) - 1;
        if (idx < 0 || idx >= 24 || (seen & (1u << idx))) { valid = 0; break; }
        seen |= 1u << idx;
        if (idx % 4 == 3 || (idx % 4 == 2 && (idx / 4 == a || idx / 4 == b))) valid = 0;
        int opp = (out[j ^ 1] >> 14) - 1;
        if (opp / 4 == idx / 4 || (idx % 4 == 2 && opp % 4 != 0)) valid = 0;
      }
      cases += valid;
    }
    expect(cases == 15, "all 15 third-place combinations: unique teams, winners vs thirds, no rematches");
    row(rows[0], 2, 3, 3, 1, 3, 3);
    row(rows[1], 2, 7, 3, 1, 1, 3);
    row(rows[4], 2, 19, 3, 2, 2, 3);
    row(rows[5], 2, 23, 3, 2, 2, 3);
    int ok = ccup_round16(tables, out) == 16;
    for (int k = 0; k < 16; k++) if (out[k] == CLUB(3) || out[k] == CLUB(7)) ok = 0;
    expect(ok, "thirds break equal points by goal difference then goals scored");
    rows[5][15] = 2;
    expect(!ccup_round16(tables, out), "incomplete group cannot advance");
    for (int best = 0; best < 3; best++) {
      for (int g = 0; g < 5; g++) {
        for (int k = 0; k < 4; k++) row(rows[g], k, 4 * g + k + 1, 7 - k * 2, 3, 3, 3);
      }
      row(rows[best], 1, 4 * best + 2, 6, 3, 3, 3);
      static unsigned char wide[5][0x400];
      const unsigned char* five[5];
      for (int g = 0; g < 5; g++) {
        memset(wide[g], 0, sizeof wide[g]);
        memcpy(wide[g], rows[g], 80);
        *(uint32_t*)(wide[g] + 0x3c0) = 4;
        five[g] = wide[g];
      }
      int ok = acgl_round8(five, out) == 8 && out[1] == CLUB(4 * best + 2) && out[0] >> 14 != 4 * best + 1;
      for (int j = 0; ok && j < 8; j++) ok = (j < 4) == ((int)(out[j] >> 14) <= 12);
      expect(ok && out[4] == CLUB(13) && out[5] == CLUB(18) && out[6] == CLUB(17) && out[7] == CLUB(14),
             "challenge quarter-finals: best western runner-up, regions apart");
    }
    {
      uint32_t field[20], grp[5][4];
      for (int i = 0; i < 20; i++) field[i] = CLUB(i + 1);
      acgl_deal(field, grp);
      unsigned seen = 0;
      int ok = 1;
      for (int g = 0; g < 5; g++) for (int k = 0; k < 4; k++) {
        int id = (int)(grp[g][k] >> 14) - 1;
        ok &= (g < 3) == (id < 12);
        seen |= 1u << id;
      }
      expect(ok && seen == 0xfffffu, "challenge deal: twelve western clubs in A-C, eight eastern in D-E");
      unsigned met = 0, home[4] = {0};
      ok = 1;
      for (unsigned day = 0; day < 3; day++) {
        unsigned today_mask = 0;
        for (unsigned game = 0; game < 2; game++) {
          unsigned h, a;
          acgl_pair(day, game, &h, &a);
          today_mask |= (1u << h) | (1u << a);
          met |= 1u << (h < a ? 4 * h + a : 4 * a + h);
          home[h]++;
        }
        ok &= today_mask == 15;
      }
      int pairs = 0;
      for (unsigned m = met; m; m &= m - 1) pairs++;
      expect(ok && pairs == 6 && home[0] && home[1] && home[2] && home[3],
             "challenge group: one round, everyone meets once and plays at home");
    }
    for (int n = 3; n <= 8; n++) {
      int pairs[3 * 28], np = once_pairs(n, pairs), ok = np == n * (n - 1) / 2;
      unsigned met[8] = {0}, day[8] = {0};
      int md = n & 1 ? n : n - 1;
      for (int k = 0; ok && k < np; k++) {
        int d = pairs[3 * k], h = pairs[3 * k + 1], a = pairs[3 * k + 2];
        ok = d >= 0 && d < md && h != a && h < n && a < n && !(met[h] & (1u << a)) && !(day[d] & ((1u << h) | (1u << a)));
        met[h] |= 1u << a; met[a] |= 1u << h; day[d] |= (1u << h) | (1u << a);
      }
      for (int c = 0; ok && c < n; c++) ok = met[c] == (((1u << n) - 1) & ~(1u << c));
      char what[80];
      snprintf(what, sizeof what, "legs=1: a group of %d meets once in %d matchdays", n, md);
      expect(ok, what);
    }
    for (int per = 3; per <= 4; per++)
      for (int best = 0; best < 3; best++) {
        static unsigned char t3[3][0x400];
        const unsigned char* three[3];
        for (int g = 0; g < 3; g++) {
          memset(t3[g], 0, sizeof t3[g]);
          for (int k = 0; k < per; k++) row(t3[g], k, 10 * g + k + 1, 9 - 3 * k, 4 - k, 2, per - 1);
          if (g == best) row(t3[g], 1, 10 * g + 2, 6, 5, 2, per - 1);
          *(uint32_t*)(t3[g] + 0x3c0) = (uint32_t)per;
          three[g] = t3[g];
        }
        uint32_t out[4];
        int ok = ccup_semis3(three, (unsigned)per, per - 1, out) == 4 && out[1] == CLUB(10 * best + 2)
                 && (out[0] >> 14) / 10 != (unsigned)best;
        unsigned firsts = 0;
        for (int j = 0; j < 4; j++) if (j != 1) firsts |= 1u << ((out[j] >> 14) / 10);
        char what[80];
        snprintf(what, sizeof what, "three groups of %d: winners and the best runner-up (%c) in the semi-finals", per, 'A' + best);
        expect(ok && firsts == 7, what);
      }
    {
      static unsigned char t3[3][0x400];
      const unsigned char* three[3];
      for (int g = 0; g < 3; g++) {
        memset(t3[g], 0, sizeof t3[g]);
        for (int k = 0; k < 3; k++) row(t3[g], k, 10 * g + k + 1, 6 - 3 * k, 3, 2, g == 2 ? 1 : 2);
        *(uint32_t*)(t3[g] + 0x3c0) = 3;
        three[g] = t3[g];
      }
      uint32_t out[4];
      expect(!ccup_semis3(three, 3, 2, out), "three groups: a group under way sends nobody");
    }
    {
      uint16_t high[6 + 4] = { 2277, 0, 36, 40, 40, 4, 67, 1, 67, 4 };
      high[4] = 40;
      int was = g_nlpre, k = -9;
      expect(fl26_swiss_lpre(high, 1) == 1, "a preliminary round above reg 1023 is taken");
      expect(lpre_of(2277, &k) == 0 && k == -1, "its own regulation");
      expect(lpre_of(2277 + 1024, &k) == 0 && k == 0 && lpre_of(2277 + 2048, &k) == 0 && k == 1,
             "its two ties, 1024 apart");
      expect(lpre_of(2277 + 9 * 1024, &k) < 0 && lpre_of(229 + 1024, &k) < 0, "nothing past its rows, nothing of reg 229");
      high[0] = 63000;
      expect(fl26_swiss_lpre(high, 1) == 1, "the last tie still fits 16 bits");
      high[0] = 65000;
      expect(fl26_swiss_lpre(high, 1) == 0, "a tie past 16 bits is refused");
      g_nlpre = was;
    }
    g_nccup = 2;
    for (int i = 0; i < 2; i++) {
      g_ccup[i].reg = i ? 44 : 33800;
      g_ccup[i].groups = 6;
      g_ccup[i].thirds = 4;
      for (int g = 0; g < 6; g++) {
        int ko;
        expect(ccup_progress_owner(ccup_rep(&g_ccup[i], g), &ko) == i && !ko, "group id resolves to its own cup");
      }
    }
    g_nccup = 0;
  }
  char tmp[MAX_PATH];
  GetTempPathA(sizeof tmp, tmp);
  snprintf(g_path_test, sizeof g_path_test, "%sfl26swiss-ssum-test-%lu.bin", tmp, GetCurrentProcessId());
  DeleteFileA(g_path_test);

  printf("The halves' tables added together\n");
  {
    unsigned char a[20 * 40], b[20 * 40];
    /* the Apertura: 1 on 40 pts, 2 on 38, 3 and 4 on 30 (3 the better difference), 5 on 10 */
    row(a, 0, 1, 40, 35, 10, 19); row(a, 1, 2, 38, 30, 12, 19); row(a, 2, 3, 30, 70, 20, 19);
    row(a, 3, 4, 30, 25, 20, 19); row(a, 4, 5, 10, 8, 40, 19);
    /* the Clausura: 2 on 41, 4 on 35, 1 on 30, 3 on 30, 6 (up in the summer) on 20 */
    row(b, 0, 2, 41, 30, 9, 19); row(b, 1, 4, 35, 22, 15, 19); row(b, 2, 1, 30, 20, 20, 19);
    row(b, 3, 3, 30, 15, 25, 19); row(b, 4, 6, 20, 12, 30, 19);
    ssum_tab_t s; s.n = 0;
    expect(ssum_rows(a, 5, &s) == 19 && ssum_rows(b, 5, &s) == 19 && s.n == 6, "two tables of 19 matches a club, six clubs");
    ssum_order(&s);
    /* 2: 79, 1: 70, 4: 65, 3: 60 (difference 40), 6: 20, 5: 10 */
    expect(s.club[0] == CLUB(2) && s.pts[0] == 79 && s.club[1] == CLUB(1) && s.pts[1] == 70
           && s.club[2] == CLUB(4) && s.club[3] == CLUB(3) && s.gd[3] == 40 && s.gf[3] == 85
           && s.club[4] == CLUB(6) && s.club[5] == CLUB(5), "points, then difference: 2, 1, 4, 3, 6, 5");
    expect(s.gf[0] == 60 && s.gd[0] == 39 && s.gf[3] == 85, "goals (70 in one half: over six bits) and the difference from the counts");
    row(b, 0, 7, 50, 2, 1, 2); row(b, 1, 8, 50, 2, 1, 2); row(b, 2, 9, 50, 2, 1, 2);
    row(b, 3, 10, 50, 2, 1, 1); row(b, 4, 11, 50, 2, 1, 2);
    ssum_tab_t z; z.n = 0;
    expect(ssum_rows(b, 5, &z) == 0 && z.n == 0, "a half under way (one club a match short): refused, nothing added");
    for (int k = 0; k < 5; k++) b[k * 20 + 0x0f] = 0;
    expect(ssum_rows(b, 5, &z) == 0 && z.n == 0, "a half nobody has played: refused");
    expect(ssum_rows(0, 5, &z) == -1 && ssum_rows(b, 3, &z) == -1, "no table, or one of 3 rows: none");
    /* equal on everything: the first counted stays first */
    ssum_tab_t e; e.n = 0;
    row(a, 0, 20, 10, 5, 5, 3); row(a, 1, 21, 10, 5, 5, 3); row(a, 2, 22, 9, 5, 5, 3); row(a, 3, 23, 9, 5, 5, 3);
    ssum_rows(a, 4, &e); ssum_order(&e);
    expect(e.club[0] == CLUB(20) && e.club[1] == CLUB(21) && e.club[2] == CLUB(22), "a tie keeps the first table's order");
  }

  printf("\nThe world file's seasonsum lines\n");
  {
    const uint16_t v[] = { COL, COL_I, COL_II, 0,
                           MLS, 166, 167, 0,
                           300, 0, 0, 0,                  /* no half */
                           301, 301, 302, 0,              /* the total as its own half */
                           COL, COL_I, 0, 0 };            /* Colombia again */
    expect(fl26_swiss_seasonsum(v, 5) == 2, "Colombia and the MLS taken, three lines left out");
    const ssum_t* s = ssum_of(COL);
    expect(s && s->part[0] == COL_I && s->part[1] == COL_II && !s->part[2], "Colombia: 119 = 168 + 169");
    expect(ssum_of(MLS) && !ssum_of(300) && !ssum_of(301) && !ssum_of(COL_I), "no other id is a whole season");
    expect(fl26_swiss_seasonsum(0, 0) == 0 && !ssum_of(COL), "an empty list clears them");
    expect(fl26_swiss_seasonsum(0, 1) == -1, "a count without a list: refused");
    expect(fl26_swiss_seasonsum(v, 2) == 2, "taken again");
  }

  printf("\nNothing but the whole-season count keeps the total's table\n");
  restart();
  g_user_test = USER_A;
  go(2026, 10);
  expect(keep_final(COL, 360, abs_day()) == 0 && !final_of(COL), "keep_final leaves the total alone (New Year, July)");

  printf("\nA first season: no whole-season table yet\n");
  restart();
  go(2026, 176);
  keep_table(COL_I, 100, 20);                     /* the Apertura's table, kept at the July teardown */
  go(2026, 250);
  expect(cup_places(COL, 100, 4, "kept table"), "a cup of ours: the Apertura's kept table, as a place of 168 had it");
  go(2026, 300);
  expect(lib_places(COL, 100, 4), "the total's Libertadores places read the Apertura, as a place of 168 did");

  printf("\nThe season ends: the whole-season table kept in December\n");
  go(2026, 350);
  keep_table(COL, 500, 20);                       /* what ssum_keep keeps: club 500 first */
  state_store();
  go(2027, 0);
  expect(lib_places(COL, 500, 6), "1 January, the Libertadores filed: the whole season's 1st-6th");
  expect(lib_places(COL_I, 100, 2), "168's own places stay the Apertura's");
  go(2027, 41);
  expect(lib_places(COL, 500, 6), "day 41, its groups: the same");
  go(2027, 226);
  expect(cup_places(COL, 500, 4, "whole-season table"), "an August-May cup of ours in August: still the whole season's");
  expect(keep_final(COL, 360, abs_day()) == 0 && final_of(COL)->club[0] == CLUB(500),
         "the New Year teardown leaves the whole-season table as it is");

  printf("\nThe game quit, the save of 20 January 2027 loaded\n");
  restart();
  go(2027, 20);
  expect(lib_places(COL, 500, 6), "the whole-season table from the save folder's file");

  printf("\nA world without the line\n");
  fl26_swiss_seasonsum(0, 0);
  restart();
  go(2026, 176);
  keep_table(COL_I, 100, 20);
  go(2026, 300);
  expect(lib_places(COL_I, 100, 4), "168's places from its own table, as before");
  expect(!ssum_of(COL), "119 is an id like any other again");

  DeleteFileA(g_path_test);
  printf(fails ? "\n%d check(s) FAILED\n" : "\nall checks passed\n", fails);
  return fails ? 1 : 0;
}
