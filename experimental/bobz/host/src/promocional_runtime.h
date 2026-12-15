#include "promocional_dados.h"

#define PA_CID 842u
#define PA_A 63000u
#define PA_B 63001u
#define PA_KO 64024u

static int pa_ativa(void)
{
  const unsigned char* r=get_rec(PA_KO);
  return r && *(const uint32_t*)(r+0x80)==PA_CID;
}

static int pa_cmp(const co_row_t* a,const co_row_t* b)
{
  if (a->points!=b->points) return b->points-a->points;
  if (a->gf-a->ga!=b->gf-b->ga) return (b->gf-b->ga)-(a->gf-a->ga);
  return b->gf-a->gf;
}

static int pa_mini(fa_row* t,unsigned n,const int16_t gols[10][10],int fronteira)
{
  if (n<2) return 1;
  co_row_t m[10]={0};
  for (unsigned i=0;i<n;i++) {
    m[i].last=t[i].seed;
    for (unsigned j=0;j<n;j++) if (i!=j) {
      unsigned a=gols[t[i].seed][t[j].seed],b=gols[t[j].seed][t[i].seed];
      co_add(m+i,a>>7,a&127,0);co_add(m+i,b&127,b>>7,1);
    }
    for (unsigned k=i;k && pa_cmp(m+k-1,m+k)>0;k--) {
      co_row_t x=m[k];m[k]=m[k-1];m[k-1]=x;
    }
  }
  if (!pa_cmp(m,m+n-1)) {
    if (!fronteira) return 1;

    int ano=orc_cal_year();
    for (unsigned i=1;i<n;i++)
      for (unsigned k=i;k && pe2_sorteio(t[k].placar.club,ano)<pe2_sorteio(t[k-1].placar.club,ano);k--) {
        fa_row x=t[k];t[k]=t[k-1];t[k-1]=x;
      }
    static int dito;
    if (dito!=ano) { dito=ano; logf("fl26swiss: Promocional %d -- igualdade total na fronteira: ordem por sorteio (G-35)",ano); }
    return 1;
  }
  fa_row ordenadas[10];
  for (unsigned i=0;i<n;i++) for (unsigned j=0;j<n;j++) if(t[j].seed==m[i].last) ordenadas[i]=t[j];
  memcpy(t,ordenadas,n*sizeof *t);
  for (unsigned i=0,j;i<n;i=j) {
    for (j=i+1;j<n && !pa_cmp(m+i,m+j);j++) {}
    if (!pa_mini(t+i,j-i,gols,fronteira)) return 0;
  }
  return 1;
}

static int pa_tabela(uint16_t rid,int ano,fa_row* t)
{
  unsigned char* r=get_rec(rid);
  unsigned n=r?rec_count(r):0;
  int16_t gols[10][10];
  if (n<7 || n>9 || !fa_ler(rid,ano,n,2,t,gols)) return 0;
  for (unsigned i=1;i<n;i++) for (unsigned k=i;k && pa_cmp(&t[k-1].placar,&t[k].placar)>0;k--) {
    fa_row x=t[k];t[k]=t[k-1];t[k-1]=x;
  }
  for (unsigned i=0,j;i<n;i=j) {
    for (j=i+1;j<n && !pa_cmp(&t[i].placar,&t[j].placar);j++) {}
    if (!pa_mini(t+i,j-i,gols,i<4)) return 0;
  }
  return n;
}

static int pa_melhor(const fa_row t[2][10],uint32_t a,uint32_t b)
{
  const co_row_t *x=NULL,*y=NULL;
  for (unsigned p=0;p<4;p++) {
    for (unsigned z=0;z<2;z++) {
      if (same_club(t[z][p].placar.club,a)) x=&t[z][p].placar;
      if (same_club(t[z][p].placar.club,b)) y=&t[z][p].placar;
    }
    if (!!x!=!!y) return x?1:-1;
    if (x && y) break;
  }
  if (!x || !y) return 0;
  int p=x->points*y->games-y->points*x->games;
  if (p) return p;
  int s=(x->gf-x->ga)-(y->gf-y->ga);
  if (s) return s;
  if (x->gf!=y->gf) return x->gf-y->gf;

  unsigned ka=pe2_sorteio(a,orc_cal_year()),kb=pe2_sorteio(b,orc_cal_year());
  return ka<kb?1:ka>kb?-1:0;
}

static int pa_mando(const fa_row t[2][10],uint32_t a,uint32_t b,uint32_t* out)
{
  int d=pa_melhor(t,a,b);
  if (!d) return 0;
  out[0]=d>0?b:a;out[1]=d>0?a:b;
  return 1;
}

static int pa_c_ultimos(int ano,uint32_t* campo)
{
  for (int i=0;i<brreg_count;i++) if(pc_config(brreg+i) && brreg_in_year(brreg+i,ano)) {
    br_row_t g[BRREG_GROUPS][BRREG_GROUP_SIZE],geral[BRREG_GROUP_SIZE];
    if (brreg_tables(brreg+i,ano,g,geral)!=28) return 0;
    for (unsigned z=0;z<2;z++) {
      pc_ordena_grupo(g[z],14);
      if(g[z][13].played!=32) return 0;

      static int dito[2];
      if(g[z][13].pts==g[z][12].pts && dito[z]!=ano) {
        dito[z]=ano;
        logf("fl26swiss: Promocional %d -- Primera C zona %u: ultimo e penultimo iguais em pontos, jogo-desempate "
             "(art. 111) nao modelado: ordem da tabela e sorteio (G-35)",ano,z+1);
      }
      campo[z]=g[z][13].club;
    }
    return 1;
  }
  return 0;
}

static void pa_reter(uint32_t v[6])
{
  const final_t* k=final_of(PA_KO);
  v[5]=0;
  if (k && k->n>=5 && retained_recent(abs_day(),k->day,450))
    v[5]=k->n>=6 && !memcmp(k->club,v,5*sizeof *v)?k->club[5]:k->club[1];
  if (v[5]==v[1]) v[5]=0;
  chsc_reter(PA_KO,v,6);
}

static void pa_tick(int ano,int hoje)
{
  if (ano<2026 || hoje<250 || !pa_ativa()) return;
  fa_row t[2][10];
  if (!pa_tabela(PA_A,ano,t[0]) || !pa_tabela(PA_B,ano,t[1])) return;
  uint32_t f[6],ganha[3],campeao,vice,repescado,pc,queda;
  if (!pa_mando(t,t[0][0].placar.club,t[1][0].placar.club,f)) return;
  int decidiu=ce_fase(PA_KO,50,ano,hoje,f,1,pa_datas_final,&campeao,&vice);
  f[0]=t[1][3].placar.club;f[1]=t[0][1].placar.club;
  f[2]=t[0][3].placar.club;f[3]=t[1][1].placar.club;
  if (!pa_mando(t,t[0][2].placar.club,t[1][2].placar.club,f+4)) return;
  if (!ce_fase(PA_KO,51,ano,hoje,f,3,pa_datas_primeira,ganha,NULL) || !decidiu) return;
  for (unsigned i=1;i<3;i++) for (unsigned k=i;k;k--) {
    int d=pa_melhor(t,ganha[k],ganha[k-1]);if(!d)return;if(d<0)break;
    uint32_t x=ganha[k];ganha[k]=ganha[k-1];ganha[k-1]=x;
  }
  f[0]=ganha[2];f[1]=vice;f[2]=ganha[1];f[3]=ganha[0];
  if (!ce_fase(PA_KO,52,ano,hoje,f,2,pa_datas_semis,ganha,NULL)) return;
  if (same_club(ganha[0],vice)) {f[0]=ganha[1];f[1]=ganha[0];}
  else if (!pa_mando(t,ganha[0],ganha[1],f)) return;
  int reduzido=ce_fase(PA_KO,53,ano,hoje,f,1,pa_datas_reduzido,&repescado,NULL);
  if (!pa_c_ultimos(ano,f) || !ce_fase(PA_KO,55,ano,hoje,f,1,pa_datas_permanencia,&pc,&queda) || !reduzido) return;
  f[0]=repescado;f[1]=pc;
  chcup_agendar(PA_KO,54,ano,hoje,f,1,pa_datas_promocao,pa_datas_promocao[0][0],pa_datas_promocao[0][1]+8);
  brreg_t c={.cup=PA_KO,.year=ano};brreg_phase_t e={.count=1,.second=1,.flags=BRREG_POINTS|BRREG_AGGREGATE};
  if (!brreg_kind_results(&c,54,&e,ganha,NULL)) return;
  uint32_t v[]={campeao>>14,queda>>14,pc>>14,repescado>>14,ganha[0]>>14,0};
  pa_reter(v);
}

__declspec(dllexport) int fl26_swiss_promocional_fechamento(int ano,uint32_t* out,int cap)
{
  if (!out || cap<5 || !pa_ativa() || orc_cal_year()!=ano+1) return 0;
  return fl26_swiss_kept_table(PA_KO,100,out,cap<6?5:6);
}
