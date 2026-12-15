#include "virada_argentina.h"

static const struct {uint16_t rid;uint8_t divisao,min,max;} ar_rids[]={
  {30,AR_ELITE,30,30},{333,AR_NACIONAL,18,18},{334,AR_NACIONAL,18,18},
  {335,AR_METRO,20,24},{56320,AR_C,28,28},
  {25600,AR_FEDERAL,8,10},{27648,AR_FEDERAL,8,10},{29696,AR_FEDERAL,8,10},{31744,AR_FEDERAL,8,10},
  {63010,AR_INTERIOR,16,16},{63011,AR_INTERIOR,16,16},{63012,AR_INTERIOR,16,16},{63013,AR_INTERIOR,16,16},
  {33792,AR_REGIONAL,2,32},{35840,AR_REGIONAL,2,32},{37888,AR_REGIONAL,2,32},{39936,AR_REGIONAL,2,32},
  {41984,AR_REGIONAL,2,32},{44032,AR_REGIONAL,2,32},{46080,AR_REGIONAL,2,32},{48128,AR_REGIONAL,2,32},
  {63000,AR_PROMOCIONAL,6,10},{63001,AR_PROMOCIONAL,6,10},
};
enum { AR_RIDS=sizeof ar_rids/sizeof *ar_rids, AR_VETOR=640 };
typedef struct {unsigned n;uint32_t lista[CAL_MAXCLUBS];} ar_corte;

static int ar_descritor(uint16_t r)
{
  for(unsigned i=0;i<AR_RIDS;i++) if(ar_rids[i].rid==r) return (int)i;
  return -1;
}

static int ar_agrupar(const ar_corte* cortes,int antecedente,ar_campo* divisao)
{
  memset(divisao,0,AR_DIVISOES*sizeof *divisao);
  for(unsigned i=0;i<AR_RIDS;i++) {
    unsigned k=ar_rids[i].divisao,n=cortes[i].n;
    if(antecedente && k==AR_INTERIOR) continue;
    if(n>CAL_MAXCLUBS || divisao[k].n+n>255) return 0;
    for(unsigned j=0;j<n;j++) divisao[k].times[divisao[k].n++]=cortes[i].lista[j];
  }
  return 1;
}

static int ar_campo_igual(const ar_campo* a,const ar_campo* b)
{
  if(a->n!=b->n) return 0;
  for(unsigned i=0;i<a->n;i++) if(ar_buscar(a,a->times[i])!=(int)i || ar_buscar(b,a->times[i])<0) return 0;
  return 1;
}

static int ar_ato(const uint32_t* v,int n,ar_corte* cortes)
{
  if(!v || n<54+AR_RIDS || n>AR_VETOR || v[0]!=2027 || v[1]>4) return 0;
  for(unsigned i=2;i<54;i++) {
    if(!v[i] || v[i]>=0x40000u) return 0;
    for(unsigned j=2;j<i;j++) if(v[i]==v[j]) return 0;
  }
  unsigned p=54,usados=0;uint32_t vistos[AR_VETOR];
  for(unsigned i=0;i<AR_RIDS;i++) {
    if(p>=(unsigned)n) return 0;
    unsigned k=v[p++];
    if(k<ar_rids[i].min || k>ar_rids[i].max || k>(unsigned)n-p) return 0;
    cortes[i].n=k;
    for(unsigned j=0;j<k;j++,p++) {
      if(!v[p] || v[p]>=0x40000u) return 0;
      for(unsigned k=0;k<usados;k++) if(vistos[k]==v[p]) return 0;
      vistos[usados++]=v[p];
      cortes[i].lista[j]=v[p];
    }
  }
  return p==(unsigned)n;
}

static int ar_confere(const ar_corte* antes,const ar_corte* planos,const ar_direitos* direitos,unsigned nmetro,
                      const uint32_t repescagem[3])
{
  ar_campo ab[AR_DIVISOES],projetado[AR_DIVISOES],final[AR_DIVISOES];
  if(!ar_agrupar(antes,1,ab) || !ar_agrupar(planos,0,final) || !ar_virar(ab,direitos,nmetro,projetado)) return 0;
  if(repescagem && repescagem[2]==repescagem[1]) {
    int c=ar_buscar(projetado+AR_C,repescagem[0]),p=ar_buscar(projetado+AR_PROMOCIONAL,repescagem[1]);
    if(c<0 || p<0 || ar_buscar(ab+AR_C,repescagem[0])<0 || ar_buscar(ab+AR_PROMOCIONAL,repescagem[1])<0) return 0;
    projetado[AR_C].times[c]=repescagem[1];projetado[AR_PROMOCIONAL].times[p]=repescagem[0];
  } else if(repescagem && (repescagem[2]!=repescagem[0] || ar_buscar(ab+AR_C,repescagem[0])<0 ||
                            ar_buscar(ab+AR_PROMOCIONAL,repescagem[1])<0)) return 0;
  for(unsigned i=0;i<AR_SUSPENSOS;i++) if(!ar_campo_igual(final+i,projetado+i)) return 0;
  return 1;
}

static int ar_registro_igual(uint16_t rid,const ar_corte* campo)
{
  uint32_t atual[CAL_MAXCLUBS];
  if(cal_list(rid,atual)!=(int)campo->n) return 0;
  for(unsigned j=0;j<campo->n;j++) if(club_find(atual,campo->n,campo->lista[j])<0) return 0;
  return 1;
}

static int ar_gravar(ar_corte* novos,ar_corte* velhos)
{
  unsigned char* regs[AR_RIDS];uint32_t meta[AR_RIDS];
  for(unsigned i=0;i<AR_RIDS;i++) {
    regs[i]=(unsigned char*)find_record(ar_rids[i].rid);
    if(!regs[i]) return 0;
    meta[i]=*(uint32_t*)(regs[i]+0x30c);
  }
  for(unsigned i=0;i<AR_RIDS;i++) {
    uint16_t rid=ar_rids[i].rid;
    field_store(rid,novos[i].n,novos[i].lista);
    if(ar_registro_igual(rid,novos+i)) continue;
    for(unsigned j=i+1;j>0;) {
      --j;
      field_store(ar_rids[j].rid,velhos[j].n,velhos[j].lista);
      *(uint32_t*)(regs[j]+0x30c)=meta[j];
    }
    return 0;
  }
  return 1;
}
