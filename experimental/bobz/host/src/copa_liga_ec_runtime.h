#define ECL_GRUPOS 63102u
#define ECL_CHAVE 64126u
static int ecl_registrando,ecl_ano,ecl_dia=-1,ecl_timeline;

static int ecl_config(const brreg_t* c){return c->league==ECL_GRUPOS && c->cup==ECL_CHAVE;}

static int ecl_campo(brreg_t* cfg,int ano,int jogos)
{
  unsigned char* r=get_rec(224);
  if (!r || rec_count(r)!=16 || ano<2027) return 0;
  uint32_t grupos[BRREG_GROUPS][BRREG_GROUP_SIZE]={{0}}, atual[16],usados=0;
  for (unsigned i=0;i<16;i++) {
    atual[i]=rec_clubs(r)[i]>>14;
    if (!atual[i] || atual[i]==0x3ffff || brcup_has(atual,i,atual[i])) return 0;
  }
  if (jogos) {
    unsigned char* salvo=get_rec(ECL_GRUPOS);
    if (!salvo || rec_count(salvo)!=16) return 0;
    uint32_t ja[16];
    for (unsigned i=0;i<16;i++) {
      ja[i]=rec_clubs(salvo)[i]>>14;
      if (!brcup_has(atual,16,ja[i]) || brcup_has(ja,i,ja[i])) return 0;
    }
  }
  for (int g=0;g<4;g++) for (int j=0;j<4;j++) {
    unsigned k=0;while (k<16 && atual[k]!=cfg->init_ids[g][j]) k++;
    if (k<16) {grupos[g][j]=atual[k];usados|=1u<<k;}
  }
  for (int g=0;g<4;g++) for (int j=0;j<4;j++) if (!grupos[g][j]) {
    unsigned k=16;
    for (unsigned i=0;i<16;i++) if (!(usados&(1u<<i)) && (k==16 || atual[i]<atual[k])) k=i;
    if (k==16) return 0;
    grupos[g][j]=atual[k];usados|=1u<<k;
  }
  return brreg_apply_field(cfg,grupos);
}

static int ecl_tabelas(const brreg_t* cfg,int ano,br_row_t grupos[BRREG_GROUPS][BRREG_GROUP_SIZE],br_row_t* geral,int apurar)
{
  unsigned char* r=get_rec(ECL_GRUPOS);
  if (!r || rec_count(r)!=16) return 0;
  int jogados;
  int completa=br_reg_matches(ECL_GRUPOS,ano,&jogados)==48 && jogados==48;
  uint16_t rid=ECL_GRUPOS;
  for (unsigned g=0;g<4;g++) {
    ch_row t[4];
    int definida=completa && ch_table(ECL_GRUPOS,ano,cfg->ids[g],4,t,2);
    if (apurar && !definida) return 0;
    for (unsigned p=0;p<4;p++) {
      uint32_t id=definida?t[p].club:cfg->ids[g][p];
      unsigned k=0;while (k<16 && rec_clubs(r)[k]>>14!=id) k++;
      if (k==16) return 0;
      grupos[g][p]=(br_row_t){.club=rec_clubs(r)[k],.pos=(int)p};
    }
    br_count(grupos[g],4,&rid,1,ano,0,NULL,0,1);
    if (!definida) br_sort(grupos[g],4);
    memcpy(geral+g*4,grupos[g],4*sizeof *geral);
  }
  br_sort(geral,16);
  return 16;
}
