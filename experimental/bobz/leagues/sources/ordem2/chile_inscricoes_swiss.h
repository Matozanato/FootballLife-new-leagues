#define ANFA_INSCR_RID 65493u

static int anfa_b_abertura(int ano,uint32_t* ids)
{
  const final_t* f=final_of(ANFA_INSCR_RID);
  if (!f || f->n!=29 || f->club[0]!=(uint32_t)ano) return 0;
  memcpy(ids,f->club+1,28*sizeof *ids);
  return 1;
}

static int anfa_b_grade(const uint32_t* ids)
{
  unsigned p=4;
  uint32_t v[4+3*364]={427,28|BRGRID_RETURN,26,364};
  for (unsigned g=0;g<2;g++) {
    uint32_t campo[14];memcpy(campo,ids+14*g,sizeof campo);
    for (unsigned r=0;r<13;r++) {
      for (unsigned i=0;i<7;i++,p+=3) {
        uint32_t a=campo[i],b=campo[13-i];
        if ((r+i)&1) {uint32_t t=a;a=b;b=t;}
        v[p]=r+1;v[p+1]=a;v[p+2]=b;
        v[p+546]=r+14;v[p+547]=b;v[p+548]=a;
      }
      uint32_t ultimo=campo[13];
      memmove(campo+2,campo+1,12*sizeof *campo);campo[1]=ultimo;
    }
  }
  return fl26_swiss_brgrid(v,4+3*364)==364;
}

static int anfa_b_grade_atual(int ano)
{
  static brgrid_t anterior;
  static int ref=-1;
  uint32_t ids[28];
  if (!anfa_b_abertura(ano,ids)) {
    if (ref>=0) {brgrid[ref]=anterior;ref=-1;}
    return 1;
  }
  for (int i=0;ref<0 && i<brgrid_count;i++) if (brgrid[i].reg==427 && brgrid[i].clubs==28) {
    anterior=brgrid[i];ref=i;
  }
  return ref>=0 && anfa_b_grade(ids);
}

__declspec(dllexport) int fl26_swiss_anfa_inscritos(int ano,const uint32_t* ids,int n)
{
  if (!ids || n!=28 || ano!=2027 || !anfa_ativa()) return 0;
  for (unsigned i=0;i<28;i++) {
    if (!ids[i] || ids[i]>262143) return 0;
    for (unsigned j=0;j<i;j++) if (ids[i]==ids[j]) return 0;
  }
  const final_t* anterior=final_of(ANFA_INSCR_RID);
  if (anterior && anterior->n==29 && anterior->club[0]==(uint32_t)ano)
    return !memcmp(anterior->club+1,ids,28*sizeof *ids)?28:0;
  if (!anterior && g_nfinal>=FINAL_N) return 0;
  uint32_t v[29]={(uint32_t)ano};memcpy(v+1,ids,28*sizeof *ids);
  chsc_reter(ANFA_INSCR_RID,v,29);
  return 28;
}
