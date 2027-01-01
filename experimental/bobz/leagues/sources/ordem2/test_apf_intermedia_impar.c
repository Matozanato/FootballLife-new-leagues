#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

static int club_find(const uint32_t* l,int n,uint32_t h)
{
  for(int i=0;i<n;i++) if((l[i]>>14)==(h>>14)) return i;
  return -1;
}
#include "apf_intermedia_impar.h"

static uint32_t ler(void){unsigned v;assert(scanf("%u",&v)==1);return v;}

int main(void)
{
  uint32_t b[32]={0},a[16],u[14],base_a[16],base_b[32]={0},base_u[14];
  for(unsigned i=0;i<17;i++) base_b[i]=ler()<<14;
  for(unsigned i=0;i<16;i++) base_a[i]=ler()<<14;
  for(unsigned i=0;i<14;i++) base_u[i]=ler()<<14;
  for(unsigned fora=0;fora<2;fora++) {
    memcpy(a,base_a,sizeof a);memcpy(b,base_b,sizeof b);memcpy(u,base_u,sizeof u);
    uint32_t d[]={73527,73531,77724,fora?77724:73531,73512,73517,fora?73524:73526,78745};
    uint32_t proximo[14];memcpy(proximo,u,sizeof proximo);
    int n=17;
    if (fora) proximo[club_find(u,14,77724u<<14)]=73524u<<14;
    assert(!apf_impar_trocar(a,b,&n,u,proximo,d,fora?0:4,0));
    assert(n==17 && !memcmp(a,base_a,sizeof a) && !memcmp(b,base_b,sizeof b) && !memcmp(u,base_u,sizeof u));
    assert(apf_impar_trocar(a,b,&n,u,proximo,d,fora?4:0,2028));
    assert(n==18 && club_find(a,16,78745u<<14)>=0 && club_find(a,16,d[3]<<14)>=0);
    assert((club_find(b,n,73531u<<14)>=0)==fora);
    assert((club_find(u,14,77724u<<14)>=0)==!fora);
    assert(!apf_impar_trocar(a,b,&n,u,proximo,d,fora?4:0,2028));
  }
  puts("Intermedia ímpar: ambos os vencedores, três vagas e licença separada do Interligas.");
}
