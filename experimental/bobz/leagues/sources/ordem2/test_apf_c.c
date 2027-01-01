#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static unsigned char* reg_test(uint16_t);
static unsigned char* round_test(uint16_t,uint32_t);
static unsigned char* match_test(uint16_t);
static unsigned char* matches_test(uint32_t*);
static int schedule_test(uint16_t,uint8_t,uint32_t*,unsigned,int,int);
static int year_test=2026,day_test;
static unsigned char* block_test;
static unsigned qtd,dates[132];
#include "fl26swiss.c"

static unsigned char rec[0x314],partidas[132][MATCH_STRIDE];
static unsigned num(void){unsigned n;assert(scanf("%u",&n)==1);return n;}
static unsigned char* reg_test(uint16_t r){return r==APF_C_REG?rec:NULL;}
static unsigned char* round_test(uint16_t r,uint32_t k){(void)r;(void)k;return NULL;}
static unsigned char* match_test(uint16_t id){return id<qtd?partidas[id]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=qtd;return partidas[0];}
static int schedule_test(uint16_t r,uint8_t k,uint32_t* c,unsigned n,int a,int b){
  (void)r;(void)k;(void)c;(void)n;(void)a;(void)b;abort();
}

int main(void){
  *(uint32_t*)(rec+0x80)=831;
  for(unsigned edition=0;edition<2;edition++){
    unsigned n=num();assert(n==12-edition);
    *(uint32_t*)(rec+0x308)=n<<16;
    for(unsigned i=0;i<n;i++)rec_clubs(rec)[n-1-i]=num()<<14;
    qtd=n*(n-1);
    for(unsigned i=0;i<qtd;i++){
      unsigned char* p=partidas[i];
      *(uint16_t*)p=i+1;*(uint16_t*)(p+4)=APF_C_REG;p[7]=0x40;*(uint16_t*)(p+8)=2026;
      *(uint32_t*)(p+0x14)=num()<<14;*(uint32_t*)(p+0x18)=num()<<14;p[0x1c]=num();p[0x1f]=num();
    }
    uint32_t esperado[]={num(),num()}, ids[2]={100,200};
    partidas[qtd-1][7]=0;
    assert(!fl26_swiss_apf_c_acessos(2026,ids,2) && ids[0]==100 && ids[1]==200);
    partidas[qtd-1][7]=0x40;
    assert(fl26_swiss_apf_c_acessos(2026,ids,2)==2);
    assert(ids[0]==esperado[0] && ids[1]==esperado[1]);
    assert(!fl26_swiss_apf_c_acessos(2027,ids,2));
    for(unsigned i=0;i<qtd;i++)partidas[i][0x1c]=partidas[i][0x1f]=0;
    assert(!fl26_swiss_apf_c_acessos(2026,ids,2));
    printf("Primera C %u clubes: %u jogos e dois acessos lidos.\n",n,qtd);
  }
}
