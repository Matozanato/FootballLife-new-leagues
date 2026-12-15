#define PC_LIGA 56320u
#define PC_CHAVE 57344u

static int pc_config(const brreg_t* config)
{
  return config->league==PC_LIGA && config->cup==PC_CHAVE;
}

static int pc_compara(const br_row_t* a,const br_row_t* b)
{
  if (a->pts!=b->pts) return a->pts-b->pts;
  if (a->gd!=b->gd) return a->gd-b->gd;
  return a->gf-b->gf;
}

static void pc_ordena_grupo(br_row_t* g,unsigned n)
{
  for (unsigned i=1;i<n;i++) for (unsigned j=i;j>0 && pc_compara(&g[j],&g[j-1])>0;j--) {
    br_row_t a=g[j];g[j]=g[j-1];g[j-1]=a;
  }
}

static unsigned pc_pos(const br_row_t g[BRREG_GROUPS][BRREG_GROUP_SIZE],uint32_t clube,unsigned* zona)
{
  for (unsigned z=0;z<2;z++) for (unsigned p=0;p<14;p++)
    if (same_club(g[z][p].club,clube)) {*zona=z;return p;}
  return 14;
}

static int pc_melhor(const br_row_t g[BRREG_GROUPS][BRREG_GROUP_SIZE],uint32_t alto,uint32_t a,uint32_t b)
{
  if (alto && (same_club(a,alto) || same_club(b,alto))) return same_club(a,alto)?1:-1;
  unsigned za=0,zb=0,pa=pc_pos(g,a,&za),pb=pc_pos(g,b,&zb);
  if (pa>=14 || pb>=14) return 0;
  if (pa!=pb) return (int)pb-(int)pa;
  return pc_compara(&g[za][pa],&g[zb][pb]);
}

static int pc_mando(const br_row_t g[BRREG_GROUPS][BRREG_GROUP_SIZE],uint32_t melhor,
                    uint32_t a,uint32_t b,uint32_t* out)
{
  int cmp=pc_melhor(g,melhor,a,b);
  if (!cmp) return 0;
  out[0]=cmp>0?b:a;
  out[1]=cmp>0?a:b;
  return 1;
}

static int pc_series(const brreg_t* config,unsigned fase,
                     const br_row_t g[BRREG_GROUPS][BRREG_GROUP_SIZE],
                     const uint32_t* previous,uint32_t* jogos)
{
  if (!fase) {
    for (unsigned z=0;z<2;z++) for (unsigned i=0;i<=7;i++)
      if (g[z][i].played!=32) return 0;
    unsigned n=0;
    for (unsigned p=1;p<=3;p++) for (unsigned z=0;z<2;z++) {
      jogos[n++]=g[1-z][7-p].club;
      jogos[n++]=g[z][p].club;
    }
    return pc_mando(g,0,g[0][0].club,g[1][0].club,jogos+12);
  }
  if (fase==1) {
    for (unsigned i=0;i<3;i++)
      if (!pc_mando(g,0,previous[i],previous[5-i],jogos+2*i)) return 0;
    return 1;
  }
  uint32_t perdedores[7];
  if (!brreg_results(config,0,NULL,perdedores)) return 0;
  uint32_t vice=perdedores[6];
  if (fase==2) {
    uint32_t fila[3]={previous[0],previous[1],previous[2]};
    for (unsigned i=1;i<3;i++) for (unsigned j=i;j>0;j--) {
      int cmp=pc_melhor(g,0,fila[j],fila[j-1]);
      if (!cmp) return 0;
      if (cmp<0) break;
      uint32_t t=fila[j];fila[j]=fila[j-1];fila[j-1]=t;
    }
    jogos[0]=fila[2];jogos[1]=vice;jogos[2]=fila[1];jogos[3]=fila[0];
    return 1;
  }
  return pc_mando(g,vice,previous[0],previous[1],jogos);
}

__declspec(dllexport) int fl26_swiss_pc_promovidos(int year,uint32_t* ids,int cap)
{
  if (!ids || cap<2) return 0;
  for (int i=0;i<brreg_count;i++) {
    const brreg_t* c=brreg+i;
    if (!pc_config(c) || !brreg_in_year(c,year)) continue;
    brreg_t edicao=*c;
    edicao.year=(uint16_t)year;
    uint32_t w[7],reduzido;
    if (!brreg_results(&edicao,0,w,NULL) || !brreg_results(&edicao,3,&reduzido,NULL) ||
        same_club(w[6],reduzido)) return 0;
    ids[0]=w[6]>>14;
    ids[1]=reduzido>>14;
    return 2;
  }
  return 0;
}

#define PB_DESCENSO_RID 2383u
#define PB_DESCENSO_KIND 54u
#define PB_DESCENSO_MOTOR 1

static int pb_descenso_ativo(void)
{
  const unsigned char* rec=get_rec(PB_DESCENSO_RID);
  return rec && *(const uint32_t*)(rec+0x80)==220;
}

static int pb_descenso_regra_partida(uint16_t id)
{
  if (!pe_lamb_motor_ativo || !id || id==0xffff || !pb_descenso_ativo()) return 0;
  const int ano=orc_cal_year();
  const unsigned char* m=ko_match(id);
  return ano>=2026 && m && *(const uint16_t*)m==id && *(const uint16_t*)(m+8)==ano &&
         *(const uint16_t*)(m+4)==PB_DESCENSO_RID && m[6]==PB_DESCENSO_KIND &&
         (m[7]&0x3f)==0x20;
}

static int pb_descenso_dia(const unsigned char* partida)
{
  unsigned mes=partida[10], dia=partida[11];
  if (!mes || mes>12 || !dia) return -1;
  unsigned inicio=MONTH0[mes-1], fim=mes<12?MONTH0[mes]:365;
  return inicio+dia<=fim?(int)(inicio+dia-1):-1;
}

#include "primera_b_turno.h"
#include "primera_b_turno_agenda.h"

static int pb_descensos_campo(int ano,int hoje,uint32_t descem[2],uint32_t empate[2],int* ultima)
{
  unsigned char* rec=get_rec(METRO_LIGA);
  uint32_t count=0;
  const unsigned char* matches=br_matches(&count);
  br_row_t tabela[METRO_MAX];
  unsigned n=rec?rec_count(rec):0;
  if (!n || !metro_order(matches,count,ano,rec_clubs(rec),n,tabela)) return 0;
  descem[1]=tabela[n-1].club>>14;
  if (tabela[n-3].pts!=tabela[n-2].pts) {
    descem[0]=tabela[n-2].club>>14;
    return 2;
  }
  *ultima=-1;
  for (uint32_t i=0;i<count;i++) {
    const unsigned char* m=matches+(size_t)i*MATCH_STRIDE;
    if (*(const uint16_t*)m==0xffff || *(const uint16_t*)(m+4)!=METRO_LIGA ||
        *(const uint16_t*)(m+8)!=ano) continue;
    int dia=pb_descenso_dia(m);
    if (dia<0) return 0;
    if (dia>*ultima) *ultima=dia;
  }
  if (*ultima<0) return 0;
  unsigned ini=n-3,fim=n-1;
  while (ini && tabela[ini-1].pts==tabela[n-3].pts) ini--;
  while (fim<n && tabela[fim].pts==tabela[n-3].pts) fim++;
  if (fim-ini>2)
  {
    if (hoje>=0) pb_turno_agendar(ano,hoje,*ultima,tabela+ini,fim-ini,matches,count);
    return pb_turno_classificar(ano,matches,count,tabela+ini,fim-ini,n-2-ini,*ultima,descem)?2:0;
  }
  empate[0]=tabela[n-3].club;
  empate[1]=tabela[n-2].club;
  if ((empate[0]>>14)>(empate[1]>>14)) {
    uint32_t temp=empate[0];empate[0]=empate[1];empate[1]=temp;
  }
  return 1;
}

static void chcup_agendar(uint16_t,uint8_t,int,int,uint32_t*,unsigned,const uint16_t[][2],int,int);
__declspec(dllexport) int fl26_swiss_pb_descensos(int,uint32_t*,int);

static int pb_descenso_retido(const final_t* f,int ano)
{
  return f && f->club[0] && f->club[1] && f->club[0]!=f->club[1] &&
         ((f->n==3 && f->club[2]==(uint32_t)ano) || (f->n==2 && f->day/365==ano));
}

static void pb_descenso_tick(int ano,int hoje)
{
  if (ano<2026 || !pb_descenso_ativo()) return;
  final_t* fechado=final_of(PB_DESCENSO_RID);
  if (pb_descenso_retido(fechado,ano)) return;
  uint32_t descem[2],empate[2];int ultima;
  int situacao=pb_descensos_campo(ano,hoje,descem,empate,&ultima);
  if (situacao==2 || (situacao==1 && br_reg_matches(PB_DESCENSO_RID,ano,NULL) &&
                     fl26_swiss_pb_descensos(ano,descem,2)==2)) {
    if (!fechado) fechado=final_new(PB_DESCENSO_RID);
    if (fechado) {

      *fechado=(final_t){.reg=PB_DESCENSO_RID,.n=3,.day=abs_day()};
      memcpy(fechado->club,descem,sizeof descem);
      fechado->club[2]=(uint32_t)ano;
      state_store();
    }
    return;
  }
  if (situacao!=1 || hoje<ultima || hoje>=ultima+2 || ultima+2>=365) return;

  const uint16_t datas[][2]={{(uint16_t)(ultima+2),0}};
  chcup_agendar(PB_DESCENSO_RID,PB_DESCENSO_KIND,ano,hoje+1,empate,1,datas,ultima+2,ultima+2);
}

__declspec(dllexport) int fl26_swiss_pb_descensos(int ano,uint32_t* ids,int cap)
{
  if (!ids || cap<2 || ano<2026) return 0;
  if (pb_descenso_ativo()) {

    const final_t* f=final_of(PB_DESCENSO_RID);
    if (pb_descenso_retido(f,ano)) {
      memcpy(ids,f->club,2*sizeof *ids);
      return 2;
    }
    if (!br_reg_matches(METRO_LIGA,ano,NULL)) return 0;
  }
  uint32_t descem[2],empate[2];int ultima;
  int situacao=pb_descensos_campo(ano,-1,descem,empate,&ultima);
  if (!situacao) return 0;
  if (situacao==1) {
    if (!pb_descenso_ativo() ||
        !br_round_complete(PB_DESCENSO_RID,PB_DESCENSO_KIND,ano,1,0)) return 0;
    unsigned char* round=ko_round(PB_DESCENSO_RID,PB_DESCENSO_KIND);
    if (ko_slots(round)!=1) return 0;
    const uint32_t* slot=ko_slot(round,0);
    const uint16_t* jogos=(const uint16_t*)(slot+2);
    const unsigned char* m=ko_slot_match(round,0,0);
    uint32_t vencedor;
    if (!m || m[6]!=PB_DESCENSO_KIND || jogos[1]!=0xffff) return 0;
    uint32_t a=*(const uint32_t*)(m+0x14),b=*(const uint32_t*)(m+0x18);
    if (!((same_club(a,empate[0]) && same_club(b,empate[1])) ||
          (same_club(a,empate[1]) && same_club(b,empate[0])))) return 0;
    int dia=pb_descenso_dia(m);
    if (dia<=ultima || dia>ultima+2 || !brreg_score_winner(slot,&vencedor)) return 0;
    descem[0]=(same_club(a,vencedor)?b:a)>>14;
  }
  memcpy(ids,descem,sizeof descem);
  return 2;
}
