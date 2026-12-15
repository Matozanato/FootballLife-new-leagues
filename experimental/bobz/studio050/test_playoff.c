#include <stdint.h>
#include <assert.h>
#include <stdio.h>
#define logf(...) ((void)0)
typedef struct { struct { uint16_t mid, low; } cfg; int n_stand_low; uint32_t stand_low[8]; } chain_t;
static uint32_t winner;
static uint32_t lpoff_winner(uint16_t ko) { (void)ko; return winner; }
#include "playoff.h"

int main(void){
 g_lpoff[0]=(lpoff_t){500,501,502,2};g_nlpoff=1;
 chain_t ch={{501,502},4,{1<<14,2<<14,3<<14,4<<14}};
 uint32_t up[]={1<<14,2<<14};
 assert(lpoff_apply(&ch,up,2)==0);
 winner=8<<14; assert(lpoff_apply(&ch,up,2)==0);
 winner=1<<14; assert(lpoff_apply(&ch,up,2)==0);
 winner=(4<<14)+8; assert(lpoff_apply(&ch,up,2)==1);
 assert(up[0]==(1<<14) && up[1]==(4<<14));
 puts("Studio lpoff cases passed");
}
