#include "chile_segunda_2026.h"

#define CH3_BASE 339u
#define CH3_KO 5459u
static const uint16_t ch3_regs[]={1363,2387,3411,4435};
static uint16_t ch3_registrando;

static int ch3_ativo(void)
{
  const unsigned char* r=get_rec(CH3_KO);
  return r && *(const uint32_t*)(r+0x80)==225;
}

static int ch3_proprio(uint16_t r)
{
  return (r==CH3_BASE || r==CH3_KO || r==1363 || r==2387 || r==3411 || r==4435) && ch3_ativo();
}

static int ch3_zonas(uint32_t campo[2][7])
{
  unsigned char* r=get_rec(CH3_BASE);
  if (!r || rec_count(r)!=14) return 0;
  const uint32_t* vivos=rec_clubs(r);
  unsigned novos=0;
  uint32_t sobraram[14];
  for (unsigned i=0;i<14;i++) {
    if (!(vivos[i]>>14) || has_club(vivos,i,vivos[i])) return 0;
    if (!has_club(ch3_abertura[0],7,vivos[i]) && !has_club(ch3_abertura[1],7,vivos[i]))
      sobraram[novos++]=canon_club(vivos[i]);
  }
  unsigned usado=0;
  for (unsigned g=0;g<2;g++) for (unsigned i=0;i<7;i++) {
    uint32_t t=ch3_abertura[g][i];
    if (has_club(vivos,14,t)) campo[g][i]=canon_club(t);
    else if (usado<novos) campo[g][i]=sobraram[usado++];
    else return 0;
  }
  return usado==novos;
}

static int ch3_grade(unsigned g,const uint32_t* times)
{
  uint32_t a[4+3*42]={ch3_regs[g],7|BRGRID_RETURN|BRGRID_TRAILING_BYE,14,42};
  for (unsigned i=0;i<42;i++) {
    const uint8_t* m=ch3_calendario[g][i];
    a[4+3*i]=m[0];a[5+3*i]=times[m[1]]>>14;a[6+3*i]=times[m[2]]>>14;
  }
  return fl26_swiss_brgrid(a,4+3*42)==42;
}

static void ch3_listar(uint16_t reg,const uint32_t* times)
{
  ch3_registrando=reg;
  orc_list(reg,times,7);
  br_rodadas_nova_edicao(reg,orc_cal_year(),"chile_segunda_runtime");
  start_stage(0,reg);
  struct {uint16_t *b,*e,*c;} args={&reg,&reg+1,&reg+1};
  ((regall_fn)(uintptr_t)(g_base+REGALL_RVA))(0,&args);
  run_flush();
  ch3_registrando=0;
}

static int ch3_compara(const br_row_t* a,const br_row_t* b,const int* visitante)
{
  if (a->pts!=b->pts) return b->pts-a->pts;
  if (a->gd!=b->gd) return b->gd-a->gd;
  if (a->w!=b->w) return b->w-a->w;
  if (a->gf!=b->gf) return b->gf-a->gf;
  return visitante[b->pos]-visitante[a->pos];
}

static int ch3_tabela(unsigned g,int ano,br_row_t* t)
{
  unsigned char* rec=get_rec(ch3_regs[g]);
  if (!rec || rec_count(rec)!=7) return 0;
  int registrada=0;
  for (int i=0;i<brgrid_count;i++) registrada|=brgrid[i].reg==ch3_regs[g];

  if (!registrada && !ch3_grade(g,rec_clubs(rec))) return 0;
  ven_scores_t placares;
  if (!ven_table(ch3_regs[g],ano,0,t,7,&placares)) return 0;
  int fora[7]={0};
  for (unsigned i=0;i<7;i++) for (unsigned j=0;j<7;j++)
    if (placares.ga[j][i]>=0) fora[i]+=placares.ga[j][i];

  for (unsigned i=1;i<7;i++) for (unsigned j=i;j;j--) {
    int d=ch3_compara(t+j,t+j-1,fora);
    if (d>0 || (!d && pe2_sorteio(t[j].club,ano)>=pe2_sorteio(t[j-1].club,ano))) break;
    br_row_t r=t[j];t[j]=t[j-1];t[j-1]=r;
  }
  int sorteio=g<2 ? !ch3_compara(t+2,t+3,fora) || !ch3_compara(t+3,t+4,fora) :
              g==3 ? !ch3_compara(t+4,t+5,fora) :
              t[0].pts==t[1].pts && t[1].pts==t[2].pts && !ch3_compara(t+1,t+2,fora);
  static int dito[4]={-1,-1,-1,-1};
  if (sorteio && dito[g]!=ano) {
    dito[g]=ano;
    logf("fl26swiss: Segunda Chile %d, grupo %u (reg %u) -- igualdade total numa vaga, sem dado de disciplina: sorteio "
         "(E3)",ano,g,ch3_regs[g]);
  }
  return 1;
}

static int ch3_resultado(int ano,uint8_t kind,int duas,uint32_t* vence,uint32_t* perde)
{
  brreg_t config={.cup=CH3_KO,.year=ano};
  brreg_phase_t fase={.count=1,.second=duas};
  return brreg_kind_results(&config,kind,&fase,vence,perde);
}

static void ch3_agendar(int ano,int hoje,uint8_t kind,uint32_t* times,int ida,int volta,int limite)
{
  uint32_t flags[2];
  br_new_edition(CH3_KO,&kind,1,ano,"Segunda Chile");
  if (!br_round_legs(CH3_KO,kind,ano,1,flags) || br_all_legs(flags,1,volta!=0)) return;
  orc_list(CH3_KO,times,2);
  brreg_schedule(CH3_KO,kind,times,1,ano,hoje,ida,volta,limite,"Segunda Chile");
}

static uint32_t ch3_campeao(int ano)
{
  br_row_t t[7];uint32_t vence;
  if (!ch3_tabela(2,ano,t)) return 0;
  if (t[0].pts!=t[1].pts) return t[0].club;
  return ch3_resultado(ano,54,0,&vence,NULL)?vence:0;
}

static int ch3_movimentos(int ano,uint32_t* out)
{
  uint32_t vence=ch3_campeao(ano);br_row_t t[7];
  if (!vence || !ch3_tabela(3,ano,t)) return 0;
  out[0]=vence>>14;out[1]=t[5].club>>14;out[2]=t[6].club>>14;
  return 3;
}

__declspec(dllexport) int fl26_swiss_ch3_fechamento(int ano,uint32_t* out,int cap)
{
  if (!ch3_ativo()) return -1;
  if (!out || cap<3) return 0;
  if (orc_cal_year()==ano+1 && fl26_swiss_kept_table(CH3_BASE,75,out,cap)==3) return 3;
  return ch3_movimentos(ano,out);
}

static void ch3_tick(int ano,int hoje)
{
  if (ano<2026 || hoje<76 || !ch3_ativo()) return;
  if (hoje<=79) {
    uint32_t zonas[2][7];
    if (!ch3_zonas(zonas)) return;
    for (unsigned i=0;i<2;i++) if (!br_reg_matches(ch3_regs[i],ano,NULL) && ch3_grade(i,zonas[i]))
      ch3_listar(ch3_regs[i],zonas[i]);
  }
  if (hoje<202) return;
  if (hoje<=219) {
    br_row_t t[2][7];
    if (!ch3_tabela(0,ano,t[0]) || !ch3_tabela(1,ano,t[1])) return;
    uint32_t q[]={t[0][3].club,t[1][3].club};
    unsigned inverte=t[0][3].pts>t[1][3].pts;
    if (t[0][3].pts==t[1][3].pts)
      inverte=(((q[0]>>14)*31u+(q[1]>>14)+(unsigned)ano)*2654435761u)>>31;
    if (inverte) {uint32_t tmp=q[0];q[0]=q[1];q[1]=tmp;}
    ch3_agendar(ano,hoje,52,q,206,212,216);
    uint32_t vence,perde;
    if (!ch3_resultado(ano,52,1,&vence,&perde)) return;
    if (!has_club(q,2,vence) || !has_club(q,2,perde) || same_club(vence,perde)) return;
    uint32_t grupos[2][7];
    for (unsigned f=0;f<2;f++) {
      for (unsigned z=0;z<2;z++) for (unsigned i=0;i<3;i++) grupos[f][3*z+i]=t[z][4*f+i].club;
      grupos[f][6]=f?perde:vence;
      if (!br_reg_matches(ch3_regs[2+f],ano,NULL) && ch3_grade(2+f,grupos[f]))
        ch3_listar(ch3_regs[2+f],grupos[f]);
    }
  }
  if (hoje<332) return;
  br_row_t t[7];
  if (hoje<=352 && ch3_tabela(2,ano,t) && t[0].pts==t[1].pts) {
    uint32_t q[]={t[0].club,t[1].club};
    ch3_agendar(ano,hoje,54,q,338,0,352);
  }
  final_t* salvo=final_of(CH3_BASE);
  int agora=abs_day();
  if (salvo && salvo->n==3 && retained_recent(agora,salvo->day,40)) return;
  uint32_t movimentos[3];
  if (ch3_movimentos(ano,movimentos)==3) {
    if (!salvo) salvo=final_new(CH3_BASE);
    if (salvo) {
      *salvo=(final_t){.reg=CH3_BASE,.n=3,.day=agora};
      memcpy(salvo->club,movimentos,sizeof movimentos);
      state_store();
    }
  }
}
