#define PE_LIGA3_ABERTURA 1

static unsigned liga3_largura(unsigned g,int ano)
{
  return g<4?(pe_inf_publicado(ano)?8:liga3_larguras[g]):4;
}

static int pe_liga3_campo_oito(unsigned g,unsigned char* r,uint32_t* times)
{
  const uint32_t* ordem=pe_inf_liga3_edicao(orc_cal_year(),g);
  if (!ordem || rec_count(r)!=8) return 0;
  const uint32_t* c=rec_clubs(r);
  for (unsigned i=0;i<8;i++) {
    unsigned j=0;
    while(j<8 && c[j]>>14!=ordem[i]) j++;
    if(j==8) return 0;
    times[i]=canon_club(c[j]);
  }
  return 1;
}

static int pe_liga3_grade_oito(uint16_t rid,const uint32_t* times)
{
  unsigned ordem[]={0,1,2,3,4,5,6,7},p=4;
  uint32_t v[4+3*56]={rid,8|BRGRID_RETURN,14,56};
  for (unsigned r=0;r<7;r++) {
    for (unsigned i=0;i<4;i++,p+=3) {
      uint32_t a=times[ordem[i]]>>14,b=times[ordem[7-i]]>>14;
      if ((r+i)&1) {uint32_t tmp=a;a=b;b=tmp;}
      v[p]=r+1;v[p+1]=a;v[p+2]=b;v[p+84]=r+8;v[p+85]=b;v[p+86]=a;
    }
    unsigned ultimo=ordem[7];
    memmove(ordem+2,ordem+1,6*sizeof *ordem);ordem[1]=ultimo;
  }
  return fl26_swiss_brgrid(v,4+3*56)==56;
}
