#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

static unsigned char* reg_test(uint16_t);
static unsigned char* matches_test(uint32_t*);
static unsigned char* block_test;
static unsigned dates[76];
static const int year_test=2027,day_test=0;
static unsigned char* round_test(uint16_t r,uint32_t k){(void)r;(void)k;abort();}
static unsigned char* match_test(uint16_t id){(void)id;abort();}
static int schedule_test(uint16_t r,uint8_t k,uint32_t* f,unsigned n,int a,int b)
{(void)r;(void)k;(void)f;(void)n;(void)a;(void)b;abort();}
#include "fl26swiss.c"

static unsigned count;
static _Alignas(8) unsigned char record[0x314], games[241][MATCH_STRIDE];
static unsigned char* reg_test(uint16_t r){return r==325?record:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=count;return games[0];}
static uint32_t ler(void){unsigned v;assert(scanf("%u",&v)==1);return v;}
int main(void)
{
  unsigned n=ler();
  assert(n>=14 && n<=16);
  uint32_t ids[16];
  for(unsigned i=0;i<n;i++) ids[i]=ler();
  unsigned nd=ler();
  uint32_t cfg[60];
  assert(nd==60);
  for(unsigned i=0;i<nd;i++) cfg[i]=ler();
  assert(fl26_swiss_br_dates(cfg,nd)==2);
  unsigned dates=n==14?26:30;
  unsigned pos=n==14?2:30;
  date_t found[30];
  for(unsigned i=0;i<dates;i++) found[i]=(date_t){0,dates-i-1,FL26_DATE_KIND_LEAGUE};
  assert(br_league_dates(325,found,dates));
  for(unsigned i=0;i<dates;i++) assert(found[i].day==cfg[pos+dates-1-i]);
  assert(!br_league_dates(325,found,28));

  *(uint32_t*)(record+0x308)=n<<16;
  for(unsigned i=0;i<n;i++) {
    rec_clubs(record)[i]=ids[i]<<14;
    for(unsigned j=0;j<n;j++) if(i!=j){
      unsigned char* m=games[count++];
      *(uint16_t*)m=count;*(uint16_t*)(m+4)=325;*(uint16_t*)(m+8)=2027;
      *(uint32_t*)(m+0x14)=ids[i]<<14;*(uint32_t*)(m+0x18)=ids[j]<<14;
      m[7]=0x40;m[0x1c]=i>j;m[0x1f]=i<j;
    }
  }
  ch_row rows[16];
  count--;assert(!anfa_a_tabela(2027,rows));count++;
  assert(anfa_a_tabela(2027,rows)==n);
  for(unsigned i=0;i<n;i++) assert(rows[i].club==ids[n-1-i]);
  printf("Swiss: A %u, %u datas, %u partidas e classificacao completa.\n", n,dates,count);
}

