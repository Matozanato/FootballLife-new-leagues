#include "caliente_2026.h"

#define CALIENTE_CUP 543u
#define CALIENTE_RESULTADOS 0xfff8u
static const uint16_t caliente_regs[]={1567,2591};
static uint16_t caliente_registrando;

static int caliente_ativo(void)
{
  unsigned char* r=get_rec(caliente_regs[1]);
  return r && *(const uint32_t*)(r+0x80)==441;
}

static int caliente_proprio(uint16_t r)
{
  return (r==CALIENTE_CUP || r==caliente_regs[0] || r==caliente_regs[1]) && caliente_ativo();
}

static unsigned caliente_ranking(const uint32_t* inscritos,uint32_t c)
{
  unsigned i=0;
  while (i<34 && !same_club(inscritos[i],c)) i++;
  return i;
}

static int caliente_campos(int ano,uint32_t* campo)
{
  for (unsigned i=0;i<34;i++) campo[i]=canon_club(caliente_ids[i]<<14);
  if (ano==2026) return 1;
  unsigned char *elite=get_rec(226),*baixo=get_rec(344);
  if (!elite || !baixo || rec_count(elite)!=18 || rec_count(baixo)!=18) return 0;
  const uint32_t *a=rec_clubs(elite),*b=rec_clubs(baixo);
  /* shortcut: conserva os postos da edição de referência até a publicação
     dos potes. Vagas livres recebem primeiro quem figura na divisão da vaga. */
  for (unsigned i=0;i<34;i++) {
    if (has_club(a,18,campo[i]) || has_club(b,18,campo[i])) continue;
    const uint32_t* origem=i<18?a:b;
    unsigned j=0;
    while (j<18 && ((origem[j]>>14)==78702 || has_club(campo,34,origem[j]))) j++;
    if (j==18) return 0;
    campo[i]=canon_club(origem[j]);
  }
  for (unsigned i=0;i<18;i++) {
    if (has_club(campo,34,a[i])) continue;
    unsigned j=0;
    while (j<34 && has_club(a,18,campo[j])) j++;
    if (j==34) return 0;
    campo[j]=canon_club(a[i]);
  }
  unsigned elite_count[10]={0};
  for (unsigned g=0;g<10;g++) {
    for (unsigned i=0;i<caliente_tamanhos[g];i++) elite_count[g]+=has_club(a,18,campo[caliente_grupos[g][i]])!=0;
  }
  for (unsigned g=0;g<10;g++) {
    if (elite_count[g] && elite_count[g]!=caliente_tamanhos[g]) continue;
    int busca_elite=!elite_count[g];
    unsigned outro=0;
    while (outro<10 && (outro==g || (busca_elite?elite_count[outro]:caliente_tamanhos[outro]-elite_count[outro])<2)) outro++;
    if (outro==10) return 0;
    unsigned j=0;
    while (j<caliente_tamanhos[outro] && !!has_club(a,18,campo[caliente_grupos[outro][j]])!=busca_elite) j++;
    if (j==caliente_tamanhos[outro]) return 0;
    uint32_t *x=campo+caliente_grupos[g][0],*y=campo+caliente_grupos[outro][j],temp=*x;
    *x=*y;*y=temp;
    if (busca_elite) {elite_count[g]++;elite_count[outro]--;}
    else {elite_count[g]--;elite_count[outro]++;}
  }
  return 1;
}

static void caliente_listar(uint16_t r,const uint32_t* lista)
{
  caliente_registrando=r;
  orc_list(r,lista,17);
  start_stage(0,r);
  struct {uint16_t *b,*e,*c;} args={&r,&r+1,&r+1};
  ((regall_fn)(uintptr_t)(g_base+REGALL_RVA))(0,&args);
  run_flush();
  caliente_registrando=0;
}

static int caliente_montar(int ano,const uint32_t* campo,int abrir)
{
  for (unsigned p=0;p<2;p++) {
    uint16_t rid=caliente_regs[p];
    uint32_t grade[67]={rid,17|BRGRID_TRAILING_BYE,3,21},lista[17];
    for (unsigned j=0;j<21;j++) {
      const uint8_t* ref=caliente_grade[p][j];
      grade[4+3*j]=ref[0];grade[5+3*j]=campo[ref[1]]>>14;grade[6+3*j]=campo[ref[2]]>>14;
    }
    unsigned n=0;
    for (unsigned g=5*p;g<5*p+5;g++)
      for (unsigned j=0;j<caliente_tamanhos[g];j++) lista[n++]=campo[caliente_grupos[g][j]];
    if (n!=17 || fl26_swiss_brgrid(grade,67)!=21) return 0;
    if (abrir && !br_reg_matches(rid,ano,NULL)) caliente_listar(rid,lista);
  }
  return 1;
}

typedef struct {br_row_t geral; int pts,sg,gf; unsigned ranking;} caliente_linha;
static int caliente_ordem(const void* a,const void* b)
{
  const caliente_linha *x=a,*y=b;
  if (x->geral.pts!=y->geral.pts) return y->geral.pts-x->geral.pts;
  if (x->pts!=y->pts) return y->pts-x->pts;
  if (x->sg!=y->sg) return y->sg-x->sg;
  if (x->gf!=y->gf) return y->gf-x->gf;
  int dif=ven_cmp(&x->geral,&y->geral);
  /* shortcut: o jogo não oferece a súmula da LFPP ao leitor de partidas. */
  return dif?dif:(int)x->ranking-(int)y->ranking;
}

static int caliente_tabelas(int ano,const uint32_t* campo,caliente_linha tabelas[10][4])
{
  for (unsigned h=0;h<2;h++) {
    ven_scores_t j;
    br_row_t linhas[17];
    if (!ven_table(caliente_regs[h],ano,0,linhas,17,&j)) return 0;
    for (unsigned g=5*h;g<5*h+5;g++) {
      unsigned n=caliente_tamanhos[g];
      caliente_linha* tab=tabelas[g];
      for (unsigned i=0;i<n;i++) {
        unsigned idx=caliente_grupos[g][i],x=0;
        while (x<17 && !same_club(campo[idx],linhas[x].club)) x++;
        if (x==17) return 0;
        tab[i]=(caliente_linha){.geral=linhas[x],.ranking=idx};
      }
      for (unsigned a=0;a<n;a++)for (unsigned b=0;b<n;b++) {
        if (a==b || tab[a].geral.pts!=tab[b].geral.pts) continue;
        unsigned x=tab[a].geral.pos,y=tab[b].geral.pos;
        int gf=j.gf[x][y],ga=j.ga[x][y];
        if (gf<0) {gf=j.ga[y][x];ga=j.gf[y][x];}
        if (gf<0) return 0;
        tab[a].pts+=gf>ga?3:gf==ga;
        tab[a].sg+=gf-ga;tab[a].gf+=gf;
      }
      qsort(tab,n,sizeof *tab,caliente_ordem);
    }
  }
  return 1;
}

static void caliente_oitavas(caliente_linha t[10][4],uint32_t* jogos)
{
  unsigned curtos[]={1,2,3,6,7,8};
  for (unsigned i=1;i<6;i++)for (unsigned j=i;j &&
       (ven_cmp(&t[curtos[j]][1].geral,&t[curtos[j-1]][1].geral)<0 ||
       (!ven_cmp(&t[curtos[j]][1].geral,&t[curtos[j-1]][1].geral) &&
        t[curtos[j]][1].ranking<t[curtos[j-1]][1].ranking));j--) {
    unsigned x=curtos[j];curtos[j]=curtos[j-1];curtos[j-1]=x;
  }
  unsigned a=curtos[0],b=curtos[1];
  unsigned prioridade[]={0,1,2,3,0,0,5,6,4,0};
  if ((a>5 && b<5) || (a<5 && b<5 && a<b) || (a>5 && b>5 && prioridade[a]>prioridade[b])) {
    unsigned x=a;a=b;b=x;
  }
  unsigned refs[][4]={{0,0,a,1},{1,0,2,0},{3,0,0,1},{8,0,9,1},{9,0,b,1},{4,0,6,0},{5,0,4,1},{7,0,5,1}};
  for (unsigned i=0;i<8;i++) {
    unsigned* s=refs[i];
    caliente_linha *x=&t[s[0]][s[1]],*y=&t[s[2]][s[3]];
    unsigned muda=s[1]==s[3] && x->ranking>y->ranking;
    jogos[2*i+muda]=x->geral.club;jogos[2*i+1-muda]=y->geral.club;
  }
}

static int caliente_resultado(int ano,uint8_t kind,unsigned duelos,int voltas,uint32_t* vence,uint32_t* perde)
{
  brreg_t cfg={.cup=CALIENTE_CUP,.year=ano};
  brreg_phase_t etapa={.count=duelos,.second=voltas};
  return brreg_kind_results(&cfg,kind,&etapa,vence,perde);
}

static uint32_t caliente_campeao(int ano)
{
  uint32_t campeao=0;
  return caliente_resultado(ano,54,1,0,&campeao,NULL)?campeao:0;
}

static void caliente_registrar(uint16_t reg,int dia,uint32_t clube)
{
  cupwin_t* salvo=cupwin_of(reg);
  if (!salvo && g_ncupwin<CUPWIN_MAX) salvo=&g_cupwin[g_ncupwin++];
  if (salvo) *salvo=(cupwin_t){.reg=reg,.day=dia,.club=clube};
}

static void caliente_reter(int ano,uint32_t campeao,uint32_t vice)
{
  int dia=abs_day();
  uint16_t chave=CALIENTE_RESULTADOS+2*(ano&1);
  const cupwin_t *c=cupwin_of(chave),*v=cupwin_of(chave+1);
  if (c && v && c->day==v->day && retained_recent(dia,c->day,30) &&
      same_club(c->club,campeao) && same_club(v->club,vice)) return;
  caliente_registrar(CALIENTE_CUP,dia,campeao);
  caliente_registrar(chave,dia,campeao);
  caliente_registrar(chave+1,dia,vice);
  state_store();
}

static void caliente_agendar(uint8_t kind,uint32_t* campo,unsigned n,int ano,int hoje,int ida,int volta,int limite,
                             const uint16_t dias[][2])
{
  uint32_t flags[2];
  if (hoje<ida-3 || hoje>limite) return;
  br_new_edition(CALIENTE_CUP,&kind,1,ano,"Copa Caliente");
  if (!br_round_legs(CALIENTE_CUP,kind,ano,n,flags) || br_all_legs(flags,n,volta!=0)) return;
  orc_list(CALIENTE_CUP,campo,2*n);
  brreg_schedule_dates(CALIENTE_CUP,kind,campo,n,ano,hoje,ida,volta,limite,"Copa Caliente",dias);
}

static void caliente_trocar(uint32_t* a)
{
  uint32_t c=a[0];a[0]=a[1];a[1]=c;
}

static void caliente_quartas(const uint32_t* clubes,uint32_t* campo)
{
  unsigned mandos[34]={0};
  for (unsigned h=0;h<2;h++)for (unsigned i=0;i<21;i++) mandos[caliente_grade[h][i][1]]++;
  unsigned char* rd=ko_round(CALIENTE_CUP,50);
  for (unsigned i=0;i<8;i++) {
    unsigned rank=caliente_ranking(clubes,ko_slot(rd,i)[0]);
    if (rank<34) mandos[rank]++;
  }
  for (unsigned i=0;i<8;i+=2) {
    unsigned a=caliente_ranking(clubes,campo[i]),b=caliente_ranking(clubes,campo[i+1]);
    if (a<34 && b<34 && (mandos[a]>mandos[b] || (mandos[a]==mandos[b] && a>b))) caliente_trocar(campo+i);
  }
}

__declspec(dllexport) int fl26_swiss_caliente_premios(int ano,uint32_t* out,int n)
{
  if (!out || n<2 || !caliente_ativo()) return 0;
  uint32_t campeao,vice;
  if (!caliente_resultado(ano,54,1,0,&campeao,&vice)) {
    int edicao_atual=orc_cal_year();
    if (ano!=edicao_atual-1 && ano!=edicao_atual) return 0;
    uint16_t chave=CALIENTE_RESULTADOS+2*(ano&1);
    const cupwin_t *c=cupwin_of(chave),*v=cupwin_of(chave+1);
    int inicio=abs_day()-today()-365*(edicao_atual-ano);
    if (!c || !v || c->day!=v->day || c->day<inicio || c->day>=inicio+365) return 0;
    campeao=c->club;vice=v->club;
  }
  out[0]=campeao>>14;out[1]=vice>>14;
  return 2;
}

/* Art. 9.2. A cada leitura, parte dos pontos obtidos em partidas. */
static void caliente_bonus(br_row_t* tabela,unsigned n,int ano)
{
  uint32_t premios[2];
  if (ano<=2026 || !fl26_swiss_caliente_premios(ano-1,premios,2)) return;
  for (unsigned i=0;i<n;i++)for (unsigned p=0;p<2;p++)
    if ((tabela[i].club>>14)==premios[p]) tabela[i].pts+=2-p;
}

static void caliente_tick(int ano,int hoje)
{
  if (ano<2026 || hoje<158 || !caliente_ativo()) return;
  uint32_t campeao,vice;
  if (hoje>=318 && caliente_resultado(ano,54,1,0,&campeao,&vice)) {
    if (hoje<=345) caliente_reter(ano,campeao,vice);
    return;
  }
  if (hoje>323) return;
  uint32_t campo[34],jogos[16];
  if (!caliente_campos(ano,campo) || !caliente_montar(ano,campo,hoje<=161)) return;
  if (hoje>=186 && hoje<=196) {
    caliente_linha tabelas[10][4];
    if (caliente_tabelas(ano,campo,tabelas)) {
      caliente_oitavas(tabelas,jogos);
      caliente_agendar(50,jogos,8,ano,hoje,189,0,196,caliente_datas_oitavas);
    }
  }
  if (hoje>=233 && hoje<=243 && caliente_resultado(ano,50,8,0,jogos,NULL)) {
    caliente_quartas(campo,jogos);
    caliente_agendar(51,jogos,4,ano,hoje,236,0,243,caliente_datas_quartas);
  }
  if (hoje>=266 && hoje<=283 && caliente_resultado(ano,51,4,0,jogos,NULL)) {
    for (unsigned i=0;i<4;i+=2)
      if (caliente_ranking(campo,jogos[i])<caliente_ranking(campo,jogos[i+1])) caliente_trocar(jogos+i);
    caliente_agendar(52,jogos,2,ano,hoje,269,273,283,caliente_datas_semis);
  }
  if (hoje>=315 && caliente_resultado(ano,52,2,1,jogos,NULL)) {
    if (caliente_ranking(campo,jogos[0])>caliente_ranking(campo,jogos[1])) caliente_trocar(jogos);
    caliente_agendar(54,jogos,1,ano,hoje,318,0,323,NULL);
  }
}
