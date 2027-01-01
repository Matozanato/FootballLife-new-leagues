#define TI_PROJETADO 0x80000000u

static int ti_leitura(int ano,uint32_t* plano)
{
  uint32_t marca=0;
  for(unsigned i=0;i<2;i++) {
    uint32_t v[33];
    if(fl26_swiss_kept_table(TI_ABERTURA+i,390,v,33)!=33 ||
       (v[0]&~TI_PROJETADO)!=(uint32_t)ano || (i && marca!=v[0])) return 0;
    marca=v[0];
    memcpy(plano+1+32*i,v+1,32*sizeof *v);
  }
  plano[0]=(uint32_t)ano;
  return ti_lista(plano+1,64)?(marca&TI_PROJETADO?2:1):0;
}

static unsigned ti_campo_regional(uint32_t* campo)
{
  unsigned n=0;
  for(unsigned g=0;g<8;g++) {
    unsigned char* r=get_rec(trfa_regs[g]);unsigned k=r?rec_count(r):0;
    if (k<2 || k>32 || n+k>255) return 0;
    for(unsigned j=0;j<k;j++)campo[n++]=rec_clubs(r)[j]>>14;
  }
  return n;
}

static int ti_regional_separado(const uint32_t* interior)
{
  uint32_t campo[255];unsigned n=ti_campo_regional(campo);
  if (!n || !ti_lista(campo,n)) return 0;
  for(unsigned i=0;i<n;i++) if (ti_pos(interior,64,campo[i])>=0) return 0;
  return 1;
}

static int ti_rid_regional(uint16_t rid)
{
  for(unsigned g=0;g<8;g++) if (rid==trfa_regs[g] || rid==trfa_regs[g]+1024) return 1;
  return 0;
}

static int ti_pode_projetar(int ano)
{
  if (ano!=2027 || !g_new_career || g_built_gdate!=ano*365) return 0;
  uint32_t cap=0;const unsigned char* mt=br_matches(&cap);
  if (!mt) return 0;
  int regional_ativo=0;
  for(uint32_t i=0;i<cap;i++) {
    const unsigned char* m=mt+i*(size_t)MATCH_STRIDE;
    if (*(const uint16_t*)m==0xffff) continue;
    int ed=*(const uint16_t*)(m+8);
    uint32_t a=*(const uint32_t*)(m+0x14)>>14,b=*(const uint32_t*)(m+0x18)>>14;
    if (ed>=1990 && ed<ano && a && b) return 0;
    if (ed!=ano) continue;
    uint16_t rid=*(const uint16_t*)(m+4);
    if (ti_rid_regional(rid)) {
      if (ti_pos(ti_referencia,64,a)>=0 || ti_pos(ti_referencia,64,b)>=0) return 0;
      regional_ativo=1;
    }
  }
  return !regional_ativo || ti_regional_separado(ti_referencia);
}

static int ti_bloqueia_regional(uint16_t rid)
{
  if (!ti_rid_regional(rid) || orc_cal_year()!=2027) return 0;
  uint32_t plano[65];
  return ti_leitura(2027,plano)==2 && !ti_regional_separado(plano+1);
}

static int ti_preparar(int ano,uint32_t* plano)
{
  int tipo=ti_leitura(ano,plano);
  if (tipo) return tipo;
  if (g_nfinal+2>FINAL_N) return 0;
  uint32_t reg[16],fed[6];const uint32_t* times;
  int r=fl26_swiss_trfa_abertura(ano-1,reg,16),f=fl26_swiss_federal_movimentos(ano-1,fed,6);
  if (ti_edicao[0]==(uint32_t)ano) {
    uint32_t campo[255];unsigned n=ti_campo_regional(campo);
    if (r!=16 || f!=6 || !n || !ti_inscricao(ti_edicao,reg,fed,campo,n)) return 0;
    times=ti_edicao+1;
  } else {
    if (r || f || !ti_pode_projetar(ano)) return 0;
    times=ti_referencia;
  }
  for(unsigned i=0;i<64;i++) if(br_registered_team(times[i])>>14!=times[i]) return 0;
  int proj=times==ti_referencia;
  for(unsigned i=0;i<2;i++) {
    uint32_t v[33]={(uint32_t)ano|(proj?TI_PROJETADO:0)};
    memcpy(v+1,times+32*i,32*sizeof *v);
    chsc_reter(TI_ABERTURA+i,v,33);
  }
  if (proj) logf("Interior %d: campo projetado de 64 clubes da abertura, sem ato de inscricao.",ano);
  return ti_leitura(ano,plano);
}


