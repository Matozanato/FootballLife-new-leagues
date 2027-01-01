#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

enum { CAL_MAXCLUBS=48 };
static int cal_list(uint16_t,uint32_t*);
static const unsigned char* find_record(uint16_t);
static void field_store(unsigned,unsigned,uint32_t*);
static int club_find(const uint32_t* a,int n,uint32_t h)
{
  for(int i=0;i<n;i++) if(a[i]>>14==h>>14) return i;
  return -1;
}
#include "virada_campos.h"
static ar_corte banco[AR_RIDS];
static unsigned char recs[AR_RIDS][0x314];
static int falhar=-1;

static const unsigned char* find_record(uint16_t rid){return recs[ar_descritor(rid)];}
static int cal_list(uint16_t rid,uint32_t* out)
{
  ar_corte* p=banco+ar_descritor(rid);
  memcpy(out,p->lista,p->n*sizeof *out);return p->n;
}
static void field_store(unsigned rid,unsigned n,uint32_t* in)
{
  int i=ar_descritor(rid);ar_corte* p=banco+i;
  if(i==falhar){n--;falhar=-1;}
  p->n=n;memcpy(p->lista,in,n*sizeof *in);
  *(uint32_t*)(recs[i]+0x30c)=n;
}
static uint32_t ler(void){unsigned v;assert(scanf("%u",&v)==1);return v;}

int main(void)
{
  ar_corte antigos[AR_RIDS]={0},plano[AR_RIDS]={0},antes[AR_RIDS]={0};
  ar_direitos d;uint32_t bruto[sizeof d/sizeof(uint32_t)],rep[3],ato[AR_VETOR];
  for(unsigned i=0;i<AR_RIDS;i++) {
    unsigned n=ler();assert(n<=CAL_MAXCLUBS);antigos[i].n=antes[i].n=n;
    for(unsigned j=0;j<n;j++) {uint32_t t=ler();antigos[i].lista[j]=t;antes[i].lista[j]=t<<14|1;}
  }
  for(unsigned i=0;i<sizeof bruto/sizeof *bruto;i++) bruto[i]=ler();
  memcpy(&d,bruto,sizeof d);
  for(unsigned i=0;i<3;i++) rep[i]=ler();
  int n=ler();assert(n<=AR_VETOR);
  for(int i=0;i<n;i++) ato[i]=ler();
  assert(!ar_ato(ato,n-1,plano) && ar_ato(ato,n,plano));
  assert(ar_confere(antigos,plano,&d,ato[1],rep));
  uint32_t id=plano[3].lista[0];plano[3].lista[0]=plano[4].lista[0];
  assert(!ar_confere(antigos,plano,&d,ato[1],rep));plano[3].lista[0]=id;
  memcpy(banco,antes,sizeof banco);
  for(unsigned i=0;i<AR_RIDS;i++) {
    *(uint32_t*)(recs[i]+0x30c)=0x12340000u+i;
    for(unsigned j=0;j<plano[i].n;j++) plano[i].lista[j]=plano[i].lista[j]<<14|1;
  }
  falhar=AR_RIDS-2;
  assert(!ar_gravar(plano,antes));
  for(unsigned i=0;i<AR_RIDS;i++) {
    assert(ar_registro_igual(ar_rids[i].rid,antes+i));
    assert(*(uint32_t*)(recs[i]+0x30c)==0x12340000u+i);
  }
  assert(ar_gravar(plano,antes));
  for(unsigned i=0;i<AR_RIDS;i++) assert(ar_registro_igual(ar_rids[i].rid,plano+i));
  puts("Argentina: 23 inscrições gravadas e relidas, reversão integral após falha e repescagem conferida.");
}
