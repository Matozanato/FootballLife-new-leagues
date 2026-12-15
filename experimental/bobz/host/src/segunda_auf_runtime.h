#ifndef BR_KIND_KO
#define BR_KIND_KO 46u
#endif
#include "segunda_auf_2026.h"

#define UR2_MAIN 345u
#define UR2_GROUP 1369u
#define UR2_PLAY 2393u
static unsigned ur2_registrando;

static int ur2_ativa(void)
{
  const unsigned char* r=get_rec(UR2_PLAY);
  return r && *(const uint32_t*)(r+0x80)==235;
}

static int ur2_campo(const uint32_t* liga,uint32_t* campo)
{
  unsigned n=0;
  for (unsigned i=0;i<14;i++) {
    if (has_club(liga,14,ur2_clubes[i]<<14)) campo[i]=canon_club(ur2_clubes[i]<<14);
    else {campo[i]=0;n++;}
  }
  uint32_t restantes[14];unsigned r=0;
  for (unsigned i=0;i<14;i++) if (!has_club(campo,14,liga[i])) restantes[r++]=liga[i];
  if (n!=r) return 0;
  for (unsigned i=0,k=0;i<14;i++) if (!campo[i]) campo[i]=restantes[k++];
  return 1;
}

static int ur2_grade(const uint32_t* campo)
{
  uint32_t v[4+3*42]={UR2_GROUP,14,7,42};
  for (unsigned i=0;i<42;i++) {
    v[4+3*i]=ur2_comp_grade[i][0];
    v[5+3*i]=campo[ur2_comp_grade[i][1]]>>14;
    v[6+3*i]=campo[ur2_comp_grade[i][2]]>>14;
  }
  return fl26_swiss_brgrid(v,sizeof v/sizeof *v)==42;
}

static void ur2_listar(const uint32_t* clubes)
{
  uint16_t r=UR2_GROUP;
  ur2_registrando=r;orc_list(r,clubes,14);
  br_rodadas_nova_edicao(r,orc_cal_year(),"segunda_auf_runtime");
  start_stage(0,r);
  struct {uint16_t *b,*e,*c;} args={&r,&r+1,&r+1};
  ((regall_fn)(uintptr_t)(g_base+REGALL_RVA))(0,&args);
  run_flush();ur2_registrando=0;
}

static int ur2_tabela(int ano,co_row_t* t)
{
  unsigned char* reg=get_rec(UR2_GROUP);
  if (!reg || rec_count(reg)!=14) return 0;
  const uint32_t* campo=rec_clubs(reg);
  if (!ur1_placares(UR2_GROUP,ano,2,campo,7,t) || !ur1_placares(UR2_GROUP,ano,2,campo+7,7,t+7)) return 0;
  unsigned jogos=0;
  uint32_t cap;uint16_t vistos[14]={0};
  const unsigned char* ms=br_matches(&cap);
  for (uint32_t i=0;ms && i<cap;i++) {
    const unsigned char* m=ms+(size_t)i*MATCH_STRIDE;
    if (*(const uint16_t*)m==0xffff || *(const uint16_t*)(m+4)!=UR2_MAIN || *(const uint16_t*)(m+8)!=ano || m[6]>=BR_KIND_KO) continue;
    unsigned h=0,v=0;
    while (h<14 && !same_club(t[h].club,*(const uint32_t*)(m+0x14))) h++;
    while (v<14 && !same_club(t[v].club,*(const uint32_t*)(m+0x18))) v++;
    if (h==14 || v==14 || h==v || !(m[7]&0x40) || (vistos[h]&(1u<<v))) return 0;
    vistos[h]|=1u<<v;jogos++;
    co_add(t+h,m[0x1c],m[0x1f],0);co_add(t+v,m[0x1f],m[0x1c],1);
    if (ano==2026 && t[h].club>>14==141011 && t[v].club>>14==140616 && m[0x1c]==2 && !m[0x1f]) {
      t[h].points-=3;t[v].points+=3;t[h].wins--;t[v].wins++;
    }
  }
  return jogos==182;
}

static void ur2_semis(const co_row_t* t,uint32_t competencia,uint32_t* semis)
{
  semis[0]=competencia;semis[1]=t[2].club;semis[2]=t[4].club;semis[3]=t[3].club;
  for (unsigned i=0;i<5;i++) if (same_club(t[i].club,competencia)) {semis[0]=t[5].club;break;}
}

static void ur2_tick(int ano,int dia)
{
  if (!ur2_ativa() || ano<2026 || dia<57) return;
  unsigned char* reg=get_rec(UR2_MAIN);
  if (!reg || rec_count(reg)!=14) return;
  uint32_t campo[14];
  if (dia<82 && !br_reg_matches(UR2_GROUP,ano,NULL) && ur2_campo(rec_clubs(reg),campo) && ur2_grade(campo)) ur2_listar(campo);
  unsigned char* inter=get_rec(UR2_GROUP);
  if (!inter || rec_count(inter)!=14 || dia<112) return;
  const uint32_t* grupos=rec_clubs(inter);
  co_row_t t_a[7],t_b[7];
  if (!ur1_placares(UR2_GROUP,ano,2,grupos,7,t_a) || !ur1_placares(UR2_GROUP,ano,2,grupos+7,7,t_b)) return;
  qsort(t_a,7,sizeof *t_a,ur1_cmp);qsort(t_b,7,sizeof *t_b,ur1_cmp);
  uint32_t decisao[]={t_a[0].club,t_b[0].club},competencia;
  const uint16_t datas0[][2]={{121,0}};
  chcup_agendar(UR2_PLAY,50,ano,dia,decisao,1,datas0,121,130);
  if (dia<305 || !chcup_edicao(UR2_PLAY,50,ano,1,0,&competencia,NULL)) return;
  co_row_t t[14];
  if (!ur2_tabela(ano,t)) return;
  qsort(t,14,sizeof *t,ur1_cmp);
  uint32_t semis[4],final[2],terceiro;
  ur2_semis(t,competencia,semis);
  const uint16_t datas1[][2]={{318,321},{318,321}};
  chcup_agendar(UR2_PLAY,51,ano,dia,semis,2,datas1,318,328);
  uint32_t ganham[2];
  if (!chcup_edicao(UR2_PLAY,51,ano,2,1,ganham,NULL)) return;
  unsigned p[2]={0,0};
  for (unsigned i=0;i<14;i++) for (unsigned j=0;j<2;j++) if (same_club(ganham[j],t[i].club)) p[j]=i;
  final[0]=ganham[p[0]>p[1]?0:1];final[1]=ganham[p[0]>p[1]?1:0];
  const uint16_t datas2[][2]={{328,338}};
  chcup_agendar(UR2_PLAY,52,ano,dia,final,1,datas2,328,350);
  if (!chcup_edicao(UR2_PLAY,52,ano,1,1,&terceiro,NULL)) return;
  uint32_t sobem[]={t[0].club>>14,t[1].club>>14,terceiro>>14};
  chsc_reter(UR2_PLAY,sobem,3);
}

__declspec(dllexport) int fl26_swiss_ur2_acessos(int ano,uint32_t* out,int cap)
{
  if (!ur2_ativa() || !out || cap<3 || orc_cal_year()!=ano+1) return 0;
  return fl26_swiss_kept_table(UR2_PLAY,120,out,3);
}
