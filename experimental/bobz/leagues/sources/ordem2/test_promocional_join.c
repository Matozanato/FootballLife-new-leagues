#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

enum {CAL_MAXCLUBS=48};
static int club_find(const uint32_t* l,int n,uint32_t h)
{
  for(int i=0;i<n;i++) if(l[i]>>14==h>>14) return i;
  return -1;
}
#define PA_JOIN_TEST
#include "promocional_join.h"

int main(void)
{
  const uint32_t times[2][9]={{79630,79631,79632,79633,79634,79635,79636,79637},
                             {78328,79639,79640,79641,79642,79643,79644,79645,79646}};
  for(int alternativa=0;alternativa<2;alternativa++) {
    uint32_t ids[]={78328,78316,78302,79631,alternativa?79631:78302};
    uint32_t c[28],baixo[2][CAL_MAXCLUBS],moves[4];int n[]={8,9};
    for(unsigned i=0;i<28;i++)c[i]=((78300u+i)<<14)|i;
    for(unsigned z=0;z<2;z++) for(int i=0;i<n[z];i++) baixo[z][i]=(times[z][i]<<14)|i;
    assert(pa_trocar(c,baixo,n,ids,moves)==(alternativa?4:2));
    assert(n[0]==8 && n[1]==8 && c[16]>>14==78328 && baixo[1][0]>>14==79639);
    assert(moves[0]==78328u<<14 && moves[1]==((78316u<<14)|16));
    assert(c[2]>>14==(alternativa?79631:78302) && baixo[0][1]>>14==(alternativa?78302:79631));
    assert(!pa_trocar(c,baixo,n,ids,moves));
    ids[0]=79635;ids[1]=78303;ids[2]=78304;ids[3]=79640;ids[4]=78304;
    assert(pa_trocar(c,baixo,n,ids,moves)==2 && n[0]==7 && n[1]==8);
    ids[0]=79630;ids[1]=78305;
    assert(!pa_trocar(c,baixo,n,ids,moves) && n[0]==7 && c[5]>>14==78305);
  }
  puts("Promocional: trocas reais e alternativa, desfiliação, grupos 8/9, 8/8 e 7/8 e segunda passagem sem escrita.");
}
