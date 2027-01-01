static int brreg_schedule_dates(uint16_t reg,uint8_t kind,uint32_t* field,unsigned ties,
                                int year,int today_idx,int first,int second,int latest,const char* label,
                                const uint16_t requested[][2]);

static int brcup_pre_lib_edicao(int ano)
{
  return brcup.year==2027 && (ano==brcup.year || ano==brcup.first_season);
}

/* As datas de 24/02 e 03/03 de 2027 ficam livres para os clubes da Pré-Libertadores. */
static int brcup_pre_libertadores(const uint32_t* jogos,unsigned n,int ano,uint16_t dias[][2])
{
  if (!brcup_pre_lib_edicao(ano)) return 0;
  uint32_t cap=0;
  const unsigned char* partidas=br_matches(&cap);
  if (!partidas) return 0;
  unsigned marcadas=0;
  for (uint32_t i=0;i<cap;i++) {
    const unsigned char* m=partidas+(size_t)i*MATCH_STRIDE;
    if (*(const uint16_t*)m==0xffff || *(const uint16_t*)(m+8)!=ano) continue;
    unsigned rid=*(const uint16_t*)(m+4);
    if ((rid&1023u)!=CONM_LIBQ_REG && !libq_alias_stage((uint16_t)rid)) continue;
    uint32_t a=*(const uint32_t*)(m+0x14),b=*(const uint32_t*)(m+0x18);
    if (!(a>>14) || !(b>>14)) continue;
    for (unsigned j=0;j<n;j++) {
      if (dias[j][0]==brcup.day[4][2]) continue;
      const uint32_t* par=jogos+2*j;
      if (!has_club(par,2,a) && !has_club(par,2,b)) continue;
      dias[j][0]=brcup.day[4][2];
      dias[j][1]=brcup.day[4][3];
      marcadas++;
    }
  }
  return (int)marcadas;
}
