#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
static unsigned char* reg_test(uint16_t);
static unsigned char* round_test(uint16_t,uint32_t);
static unsigned char* match_test(uint16_t);
static unsigned char* matches_test(uint32_t*);
static int schedule_test(uint16_t,uint8_t,uint32_t*,unsigned,int,int);
static int year_test=2026,day_test,dates[211];
static unsigned char* block_test;
#include "fl26swiss.c"
#include "primera_bc_join.h"

static unsigned char games[510][MATCH_STRIDE], regs[8][0x314], rounds[3][0x210];
static unsigned n, alongamento, semis[4][4];
static unsigned ler(void){unsigned v;assert(scanf("%u",&v)==1);return v;}
static unsigned char* reg_test(uint16_t r)
{
  int pool=pe2_pool(r);
  return pool?regs[pool]:r==PE2_LIGA?regs[0]:r==PE2_CHAVE?regs[6]:r==226?regs[7]:NULL;
}
static unsigned char* round_test(uint16_t r,uint32_t k){return r==PE2_CHAVE && k>=51 && k<=53?rounds[k-51]:NULL;}
static unsigned char* match_test(uint16_t id){return id<n?games[id]:NULL;}
static unsigned char* matches_test(uint32_t* count){*count=n;return games[0];}

static uint16_t jogo(uint16_t rid,uint8_t kind,int dia,uint32_t a,uint32_t b,unsigned x,unsigned y)
{
  unsigned id=n++;
  assert(n<=510);
  unsigned char* m=games[id];memset(m,0,MATCH_STRIDE);
  *(uint16_t*)m=id;*(uint16_t*)(m+4)=rid;*(uint16_t*)(m+8)=year_test;
  m[6]=kind;m[7]=0x40;
  *(uint32_t*)(m+0x14)=a;*(uint32_t*)(m+0x18)=b;m[0x1c]=x;m[0x1f]=y;
  if (id<211) dates[id]=dia;
  return id;
}

static uint16_t leg(uint8_t kind,int date,uint32_t a,uint32_t b,unsigned volta)
{
  if (kind==51) {
    for (unsigned i=0;i<4;i++) if (semis[i][0]==a>>14 && semis[i][1]==b>>14)
      return jogo(PE2_CHAVE,kind,date,a,b,semis[i][2],semis[i][3]);
    assert(0);
  }
  if (kind==52 && !volta) assert((a>>14==73561 && b>>14==73571) || (a>>14==73572 && b>>14==73569));
  if (kind==53) assert(a>>14==(alongamento?73561:73571) && b>>14==(alongamento?73569:73572));
  uint16_t id=jogo(PE2_CHAVE,kind,date,a,b,0,0);
  if (kind==53 || volta) {
    games[id][0x1e]=alongamento?5:4;
    games[id][0x21]=alongamento?4:5;
  }
  return id;
}

static int schedule_test(uint16_t rid,uint8_t kind,uint32_t* field,unsigned ties,int first,int second)
{
  unsigned char* rd=round_test(rid,kind);
  assert(rd && !ko_slots(rd) && ties==(kind==53?1:2));
  rd[0x204]=ties;
  for (unsigned i=0;i<ties;i++) {
    uint32_t* slot=ko_slot(rd,i),a=field[2*i],b=field[2*i+1];
    slot[0]=a;slot[1]=b;slot[2]=UINT32_MAX;slot[3]=i<<22;
    uint16_t* legs=(uint16_t*)(slot+2);
    legs[0]=leg(kind,first,a,b,0);
    if (second) legs[1]=leg(kind,second,b,a,1);
  }
  return 1;
}

int main(void)
{
  uint32_t v[500];
  unsigned nv=ler();assert(nv<500);
  for (unsigned i=0;i<nv;i++)v[i]=ler();
  assert(fl26_swiss_brgrid(v,nv)==144);
  nv=ler();assert(nv<500);
  for (unsigned i=0;i<nv;i++)v[i]=ler();
  assert(fl26_swiss_brregional(v,nv)==3);
  for (unsigned g=0;g<6;g++) {
    unsigned clubes=g==0?18:g>=4?3:4;
    *(uint32_t*)(regs[g]+0x308)=clubes<<16;
    for (unsigned i=0;i<clubes;i++) rec_clubs(regs[g])[clubes-1-i]=ler()<<14;
  }
  *(uint32_t*)(regs[7]+0x308)=18u<<16;
  rec_clubs(regs[7])[0]=73550u<<14;
  for (unsigned i=0;i<192;i++) {
    unsigned reg=ler(),a=ler(),b=ler(),x=ler(),y=ler();
    jogo(reg,0,0,a<<14,b<<14,x,y);
  }
  for (unsigned i=0;i<4;i++) for (unsigned j=0;j<4;j++)semis[i][j]=ler();
  block_test=calloc((size_t)TODAY_OFF+32,1);assert(block_test);
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;g_base=1;g_tramp_setcl=(unsigned char*)1;
  br_row_t g[BRREG_GROUPS][BRREG_GROUP_SIZE], o[BRREG_GROUP_SIZE];
  assert(brreg_tables(brreg,2026,g,o)==18);
  const unsigned seeds[5][4]={{1,259,4,262},{257,3,260,6},{2,258,5,261},{7,264,9},{263,8,265}};
  for (unsigned i=0;i<5;i++) for (int j=0;j<(i>=3?3:4);j++) {
    uint32_t t=g[seeds[i][j]>>8][(seeds[i][j]&255)-1].club;
    int encontrado=0;
    for (int k=0;k<(i>=3?3:4);k++) encontrado|=same_club(t,rec_clubs(regs[i+1])[k]);
    assert(encontrado);
  }
  for (alongamento=0;alongamento<2;alongamento++) {
    n=192;memset(rounds,0,sizeof rounds);brreg[0].done=0;
    uint32_t resultado[4];
    for (unsigned i=0;i<3;i++) {
      day_test=brreg[0].phases[i].first;
      assert(!fl26_swiss_pe2_fechamento(2026,resultado,4));
      brreg_tick();
      assert(n==(i==0?196:i==1?200:201));
    }
    assert(fl26_swiss_pe2_fechamento(2026,resultado,4)==4);
    assert(resultado[0]==(alongamento?73571:73561));
    assert(resultado[1]==(alongamento?73561:73572));
    assert(resultado[2]==78700 && resultado[3]==78701);
  }
  uint32_t a[18],b[18],caem[2],sobe[4],down[2],up[2];
  assert(!fl26_swiss_pe1_descensos(2026,caem,2));
  for (unsigned i=0;i<18;i++) {
    a[i]=rec_clubs(regs[7])[i]=(i?73600+i:73550u)<<14;
    b[i]=rec_clubs(regs[0])[i];
  }
  for (unsigned i=0;i<18;i++) for (unsigned j=0;j<18;j++) if (i!=j) jogo(226,0,0,a[i],a[j],i<j,j<i);
  assert(!fl26_swiss_pe1_descensos(2027,caem,2));
  assert(fl26_swiss_pe1_descensos(2026,caem,2)==2 && caem[0]==73616 && caem[1]==73617);
  assert(fl26_swiss_pe2_fechamento(2026,sobe,4)==4);
  assert(cal_swap_ids(a,18,b,18,caem,sobe,down,up)==2 && a[16]>>14==sobe[0] && a[17]>>14==sobe[1]);
  assert(!cal_swap_ids(a,18,b,18,caem,sobe,down,up));
  uint32_t* final=ko_slot(rounds[1],0);
  uint16_t* legs=(uint16_t*)(final+2);
  assert(final[1]>>14==73571);
  final[1]=78702u<<14;
  *(uint32_t*)(games[legs[0]]+0x18)=final[1];
  *(uint32_t*)(games[legs[1]]+0x14)=final[1];
  assert(fl26_swiss_pe2_fechamento(2026,sobe,4)==4 && sobe[0]==73568 && sobe[1]==73561);
  free(block_test);
  puts("Liga2: 192 resultados publicados, cinco grupos finais, semifinal e acessos em dois desfechos, dois descensos.");
  puts("Liga1/Liga2: duas trocas, campo fechado de 18 clubes por liga e proteção contra reaplicação.");
  return 0;
}
