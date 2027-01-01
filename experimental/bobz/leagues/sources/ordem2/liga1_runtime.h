#define PE1_LIGA 226u
#define PE1_CHAVE 1250u

typedef struct {uint32_t direto,certificado,semis[4];unsigned n;} pe1_chave;

static int pe1_ativo(void)
{
  unsigned char* r=get_rec(PE1_CHAVE);
  return r && *(const uint32_t*)(r+0x80)==232;
}

static int pe1_plano(const br_row_t* anual,uint32_t apertura,uint32_t clausura,pe1_chave* chave)
{
  *chave=(pe1_chave){0};
  if (same_club(apertura,clausura)) {
    if (!same_club(apertura,anual[0].club)) return 0;
    *chave=(pe1_chave){.direto=anual[1].club,.certificado=apertura,
                      .semis={anual[3].club,anual[2].club},.n=1};
    return 1;
  }
  uint32_t fila[4]={anual[0].club,anual[1].club};unsigned n=2;
  for (unsigned i=2;i<8;i++) {
    uint32_t t=anual[i].club;
    if (same_club(t,apertura) || same_club(t,clausura)) fila[n++]=t;
  }
  if (n==2) {
    chave->direto=fila[0];
    chave->semis[0]=fila[1];
  } else if (n==3) {
    unsigned pos=same_club(fila[1],apertura) || same_club(fila[1],clausura);
    chave->direto=fila[pos];chave->semis[0]=fila[2];chave->semis[1]=fila[1-pos];chave->n=1;
  } else {
    chave->semis[0]=fila[3];chave->semis[1]=fila[0];
    chave->semis[2]=fila[2];chave->semis[3]=fila[1];chave->n=2;
  }
  return 1;
}

static int pe1_dados(int ano,br_row_t* anual,pe1_chave* chave)
{
  ven_scores_t placares;
  br_row_t a[18],b[18];
  if (!ven_table(PE1_LIGA,ano,1,a,18,&placares) || !ven_table(PE1_LIGA,ano,2,b,18,&placares) ||
      !ven_table(PE1_LIGA,ano,3,anual,18,&placares)) return 0;
  pc_ordena_grupo(a,18);pc_ordena_grupo(b,18);
  /* shortcut: a disciplina dos turnos precisa dos dados de fair play da edição. */
  if (!pc_compara(a,a+1) || !pc_compara(b,b+1)) return 0;
  uint16_t reg=PE1_LIGA;
  caliente_bonus(anual,18,ano);
  return pe2_ordem(anual,18,&reg,1,ano) && pe1_plano(anual,a[0].club,b[0].club,chave);
}

static int pe1_resultado(int ano,uint8_t kind,unsigned n,uint32_t* vence,uint32_t* perde)
{
  brreg_t c={.cup=PE1_CHAVE,.year=ano};
  brreg_phase_t p={.count=n,.second=1};
  return brreg_kind_results(&c,kind,&p,vence,perde);
}

static unsigned pe1_posicao(const br_row_t* t,uint32_t clube)
{
  unsigned i=0;
  while(i<18 && !same_club(t[i].club,clube)) i++;
  return i;
}

static int pe1_finalistas(int ano,const br_row_t* anual,const pe1_chave* chave,uint32_t* jogos)
{
  if (!chave->n) {jogos[0]=chave->semis[0];jogos[1]=chave->direto;return 1;}
  if (!pe1_resultado(ano,52,chave->n,jogos,NULL)) return 0;
  if (chave->n==1) jogos[1]=chave->direto;
  if (pe1_posicao(anual,jogos[0])<pe1_posicao(anual,jogos[1])) {
    uint32_t c=jogos[0];jogos[0]=jogos[1];jogos[1]=c;
  }
  return 1;
}

static uint32_t pe1_campeao(int ano)
{
  br_row_t anual[18];pe1_chave chave;
  uint32_t campeao=0;
  if (!pe1_dados(ano,anual,&chave)) return 0;
  if (chave.certificado) return chave.certificado;
  return pe1_resultado(ano,54,1,&campeao,NULL)?campeao:0;
}

__declspec(dllexport) int fl26_swiss_pe1_fechamento(int ano,uint32_t* ids,int cap)
{
  if (!ids || cap<18 || !pe1_ativo()) return 0;
  br_row_t anual[18];pe1_chave chave;
  uint32_t campeao,vice,eliminados[2];
  if (!pe1_dados(ano,anual,&chave) || !pe1_resultado(ano,54,1,&campeao,&vice) ||
      (chave.n && !pe1_resultado(ano,52,chave.n,NULL,eliminados))) return 0;
  int n=0;
  if (chave.certificado) ids[n++]=chave.certificado>>14;
  ids[n++]=campeao>>14;ids[n++]=vice>>14;
  if (chave.n==2 && pe1_posicao(anual,eliminados[0])>pe1_posicao(anual,eliminados[1])) {
    uint32_t x=eliminados[0];eliminados[0]=eliminados[1];eliminados[1]=x;
  }
  for (unsigned i=0;i<chave.n;i++) ids[n++]=eliminados[i]>>14;
  for (unsigned i=0;i<18;i++) {
    uint32_t t=anual[i].club>>14;int tem=0;
    for (int j=0;j<n;j++) tem|=ids[j]==t;
    if (!tem) ids[n++]=t;
  }
  return n;
}

static void pe1_agendar(int ano,int hoje,uint8_t kind,uint32_t* campo,unsigned n,int ida,int volta,int limite)
{
  if (hoje<ida-3 || hoje>limite) return;
  uint32_t flags[2];
  br_new_edition(PE1_CHAVE,&kind,1,ano,"Liga1 Perú");
  if (!br_round_legs(PE1_CHAVE,kind,ano,n,flags) || br_all_legs(flags,n,1)) return;
  orc_list(PE1_CHAVE,campo,2*n);
  brreg_schedule_dates(PE1_CHAVE,kind,campo,n,ano,hoje,ida,volta,limite,"Liga1 Perú",NULL);
}

static void pe1_tick(int ano,int hoje)
{
  if (ano<2026 || hoje<329 || !pe1_ativo()) return;
  br_row_t anual[18];pe1_chave chave;
  if (!pe1_dados(ano,anual,&chave)) return;
  uint32_t campeao=chave.certificado;
  if (campeao || pe1_resultado(ano,54,1,&campeao,NULL)) {
    const cupwin_t* salvo=cupwin_of(PE1_LIGA);
    int data=abs_day();
    if (!salvo || !retained_recent(data,salvo->day,40) || !same_club(salvo->club,campeao)) {
      caliente_registrar(PE1_LIGA,data,campeao);
      state_store();
    }
  }
  if (hoje>350) return;
  if (chave.n) pe1_agendar(ano,hoje,52,chave.semis,chave.n,332,337,340);
  if (hoje<340) return;
  uint32_t jogos[2];
  if (pe1_finalistas(ano,anual,&chave,jogos))
    pe1_agendar(ano,hoje,54,jogos,1,342,346,350);
}
