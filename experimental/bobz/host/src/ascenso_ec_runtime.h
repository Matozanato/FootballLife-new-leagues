#ifndef BR_KIND_KO
#define BR_KIND_KO 46u
#endif
#include "ascenso_ec_dados.h"

#define ASC_EC_CID 840u
#define ASC_EC_A 62991u
#define ASC_EC_FINAL 62994u
#define ASC_EC_PICHINCHA_STATE 65508u
static const unsigned asc_ec_pichincha_pos[]={8,34,38,6};
static uint16_t asc_ec_registrando;

static int asc_ec_ativo(void)
{
  const unsigned char* r=get_rec(ASC_EC_FINAL);
  return r && *(const uint32_t*)(r+0x80)==ASC_EC_CID;
}

static int asc_ec_proprio(uint16_t r){return r>=ASC_EC_A && r<=ASC_EC_FINAL && asc_ec_ativo();}

static void asc_ec_listar(uint16_t r,const uint32_t* campo,unsigned n)
{
  asc_ec_registrando=r;
  orc_list(r,campo,n);
  br_rodadas_nova_edicao(r,orc_cal_year(),"ascenso_ec_runtime");
  start_stage(0,r);
  struct {uint16_t *b,*e,*c;} args={&r,&r+1,&r+1};
  ((regall_fn)(uintptr_t)(g_base+REGALL_RVA))(0,&args);
  run_flush();
  asc_ec_registrando=0;
}

static int asc_ec_grade(unsigned fase,const uint32_t* t)
{
  unsigned j=asc_ec_jogos[fase],n=asc_ec_larguras[fase];
  uint32_t v[4+3*120]={ASC_EC_A+fase,n|BRGRID_RETURN,fase<2?10:6,j};
  const uint8_t (*m)[3]=asc_ec_grades[fase];
  for (unsigned i=0;i<j;i++) {
    v[4+3*i]=m[i][0];v[5+3*i]=t[m[i][1]]>>14;v[6+3*i]=t[m[i][2]]>>14;
  }
  return fl26_swiss_brgrid(v,4+3*j)==(int)j;
}

static int asc_ec_campo_pichincha(unsigned f,int ano,const uint32_t* pichincha,uint32_t* out)
{
  if (f>=2) return 0;
  unsigned char* r=get_rec(ASC_EC_A+f);
  unsigned n=asc_ec_larguras[f];
  if (!r) return 0;
  int salvo=rec_count(r)==n && *(const uint16_t*)(r+0x2fc)==ano && br_reg_matches(ASC_EC_A+f,ano,NULL);
  unsigned char* elite=get_rec(224);
  unsigned char* b=get_rec(341);
  uint32_t nivel[28],referencia[24],virada[4];unsigned ativos=0;
  int recuperada=ano>2026 && fl26_swiss_kept_table(ASC_EC_A+f,420,referencia,24)==24;
  if (!recuperada) memcpy(referencia,asc_ec_inscritos[f],sizeof referencia);
  if (pichincha) for (unsigned i=0;i<4;i++)
    if (asc_ec_pichincha_pos[i]/24==f) referencia[asc_ec_pichincha_pos[i]%24]=pichincha[i];
  int tem_virada=ano>2026 && fl26_swiss_kept_table(ASC_EC_FINAL,355,virada,4)==4;
  if (ano>2026 && elite && b && rec_count(elite)==16 && rec_count(b)==12) {
    memcpy(nivel,rec_clubs(elite),16*sizeof *nivel);
    memcpy(nivel+16,rec_clubs(b),12*sizeof *nivel);ativos=28;
  }
  for (unsigned i=0;i<n;i++) {
    uint32_t id=referencia[i],t=id<<14;
    if (ativos && has_club(nivel,ativos,t)) {
      unsigned k=0;
      if (!tem_virada) return 0;
      while (k<2 && virada[k]!=id) k++;
      if (k==2) return 0;
      t=virada[k+2]<<14;
      if (!(t>>14) || has_club(nivel,ativos,t)) return 0;
    }
    if (salvo && !has_club(rec_clubs(r),n,t)) return 0;
    if (has_club(out,i,t)) return 0;
    out[i]=canon_club(t);
  }
  return 1;
}

static int asc_ec_campo(unsigned f,int ano,uint32_t* out)
{
  const final_t* salvo=final_of(ASC_EC_PICHINCHA_STATE);
  const uint32_t* pichincha=salvo && salvo->n==5 && salvo->club[0]==(uint32_t)ano?salvo->club+1:NULL;
  return asc_ec_campo_pichincha(f,ano,pichincha,out);
}

__declspec(dllexport) int fl26_swiss_ascenso_ec_pichincha(const uint32_t* v,int n)
{
  if (!v || n!=5 || v[0]<2026 || v[0]!=(uint32_t)orc_cal_year() || !asc_ec_ativo()) return 0;
  int ano=(int)v[0];
  const final_t* existente=final_of(ASC_EC_PICHINCHA_STATE);
  if (existente && existente->n==5 && !memcmp(existente->club,v,5*sizeof *v)) return 4;
  if (br_reg_matches(ASC_EC_A,ano,NULL) || br_reg_matches(ASC_EC_A+1,ano,NULL)) return 0;
  uint32_t cap=0;
  const unsigned char* times=team_array(&cap);
  if (!times) return 0;
  for (unsigned i=1;i<5;i++) {
    if (!v[i] || v[i]>=0x3ffffu) return 0;
    uint32_t h=canon_club(v[i]<<14),row=h&0x3fffu;
    if (row>=cap || team_at(times,row)!=h) return 0;
    for (unsigned j=1;j<i;j++) if (v[i]==v[j]) return 0;
  }
  uint32_t campo[2][24];
  if (!asc_ec_campo_pichincha(0,ano,v+1,campo[0]) ||
      !asc_ec_campo_pichincha(1,ano,v+1,campo[1])) return 0;
  for (unsigned i=0;i<24;i++) if (has_club(campo[0],24,campo[1][i])) return 0;
  chsc_reter(ASC_EC_PICHINCHA_STATE,v,5);
  existente=final_of(ASC_EC_PICHINCHA_STATE);
  return existente && existente->n==5 && !memcmp(existente->club,v,5*sizeof *v)?4:0;
}

static int asc_ec_cmp(const br_row_t* a,const br_row_t* b)
{
  if (a->pts!=b->pts) return a->pts-b->pts;
  if (a->gd!=b->gd) return a->gd-b->gd;
  return a->gf-b->gf;
}

static int asc_ec_tabela(uint16_t rid,int ano,const uint32_t* t,unsigned n,unsigned corte,br_row_t* linhas)
{
  unsigned vistos[6]={0};int direto[6][6]={{0}};
  for (unsigned i=0;i<n;i++) linhas[i]=(br_row_t){.club=t[i],.pos=(int)i};
  uint32_t cap;
  const unsigned char* m=br_matches(&cap);
  for (unsigned i=0;m && i<cap;i++,m+=MATCH_STRIDE) {
    if (*(const uint16_t*)m==0xffff || *(const uint16_t*)(m+4)!=rid || *(const uint16_t*)(m+8)!=ano || m[6]>=BR_KIND_KO || !(m[7]&0x40)) continue;
    unsigned h=0,a=0;
    while (h<n && t[h]>>14!=*(const uint32_t*)(m+0x14)>>14) h++;
    while (a<n && t[a]>>14!=*(const uint32_t*)(m+0x18)>>14) a++;
    if (h==n && a==n) continue;
    if (h==n || a==n || h==a || vistos[h]&(1u<<a)) return 0;
    vistos[h]|=1u<<a;
    int x=m[0x1c],y=m[0x1f];br_row_t *c=linhas+h,*v=linhas+a;
    c->played++;c->pts+=3*(x>y)+(x==y);c->w+=x>y;c->gf+=x;c->gd+=x-y;
    v->played++;v->pts+=3*(x<y)+(x==y);v->w+=x<y;v->gf+=y;v->gd+=y-x;
    direto[h][a]+=3*(x>y)+(x==y);direto[a][h]+=3*(x<y)+(x==y);
  }
  for (unsigned i=0;i<n;i++) {
    if (corte && linhas[i].played!=(int)(2*(n-1))) return 0;
    for (unsigned j=i;j && asc_ec_cmp(linhas+j,linhas+j-1)>0;j--) {
      br_row_t tmp=linhas[j];linhas[j]=linhas[j-1];linhas[j-1]=tmp;
    }
  }
  if (!corte) return 1;
  for (unsigned lo=0;lo<n;) {
    unsigned hi=lo+1;
    while (hi<n && !asc_ec_cmp(linhas+lo,linhas+hi)) hi++;
    int pts[6]={0};
    for (unsigned i=lo;i<hi;i++) for (unsigned j=lo;j<hi;j++) pts[linhas[i].pos]+=direto[linhas[i].pos][linhas[j].pos];
    for (unsigned i=lo+1;i<hi;i++) for (unsigned j=i;j>lo && pts[linhas[j].pos]>pts[linhas[j-1].pos];j--) {
      br_row_t tmp=linhas[j];linhas[j]=linhas[j-1];linhas[j-1]=tmp;
    }

    for (unsigned i=lo+1;i<hi && i<=corte;i++) if (pts[linhas[i].pos]==pts[linhas[i-1].pos]) return 0;
    lo=hi;
  }
  return 1;
}

static int asc_ec_classificados(int ano,uint32_t* selecao)
{
  for (unsigned f=0;f<2;f++) {
    uint32_t times[24];
    if (!asc_ec_campo(f,ano,times)) return 0;
    for (unsigned g=0;g<4;g++) {
      br_row_t t[6];
      if (!asc_ec_tabela(ASC_EC_A+f,ano,times+6*g,6,2,t)) return 0;
      for (unsigned i=0;i<2;i++) selecao[8*f+2*g+i]=t[i].club;
    }
  }
  return 1;
}

static int asc_ec_quad(int ano,uint32_t* quad)
{
  uint32_t base[16];
  if (!asc_ec_classificados(ano,base)) return 0;
  for (unsigned i=0;i<16;i++) quad[i]=base[asc_ec_chaves[i]];
  return 1;
}

static int asc_ec_final(int ano,uint32_t* out)
{
  uint32_t campo[16];
  if (!asc_ec_quad(ano,campo)) return 0;
  for (unsigned g=0;g<4;g++) {
    br_row_t t[4];
    if (!asc_ec_tabela(ASC_EC_A+2,ano,campo+4*g,4,1,t)) return 0;
    out[g]=t[0].club;
  }
  return 1;
}

static int pich_abriu(int ano);

static void asc_ec_tick(int ano,int dia)
{
  if (ano<2026 || dia<asc_ec_primeiras[0]-3 || !asc_ec_ativo()) return;
  if (ano==2027 && pich_abriu(ano) && !br_reg_matches(ASC_EC_A,ano,NULL) &&
      !br_reg_matches(ASC_EC_A+1,ano,NULL)) {
    const final_t* pich=final_of(ASC_EC_PICHINCHA_STATE);
    if (!pich || pich->n!=5 || pich->club[0]!=(uint32_t)ano) return;
  }
  for (unsigned f=0;f<4;f++) {
    uint16_t r=ASC_EC_A+f;
    if (dia<asc_ec_primeiras[f]-3 || dia>asc_ec_primeiras[f] || br_reg_matches(r,ano,NULL)) continue;
    uint32_t t[24];
    int tem=f<2?asc_ec_campo(f,ano,t):f==2?asc_ec_quad(ano,t):asc_ec_final(ano,t);
    if (tem && asc_ec_grade(f,t) && get_rec(r)) {
      asc_ec_listar(r,t,asc_ec_larguras[f]);
      if (f<2) {
        uint32_t ids[24];for (unsigned i=0;i<24;i++)ids[i]=t[i]>>14;
        chsc_reter(r,ids,24);
      }
    }
  }
  uint32_t campo[4];br_row_t t[4];
  if (dia>=asc_ec_primeiras[3] && asc_ec_final(ano,campo) && asc_ec_tabela(ASC_EC_FINAL,ano,campo,4,2,t)) {
    uint32_t o[4]={t[0].club>>14,t[1].club>>14},b[12];uint8_t jogados[12];
    if (fl26_swiss_ec_table(341,ano,b,jogados,12)==12) {
      o[2]=b[11]>>14;o[3]=b[10]>>14;chsc_reter(ASC_EC_FINAL,o,4);
    } else if (fl26_swiss_kept_table(ASC_EC_FINAL,50,b,4)!=4) chsc_reter(ASC_EC_FINAL,o,2);
  }
}

__declspec(dllexport) int fl26_swiss_ascenso_ec_fechamento(int ano,uint32_t* out,int cap)
{
  int atual=orc_cal_year();
  if (!asc_ec_ativo() || !out || cap<2 || (atual!=ano+1 && (atual!=ano || today()<asc_ec_primeiras[3]))) return 0;
  return fl26_swiss_kept_table(ASC_EC_FINAL,50,out,cap>=4?4:2);
}
