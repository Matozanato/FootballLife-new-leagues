#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
static unsigned char* reg_test(uint16_t);
static unsigned char* round_test(uint16_t,uint32_t);
static unsigned char* match_test(uint16_t);
static unsigned char* matches_test(uint32_t*);
static int schedule_test(uint16_t,uint8_t,uint32_t*,unsigned,int,int);
static int year_test=2026,day_test,dates[660];
static unsigned char* block_test;
#include "fl26swiss.c"
#define CAL_MAXCLUBS 48
#define FL26_JOIN_TEST
#include "simon_movimentos.h"

static unsigned char games[660][MATCH_STRIDE],regs[14][0x314],rounds[4][0x210];
static unsigned char elite[0x314],indireto[0x314],round_indireto[0x210];
static unsigned n,variante,resultados[14][8];
static unsigned ler(void){unsigned v;assert(scanf("%u",&v)==1);return v;}
static unsigned char* reg_test(uint16_t r){return r%1024==429 && r/1024<14?regs[r/1024]:r==223?elite:r==733?indireto:NULL;}
static unsigned char* round_test(uint16_t r,uint32_t k){return r==SIMON_CHAVE && k>=50 && k<=53?rounds[k-50]:r==733 && k==53?round_indireto:NULL;}
static unsigned char* match_test(uint16_t id){return id<n?games[id]:NULL;}
static unsigned char* matches_test(uint32_t* count){*count=n;return games[0];}

static unsigned jogo(uint16_t rid,uint8_t kind,int dia,uint32_t a,uint32_t b,unsigned x,unsigned y)
{
  unsigned id=n++;
  assert(n<=660);
  unsigned char* m=games[id];memset(m,0,MATCH_STRIDE);
  *(uint16_t*)m=id;*(uint16_t*)(m+4)=rid;*(uint16_t*)(m+8)=year_test;
  m[6]=kind;m[7]=0x40;
  *(uint32_t*)(m+0x14)=a;*(uint32_t*)(m+0x18)=b;m[0x1c]=x;m[0x1f]=y;
  dates[id]=dia;
  return id;
}

static int schedule_test(uint16_t rid,uint8_t kind,uint32_t* field,unsigned ties,int first,int second)
{
  unsigned char* rd=round_test(rid,kind);
  if (rid==733) {
    assert(rd && !ko_slots(rd) && ties==1 && field[0]>>14==(variante?75088:75092) && field[1]>>14==74014);
    rd[0x204]=1;
    uint32_t* slot=ko_slot(rd,0);
    slot[0]=field[0];slot[1]=field[1];slot[2]=UINT32_MAX;slot[3]=0;
    uint16_t* legs=(uint16_t*)(slot+2);
    legs[0]=jogo(rid,kind,first,field[0],field[1],2*variante,2*!variante);
    legs[1]=jogo(rid,kind,second,field[1],field[0],0,0);
    return 1;
  }
  unsigned fase=kind-50,base=fase==0?0:fase==1?8:12;
  assert(rd && !ko_slots(rd) && ties==(8u>>fase) && second>first);
  rd[0x204]=ties;
  for (unsigned i=0;i<ties;i++) {
    uint32_t a=field[2*i],b=field[2*i+1],*slot=ko_slot(rd,i);
    slot[0]=a;slot[1]=b;slot[2]=UINT32_MAX;slot[3]=i<<22;
    uint16_t* legs=(uint16_t*)(slot+2);
    unsigned dados_final[8]={75088,75092,2*(!variante),2*variante,0,0,0,0};
    unsigned* r=fase==3?dados_final:resultados[base+i];
    if ((a>>14)!=r[0] || (b>>14)!=r[1]) fprintf(stderr,"fase %u: %u x %u, esperados %u x %u\n",fase,a>>14,b>>14,r[0],r[1]);
    assert((a>>14)==r[0] && (b>>14)==r[1]);
    legs[0]=jogo(rid,kind,first,a,b,r[2],r[3]);
    legs[1]=jogo(rid,kind,second,b,a,r[4],r[5]);
    games[legs[1]][0x1e]=r[6];games[legs[1]][0x21]=r[7];
  }
  return 1;
}

int main(void)
{
  uint32_t v[500];
  for (unsigned g=0;g<18;g++) {
    unsigned nv=ler();assert(nv<500);
    for (unsigned i=0;i<nv;i++)v[i]=ler();
    assert(g<13?fl26_swiss_brgrid(v,nv)==v[3]:fl26_swiss_brregional(v,nv)==(g==16?4:1));
  }
  for (unsigned g=0;g<13;g++) {
    unsigned clubes=ler();assert(clubes==(g<=2?23:g==12?24:4));
    *(uint32_t*)(regs[g]+0x308)=clubes<<16;
    *(uint32_t*)(regs[g]+0x80)=SIMON_CID;
    for (unsigned i=0;i<clubes;i++) rec_clubs(regs[g])[clubes-1-i]=ler()<<14;
  }
  for (unsigned i=0;i<378;i++) {
    unsigned reg=ler(),a=ler(),b=ler(),x=ler(),y=ler();
    jogo(reg,0,0,a<<14,b<<14,x,y);
  }
  for (unsigned i=0;i<14;i++) for (unsigned j=0;j<8;j++)resultados[i][j]=ler();
  block_test=calloc((size_t)TODAY_OFF+32,1);assert(block_test);
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;g_base=1;g_tramp_setcl=(unsigned char*)1;
  assert(simon_field(SIMON_CID,simon_zones,18) && simon_tables(simon_zones,18));
  for (unsigned g=0;g<18;g++) {
    const br_screen_row* r=(const br_screen_row*)br_group_view[g][0];
    assert(r && r->played==2*(simon_zones[g].count-1));
  }
  uint32_t classificados[24];
  assert(simon_quadrangulares(2026,classificados));
  for (unsigned i=0;i<24;i++) {
    unsigned j=0;while (j<24 && !same_club(rec_clubs(regs[12])[j],classificados[i])) j++;
    assert(j<24);
  }
  assert(br_comp_groups(SIMON_CID)==&simon_final_menu && br_make_group_view(&simon_final_menu));
  *(uint32_t*)(elite+0x308)=16u<<16;
  for (unsigned i=0;i<16;i++) rec_clubs(elite)[i]=(74000u+i)<<14;
  for (variante=0;variante<2;variante++) {
    n=378;memset(rounds,0,sizeof rounds);memset(round_indireto,0,sizeof round_indireto);brreg[3].done=brreg[4].done=0;
    uint32_t finais[2];
    for(unsigned i=0;i<4;i++) {
      day_test=brreg[3].phases[i].first;
      assert(!fl26_swiss_simon_finalistas(2026,finais,2));
      brreg_tick();
      assert(n==(i==0?394:i==1?402:i==2?406:408));
    }
    assert(fl26_swiss_simon_finalistas(2026,finais,2)==2 && finais[0]==(variante?75092:75088));
    assert(finais[1]==(variante?75088:75092));
    uint32_t mov[4];
    assert(!fl26_swiss_simon_virada(2026,mov,4));
    for (unsigned a=0;a<16;a++) for (unsigned b=0;b<16;b++) if (a!=b)
      jogo(223,0,0,rec_clubs(elite)[a],rec_clubs(elite)[b],a<b,b<a);
    day_test=brreg[4].phases[0].first;
    brreg_tick();
    assert(n==650 && fl26_swiss_simon_virada(2026,mov,4)==4);
    assert(mov[0]==finais[0] && mov[1]==74015 && mov[2]==(variante?finais[1]:0) && mov[3]==(variante?74014:0));
    uint32_t campos[4][CAL_MAXCLUBS],subiram[2],cairam[2];
    memcpy(campos[0],rec_clubs(elite),16*sizeof(uint32_t));
    for (unsigned i=0;i<3;i++) memcpy(campos[i+1],rec_clubs(regs[i]),23*sizeof(uint32_t));
    assert(simon_swap(campos,mov,subiram,cairam)==1+variante);
    assert(campos[0][15]>>14==finais[0]);
    assert(!simon_swap(campos,mov,subiram,cairam));
  }
  free(block_test);
  puts("Simón Bolívar: 69 inscritos, 18 grupos departamentais, 24 classificados, 378 resultados, acesso direto e indireto em dois desfechos.");
  return 0;
}
