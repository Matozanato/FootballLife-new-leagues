#ifndef BR_KIND_KO
#define BR_KIND_KO 46u
#endif
#include "copa_auf_2026.h"

#define AUCUP 544u
#define AUCUP_G 1568u
#define AUCUP_C 2592u
#define AUCUP_AM 3616u
#define AU_PRE_C 65528u
#define AU_PRE_D 65527u
static uint16_t aucup_registrando;

static int aucup_ativa(void)
{
  const unsigned char* r=get_rec(AUCUP_G);
  return r && *(const uint32_t*)(r+0x80)==442;
}

static int aucup_propria(uint16_t r)
{
  return (r==AUCUP || r==AUCUP_G || r==AUCUP_C || r==AUCUP_AM) && aucup_ativa();
}

static void aucup_listar(const uint32_t* times,int ano)
{
  br_rodadas_nova_edicao(AUCUP_G,ano,"Copa AUF");
  aucup_registrando=AUCUP_G;orc_list(AUCUP_G,times,24);
  start_stage(0,AUCUP_G);
  uint16_t rid=AUCUP_G;
  struct {uint16_t *b,*e,*c;} args={&rid,&rid+1,&rid+1};
  ((regall_fn)(uintptr_t)(g_base+REGALL_RVA))(0,&args);
  run_flush();aucup_registrando=0;
}

static int aucup_primeira_roda(uint16_t rid,int ano,co_row_t* t,unsigned n)
{
  const unsigned char* r=get_rec(rid);
  if (!r || rec_count((unsigned char*)r)!=n) return 0;
  for (unsigned i=0;i<n;i++) t[i]=(co_row_t){.club=rec_clubs((unsigned char*)r)[i]};
  const unsigned char* jogos[16][16]={{0}};
  uint32_t cap;const unsigned char* ms=br_matches(&cap);
  for (uint32_t i=0;ms && i<cap;i++) {
    const unsigned char* m=ms+(size_t)i*MATCH_STRIDE;
    const uint16_t id=*(const uint16_t*)m;
    if (id==0xffff || *(const uint16_t*)(m+4)!=rid || *(const uint16_t*)(m+8)!=ano || m[6]>=BR_KIND_KO) continue;
    unsigned h=0,v=0;
    while (h<n && (t[h].club>>14)!=(*(const uint32_t*)(m+0x14)>>14)) h++;
    while (v<n && (t[v].club>>14)!=(*(const uint32_t*)(m+0x18)>>14)) v++;
    if (h==n || v==n || h==v) continue;
    const unsigned char** anterior=&jogos[h<v?h:v][h<v?v:h];
    if (!*anterior || row_day(m)<row_day(*anterior)) *anterior=m;
  }
  for (unsigned h=0;h<n;h++) for (unsigned v=h+1;v<n;v++) {
    const unsigned char* m=jogos[h][v];
    if (!m || !(m[7]&0x40)) return 0;
    unsigned a=t[h].club>>14==*(const uint32_t*)(m+0x14)>>14?h:v;
    unsigned b=a==h?v:h;
    co_add(t+a,m[0x1c],m[0x1f],0);co_add(t+b,m[0x1f],m[0x1c],1);
  }
  qsort(t,n,sizeof *t,co_cmp);return 1;
}

static void aucup_sortear(uint32_t* t,unsigned n,unsigned* seed)
{
  for (unsigned i=n-1;i;i--) {
    unsigned k=br_verde_sorteio(seed)%(i+1);uint32_t club=t[i];t[i]=t[k];t[k]=club;
  }
}

static int aucup_campo(int ano,uint32_t* t)
{
  if (ano==2026) {
    for (unsigned i=0;i<24;i++) t[i]=canon_club(aucup_prof[i]<<14);
    return 1;
  }
  co_row_t a[16],b[14];
  if (!aucup_primeira_roda(227,ano,a,16) || !aucup_primeira_roda(345,ano,b,14)) return 0;
  uint32_t potes[4][6]={{0}},outros[16];
  unsigned n=0,k=0;
  for (unsigned i=0;i<16;i++) {
    uint32_t c=a[i].club;
    if (c>>14==140129) potes[0][0]=c;
    else if (c>>14==140458) potes[0][1]=c;
    else outros[n++]=c;
  }

  if (!potes[0][0]) potes[0][0]=outros[k++];
  if (!potes[0][1]) potes[0][1]=outros[k++];
  potes[0][2]=outros[k++];potes[0][3]=outros[k++];
  for (unsigned j=0;j<12;j++) potes[1+j/6][j%6]=outros[k++];
  if (k!=n) return 0;
  potes[0][4]=b[0].club;potes[0][5]=b[1].club;
  for (unsigned i=0;i<6;i++) potes[3][i]=b[i+2].club;
  unsigned seed=(unsigned)ano*443u+544u;
  for (unsigned p=0;p<4;p++) aucup_sortear(potes[p],6,&seed);
  for (unsigned g=0;g<6;g++) for (unsigned p=0;p<4;p++) t[4*g+p]=potes[p][g];
  return 1;
}

static int aucup_grade(const uint32_t* t)
{
  uint32_t v[112]={AUCUP_G,24,3,36};
  for (unsigned i=0;i<36;i++) {
    v[4+3*i]=aucup_grade_base[i][0];
    v[5+3*i]=t[aucup_grade_base[i][1]]>>14;
    v[6+3*i]=t[aucup_grade_base[i][2]]>>14;
  }
  return fl26_swiss_brgrid(v,112)==36;
}

static int aucup_cmp(const void* x,const void* y)
{
  const co_row_t *a=x,*b=y;
  if (a->points!=b->points) return b->points-a->points;
  if (a->gf-a->ga!=b->gf-b->ga) return (b->gf-b->ga)-(a->gf-a->ga);
  return b->gf-a->gf;
}

static int aucup_tabelas(int ano,const uint32_t* t,co_row_t g[6][4],int completo)
{
  uint32_t n;const unsigned char* ms=br_matches(&n);
  unsigned total=0,ajuste=0;uint32_t pares[24]={0};
  for (unsigned i=0;i<24;i++) g[i/4][i%4]=(co_row_t){.club=t[i]};
  for (uint32_t i=0;ms && i<n;i++) {
    const unsigned char* m=ms+(size_t)i*MATCH_STRIDE;
    if (*(const uint16_t*)m==0xffff || *(const uint16_t*)(m+4)!=AUCUP_G || *(const uint16_t*)(m+8)!=ano) continue;
    unsigned h=0,v=0;
    while (h<24 && (t[h]>>14)!=(*(const uint32_t*)(m+0x14)>>14)) h++;
    while (v<24 && (t[v]>>14)!=(*(const uint32_t*)(m+0x18)>>14)) v++;
    if (h==24 || v==24 || h==v || h/4!=v/4 || pares[h]&(1u<<v)) return 0;
    pares[h]|=1u<<v;pares[v]|=1u<<h;
    if (!(m[7]&0x40)) continue;
    unsigned p=m[0x1c],q=m[0x1f];
    co_add(&g[h/4][h%4],p,q,0);co_add(&g[v/4][v%4],q,p,1);total++;
    if (ano==2026 && t[h]>>14==140924 && t[v]>>14==140888 && p==4 && q==1) {
      g[h/4][h%4].points-=3;g[v/4][v%4].points+=3;ajuste++;
    }
  }
  if ((completo && total!=36) || ajuste>1) return 0;
  for (unsigned i=0;i<6;i++) {
    qsort(g[i],4,sizeof *g[i],aucup_cmp);
    if (completo) desempate_sorteio(g[i],4,sizeof *g[i],aucup_cmp,ano);
  }
  return 1;
}

static int aucup_vagas(int ano,const uint32_t* t,uint32_t* prof)
{
  co_row_t g[6][4],terceiros[6];
  if (!aucup_tabelas(ano,t,g,1)) return 0;
  for (unsigned i=0;i<6;i++) {
    prof[2*i]=g[i][0].club;prof[2*i+1]=g[i][1].club;terceiros[i]=g[i][2];
  }
  qsort(terceiros,6,sizeof *terceiros,aucup_cmp);
  desempate_sorteio(terceiros,6,sizeof *terceiros,aucup_cmp,ano);
  for (unsigned i=0;i<4;i++) prof[12+i]=terceiros[i].club;
  return 1;
}

static void aucup_classificacoes(int ano)
{
  for (int i=0;i<brreg_count;i++) {
    brreg_t config=brreg[i];config.year=ano;
    int c=config.league==AUF_C_FINAL,d=config.league==AUF_DIV_D;
    if (!c && !d) continue;
    br_row_t grupos[BRREG_GROUPS][BRREG_GROUP_SIZE],rank[BRREG_GROUP_SIZE];
    int n=brreg_tables(&config,ano,grupos,rank);
    if ((c && n!=18) || (d && (n<8 || n>12))) continue;
    unsigned todo=1;
    for (int j=0;j<n;j++) todo&=rank[j].played==n-1;
    if (!todo) continue;
    uint32_t clubes[18];
    for (int j=0;j<n;j++) clubes[j]=rank[j].club>>14;
    chsc_reter(c?AU_PRE_C:AU_PRE_D,clubes,(unsigned)n);
  }
}

static int aucup_pre_c(int ano,uint32_t* c)
{
  if (ano==2026) {
    for (unsigned i=0;i<8;i++) c[i]=canon_club(aucup_c_2026[i]<<14);
    return 1;
  }
  uint32_t posse[32],prev[18],semi[2],fora[2];
  unsigned char* r=get_rec(AUF_C_INICIAL);
  unsigned n=r?rec_count(r):0;
  if (n<28 || n>32 || !apf_copa_campo(AUF_C_INICIAL,n,posse) ||
      fl26_swiss_kept_table(AU_PRE_C,365,prev,18)!=18) return 0;
  for (int i=0;i<brreg_count;i++) {
    brreg_t conf=brreg[i];conf.year=ano;
    if (conf.league!=AUF_C_INICIAL || !brreg_results(&conf,0,semi,fora)) continue;
    uint32_t atual[]={semi[0],semi[1],fora[0],fora[1]};
    unsigned q=0;
    for (unsigned j=0;j<18 && q<4;j++) {
      uint32_t t=canon_club(prev[j]<<14);
      if (has_club(posse,n,t) && !has_club(atual,4,t)) {c[2*q]=atual[q];c[2*q+1]=t;q++;}
    }
    return q==4;
  }
  return 0;
}

static int aucup_amador(int ano,uint32_t* c,const uint32_t* da_c)
{
  memcpy(c,da_c,4*sizeof *c);
  if (ano==2026) {
    for (unsigned i=0;i<12;i++) c[4+i]=canon_club(aucup_outras[i]<<14);
    return 1;
  }
  uint32_t pos_d[12],atuais[12],ofi[10];
  int n=fl26_swiss_kept_table(AU_PRE_D,365,pos_d,12);
  const unsigned char* r=get_rec(AUF_DIV_D);
  if (n<8 || !r || rec_count((unsigned char*)r)<8 || rec_count((unsigned char*)r)>12 ||
      fl26_swiss_ofi_qualificados(OFI_A,ano,ofi,10)!=10) return 0;
  unsigned membros=rec_count((unsigned char*)r);
  memcpy(atuais,rec_clubs((unsigned char*)r),membros*sizeof *atuais);
  unsigned q=4;
  for (int j=0;j<n && q<6;j++)
    if (has_club(atuais,membros,pos_d[j]<<14)) c[q++]=canon_club(pos_d[j]<<14);
  if (q!=6) return 0;
  for (unsigned j=0;j<10;j++) c[q++]=canon_club(ofi[j]<<14);
  return 1;
}

static void aucup_parear(uint32_t* field,unsigned n,const uint32_t* ref,int ano,unsigned etapa)
{
  int manter=ano==2026;
  for (unsigned i=0;i<n && manter;i++) manter=has_club(field,n,ref[i]<<14);
  if (manter) {
    for (unsigned i=0;i<n;i++) field[i]=canon_club(ref[i]<<14);
  } else {
    unsigned seed=(unsigned)ano*2387u+etapa;
    aucup_sortear(field,n,&seed);
  }
}

static void aucup_tick(int ano,int hoje)
{
  if (ano<2026 || hoje<220 || !aucup_ativa()) return;
  if (hoje>=330) aucup_classificacoes(ano);
  uint32_t grupos[24],prof[16],c[8],am[16],am_c[4],prof_up[8],am_up[8],oit[16],q[8],s[4],f[2];
  if (aucup_campo(ano,grupos)) {
    if (hoje>=232 && hoje<250 && !br_reg_matches(AUCUP_G,ano,NULL) && aucup_grade(grupos)) aucup_listar(grupos,ano);
    if (aucup_vagas(ano,grupos,prof)) {
      aucup_parear(prof,16,aucup_c_prof,ano,1);
      chcup_agendar(AUCUP,50,ano,hoje,prof,8,aucup_d_prof,279,303);
    }
  }
  if (aucup_pre_c(ano,c)) {
    chcup_agendar(AUCUP_C,50,ano,hoje,c,4,aucup_d_c,242,264);
    if (chcup_edicao(AUCUP_C,50,ano,4,0,am_c,NULL) && aucup_amador(ano,am,am_c)) {
      aucup_parear(am,16,aucup_c_am,ano,2);
      chcup_agendar(AUCUP_AM,50,ano,hoje,am,8,aucup_d_am,269,298);
    }
  }
  if (!chcup_edicao(AUCUP,50,ano,8,0,prof_up,NULL) || !chcup_edicao(AUCUP_AM,50,ano,8,0,am_up,NULL)) return;
  int historico=ano==2026;
  for (unsigned i=0;i<8 && historico;i++)
    historico=has_club(am_up,8,aucup_c_o[2*i]<<14) && has_club(prof_up,8,aucup_c_o[2*i+1]<<14);
  if (!historico) {
    unsigned seed=(unsigned)ano*1031u+544u;
    aucup_sortear(prof_up,8,&seed);aucup_sortear(am_up,8,&seed);
  }
  for (unsigned i=0;i<8;i++) {
    oit[2*i]=historico?canon_club(aucup_c_o[2*i]<<14):am_up[i];
    oit[2*i+1]=historico?canon_club(aucup_c_o[2*i+1]<<14):prof_up[i];
  }
  chcup_agendar(AUCUP,51,ano,hoje,oit,8,aucup_d_o,300,313);
  uint32_t wins[8];
  if (!chcup_edicao(AUCUP,51,ano,8,0,wins,NULL)) return;
  for (unsigned i=0;i<8;i++) q[i]=wins[aucup_q_pos[i]];
  for (unsigned i=0;i<8;i+=2) if (has_club(am_up,8,q[i+1]) && !has_club(am_up,8,q[i])) {
    uint32_t tmp=q[i];q[i]=q[i+1];q[i+1]=tmp;
  }
  chcup_agendar(AUCUP,52,ano,hoje,q,4,aucup_d_q,312,319);
  if (!chcup_edicao(AUCUP,52,ano,4,0,wins,NULL)) return;
  for (unsigned i=0;i<4;i++) s[i]=wins[aucup_s_pos[i]];
  chcup_agendar(AUCUP,53,ano,hoje,s,2,aucup_d_s,329,337);
  if (!chcup_edicao(AUCUP,53,ano,2,0,f,NULL)) return;
  chcup_agendar(AUCUP,54,ano,hoje,f,1,aucup_d_f,338,350);
  uint32_t premios[2];
  if (chcup_edicao(AUCUP,54,ano,1,0,premios,premios+1)) {
    premios[0]>>=14;premios[1]>>=14;chsc_reter(AUCUP,premios,2);
  }
}

static uint32_t aucup_campeao(int ano)
{
  uint32_t c;
  return chcup_edicao(AUCUP,54,ano,1,0,&c,NULL)?c:0;
}

__declspec(dllexport) int fl26_swiss_aucup_fechamento(int ano,uint32_t* times,int cap)
{
  if (!aucup_ativa() || !times || cap<2 || orc_cal_year()!=ano+1) return 0;
  return fl26_swiss_kept_table(AUCUP,100,times,2);
}
