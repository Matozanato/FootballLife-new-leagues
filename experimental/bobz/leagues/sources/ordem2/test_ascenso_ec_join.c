#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#define ASC_EC_JOIN_TEST

static int club_find(const uint32_t* l,int n,uint32_t h)
{
  for(int i=0;i<n;i++)if(l[i]>>14==h>>14)return i;
  return -1;
}
#include "ascenso_ec_join.h"

int main(void)
{
  uint32_t b[12],asc[2][24],ids[4],mov[4],g[2][24];
  for(unsigned i=0;i<12;i++)b[i]=((73490u+i)<<14)|i;
  for(unsigned f=0;f<2;f++)for(unsigned i=0;i<24;i++)asc[f][i]=((79530u+f*24+i)<<14)|(45+i);
  ids[0]=79532;ids[1]=79535;ids[2]=73495;ids[3]=73490;
  memcpy(g,asc,sizeof g);
  assert(asc_ec_trocar(b,g,ids,mov)==2 && g[0][2]==((73495u<<14)|5) && g[0][5]==73490u<<14);
  assert(b[5]==((ids[0]<<14)|47) && b[0]==((ids[1]<<14)|50) && asc_ec_trocar(b,g,ids,mov)==0);
  for(unsigned i=0;i<12;i++)b[i]=((73490u+i)<<14)|i;
  memcpy(g,asc,sizeof g);ids[1]=79556;
  assert(asc_ec_trocar(b,g,ids,mov)==2 && g[0][2]>>14==73495 && g[1][2]>>14==73490);
  assert(b[5]>>14==79532 && b[0]>>14==79556);
  memcpy(g,asc,sizeof g);ids[1]=79580;
  assert(asc_ec_trocar(b,g,ids,mov)==0 && !memcmp(g,asc,sizeof g));
  puts("Serie B / Ascenso: dois acessos, dois descensos, campos 12/24/24, recuperacao e repeticao controladas.");
}
