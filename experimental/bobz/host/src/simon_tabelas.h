#define SIMON_CID 544u
#define SIMON_NACIONAL 12717u
#define SIMON_CHAVE 13741u
static const brreg_t simon_menu={.league=429,.ngroups=18};
static const brreg_t simon_final_menu={.league=12717,.ngroups=6};
#include "simon_edicao.h"

static int simon_field(uint32_t comp,const trfa_zone_t* grupos,unsigned n)
{
  if (comp!=SIMON_CID) return 0;
  for (unsigned i=0;i<n;) {
    uint16_t reg=grupos[i].reg;
    unsigned char* r=get_rec(reg);
    unsigned count=0;
    do count+=grupos[i++].count; while (i<n && grupos[i].reg==reg);
    if (!r || *(const uint32_t*)(r+0x80)!=comp || rec_count(r)!=count) return 0;
  }
  return 1;
}

static int simon_tables(const trfa_zone_t* grupos,unsigned n)
{
  trfa_table_t tabelas[18]={0};
  if (!trfa_read(tabelas,grupos,n,orc_cal_year())) return 0;
  for (unsigned z=0;z<n;z++) {
    unsigned count=grupos[z].count;
    br_row_t* linha=tabelas[z].rows;
    for (unsigned j=0;j<count;j++) {
      trfa_metric_t m=trfa_metric(tabelas+z,j,(1u<<count)-1u);
      linha[j].pts=m.p;linha[j].gd=m.gd;linha[j].gf=m.gf;
    }
    pc_ordena_grupo(linha,count);
    for (unsigned j=0;j<count;j++) {
      br_row_t* r=linha+j;
      int e=r->pts-3*r->w;
      br_group_rows[z][j]=(br_screen_row){r->club,j+1,r->played,r->pts,r->w,e,r->played-r->w-e,r->gf,r->gf-r->gd,r->gd};
    }
    br_group_view[z][0]=(unsigned char*)br_group_rows[z];
    br_group_view[z][1]=br_group_view[z][2]=(unsigned char*)(br_group_rows[z]+count);
  }
  return 1;
}

static int simon_q(unsigned reg)
{
  return reg>=3501 && reg<=11693 && (reg&1023)==429;
}

static int simon_quadrangulares(int ano,uint32_t* inscritos)
{
  int n=0;
  for (unsigned k=0;k<9;k++) {
    uint16_t reg=3501+1024*k;
    unsigned char* rec=get_rec(reg);
    int played=0;
    if (!rec || rec_count(rec)!=4 || br_reg_matches(reg,ano,&played)!=12 || played!=12) return 0;
    br_row_t tabela[4];
    for (unsigned i=0;i<4;i++) tabela[i]=(br_row_t){.club=rec_clubs(rec)[i]};
    br_count(tabela,4,&reg,1,ano,0,NULL,0,1);
    if (!pe2_ordem(tabela,4,&reg,1,ano)) return 0;
    inscritos[n++]=tabela[0].club;inscritos[n++]=tabela[1].club;
    if (k!=0 && k!=5 && k!=6) inscritos[n++]=tabela[2].club;
  }
  return n==24;
}

static void simon_tick(int ano,int dia)
{
  if (ano<2026 || dia<228 || dia>241 || !get_rec(SIMON_NACIONAL) || br_reg_matches(SIMON_NACIONAL,ano,NULL)) return;
  uint32_t clubes[24];
  if (!simon_quadrangulares(ano,clubes)) return;
  br_state_pool_registering=SIMON_NACIONAL;
  orc_list(SIMON_NACIONAL,clubes,24);
  br_rodadas_nova_edicao(SIMON_NACIONAL,orc_cal_year(),"simon_tabelas");
  start_stage(0,SIMON_NACIONAL);
  uint16_t rid=SIMON_NACIONAL;
  struct {uint16_t *b,*e,*c;} list={&rid,&rid+1,&rid+1};
  ((regall_fn)(uintptr_t)(g_base+REGALL_RVA))(0,&list);
  run_flush();
  br_state_pool_registering=0;
}

static int simon_sorteio(const br_row_t g[BRREG_GROUPS][BRREG_GROUP_SIZE],uint32_t* jogos)
{
  br_row_t segundos[6],terceiros[6];
  for (unsigned i=0;i<6;i++) {
    if (g[i][0].played!=6 || g[i][1].played!=6 || g[i][2].played!=6) return 0;
    segundos[i]=g[i][1];terceiros[i]=g[i][2];
  }
  pc_ordena_grupo(segundos,6);pc_ordena_grupo(terceiros,6);
  desempate_sorteio(segundos,6,sizeof *segundos,pc_q,orc_cal_year());
  desempate_sorteio(terceiros,6,sizeof *terceiros,pc_q,orc_cal_year());
  uint32_t pote[2][8];
  for (unsigned i=0;i<6;i++) pote[0][i]=g[i][0].club;
  for (unsigned i=0;i<2;i++) pote[0][6+i]=segundos[i].club;
  for (unsigned i=0;i<4;i++) { pote[1][i]=segundos[2+i].club;pote[1][4+i]=terceiros[i].club; }
  int historico=1;
  for (unsigned i=0;i<8;i++) for (unsigned p=0;p<2;p++) {
    unsigned j=0;
    while (j<8 && (pote[p][j]>>14)!=simon_chaves[0][2*i+1-p]) j++;
    if (j==8) historico=0;
  }
  if (historico) {
    for (unsigned i=0;i<8;i++) for (unsigned p=0;p<2;p++)
      for (unsigned j=0;j<8;j++) if ((pote[p][j]>>14)==simon_chaves[0][2*i+1-p]) jogos[2*i+1-p]=pote[p][j];
  } else {

    unsigned deslocamento=(unsigned)orc_cal_year()%8;
    for (unsigned i=0;i<8;i++) {jogos[2*i]=pote[1][(i+deslocamento)%8];jogos[2*i+1]=pote[0][i];}
  }
  return 1;
}

static int simon_pares(unsigned fase,const br_row_t g[BRREG_GROUPS][BRREG_GROUP_SIZE],const uint32_t* prev,uint32_t* out)
{
  if (!fase) return simon_sorteio(g,out);
  for (unsigned i=0;i<(8u>>fase);i++) {
    uint32_t a=prev[2*i],b=prev[2*i+1];
    if (!a || !b || same_club(a,b)) return 0;
    if ((b>>14)==simon_chaves[fase][2*i] && (a>>14)==simon_chaves[fase][2*i+1]) { uint32_t t=a;a=b;b=t; }
    out[2*i]=a;out[2*i+1]=b;
  }
  return 1;
}

__declspec(dllexport) int fl26_swiss_simon_finalistas(int ano,uint32_t* ids,int cap)
{
  if (!ids || cap<2) return 0;
  for (int i=0;i<brreg_count;i++) {
    brreg_t c=brreg[i];
    if (c.cup!=SIMON_CHAVE || !brreg_in_year(&c,ano)) continue;
    c.year=ano;
    uint32_t w,l;
    if (!brreg_results(&c,3,&w,&l)) return 0;
    ids[0]=w>>14;ids[1]=l>>14;
    return 2;
  }
  return 0;
}

static int simon_elite(int ano,br_row_t* ordem)
{
  const uint16_t reg=223;
  int played=0;
  unsigned char* rec=get_rec(reg);
  if (!rec || rec_count(rec)!=16 || br_reg_matches(reg,ano,&played)!=240 || played!=240) return 0;
  for (unsigned i=0;i<16;i++) ordem[i]=(br_row_t){.club=rec_clubs(rec)[i],.pos=i};
  br_count(ordem,16,&reg,1,ano,0,NULL,0,1);
  for (unsigned i=0;i<16;i++) if (ordem[i].played!=30) return 0;
  return pe2_ordem(ordem,16,&reg,1,ano);
}

static int simon_indireto(int ano,uint32_t* jogos)
{
  uint32_t ids[2];
  br_row_t ordem[16];
  if (fl26_swiss_simon_finalistas(ano,ids,2)!=2 || !simon_elite(ano,ordem)) return 0;
  jogos[0]=br_registered_team(ids[1]);jogos[1]=ordem[14].club;
  return jogos[0]>>14==ids[1];
}

__declspec(dllexport) int fl26_swiss_simon_virada(int ano,uint32_t* ids,int cap)
{
  if (!ids || cap<4) return 0;
  uint32_t finais[2];
  br_row_t elite[16];
  if (fl26_swiss_simon_finalistas(ano,finais,2)!=2 || !simon_elite(ano,elite)) return 0;
  for (int i=0;i<brreg_count;i++) {
    brreg_t c=brreg[i];
    if (c.league!=223 || c.cup!=733 || !brreg_in_year(&c,ano)) continue;
    c.year=ano;
    uint32_t vence,perde;
    if (!brreg_results(&c,0,&vence,&perde)) return 0;
    uint32_t alto=elite[14].club>>14, v=vence>>14, p=perde>>14;
    if ((v!=alto || p!=finais[1]) && (p!=alto || v!=finais[1])) return 0;
    ids[0]=finais[0];ids[1]=elite[15].club>>14;
    ids[2]=v==alto?0:v;ids[3]=v==alto?0:alto;
    return 4;
  }
  return 0;
}
