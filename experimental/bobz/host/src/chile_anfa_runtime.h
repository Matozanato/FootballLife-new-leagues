#include "chile_anfa_2026.h"

#define ANFA_A 325u
#define ANFA_B 427u
#define ANFA_A_CHAVE 1349u
#define ANFA_B_TITULO 1451u
#define ANFA_B_NORTE 2475u
#define ANFA_B_SUL 3499u
static const uint16_t anfa_desempates[]={4523,5547};

static int anfa_ativa(void)
{
  const unsigned char* a=get_rec(ANFA_A_CHAVE);
  const unsigned char* b=get_rec(anfa_desempates[1]);
  return a && b && *(const uint32_t*)(a+0x80)==205 && *(const uint32_t*)(b+0x80)==542;
}

#include "chile_inscricoes_swiss.h"

static int anfa_proprio(uint16_t r)
{
  return (r==1349 || r==1451 || r==2475 || r==3499 || r==4523 || r==5547) && anfa_ativa();
}

static int anfa_cmp_a(const void* a,const void* b)
{
  const ch_row *x=a,*y=b;
  if (x->pts!=y->pts) return y->pts-x->pts;
  if (x->gd!=y->gd) return y->gd-x->gd;
  if (x->gf!=y->gf) return y->gf-x->gf;
  if (x->w!=y->w) return y->w-x->w;
  return y->away-x->away;
}

static int anfa_cmp_b(const void* a,const void* b)
{
  const ch_row *x=a,*y=b;
  if (x->pts!=y->pts) return y->pts-x->pts;
  if (x->w!=y->w) return y->w-x->w;
  if (x->gd!=y->gd) return y->gd-x->gd;
  return (x->gf-x->gd)-(y->gf-y->gd);
}

static int anfa_a_tabela(int ano,ch_row* t)
{
  unsigned char* reg=get_rec(ANFA_A);
  if (!reg) return 0;
  unsigned n=rec_count(reg);
  if ((n<14 || n>16) || !ch_table(ANFA_A,ano,NULL,n,t,0)) return 0;
  qsort(t,n,sizeof *t,anfa_cmp_a);
  desempate_sorteio(t,n,sizeof *t,anfa_cmp_a,ano);

  return (int)n;
}

static int anfa_b_campos(uint32_t times[2][14])
{
  unsigned char* rec=get_rec(ANFA_B);
  if (!rec || rec_count(rec)!=28) return 0;
  uint32_t nova[28];
  if (anfa_b_abertura(orc_cal_year(),nova)) {
    for (unsigned i=0;i<28;i++) if (!has_club(rec_clubs(rec),28,nova[i]<<14)) return 0;
    memcpy(times,nova,sizeof nova);return 1;
  }
  const brgrid_t* grade=NULL;
  for (int i=0;i<brgrid_count;i++) if (brgrid[i].reg==ANFA_B && brgrid[i].clubs==28) grade=brgrid+i;
  unsigned slots[32];
  if (!grade || !brgrid_slots(grade,rec_clubs(rec),slots)) return 0;
  for (unsigned g=0;g<2;g++) for (unsigned i=0;i<14;i++) {
    unsigned j=0;while(j<28 && grade->ids[j]!=anfa_b_2026[g][i]) j++;
    if (j==28) return 0;
    times[g][i]=rec_clubs(rec)[slots[j]]>>14;
  }
  return 1;
}

static int anfa_b_tabela(int ano,const uint32_t* times,ch_row* t)
{
  if (!ch_table(ANFA_B,ano,times,14,t,0)) return 0;
  qsort(t,14,sizeof *t,anfa_cmp_b);
  desempate_sorteio(t,14,sizeof *t,anfa_cmp_b,ano);
  return 1;
}

static void anfa_trocar(ch_row* a,ch_row* b)
{
  ch_row t=*a;*a=*b;*b=t;
}

static int anfa_resolver_b(int ano,int hoje,unsigned g,ch_row* t,unsigned pos)
{
  if (t[pos-1].pts!=t[pos].pts) return 1;

  if ((pos>1 && t[pos-2].pts==t[pos].pts) || t[pos+1].pts==t[pos].pts) {
    static int dito[2][13];
    if (dito[g][pos]!=ano) {
      dito[g][pos]=ano;
      logf("fl26swiss: ANFA Tercera B %d, grupo %u -- 3 ou mais igualados em pontos na posicao %u: ordem da tabela e "
           "sorteio, sem partido (G-35)",ano,g+1,pos+1);
    }
    return 1;
  }
  unsigned kind=pos==12?53:49+pos;
  uint16_t r=anfa_desempates[g];uint32_t vence;
  if (chcup_edicao(r,kind,ano,1,0,&vence,NULL)) {
    if (vence>>14==t[pos].club) anfa_trocar(t+pos-1,t+pos);
    return vence>>14==t[pos-1].club;
  }
  uint32_t par[]={t[pos-1].club<<14,t[pos].club<<14};
  const uint16_t dia[][2]={{g==1 && pos==3?300:286,0}};
  chcup_agendar(r,kind,ano,hoje,par,1,dia,dia[0][0],303);
  return 0;
}

static int anfa_a_sementes(int ano,int hoje,ch_row* t,int n)
{
  uint32_t vence;

  if (t[0].pts==t[1].pts && t[0].pts!=t[2].pts) {
    if (!chcup_edicao(ANFA_A_CHAVE,50,ano,1,0,&vence,NULL)) {
      uint32_t jogos[]={t[0].club<<14,t[1].club<<14};
      static const uint16_t dia[][2]={{293,0}};
      chcup_agendar(ANFA_A_CHAVE,50,ano,hoje,jogos,1,dia,293,302);
      return 0;
    }
    if (vence>>14==t[1].club) anfa_trocar(t,t+1);
    if (vence>>14!=t[0].club) return 0;
  }
  if (t[n-3].pts==t[n-2].pts && t[n-4].pts!=t[n-2].pts && t[n-3].pts!=t[n-1].pts) {
    if (!chcup_edicao(ANFA_A_CHAVE,51,ano,1,0,&vence,NULL)) {
      uint32_t jogos[]={t[n-3].club<<14,t[n-2].club<<14};
      static const uint16_t dia[][2]={{294,0}};
      chcup_agendar(ANFA_A_CHAVE,51,ano,hoje,jogos,1,dia,294,302);
      return 0;
    }
    if (vence>>14==t[n-2].club) anfa_trocar(t+n-3,t+n-2);
    if (vence>>14!=t[n-3].club) return 0;
  }
  return 1;
}

static void anfa_tick(int ano,int dia)
{
  if (ano<2026 || dia<283 || !anfa_ativa()) return;
  uint32_t campos[2][14],up[2]={0},bye[2]={0},partida[4];
  ch_row b[2][14],a[16];int n=anfa_a_tabela(ano,a);
  if (n && !anfa_a_sementes(ano,dia,a,n)) n=0;
  if (n) {

    uint32_t jogos[]={a[4].club<<14,a[1].club<<14,a[3].club<<14,a[2].club<<14};
    static const uint16_t semis[][2]={{296,304},{296,303}},final[][2]={{317,0}};
    chcup_agendar(ANFA_A_CHAVE,52,ano,dia,jogos,2,semis,296,308);
    if (chcup_edicao(ANFA_A_CHAVE,52,ano,2,1,partida,NULL))
      chcup_agendar(ANFA_A_CHAVE,54,ano,dia,partida,1,final,317,322);
  }
  if (!anfa_b_campos(campos) || !anfa_b_tabela(ano,campos[0],b[0]) || !anfa_b_tabela(ano,campos[1],b[1])) return;
  int pronto[2][4];static const unsigned cortes[]={1,2,3,12};
  for (unsigned g=0;g<2;g++) for (unsigned i=0;i<4;i++) pronto[g][i]=anfa_resolver_b(ano,dia,g,b[g],cortes[i]);
  if (pronto[0][0] && pronto[1][0]) {
    uint32_t jogos[]={b[0][0].club<<14,b[1][0].club<<14};
    static const uint16_t datas[][2]={{296,303}};
    chcup_agendar(ANFA_B_TITULO,54,ano,dia,jogos,1,datas,296,309);
  }
  const uint16_t rids[]={ANFA_B_NORTE,ANFA_B_SUL};
  static const uint16_t mando[][2]={{289,296},{304,310}};
  for (unsigned g=0;g<2;g++) {
    if (chcup_edicao(rids[g],51,ano,1,1,up+g,bye+g)) continue;
    if (!pronto[g][0] || !pronto[g][1] || !pronto[g][2] || !pronto[g^1][0] || !pronto[g^1][1]) continue;
    uint32_t jogos[]={b[g][2].club<<14,b[g^1][1].club<<14};
    chcup_agendar(rids[g],51,ano,dia,jogos,1,mando+g,mando[g][0],mando[g][1]+5);
  }
  if (n && bye[0] && bye[1]) {
    uint32_t jogos[]={bye[0],a[n-4].club<<14,bye[1],a[n-3].club<<14};
    static const uint16_t datas[][2]={{317,324},{317,324}};
    chcup_agendar(ANFA_A_CHAVE,53,ano,dia,jogos,2,datas,317,331);
  }
  uint32_t campeao_a,campeao_b,retidos[2],perderam[2];
  if (!n || !up[0] || !up[1] || !pronto[0][3] || !pronto[1][3] ||
      !chcup_edicao(ANFA_A_CHAVE,54,ano,1,0,&campeao_a,NULL) ||
      !chcup_edicao(ANFA_B_TITULO,54,ano,1,1,&campeao_b,NULL) ||
      !chcup_edicao(ANFA_A_CHAVE,53,ano,2,1,retidos,perderam)) return;
  uint32_t mov_a[]={a[0].club,campeao_a>>14,a[n-2].club,a[n-1].club,
                    retidos[0]>>14,retidos[1]>>14,perderam[0]>>14,perderam[1]>>14};
  uint32_t mov_b[]={b[0][0].club,b[1][0].club,up[0]>>14,up[1]>>14,
                    b[0][12].club,b[0][13].club,b[1][12].club,b[1][13].club,campeao_b>>14};
  chsc_reter(ANFA_A_CHAVE,mov_a,8);chsc_reter(ANFA_B_TITULO,mov_b,9);
}

__declspec(dllexport) int fl26_swiss_anfa_movimentos(int ano,uint32_t* out,int cap)
{
  if (!anfa_ativa()) return -1;
  if (!out || cap<17 || orc_cal_year()!=ano+1) return 0;
  if (fl26_swiss_kept_table(ANFA_A_CHAVE,100,out,8)!=8 ||
      fl26_swiss_kept_table(ANFA_B_TITULO,100,out+8,9)!=9) return 0;
  return 17;
}
