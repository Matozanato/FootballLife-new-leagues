/* Drive the real Champions Cup adapter against synthetic native records. */
#define FL26_RCAL_TEST
#define FL26_STATE_TEST
#ifndef FL26_CQ_JOURNAL_TEST
#define FL26_CQ_DRAW_TEST
#define STATE_OFF
#endif
#include "fl26swiss.c"
#include <assert.h>

enum { PRE=787, KO=623, FIXTURES=51, EDITION=2027*365+CQ_JANUARY_FILL };
static unsigned char owner[0x50], pre_rec[0x310], ko_rec[0x310], replicas[11][0x310];
static unsigned char fixtures[FIXTURES][MATCH_STRIDE], final_round[0x208];
static unsigned char squad[0x428], players[2][0x34];
static uint32_t field[CQ_PLACES], incoming[16], master[22];
static cq_draw_plan committed;
static enum cq_draw_state draw_state;
static int day, fallback, pre_calls, tie_calls, ko_calls, strength_reads, missing_squad;
static int wrong_replica, wrong_knockout;
static const uint16_t cup_days[]={61,68,89,96,117,124,145};

int rcal_test_today(void) { return day; }
int rcal_test_invites(int k, uint16_t id) { (void)k; (void)id; return 0; }
int rcal_test_recday(uint16_t id) { (void)id; return -1; }
int rcal_test_dayload(int d) { (void)d; return 0; }
int rcal_test_round(uint16_t id) { (void)id; return 0; }
static int year=2027;
static uint32_t user;
static char journal_path[MAX_PATH];
int state_test_date(void) { return year*365+day; }
uint32_t state_test_user(void) { return user; }
const char* state_test_path(void) { return journal_path[0] ? journal_path : 0; }

#ifndef FL26_CQ_JOURNAL_TEST
enum cq_draw_state cq_test_load_draw(const uint32_t* qualifications, int edition, cq_draw_plan* plan)
{
  assert(edition==EDITION && !memcmp(qualifications,field,sizeof field));
  if (draw_state==CQ_DRAW_COMMITTED) *plan=committed;
  return draw_state;
}
#endif

static uint16_t tie_id_at(int tie) { return lpre_tie(&g_lpre[0],tie); }
static void* mock_owner(void) { return owner; }
static void* mock_rec(void* block, uint64_t id)
{
  (void)block;
  if (id==PRE) return pre_rec;
  if (id==KO) return ko_rec;
  for (int j=0;j<11;j++) if (id==tie_id_at(j)) return replicas[j];
  return 0;
}

static unsigned char* mock_team(void* block, uint64_t club)
{
  (void)block;
  strength_reads++;
  if (missing_squad && club==field[0]) return 0;
  *(uint32_t*)squad=(uint32_t)club;
  return squad;
}

static unsigned char* mock_player(void* block, uint64_t player)
{
  (void)block;
  return players[player>>32];
}

static char mock_setcl(uint64_t id, u32vec* clubs, uint64_t flag)
{
  unsigned char* rec=mock_rec(fixtures,id);
  assert(rec && flag==1 && clubs->e==clubs->c);
  size_t count=clubs->e-clubs->b;
  memcpy(rec_clubs(rec),clubs->b,count*sizeof(uint32_t));
  *(uint32_t*)(rec+0x308)=(uint32_t)count<<16;
  if (id==PRE) {
    assert(count==22);
    memcpy(master,clubs->b,sizeof master);
  } else if (id==KO) {
    assert(count==16);
    memcpy(incoming,clubs->b,sizeof incoming);
    if (wrong_knockout) rec_clubs(rec)[0]=rec_clubs(rec)[1];
  } else {
    assert(count==2);
    if (wrong_replica && id==tie_id_at(0)) rec_clubs(rec)[1]=rec_clubs(rec)[0];
  }
  return 1;
}

static char mock_free(void* unused, uint64_t id)
{
  (void)unused;
  assert(id!=PRE && id!=KO && mock_rec(fixtures,id));
  return 1;
}

static char mock_start(uint64_t id) { return id==PRE || id==KO; }

static void fixture(int index, uint16_t reg, unsigned stage, int date, uint32_t home, uint32_t away)
{
  unsigned char* m=fixtures[index];
  int month=0;
  while (month<11 && MONTH0[month+1]<=date) month++;
  *(uint32_t*)m=index; *(uint16_t*)(m+4)=reg;
  m[6]=stage; m[7]=0x40;
  *(uint16_t*)(m+8)=2027; m[10]=month+1; m[11]=date-MONTH0[month]+1;
  *(uint32_t*)(m+0x14)=home; *(uint32_t*)(m+0x18)=away;
  memset(m+0x1c,0,6);
}

static void mock_register(void* unused, void* ids)
{
  (void)unused;
  struct { uint16_t* b; uint16_t* e; uint16_t* c; } reg;
  memcpy(&reg,ids,sizeof reg);
  if (reg.e-reg.b==1 && reg.b[0]==KO) { ko_calls++; return; }
  if (reg.e-reg.b==1) {
    assert(reg.b[0]==PRE);
    pre_calls++;
    if (fallback) return;
  } else {
    assert(fallback && reg.e-reg.b==11);
    tie_calls++;
  }
  for (int j=0;j<11;j++) {
    if (fallback) assert(reg.b[j]==tie_id_at(j));
    const uint32_t* pair=rec_clubs(replicas[j]);
    assert(!memcmp(pair,master+2*j,2*sizeof *pair));
    uint16_t owner_reg=fallback ? tie_id_at(j) : PRE;
    /* Alternate the first-leg host and let the away side win it. */
    fixture(2*j,owner_reg,46,33,pair[j%2],pair[1-j%2]);
    fixtures[2*j][0x1f]=1;
    fixture(2*j+1,owner_reg,46,40,pair[1-j%2],pair[j%2]);
  }
}

static void* mock_winner(uint32_t* out, uint64_t id) { (void)id; *out=0; return out; }

static unsigned char* mock_round(const uint16_t* reg, const uint32_t* stage)
{
  return *reg==KO && *stage==53 ? final_round : 0;
}

static unsigned char* mock_match(void* block, uint64_t id)
{
  assert(block==fixtures);
  return id<FIXTURES ? fixtures[id] : 0;
}

static void install_mock(unsigned rva, uintptr_t target)
{
  unsigned char* p=(unsigned char*)(g_base+rva);
  p[0]=0x48; p[1]=0xb8; memcpy(p+2,&target,8); p[10]=0xff; p[11]=0xe0;
}

static void register_round_one(int use_fallback)
{
  fallback=use_fallback; day=1; pre_calls=tie_calls=ko_calls=0;
  g_last_day=day; g_year_off=0;
  memset(fixtures,0xff,sizeof fixtures);
  memset(incoming,0,sizeof incoming);
  cq_tick(0,"day hook");
  assert(pre_calls==1 && tie_calls==use_fallback && lpre_matches(&g_lpre[0])==22);
  assert(!memcmp(final_of(CQ_SNAPSHOT)->club,field,sizeof field));
}

static void complete_knockout(void)
{
  static const int counts[]={8,8,4,4,2,2,1};
  static const int stages[]={46,46,51,51,52,52,53};
  int index=22;
  for (int r=0;r<7;r++) for (int j=0;j<counts[r];j++)
    fixture(index++,KO,stages[r],cup_days[r],incoming[2*j],incoming[2*j+1]);
  *(uint16_t*)final_round=KO;
  *(uint32_t*)(final_round+0x204)=1;
  uint32_t* slot=ko_slot(final_round,0);
  slot[0]=incoming[0]; slot[1]=incoming[1]; slot[2]=0xffff0032u;
  fixtures[50][0x1c]=1;
  day=146;
}

#ifdef FL26_CQ_JOURNAL_TEST
static const char* journal_dir;
static unsigned journal_number;
static void reload_journal(void)
{
  memset(g_final,0,sizeof g_final);
  g_nfinal=0; g_ncupwin=0;
  g_st_off=-0x7fffffff; g_st_user=0; g_year_off=0; g_last_day=-1;
  memset(&g_cq_pending,0,sizeof g_cq_pending);
}

static void new_journal(void)
{
  int n=snprintf(journal_path,sizeof journal_path,"%s/cq-%u.bin",journal_dir,journal_number++);
  assert(n>0 && n<(int)sizeof journal_path);
  reload_journal();
  day=1; year=2027; user=field[0];
  g_state_test_creation=0x01010000u|2027;
  g_cq.pre=PRE;
  memset(fixtures,0xff,sizeof fixtures);
}

static cq_draw_transaction read_stage(int edition)
{
  wchar_t path[MAX_PATH*2];
  assert(cq_stage_path(journal_path,user,concacaf_career_start(game_date()),edition,path));
  cq_draw_transaction tx;
  assert(cq_stage_draw(path,&tx,0)==1);
  return tx;
}

static void replace_journal(const state_rec_t* rows, unsigned count)
{
  FILE* file=fopen(journal_path,"wb");
  assert(file && fwrite(STATE_MAGIC,1,8,file)==8 && fwrite(rows,sizeof *rows,count,file)==count);
  assert(!fclose(file));
  reload_journal();
}

static void exercise_journal(void)
{
  /* Recover a partial write at each boundary; failure before the first full
     staging write can be repaired only by the original in-process candidate. */
  for (int boundary=1;boundary<=3;boundary++) for (int failure=0;failure<3;failure++) {
    new_journal();
    missing_squad=failure==0;
    final_t* snapshot=0;
    g_cq_test_stop=boundary;
    g_cq_test_partial=failure==1; g_cq_test_flush_failure=failure==2;
    assert(!cq_commit_new_draw(field,EDITION,&snapshot) && !snapshot);
    cq_draw_transaction original=g_cq_pending;
    int before=strength_reads;
    g_cq_test_stop=0; missing_squad=!missing_squad;
    if (boundary>1 || failure==2) reload_journal();
    assert(cq_recover_draw(EDITION,&snapshot)==1 && snapshot && strength_reads==before);
    cq_draw_transaction staged=read_stage(EDITION);
    assert(!memcmp(&staged,&original,sizeof staged));
    assert(!memcmp(snapshot->club,field,sizeof field));
    cq_draw_plan reread;
    assert(cq_edition_draw(snapshot,EDITION,1,&reread) && reread.seeded==(failure!=0));
    reload_journal();
    snapshot=final_of(CQ_SNAPSHOT);
    assert(snapshot && !final_of(CQ_DRAW_KEY) && !g_st_read_back);
    assert(cq_edition_draw(snapshot,EDITION,1,&reread));
    assert(reread.seeded==(failure!=0));
    assert(!memcmp(reread.round_one,staged.draw.club+5,sizeof reread.round_one));
  }

  new_journal();
  final_t* snapshot=0;
  g_cq_test_stop=1; g_cq_test_partial=1; g_cq_test_flush_failure=0;
  assert(!cq_commit_new_draw(field,EDITION,&snapshot));
  g_cq_test_stop=0;
  reload_journal();
  assert(cq_recover_draw(EDITION,&snapshot)==-1 && !snapshot);

  new_journal();
  g_nfinal=FINAL_N;
  assert(!cq_commit_new_draw(field,EDITION,&snapshot));
  reload_journal();
  char valid_path[MAX_PATH];
  strcpy(valid_path,journal_path);
  strcpy(journal_path,"?:/invalid-journal-location");
  assert(!cq_commit_new_draw(field,EDITION,&snapshot));
  strcpy(journal_path,valid_path);
  missing_squad=0;
  assert(cq_commit_new_draw(field,EDITION,&snapshot));
  cq_draw_transaction tx=read_stage(EDITION);
  cq_draw_plan plan;
  assert(cq_edition_draw(snapshot,EDITION,1,&plan) && plan.seeded);
  assert(memcmp(plan.round_one,field+5,sizeof plan.round_one));
  g_cq_test_no_flush=1;
  assert(!cq_edition_draw(snapshot,EDITION,1,&plan));
  pre_calls=0;
  cq_tick(0,"day hook");
  assert(pre_calls==0 && lpre_matches(&g_lpre[0])==0);
  g_cq_test_no_flush=0;
  wrong_replica=1;
  cq_tick(0,"day hook");
  assert(pre_calls==0 && lpre_matches(&g_lpre[0])==0);
  wrong_replica=0;

  /* A plan does not travel to another user, career date, edition or family. */
  assert(!cq_transaction_plan(&tx,user^0x4000,2027*365,EDITION,game_date(),&plan));
  assert(!cq_transaction_plan(&tx,user,2026*365,EDITION,game_date(),&plan));
  assert(!cq_transaction_plan(&tx,user,2027*365,EDITION+365,game_date()+365,&plan));
  g_cq.pre++;
  assert(!cq_transaction_plan(&tx,user,2027*365,EDITION,game_date(),&plan));
  g_cq.pre=PRE;
  cq_draw_transaction mixed=tx;
  uint32_t tmp=mixed.qualification.club[0];
  mixed.qualification.club[0]=mixed.qualification.club[1]; mixed.qualification.club[1]=tmp;
  mixed.qualification.check=state_check(&mixed.qualification);
  assert(!cq_transaction_plan(&mixed,user,2027*365,EDITION,game_date(),&plan));

  state_rec_t collision=tx.qualification;
  collision.reg=CQ_DRAW_KEY;
  memset(collision.club+CQ_DRAW_TAG,0,(FINAL_MAX-CQ_DRAW_TAG)*sizeof(uint32_t));
  collision.check=state_check(&collision);
  state_rec_t same_key[]={tx.draw,tx.qualification,collision};
  replace_journal(same_key,3);
  assert(final_of(CQ_DRAW_KEY) && cq_edition_draw(final_of(CQ_SNAPSHOT),EDITION,1,&plan));
  mixed=tx;
  mixed.draw.club[5]=mixed.draw.club[6];
  mixed.qualification.club[CQ_BINDING]=cq_draw_binding(&mixed.draw);
  mixed.qualification.check=state_check(&mixed.qualification);
  mixed.draw.club[CQ_BINDING]=mixed.qualification.check;
  mixed.draw.check=state_check(&mixed.draw);
  assert(!cq_transaction_plan(&mixed,user,2027*365,EDITION,game_date(),&plan));

  /* Missing and corrupt plans stay blocked even with empty native fixtures. */
  replace_journal(&tx.qualification,1);
  snapshot=final_of(CQ_SNAPSHOT);
  assert(snapshot && !cq_edition_draw(snapshot,EDITION,1,&plan));
  assert(cq_recover_draw(EDITION,&snapshot)==-1);
  pre_calls=0;
  cq_tick(0,"day hook");
  assert(pre_calls==0);
  mixed=tx; mixed.draw.check^=1;
  state_rec_t rows[]={mixed.draw,mixed.qualification};
  replace_journal(rows,2);
  snapshot=final_of(CQ_SNAPSHOT);
  assert(snapshot && !cq_edition_draw(snapshot,EDITION,1,&plan));

  /* Exercise the production reader with both native routes and both modes. */
  for (int mode=0;mode<2;mode++) for (int route=0;route<2;route++) {
    new_journal();
    missing_squad=!mode;
    snapshot=0;
    assert(cq_commit_new_draw(field,EDITION,&snapshot));
    reload_journal();
    snapshot=final_of(CQ_SNAPSHOT);
    assert(snapshot && cq_edition_draw(snapshot,EDITION,1,&plan) && plan.seeded==mode);
    register_round_one(route);
    assert(!memcmp(master,plan.round_one,sizeof master));
    day=40;
    wrong_knockout=1;
    cq_tick(0,"day hook");
    assert(ko_calls==0 && ccup_matches(KO)==0);
    wrong_knockout=0;
    cq_tick(0,"day hook");
    assert(ko_calls==1);
    complete_knockout();
    assert(cq_completed_native(game_date(),EDITION,snapshot));
    cq_keep_champion();
    assert(cupwin_of(KO) && cupwin_of(KO)->club==incoming[0]);
    uint32_t participants[27];
    day=183;
    assert(cq_view_field(participants) && !memcmp(participants,field,sizeof field));
    uint16_t ids[CQ_NATIVE_REGS];
    assert(cq_july_keep(game_date(),ids)==CQ_NATIVE_REGS && cq_native_old_matches(ids,CQ_NATIVE_REGS,2028*365));
  }

  /* A previous edition's companion and records provide no draw for the new year. */
  int before=strength_reads;
  uint32_t departed=field[26];
  field[26]=(150u<<14)|26;
  year=2028; day=1; snapshot=0;
  reload_journal();
  assert(cq_recover_draw(EDITION+365,&snapshot)==0);
  assert(cq_commit_new_draw(field,EDITION+365,&snapshot) && strength_reads==before+27);
  assert(cq_edition_draw(snapshot,EDITION+365,1,&plan) && plan.seeded);
  assert(cq_has(plan.round_one,22,field[26]) && !cq_has(plan.round_one,22,departed));
  assert(!cq_edition_draw(snapshot,EDITION,1,&plan));

  /* An existing untagged snapshot is legacy before and after registration. */
  new_journal();
  state_rec_t legacy={.user=user,.gdate=EDITION,.reg=CQ_SNAPSHOT,.n=CQ_PLACES};
  memcpy(legacy.club,field,sizeof field); legacy.check=state_check(&legacy);
  state_rec_t older=legacy, damaged=legacy;
  older.club[5]=legacy.club[6]; older.club[6]=legacy.club[5]; older.check=state_check(&older);
  damaged.check^=1;
  const state_rec_t legacy_rows[]={older,damaged,legacy};
  replace_journal(legacy_rows,3);
  snapshot=final_of(CQ_SNAPSHOT);
  assert(snapshot && cq_edition_draw(snapshot,EDITION,1,&plan) && !plan.seeded);
  register_round_one(0);
  reload_journal(); day=40;
  cq_tick(0,"day hook");
  assert(ko_calls==1 && incoming[0]==master[1] && incoming[1]==field[0]);
  assert(cq_recover_draw(EDITION,&snapshot)==-1);
  puts("Champions Cup journal: durable retry, corruption, identity, legacy, both routes and annual rollover passed");
}
#endif

int main(int argc, char** argv)
{
#ifdef FL26_CQ_JOURNAL_TEST
  assert(argc==2);
  journal_dir=argv[1];
#else
  (void)argc; (void)argv;
#endif
  g_base=(uintptr_t)VirtualAlloc(0,START_RVA+0x1000,MEM_COMMIT|MEM_RESERVE,PAGE_EXECUTE_READWRITE);
  assert(g_base);
  memcpy((void*)(g_base+MATCH_BASE_SITE),"\x48\x8d\x88\0\0\0\0",7);
  memcpy((void*)(g_base+MATCH_CAP_SITE),"\x81\xff\x33\0\0\0",6);
  *(void**)(owner+0x48)=fixtures;
  install_mock(OWNER_RVA,(uintptr_t)mock_owner);
  install_mock(GETREC_RVA,(uintptr_t)mock_rec);
  install_mock(TEAMGET_RVA,(uintptr_t)mock_team);
  install_mock(PLAYERGET_RVA,(uintptr_t)mock_player);
  install_mock(FREETAB_RVA,(uintptr_t)mock_free);
  install_mock(START_RVA,(uintptr_t)mock_start);
  install_mock(REGALL_RVA,(uintptr_t)mock_register);
  install_mock(WINNER_RVA,(uintptr_t)mock_winner);
  install_mock(FIXFIND_RVA,(uintptr_t)mock_round);
  install_mock(MATCH_RVA,(uintptr_t)mock_match);
  g_tramp_setcl=(unsigned char*)(uintptr_t)mock_setcl;
  g_cq_enabled=1; g_cq.ko=KO; g_cq.pre=PRE; g_cq.fill=CQ_JANUARY_FILL;
  g_cq.days[0]=33; g_cq.days[1]=40;
  g_nlpre=1; g_lpre[0].reg=PRE; g_lpre[0].ko=KO; g_lpre[0].ties=11;
  g_nccup=1; g_ccup[0].ko=KO; g_ccup[0].nd=7;
  memcpy(g_ccup[0].days,cup_days,sizeof cup_days);
  *(uint16_t*)pre_rec=PRE; *(uint16_t*)ko_rec=KO;
  for (int j=0;j<11;j++) *(uint16_t*)replicas[j]=tie_id_at(j);
  g_state_test_creation=0x01010000u|2027;
  for (int i=0;i<CQ_PLACES;i++) field[i]=(127u-i)<<14 | i;
  day=1;
  final_t* snapshot=final_new(CQ_SNAPSHOT);
  snapshot->reg=CQ_SNAPSHOT; snapshot->day=abs_day(); snapshot->n=CQ_PLACES;
  memcpy(snapshot->club,field,sizeof field);

  squad[0x426]=11;
  memset(players,0x55,sizeof players);
  players[0][7]=0; players[1][7]=0x10;
  *(uint32_t*)(players[0]+0x30)=0; *(uint32_t*)(players[1]+0x30)=1;
  for (int i=1;i<11;i++) *(uint64_t*)(squad+0x14c+8*i)=UINT64_C(1)<<32;
#ifdef FL26_CQ_JOURNAL_TEST
  exercise_journal();
#else
  cq_draw_plan unreadable;
  missing_squad=1;
  assert(cq_prepare_new_draw(field,EDITION,game_date(),0,0,&unreadable) && !unreadable.seeded);
  missing_squad=0; strength_reads=0;
  assert(!cq_prepare_new_draw(field,EDITION,game_date(),22,0,&committed));
  assert(strength_reads==0);
  assert(cq_prepare_new_draw(field,EDITION,game_date(),0,0,&committed) && committed.seeded);
  assert(strength_reads==27 && memcmp(committed.round_one,field+5,sizeof master));
  strength_reads=0;

  draw_state=CQ_DRAW_UNAVAILABLE;
  memset(fixtures,0xff,sizeof fixtures);
  cq_tick(0,"day hook");
  assert(pre_calls==0);
  draw_state=CQ_DRAW_COMMITTED;
  uint32_t saved=committed.round_one[0];
  committed.round_one[0]=committed.round_one[1];
  cq_tick(0,"day hook");
  assert(pre_calls==0);
  committed.round_one[0]=field[0];
  cq_tick(0,"day hook");
  assert(pre_calls==0);
  committed.round_one[0]=saved;
  register_round_one(0);
  assert(!memcmp(master,committed.round_one,sizeof master));
  uint32_t master_route[22];
  memcpy(master_route,master,sizeof master_route);
  register_round_one(1);
  assert(!memcmp(master,master_route,sizeof master));

  day=40;
  draw_state=CQ_DRAW_UNAVAILABLE;
  cq_tick(0,"day hook");
  assert(ko_calls==0 && strength_reads==0);
  draw_state=CQ_DRAW_COMMITTED;
  *(uint32_t*)(replicas[0]+0x308)=1u<<16;
  cq_tick(0,"day hook");
  assert(ko_calls==0);
  *(uint32_t*)(replicas[0]+0x308)=2u<<16;
  rec_clubs(replicas[0])[1]=master[2];
  cq_tick(0,"day hook");
  assert(ko_calls==0);
  rec_clubs(replicas[0])[1]=master[1];
  *(uint16_t*)(fixtures[0]+4)=tie_id_at(1);
  cq_tick(0,"day hook");
  assert(ko_calls==0);
  *(uint16_t*)(fixtures[0]+4)=tie_id_at(0);
  *(uint16_t*)fixtures[1]=0xffff;
  cq_tick(0,"day hook");
  assert(ko_calls==0);
  *(uint16_t*)fixtures[1]=1;
  fixtures[1][11]=fixtures[0][11]; /* Duplicate first-leg date. */
  cq_tick(0,"day hook");
  assert(ko_calls==0);
  fixtures[1][11]=10;
  *(uint32_t*)(fixtures[1]+0x14)=master[2];
  cq_tick(0,"day hook");
  assert(ko_calls==0);
  *(uint32_t*)(fixtures[1]+0x14)=master[1];
  cq_tick(0,"day hook");
  const uint32_t* d=committed.direct;
  const uint32_t expected[]={master[1],d[0], master[2],d[1], master[5],master[6],
                            master[9],d[2], master[10],d[3], master[13],master[14],
                            master[17],master[18], master[21],d[4]};
  assert(ko_calls==1 && !memcmp(incoming,expected,sizeof expected));
  complete_knockout();
  assert(cq_completed_native(game_date(),EDITION,snapshot));
  cq_keep_champion();
  assert(cupwin_of(KO) && cupwin_of(KO)->club==incoming[0]);
  day=183;
  uint32_t visible[27];
  assert(cq_view_field(visible) && !memcmp(visible,field,sizeof field));
  draw_state=CQ_DRAW_LEGACY;
  assert(!cq_completed_native(game_date(),EDITION,snapshot) && !cq_view_field(visible));
  draw_state=CQ_DRAW_COMMITTED;
  uint16_t ids[CQ_NATIVE_REGS];
  assert(cq_native_regs(ids)==CQ_NATIVE_REGS);
  assert(cq_native_old_matches(ids,CQ_NATIVE_REGS,2028*365));
  assert(!cq_native_old_matches(ids,CQ_NATIVE_REGS,2027*365+145));

  draw_state=CQ_DRAW_LEGACY;
  register_round_one(0);
  assert(!memcmp(master,field+5,sizeof master));
  day=40;
  cq_tick(0,"day hook");
  assert(ko_calls==1 && incoming[0]==master[1] && incoming[1]==field[0]);
  complete_knockout();
  assert(cq_completed_native(game_date(),EDITION,snapshot) && strength_reads==0);
  puts("Champions Cup adapter: durable-plan gate, master and fallback pairs, official handover, completion, retention and legacy passed");
#endif
}
