#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define CAL_MAXCLUBS 48
#define ANFA_INSCR_TEST
static int club_find(const uint32_t* l,int n,uint32_t h)
{
  for (int i=0;i<n;i++) if (l[i]>>14==h>>14) return i;
  return -1;
}
#include <chile_inscricoes_join.h>

static uint32_t ler(void){unsigned v;assert(scanf("%u",&v)==1);return v;}

int main(void)
{
  uint32_t antigo[3][CAL_MAXCLUBS]={{0}},campo[3][CAL_MAXCLUBS];
  for(unsigned k=0;k<3;k++) for(unsigned j=0;j<(k==2?28:14);j++) antigo[k][j]=ler()<<14;
  uint32_t seg[3],anfa[17],ato[33],A[16];
  for(unsigned j=0;j<3;j++)seg[j]=ler();
  for(unsigned j=0;j<17;j++)anfa[j]=ler();
  for(unsigned j=0;j<33;j++)ato[j]=ler();
  for(unsigned j=0;j<16;j++)A[j]=ler();

  memcpy(campo,antigo,sizeof campo);
  assert(!anfa_inscrever(n_anfa,seg,anfa,campo) && !memcmp(antigo,campo,sizeof campo));
  assert(fl26_join_anfa_admissoes(ato,33)==1);
  assert(anfa_inscrever(n_anfa,seg,anfa,campo)==16);
  for(unsigned j=0;j<2;j++) {
    assert(club_find(campo[0],14,anfa[j]<<14)>=0 && club_find(campo[0],14,seg[j+1]<<14)<0);
    assert(club_find(campo[1],16,seg[j+1]<<14)>=0 && club_find(campo[1],16,anfa[j]<<14)<0);
  }
  for(unsigned j=0;j<16;j++)assert(club_find(campo[1],16,A[j]<<14)>=0);
  for(unsigned j=0;j<28;j++)assert(campo[2][j]>>14==ato[j+5]);
  assert(!anfa_inscrever(n_anfa,seg,anfa,campo));
  unsigned old=ato[5];ato[5]=ato[6];assert(!fl26_join_anfa_admissoes(ato,33));ato[5]=old;
  ato[2]=999;assert(fl26_join_anfa_admissoes(ato,33)==1);
  memcpy(campo,antigo,sizeof campo);
  assert(!anfa_inscrever(n_anfa,seg,anfa,campo) && !memcmp(antigo,campo,sizeof campo));
  puts("ANFA: campos 14/16/28, direitos e licenças conferidos, inscrições repetidas ou parciais recusadas.");
}
