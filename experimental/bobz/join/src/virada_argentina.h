enum ar_divisao {AR_ELITE,AR_NACIONAL,AR_METRO,AR_FEDERAL,AR_INTERIOR,AR_C,AR_REGIONAL,AR_PROMOCIONAL,AR_SUSPENSOS,AR_DIVISOES};

typedef struct {unsigned n;uint32_t times[255];} ar_campo;
typedef struct {
  uint32_t lpf[2],nacional_up[2],nacional_caem[4];
  uint32_t metro_up[2],federal_up[2],metro_down[2],c_up[2];
  uint32_t c_suspenso,promocional_up,federal_down[4],regional_federal[4],regional_interior[12],licencas[48];
} ar_direitos;

typedef struct {uint32_t lpf[2],na[6],pb[4],pc[2],fd[6],rg[16],pa[5];} ar_fecho;
enum { AR_FECHO=sizeof(ar_fecho)/sizeof(uint32_t) };

static int ar_buscar(const ar_campo* c,uint32_t id)
{
  for(unsigned i=0;i<c->n;i++) if(c->times[i]==id) return (int)i;
  return -1;
}

static int ar_virar(const ar_campo* antes,const ar_direitos* d,unsigned na_metro,ar_campo* saida)
{
  if(na_metro>4) return 0;
  if(!antes[AR_PROMOCIONAL].n || antes[AR_PROMOCIONAL].n>18) return 0;
  const unsigned largura[]={30,36,22,37,0,28,245,antes[AR_PROMOCIONAL].n,0};
  const unsigned depois[]={30,36,20+na_metro,39-na_metro,64,28,181,antes[AR_PROMOCIONAL].n-1,1};
  const struct {unsigned de,para,n;const uint32_t* ids;} move[]={
    {AR_ELITE,AR_NACIONAL,2,d->lpf},{AR_NACIONAL,AR_ELITE,2,d->nacional_up},
    {AR_NACIONAL,AR_METRO,na_metro,d->nacional_caem},{AR_NACIONAL,AR_FEDERAL,4-na_metro,d->nacional_caem+na_metro},
    {AR_METRO,AR_NACIONAL,2,d->metro_up},{AR_FEDERAL,AR_NACIONAL,2,d->federal_up},
    {AR_METRO,AR_C,2,d->metro_down},{AR_C,AR_METRO,2,d->c_up},
    {AR_C,AR_SUSPENSOS,1,&d->c_suspenso},{AR_PROMOCIONAL,AR_C,1,&d->promocional_up},
    {AR_FEDERAL,AR_INTERIOR,4,d->federal_down},{AR_REGIONAL,AR_FEDERAL,4,d->regional_federal},
    {AR_REGIONAL,AR_INTERIOR,12,d->regional_interior},{AR_REGIONAL,AR_INTERIOR,48,d->licencas},
  };
  ar_campo c[AR_DIVISOES]={0};unsigned char transferidos[AR_DIVISOES][255]={0};
  for(unsigned g=0;g<AR_DIVISOES;g++) {
    if(antes[g].n!=largura[g]) return 0;
    for(unsigned i=0;i<antes[g].n;i++) {
      uint32_t id=antes[g].times[i];
      if(!id || id>=0x40000u || ar_buscar(antes+g,id)!=(int)i) return 0;
      for(unsigned h=0;h<g;h++) if(ar_buscar(antes+h,id)>=0) return 0;
    }
  }
  for(unsigned m=0;m<sizeof move/sizeof *move;m++) {
    unsigned de=move[m].de,para=move[m].para;
    for(unsigned i=0;i<move[m].n;i++) {
      uint32_t id=move[m].ids[i];
      int p=ar_buscar(antes+de,id);
      if(p<0 || transferidos[de][p] || c[para].n>=depois[para]) return 0;
      transferidos[de][p]=1;c[para].times[c[para].n++]=id;
    }
  }
  for(unsigned g=0;g<AR_DIVISOES;g++) {
    for(unsigned i=0;i<antes[g].n;i++) if(!transferidos[g][i]) {
      if(c[g].n>=depois[g]) return 0;
      c[g].times[c[g].n++]=antes[g].times[i];
    }
    if(c[g].n!=depois[g]) return 0;
  }
  memcpy(saida,c,sizeof c);
  return 1;
}
