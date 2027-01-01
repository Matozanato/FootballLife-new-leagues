#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

#define FL26_STATE_TEST 1
static unsigned char* reg_test(uint16_t);
static unsigned char* round_test(uint16_t,uint32_t);
static unsigned char* match_test(uint16_t);
static unsigned char* matches_test(uint32_t*);
static int schedule_test(uint16_t,uint8_t,uint32_t*,unsigned,int,int);
static int schedule_final(uint16_t,uint8_t,uint32_t*,unsigned,int,int,int,int,int,const uint16_t[][2]);
static int year_test=2026,day_test,dates[76];
static unsigned char* block_test;
#include "fl26swiss.c"

static unsigned char regbuf[2][0x314], rd[5][0x210], pool[12][MATCH_STRIDE];
static unsigned qtd, scheduled;
static const char* state_file;
static uint32_t winner_expected;

int state_test_date(void) {return 365*year_test+day_test;}
uint32_t state_test_user(void) {return 73605;}
const char* state_test_path(void) {return state_file;}

static unsigned char* reg_test(uint16_t rid)
{
  return rid==VEN_SUPER?regbuf[0]:rid==VEN_ABSOLUTA?regbuf[1]:NULL;
}

static unsigned char* round_test(uint16_t rid,uint32_t kind)
{
  if (kind!=(rid==VEN_CUP?53:54)) return NULL;
  switch (rid) {
    case 3300: return rd[0];
    case 4324: return rd[1];
    case VEN_ABSOLUTA: return rd[2];
    case VEN_CUP: return rd[3];
    case VEN_SUPER: return rd[4];
    default: return NULL;
  }
}

static unsigned char* match_test(uint16_t id) {return id && id<=qtd?pool[id]:NULL;}
static unsigned char* matches_test(uint32_t* n) {*n=qtd;return pool[1];}
static int schedule_test(uint16_t r,uint8_t k,uint32_t* t,unsigned n,int a,int b)
{
  (void)r;(void)k;(void)t;(void)n;(void)a;(void)b;abort();
}

static unsigned char* match(uint16_t rid,uint32_t home,uint32_t away,unsigned gf,unsigned ga)
{
  assert(++qtd<12);
  unsigned char* m=pool[qtd];
  *(uint32_t*)m=qtd;*(uint16_t*)(m+4)=rid;m[6]=rid==VEN_CUP?53:54;m[7]=0x40;
  *(uint16_t*)(m+8)=year_test;
  *(uint32_t*)(m+0x14)=home;*(uint32_t*)(m+0x18)=away;
  m[0x1c]=gf;m[0x1f]=ga;dates[qtd]=day_test;
  return m;
}

static unsigned char* final(uint16_t rid,uint32_t home,uint32_t away,int legs,unsigned gf,unsigned ga)
{
  unsigned char* round=round_test(rid,rid==VEN_CUP?53:54);assert(round);
  *(uint16_t*)round=rid;round[0x204]=1;
  uint32_t* slot=ko_slot(round,0);
  slot[0]=home;slot[1]=away;slot[3]=0;
  uint16_t* games=(uint16_t*)(slot+2);
  unsigned char* first=match(rid,home,away,gf,ga);
  games[0]=(uint16_t)qtd;
  if (legs) {match(rid,away,home,0,0);games[1]=(uint16_t)qtd;} else games[1]=0xffff;
  return first;
}

static int schedule_final(uint16_t r,uint8_t k,uint32_t* t,unsigned n,int ano,int hoje,
                         int primeiro,int volta,int limite,const uint16_t d[][2])
{
  assert(r==VEN_SUPER && k==54 && n==1 && ano==year_test && hoje==78);
  assert(primeiro==78 && !volta && limite==82 && d[0][0]==78 && !d[0][1]);
  assert(t[0]>>14==73604 && t[1]>>14==71675);
  final(r,t[0],t[1],0,1,1)[7]=0;
  scheduled++;
  return 1;
}

static void date(int year,int day)
{
  year_test=year;day_test=day;
  *(uint16_t*)(block_test+TODAY_OFF+8)=year;
}

static void reload(void)
{
  g_nfinal=0;g_ncupwin=0;
  g_st_off=g_st_day=-0x7fffffff;g_st_user=0;
  state_sync();
}

static void reset_results(void)
{
  qtd=0;
  memset(rd,0,sizeof rd);
  memset(pool,0,sizeof pool);
}

static void previous(int double_winner)
{
  const uint32_t carabobo=73604u<<14,tachira=71675u<<14,ucv=73613u<<14;
  final(3300,carabobo,ucv,0,2,0);
  final(4324,tachira,ucv,0,2,0);
  final(VEN_ABSOLUTA,carabobo,tachira,1,2,0);
  unsigned char* cup=final(VEN_CUP,tachira,carabobo,0,1,!double_winner?0:2);
  cup[7]=0;
}

int main(void)
{
  block_test=calloc(1,0x02000000);assert(block_test);g_base=1;
  *(uint32_t*)(regbuf[0]+0x80)=892;
  *(uint32_t*)(regbuf[1]+0x80)=236;
  assert(ven_super_ativa() && br_cp_reg(BR_LOCAL_CP+35)==VEN_SUPER);
  brreg_count=1;
  brreg[0]=(brreg_t){.league=VEN_GROUP,.cup=VEN_CUP,.year=2026,.first_year=2026,.nphases=4};
  brreg[0].phases[3]=(brreg_phase_t){.count=1};
  for (unsigned scenario=0;scenario<2;scenario++) {
    state_file=scenario?"dobradinha.bin":"dois-campeoes.bin";reload();reset_results();
    date(2026,78);ven_super_tick(2026,day_test);
    assert(ven_super_campeao(2026)>>14==73613 && scheduled==scenario);
    date(2026,353);previous(scenario);
    ven_super_tick(2026,day_test);
    uint32_t origin[3];assert(!fl26_swiss_kept_table(VEN_SUPER_ORIGEM,365,origin,3));
    match_test(5)[7]=0x40;
    ven_super_tick(2026,day_test);
    assert(fl26_swiss_kept_table(VEN_SUPER_ORIGEM,365,origin,3)==3 && origin[0]==2026);
    winner_expected=scenario?73604:71675;
    assert(origin[1]==73604 && origin[2]==winner_expected);
    reset_results();date(2027,78);reload();
    ven_super_tick(2027,day_test);ven_super_tick(2027,day_test);
    assert(scheduled==1);
    if (!scenario) {
      const uint16_t rid=VEN_SUPER;uint16_t page;uint8_t kind,round;
      assert(br_cp_entries(BR_LOCAL_CP+35,&page,&kind,&round,1)==1 && page==rid && kind==54 && round==0);
      assert(!ven_super_campeao(2027));
      match_test(1)[7]=0x40;
      assert(!ven_super_campeao(2027));
      match_test(1)[0x1e]=5;match_test(1)[0x21]=4;
      assert(ven_super_campeao(2027)>>14==73604);
      match_test(1)[0x1e]=4;match_test(1)[0x21]=5;
    }
    ven_super_tick(2027,day_test);
    assert(ven_super_campeao(2027)>>14==winner_expected && fl26_swiss_cup_winner(VEN_SUPER)>>14==winner_expected);
    reset_results();date(2027,79);reload();
    assert(ven_super_campeao(2027)>>14==winner_expected && fl26_swiss_cup_winner(VEN_SUPER)>>14==winner_expected);
  }
  state_file="dois-campeoes.bin";date(2027,79);reload();
  assert(ven_super_campeao(2027)>>14==71675);
  date(2027,77);reload();assert(!ven_super_campeao(2027));
  puts("Supercopa FUTVE: dois títulos de origem, resultado incompleto, sorteio, pênaltis, dobradinha e recarga de dois arquivos.");
  free(block_test);
}
