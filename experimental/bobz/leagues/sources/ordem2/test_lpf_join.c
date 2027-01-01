#include <assert.h>
#include <stdint.h>
#include <string.h>

static int club_find(const uint32_t* times,int n,uint32_t h)
{
  for (int i=0;i<n;i++) if (times[i]>>14==h>>14) return i;
  return -1;
}
#define LPF_JOIN_TEST
#include "liga_profesional_join.h"

int main(void)
{
  const uint32_t cai[]={5659,2717},sobe[]={71967,73334};
  for (unsigned uniao=0;uniao<2;uniao++) {
    uint32_t a[30],b[2][18],antes[2][18],move[4];unsigned zona[2];
    for (unsigned i=0;i<30;i++) a[i]=((i+50)<<14)|(i+1);
    for (unsigned i=0;i<2;i++) for (unsigned j=0;j<18;j++) b[i][j]=((300+i*18+j)<<14)|(i*18+j+50);
    a[4]=(cai[0]<<14)|14;a[22]=(cai[1]<<14)|7;
    b[0][6]=(sobe[0]<<14)|20;b[uniao][14]=(sobe[1]<<14)|26;
    memcpy(antes,b,sizeof b);
    uint32_t invalido[]={sobe[0],1};
    assert(!lpf_trocar(a,b,cai,invalido,move,zona) && !memcmp(antes,b,sizeof b));
    assert(a[4]==((cai[0]<<14)|14) && a[22]==((cai[1]<<14)|7));
    assert(lpf_trocar(a,b,cai,sobe,move,zona)==2 && zona[0]==0 && zona[1]==uniao);
    assert(a[4]==((sobe[0]<<14)|20) && a[22]==((sobe[1]<<14)|26));
    assert(b[0][6]==move[0] && b[uniao][14]==move[1] && move[0]>>14==cai[0] && move[1]>>14==cai[1]);
    assert(!lpf_trocar(a,b,cai,sobe,move,zona));
  }
  return 0;
}
