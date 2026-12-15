#define CH1_BASE 67u
#define CH1_DESEMPATE 1091u
#define CHSC 613u

static int ch1_ativo(void)
{
  const unsigned char* r=get_rec(CH1_DESEMPATE);
  return r && *(const uint32_t*)(r+0x80)==23;
}

static int chsc_ativa(void)
{
  const unsigned char* r=get_rec(CHSC);
  return r && *(const uint32_t*)(r+0x80)==511 && ch1_ativo();
}

static int ch1_tabela(int ano,ch_row* ordem)
{
  return ch_table(CH1_BASE,ano,NULL,16,ordem,0) && ch_cmp(ordem+1,ordem+2);
}

static int ch1_resultado(int ano,ch_row* ordem)
{
  if (!ch1_tabela(ano,ordem)) return 0;
  return ch_set_decision(ordem,CH1_DESEMPATE,ano);
}

__declspec(dllexport) int fl26_swiss_ch1_fechamento(int ano,uint32_t* out,int cap)
{
  if (!ch1_ativo()) return -1;
  if (!out || cap<4) return 0;
  if (orc_cal_year()==ano+1 && fl26_swiss_kept_table(CH1_DESEMPATE,90,out,cap)==4) return 4;
  ch_row ordem[16];
  if (!ch1_resultado(ano,ordem)) return 0;
  desempate_sorteio(ordem,16,sizeof *ordem,ch_cmp,ano);
  for (unsigned i=0;i<4;i++) out[i]=ordem[i].club;
  return 4;
}

static uint32_t ch1_campeao(int ano)
{
  ch_row ordem[16];
  return ch1_resultado(ano,ordem)?canon_club(ordem[0].club<<14):0;
}

static void chsc_reter(uint16_t rid,const uint32_t* ids,unsigned n)
{
  int dia=abs_day();final_t* salvo=final_of(rid);
  if (salvo && salvo->n==n && retained_recent(dia,salvo->day,65) && !memcmp(ids,salvo->club,n*sizeof *ids)) return;
  if (!salvo) salvo=final_new(rid);
  if (salvo) {
    *salvo=(final_t){.reg=rid,.n=n,.day=dia};
    memcpy(salvo->club,ids,n*sizeof *ids);
    state_store();
  }
}

static void ch_copa_tick(int ano,int hoje)
{
  if (ano<2026 || hoje<339) return;
  int tem=0;
  for (int i=0;i<brreg_count;i++) tem|=ch_config(brreg+i);
  ch_row top[16],second[16];
  if (!tem || !ch_table(67,ano,NULL,16,top,14) || !ch_table(338,ano,NULL,16,second,0) ||
      !ch_set_decision(second,1362u,ano)) return;
  uint32_t ordem[CH_COPA_ORDEM_N]={(uint32_t)ano};
  for (unsigned k=0;k<16;k++) {ordem[1+k]=top[k].club;ordem[17+k]=second[k].club;}
  chsc_reter(CH_COPA_ORDEM,ordem,CH_COPA_ORDEM_N);
}

static int ch_liga_premios(int ano,uint32_t* out)
{
  if (orc_cal_year()==ano+1 && fl26_swiss_kept_table(CH_COPA_FINAL,100,out,2)==2) return 2;
  for (int i=0;i<brreg_count;i++) if (ch_config(brreg+i) && brreg_in_year(brreg+i,ano)) {
    brreg_t cfg=brreg[i];cfg.year=ano;
    uint32_t c,v;
    if (!brreg_results(&cfg,cfg.nphases-1,&c,&v)) return 0;
    out[0]=c>>14;out[1]=v>>14;return 2;
  }
  return 0;
}

static int chsc_vagas(const uint32_t* liga,const uint32_t* copa,const uint32_t* lc,uint32_t* selecao)
{
  selecao[0]=liga[0];selecao[1]=liga[1];selecao[2]=selecao[3]=0;
  if (!liga[0] || !liga[1] || liga[0]==liga[1] || !copa[0] || !copa[1] || copa[0]==copa[1] ||
      !lc[0] || !lc[1] || lc[0]==lc[1]) return 0;
  const uint32_t* copas[]={copa,lc};
  for (unsigned i=0;i<2;i++) if (!brcup_has(selecao,4,copas[i][0])) selecao[2+i]=copas[i][0];
  for (unsigned i=0;i<2;i++) if (!selecao[2+i] && !brcup_has(selecao,4,copas[i][1])) selecao[2+i]=copas[i][1];
  for (unsigned i=2;i<4;i++) if (!selecao[i]) for (unsigned j=2;j<4;j++)
    if (liga[j] && !brcup_has(selecao,4,liga[j])) {selecao[i]=liga[j];break;}
  return selecao[2] && selecao[3];
}

static int chsc_campo(int ano,uint32_t* campo)
{
  if (ano==2026) {
    const uint32_t abertura[]={140942,140291,141100,140023};
    for (unsigned i=0;i<4;i++) campo[i]=canon_club(abertura[i]<<14);
    return 1;
  }
  uint32_t liga[4],copa[2],lc[2],sel[4];
  if (fl26_swiss_ch1_fechamento(ano-1,liga,4)!=4 || fl26_swiss_chcup_fechamento(ano-1,copa,2)!=2 ||
      ch_liga_premios(ano-1,lc)!=2 || !chsc_vagas(liga,copa,lc,sel)) return 0;
  campo[0]=canon_club(sel[1]<<14);campo[1]=canon_club(sel[2]<<14);
  campo[2]=canon_club(sel[0]<<14);campo[3]=canon_club(sel[3]<<14);
  return 1;
}

static void chsc_tick(int ano,int hoje)
{
  if (ano<2026 || !chsc_ativa()) return;
  if (hoje>=317) {
    uint32_t lc[2];
    if (ch_liga_premios(ano,lc)==2) chsc_reter(CH_COPA_FINAL,lc,2);
  }
  if (hoje>=339) {
    uint32_t ordem[4];
    if (fl26_swiss_ch1_fechamento(ano,ordem,4)==4) chsc_reter(CH1_DESEMPATE,ordem,4);
    else if (hoje<=357) {
      ch_row t[16];
      if (ch1_tabela(ano,t) && t[0].pts==t[1].pts) {
        uint32_t campo[]={canon_club(t[0].club<<14),canon_club(t[1].club<<14)};
        static const uint16_t dia[1][2]={{345,0}};
        chcup_agendar(CH1_DESEMPATE,54,ano,hoje,campo,1,dia,345,357);
      }
    }
  }
  if (hoje<16 || hoje>29) return;
  static const uint16_t semi[][2]={{19,0},{20,0}},final[][2]={{24,0}};
  uint32_t campo[4],jogo[2];
  if (chsc_campo(ano,campo)) chcup_agendar(CHSC,52,ano,hoje,campo,2,semi,19,23);
  if (chcup_edicao(CHSC,52,ano,2,0,jogo,NULL)) {
    if (ano==2026) {uint32_t tmp=jogo[0];jogo[0]=jogo[1];jogo[1]=tmp;}
    chcup_agendar(CHSC,54,ano,hoje,jogo,1,final,24,29);
  }
}
