#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
static unsigned char* reg_test(uint16_t);
static unsigned char* round_test(uint16_t,uint32_t);
static unsigned char* match_test(uint16_t);
static unsigned char* matches_test(uint32_t*);
static int schedule_test(uint16_t,uint8_t,uint32_t*,unsigned,int,int);
static int year_test=2026,day_test,dates[490];
static unsigned char* block_test;
#include "fl26swiss.c"
#include "primera_bc_join.h"

static unsigned char league[0x314],metro[0x314],cup[0x314],rows[4][0x210],games[960][MATCH_STRIDE];
static unsigned count,etapas,alternativa;
static unsigned input[24][6];
static unsigned ler(void){unsigned n;assert(scanf("%u",&n)==1);return n;}
static unsigned char* reg_test(uint16_t r){return r==PC_LIGA?league:r==PC_CHAVE?cup:r==METRO_LIGA?metro:NULL;}
static unsigned char* round_test(uint16_t r,uint32_t k){return r==PC_CHAVE && k>=50 && k<=53?rows[k-50]:NULL;}
static unsigned char* match_test(uint16_t id){return id<count?games[id]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=count;return games[0];}

static unsigned jogo(unsigned rid,unsigned kind,unsigned dia,uint32_t a,uint32_t b,unsigned x,unsigned y)
{
  unsigned i=count++;
  assert(i<960);
  unsigned char* m=games[i];
  memset(m,0,MATCH_STRIDE);
  *(uint16_t*)m=i;
  *(uint16_t*)(m+4)=rid;
  m[6]=(uint8_t)kind;
  *(uint16_t*)(m+8)=year_test;
  *(uint32_t*)(m+0x14)=a;
  *(uint32_t*)(m+0x18)=b;
  m[0x1c]=x;m[0x1f]=y;
  if (i<490) dates[i]=dia;
  return i;
}

static unsigned placar(unsigned kind,unsigned dia,uint32_t a,uint32_t b,int volta)
{
  if (kind==53)
    return jogo(PC_CHAVE,kind,dia,a,b,!volta&&!alternativa?2:0,!volta&&alternativa?2:0);
  for (unsigned i=0;i<24;i++) {
    unsigned* j=input[i];
    if (j[0]!=kind || j[1]!=a>>14 || j[2]!=b>>14) continue;
    unsigned id=jogo(PC_CHAVE,kind,dia,a,b,j[3],j[4]);
    if (volta && j[5]) {
      games[id][0x1e]=j[5]==a>>14?5:4;
      games[id][0x21]=j[5]==b>>14?5:4;
    }
    return id;
  }
  fprintf(stderr,"Chave %u: %u x %u\n",kind,a>>14,b>>14);
  assert(0);
  return 0;
}

static int schedule_test(uint16_t rid,uint8_t kind,uint32_t* field,unsigned n,int ida,int volta)
{
  assert(rid==PC_CHAVE && volta>ida);
  unsigned char* rd=round_test(rid,kind);
  assert(rd && !ko_slots(rd));
  rd[0x204]=(uint8_t)n;
  etapas++;
  for (unsigned i=0;i<n;i++) {
    uint32_t a=field[2*i],b=field[2*i+1],*slot=ko_slot(rd,i);
    slot[0]=a;slot[1]=b;slot[3]=i<<22;
    uint16_t* legs=(uint16_t*)(slot+2);
    legs[0]=(uint16_t)placar(kind,ida,a,b,0);
    legs[1]=(uint16_t)placar(kind,volta,b,a,1);
  }
  return 1;
}

int main(void)
{
  uint32_t grade[1400],chaves[220];
  unsigned n=ler();
  assert(n<1400);
  for (unsigned i=0;i<n;i++) grade[i]=ler();
  assert(fl26_swiss_brgrid(grade,n)==448);
  n=ler();
  assert(n<220);
  for (unsigned i=0;i<n;i++) chaves[i]=ler();
  assert(fl26_swiss_brregional(chaves,n)==4);
  *(uint32_t*)(league+0x308)=28u<<16;
  for (unsigned i=0;i<28;i++) rec_clubs(league)[27-i]=ler()<<14;
  for (unsigned i=0;i<448;i++) {
    unsigned d=ler(),a=ler(),b=ler(),x=ler(),y=ler();
    unsigned id=jogo(PC_LIGA,0,d,a<<14,b<<14,x,y);
    games[id][7]=0x40;
  }
  for (unsigned i=0;i<24;i++) for(unsigned j=0;j<6;j++) input[i][j]=ler();
  unsigned esperado=ler();
  block_test=calloc((size_t)TODAY_OFF+32,1);
  assert(block_test);
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  g_base=1;g_tramp_setcl=(unsigned char*)1;
  uint32_t primeiro_fim=0,promovidos[2];
  for (alternativa=0;alternativa<2;alternativa++) {
    memset(rows,0,sizeof rows);
    count=448;etapas=0;brreg[0].done=0;
    for (unsigned f=0;f<4;f++) {
      unsigned antes=count;
      day_test=brreg[0].phases[f].first;
      assert(!fl26_swiss_pc_promovidos(2026,promovidos,2));
      brreg_tick();
      assert(count==antes+2*brreg[0].phases[f].count && etapas==f+1);
      for (unsigned i=antes;i<count;i++) games[i][7]=0x40;
    }
    assert(fl26_swiss_pc_promovidos(2026,promovidos,2)==2 && promovidos[0]==esperado);
    if (!alternativa) primeiro_fim=promovidos[1];
    else assert(primeiro_fim!=promovidos[1]);
  }
  uint32_t caem[2],a[22],b[28],down[2],up[2];
  *(uint32_t*)(metro+0x308)=22u<<16;
  for (unsigned i=0;i<22;i++) a[i]=rec_clubs(metro)[i]=(73300u+i)<<14 | i;
  for (unsigned i=0;i<28;i++) b[i]=rec_clubs(league)[i] | i;
  assert(!fl26_swiss_pb_descensos(2026,caem,2));
  for (unsigned i=0;i<22;i++) for (unsigned j=0;j<22;j++) if (i!=j) {
    unsigned g=jogo(METRO_LIGA,0,0,a[i],a[j],i<j,j<i);
    games[g][7]=0x40;
  }
  assert(!fl26_swiss_pb_descensos(2027,caem,2));
  assert(fl26_swiss_pb_descensos(2026,caem,2)==2 && caem[0]==73320 && caem[1]==73321);
  uint32_t errado[2]={promovidos[0],caem[0]};
  assert(!cal_swap_ids(a,22,b,28,caem,errado,down,up));
  assert(a[20]>>14==caem[0] && a[21]>>14==caem[1]);
  assert(cal_swap_ids(a,22,b,28,caem,promovidos,down,up)==2);
  for (unsigned i=0;i<2;i++) {
    assert(down[i]>>14==caem[i] && up[i]>>14==promovidos[i]);
    assert(a[20+i]==up[i]);
  }
  assert(!cal_swap_ids(a,22,b,28,caem,promovidos,down,up));
  for (unsigned i=count-462;i<count;i++) {
    uint32_t h=*(uint32_t*)(games[i]+0x14)>>14,v=*(uint32_t*)(games[i]+0x18)>>14;
    if ((h==73319 && v==73320) || (h==73320 && v==73319)) games[i][0x1c]=games[i][0x1f]=0;
  }
  assert(!fl26_swiss_pb_descensos(2026,caem,2));
  free(block_test);
  puts("Primera C: 448 partidas, mandos do primeiro acesso e do Reducido, dois campeões alternativos no Reducido.");
  puts("Primera B/C: 462 partidas da B, dois acessos e dois descensos, inscrições trocadas uma vez e em seus lugares.");
  return 0;
}
