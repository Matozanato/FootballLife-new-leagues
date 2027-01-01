#define VEN_SUPER_ORIGEM 65473u

static int ven_super_ativa(void)
{
  const unsigned char* r=get_rec(VEN_SUPER);
  return r && *(const uint32_t*)(r+0x80)==892;
}

static void ven_super_guardar_origens(int ano)
{
  uint32_t liga[6],copa;
  if (fl26_swiss_ven_elite(ano,liga,6)!=6) return;
  for (int i=0;i<brreg_count;i++) {
    brreg_t c=brreg[i];
    if (!ven_config(&c) || !brreg_in_year(&c,ano) || !c.nphases) continue;
    c.year=ano;
    if (brreg_results(&c,c.nphases-1,&copa,NULL)) {
      const uint32_t v[]={(uint32_t)ano,liga[0],copa>>14};
      chsc_reter(VEN_SUPER_ORIGEM,v,3);
    }
    return;
  }
}

static int ven_super_campo(int ano,uint32_t* times)
{
  uint32_t v[3];
  if (ano==2026) {
    v[1]=v[2]=73613;
  } else if (fl26_swiss_kept_table(VEN_SUPER_ORIGEM,365,v,3)!=3 || v[0]!=(uint32_t)(ano-1)) {
    if (ano!=2027 || !g_new_career || g_built_gdate<0 || g_built_gdate/365!=ano) return 0;
    /* Referência esportiva de abertura até a confirmação dos dois títulos de 2026. */
    v[1]=73604;v[2]=71675;
  }
  if (!v[1] || !v[2]) return 0;
  times[0]=canon_club(v[1]<<14);times[1]=canon_club(v[2]<<14);
  return v[1]==v[2]?1:2;
}

static uint32_t ven_super_campeao(int ano)
{
  uint32_t v[2],w;
  if (fl26_swiss_kept_table(VEN_SUPER,400,v,2)==2 && v[0]==(uint32_t)ano) return canon_club(v[1]<<14);
  return chcup_edicao(VEN_SUPER,54,ano,1,0,&w,NULL)?w:0;
}

static void ven_super_tick(int ano,int dia)
{
  if (ano<2026 || !ven_super_ativa()) return;
  if (dia>=330) ven_super_guardar_origens(ano);
  if (dia<78) return;
  uint32_t times[2],w;
  int n=ven_super_campo(ano,times);
  if (n==1) {
    w=times[0];
  } else if (n==2) {
    const uint16_t datas[][2]={{78,0}};
    chcup_agendar(VEN_SUPER,54,ano,dia,times,1,datas,78,82);
    if (!chcup_edicao(VEN_SUPER,54,ano,1,0,&w,NULL)) return;
  } else return;
  const uint32_t v[]={(uint32_t)ano,w>>14};
  chsc_reter(VEN_SUPER,v,2);
}
