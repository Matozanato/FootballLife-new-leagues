#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "virada_argentina.h"

static uint32_t ler(void)
{
  unsigned v;
  assert(scanf("%u",&v)==1);
  return v;
}

static void campo(ar_campo* v)
{
  for(unsigned g=0;g<AR_DIVISOES;g++) {
    v[g].n=ler();assert(v[g].n<=255);
    for(unsigned i=0;i<v[g].n;i++) v[g].times[i]=ler();
  }
}

int main(void)
{
  ar_campo antes[AR_DIVISOES]={0},esperados[AR_DIVISOES]={0},nova[AR_DIVISOES];
  campo(antes);campo(esperados);
  uint32_t v[sizeof(ar_direitos)/sizeof(uint32_t)];
  for(unsigned i=0;i<sizeof v/sizeof *v;i++) v[i]=ler();
  ar_direitos d;memcpy(&d,v,sizeof d);
  assert(ar_virar(antes,&d,3,nova));
  for(unsigned g=0;g<AR_DIVISOES;g++) {
    assert(nova[g].n==esperados[g].n);
    for(unsigned i=0;i<nova[g].n;i++) assert(ar_buscar(esperados+g,nova[g].times[i])>=0);
  }
  ar_campo anterior[AR_DIVISOES];memcpy(anterior,nova,sizeof nova);
  uint32_t licenca=d.licencas[0];d.licencas[0]=d.regional_federal[0];
  assert(!ar_virar(antes,&d,3,nova) && !memcmp(anterior,nova,sizeof nova));
  d.licencas[0]=licenca;
  for(unsigned metro=0;metro<=4;metro++) {
    assert(ar_virar(antes,&d,metro,nova));
    assert(nova[AR_FEDERAL].n==39-metro && nova[AR_METRO].n==20+metro);
    for(unsigned i=0;i<4;i++)
      assert(ar_buscar(nova+(i<metro?AR_METRO:AR_FEDERAL),d.nacional_caem[i])>=0);
  }
  d.federal_up[0]=d.metro_up[0];
  assert(!ar_virar(antes,&d,3,nova));
  puts("Virada argentina: nove campos, clubes conservados, origem e movimentação única verificadas.");
}
