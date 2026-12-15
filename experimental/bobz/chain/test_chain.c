#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <assert.h>
#define MAX_CLUBS 48
#define logf(...) ((void)0)
typedef struct { uint16_t up, ko; } poff_t;
typedef struct { struct {uint16_t regular,mid;} cfg; int seen; uint64_t flag_mid; } chain_t;
static int g_nchain=1, g_stat[3];
static chain_t g_chain[] = {{{501,502},1,7}};
static struct {int seen; uint64_t flag;} g_gl[]={{1,9}};
static uint32_t total[3]={91,92,93};
static int gl_find(uint16_t rid){return rid==502?0:-1;}
static int reg_list(uint16_t rid,uint32_t *out){
  assert(rid==502); memcpy(out,total,sizeof total); return 3;
}
static void write_list(uint16_t rid,uint32_t *in,int n,uint64_t flag){
  assert(rid==502 && n==3 && flag==9); memcpy(total,in,sizeof total);
}
#include "test_rules.h"
int main(void){
  uint32_t old[16],up[16],low[16];
  int wrong[2],missing[2];
  for(int i=0;i<16;i++){old[i]=(91000u+i)<<14; up[i]=(92000u+i)<<14; low[i]=old[i];}
  for(int i=0;i<2;i++){uint32_t x=up[i]; up[i]=low[i]; low[i]=x;}
  low[15]=93000u<<14;
  for(int i=1;i<=7;i++){
    int n=ch_chain_swaps(old,16,up,16,low,16,old[i]|7u,wrong,missing);
    assert(n==(i==1?0:1));
    if(n)assert(wrong[0]==1 && missing[0]==i);
  }
  assert(ch_chain_swaps(old,16,up,16,low,16,old[8],wrong,missing)==-1);
  assert(ch_chain_swaps(old,16,up,16,low,16,old[0],wrong,missing)==-1);
  up[2]=low[2];
  assert(ch_chain_swaps(old,16,up,16,low,16,old[2],wrong,missing)==-1);
  poff_t playoff={501,503};
  poff_total(&playoff,94,92);
  assert(total[1]==94 && g_stat[1]==1);
  poff_total(&playoff,94,92);
  poff_total(&playoff,95,99);
  assert(total[0]==91 && total[1]==94 && total[2]==93 && g_stat[1]==1);
  puts("Seven playoff places, invalid fields and split total replay passed.");
}
