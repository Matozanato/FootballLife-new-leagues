#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

/* A comparação contém clubes instalados. Os placares e licenças são de bancada. */
#include <interior_mov.h>

static unsigned ler(void){unsigned v;assert(scanf("%u",&v)==1);return v;}

int main(void)
{
  uint32_t plano[65],acessos[16],federal[6],regional[245],ordenados[4][16];
  plano[0]=2027;
  for(unsigned i=1;i<65;i++) plano[i]=ler();
  for(unsigned i=0;i<16;i++) acessos[i]=ler();
  for(unsigned i=0;i<6;i++) federal[i]=ler();
  unsigned n=ler();assert(n<=245);
  for(unsigned i=0;i<n;i++) regional[i]=ler();
  assert(ti_inscricao(plano,acessos,federal,regional,n));
  assert(!ti_inscricao(plano,acessos,federal,plano+1,64));
  uint32_t antigo=plano[2];plano[2]=plano[1];
  assert(!ti_inscricao(plano,acessos,federal,regional,n));plano[2]=antigo;
  for(unsigned g=0;g<4;g++) for(unsigned i=0;i<16;i++) ordenados[g][i]=ler();
  uint32_t oitavas[16],descensos[16];
  assert(ti_cortes(plano,&ordenados[0][0],oitavas,descensos));
  for(unsigned i=0;i<16;i++) assert(oitavas[i]==ler());
  for(unsigned i=0;i<16;i++) assert(descensos[i]==ler());
  uint32_t quarter_w[4],quarter_l[4],rep[4],novos[6];
  for(unsigned i=0;i<4;i++) quarter_w[i]=ler();
  for(unsigned i=0;i<4;i++) quarter_l[i]=ler();
  ti_pares(quarter_l,2,rep);
  assert(rep[0]==quarter_l[3] && rep[1]==quarter_l[0] && rep[2]==quarter_l[2] && rep[3]==quarter_l[1]);
  const uint32_t rep_vencem[]={rep[0],rep[2]};
  assert(ti_saida(quarter_w,rep_vencem,descensos,novos));
  assert(!ti_saida(quarter_w,descensos,descensos,novos));
  puts("Interior: 16 direitos de inscrição, quatro zonas, 64 clubes, seis acessos e 16 descensos sem sobrepor o Regional.");
}
