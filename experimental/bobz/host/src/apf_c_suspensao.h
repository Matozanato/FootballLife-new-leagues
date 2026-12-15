static const uint32_t apf_c_oficial[][4]={
  {187726,0,0,11542},
  {141048,10774,12566,7190},
  {187725,6422,8214,10006},
  {140255,9238,11030,12822},
  {141094,12054,6678,8470},
  {141003,7702,9494,11286},
  {140148,10518,12310,6934},
  {140748,0,7958,9750},
  {140585,8982,10774,12566},
  {141339,11798,6422,8214},
  {140660,0,0,11030},
  {140248,0,0,6678},
};
#define APF_C_HIST 65468u

static uint16_t apf_c_arquivo(int ano)
{
  return (uint16_t)(APF_C_HIST+ano%3u);
}

static unsigned apf_c_campanha(int ano,uint32_t id)
{
  const final_t* f=final_of(apf_c_arquivo(ano));
  if (f && f->n && f->club[0]==(uint32_t)ano) {
    for (unsigned i=1;i+1<f->n;i+=2) if (f->club[i]==id) return f->club[i+1];
    return 0;
  }
  if (ano>=2024 && ano<=2026)
    for (unsigned i=0;i<sizeof apf_c_oficial/sizeof *apf_c_oficial;i++)
      if (apf_c_oficial[i][0]==id) return apf_c_oficial[i][ano-2024+1];
  return 0;
}

static uint32_t apf_c_suspenso(int ano)
{
  unsigned char* r=get_rec(APF_C_REG);
  if (!r || *(const uint32_t*)(r+0x80)!=831) return 0;
  unsigned n=rec_count(r);
  int jogados;
  if (n<8 || n>12 || br_reg_matches(APF_C_REG,ano,&jogados)!=(int)(n*(n-1)) ||
      jogados!=(int)(n*(n-1))) return 0;
  uint16_t rid=APF_C_REG;
  br_row_t linhas[12]={0};
  for (unsigned i=0;i<n;i++) linhas[i].club=rec_clubs(r)[i];
  br_count(linhas,n,&rid,1,ano,0,NULL,0,1);
  uint32_t campanha[26]={(uint32_t)ano},ids[12];
  unsigned menor_p=0,menor_j=0;uint32_t ultimo=0;
  for (unsigned i=0;i<n;i++) {
    ids[i]=linhas[i].club>>14;
    if (!ids[i] || brcup_has(ids,i,ids[i]) || linhas[i].played!=(int)(2*(n-1)) || linhas[i].pts<0) return 0;
    unsigned pts=linhas[i].pts, jogos=linhas[i].played;
    campanha[2*i+1]=ids[i];campanha[2*i+2]=(pts<<8)|jogos;
    for (int y=ano-1;y>=ano-2;y--) {
      unsigned anterior=apf_c_campanha(y,ids[i]);
      if (!(anterior&255u)) break;
      pts+=anterior>>8;jogos+=anterior&255u;
    }
    if (!menor_j || pts*menor_j<menor_p*jogos) {
      menor_p=pts;menor_j=jogos;ultimo=ids[i];
    } else if (pts*menor_j==menor_p*jogos && pe2_sorteio(ids[i]<<14,ano)<pe2_sorteio(ultimo<<14,ano)) ultimo=ids[i];
  }
  campanha[1+2*n]=ultimo;
  chsc_reter(apf_c_arquivo(ano),campanha,2+2*n);
  return ultimo;
}

__declspec(dllexport) int fl26_swiss_apf_c_suspenso_de(int ano,uint32_t* out,int cap)
{
  const final_t* f=final_of(apf_c_arquivo(ano));
  if (!out || cap<1 || !f || f->n<3 || f->club[0]!=(uint32_t)ano) return 0;
  if (!(f->n&1)) {out[0]=f->club[f->n-1];return out[0]?1:0;}
  unsigned menor_p=0,menor_j=0;uint32_t ultimo=0;
  for (unsigned i=1;i+1<f->n;i+=2) {
    uint32_t id=f->club[i];unsigned pts=f->club[i+1]>>8,jogos=f->club[i+1]&255u;
    for (int y=ano-1;y>=ano-2;y--) {
      unsigned anterior=apf_c_campanha(y,id);
      if (!(anterior&255u)) break;
      pts+=anterior>>8;jogos+=anterior&255u;
    }
    if (!id || !jogos) return 0;
    if (!menor_j || pts*menor_j<menor_p*jogos) {menor_p=pts;menor_j=jogos;ultimo=id;}
    else if (pts*menor_j==menor_p*jogos && pe2_sorteio(id<<14,ano)<pe2_sorteio(ultimo<<14,ano)) ultimo=id;
  }
  out[0]=ultimo;
  return ultimo?1:0;
}
