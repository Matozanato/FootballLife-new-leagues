#include "primera_auf_2026.h"

#define UR1_MAIN 227u
#define UR1_GROUP 1251u
#define UR1_FINAL 2275u
#define UR1_MEDIA 65525u
static const unsigned ur1_serie_a[]={0,3,4,7,8,11,12,15};
static unsigned ur1_registrando;

static int ur1_ativa(void)
{
  const unsigned char* r=get_rec(UR1_FINAL);
  return r && *(const uint32_t*)(r+0x80)==234;
}

static unsigned ur1_dia(uint16_t rid,int ano,unsigned rodada,unsigned padrao)
{
  if (ano<2027 || !ur1_ativa()) return padrao;
  if (rid==UR1_MAIN && rodada<30) return ur1_dias_main[rodada];
  if (rid==UR1_GROUP && rodada<7) return 28+7*rodada;
  return padrao;
}

static int ur1_cmp(const void* v,const void* w)
{
  const co_row_t *a=v,*b=w;
  if (a->points!=b->points) return b->points-a->points;
  if (a->gf-a->ga!=b->gf-b->ga) return (b->gf-b->ga)-(a->gf-a->ga);
  if (a->gf!=b->gf) return b->gf-a->gf;
  return b->head-a->head;
}

static int ur1_placares(uint16_t rid,int ano,int fase,const uint32_t* clubes,unsigned n,co_row_t* tab)
{
  unsigned total=0, por_clube=n-1;
  uint32_t cap, vistos[16]={0};
  const unsigned char* ms=br_matches(&cap);
  int corte=ano==2026?200:211;
  for (unsigned i=0;i<n;i++) tab[i]=(co_row_t){.club=clubes[i]};
  for (uint32_t i=0;ms && i<cap;i++) {
    const unsigned char* m=ms+(size_t)i*MATCH_STRIDE;
    uint16_t id=*(const uint16_t*)m;
    if (id==0xffff || *(const uint16_t*)(m+4)!=rid || *(const uint16_t*)(m+8)!=ano || m[6]) continue;
    if (rid==UR1_MAIN && (rec_day(orc_blk(),id)>=corte)!=(fase==1)) continue;
    unsigned h=0,a=0;
    while (h<n && !same_club(tab[h].club,*(const uint32_t*)(m+0x14))) h++;
    while (a<n && !same_club(tab[a].club,*(const uint32_t*)(m+0x18))) a++;
    if (h==n && a==n) continue;
    if (h==n || a==n || h==a || !(m[7]&0x40) || (vistos[h]&(1u<<a))) return 0;
    vistos[h]|=1u<<a;vistos[a]|=1u<<h;
    co_add(tab+h,m[0x1c],m[0x1f],0);co_add(tab+a,m[0x1f],m[0x1c],1);
    total++;
  }
  if (total!=n*por_clube/2) return 0;
  if (ano==2026) {
    for (unsigned i=0;i<n;i++)
      if ((rid==UR1_GROUP && tab[i].club>>14==73578) ||
          (rid==UR1_MAIN && fase==1 && tab[i].club>>14==1263)) tab[i].points--;
  }
  return 1;
}

static int ur1_campos(int ano,const uint32_t* clubes,uint32_t* out)
{
  uint32_t ordem[16];
  unsigned n=0;
  if (ano==2026) {
    co_row_t ap[16];
    if (!ur1_placares(UR1_MAIN,ano,0,clubes,16,ap)) return 0;
    qsort(ap,16,sizeof *ap,ur1_cmp);
    if (ap[0].points==ap[1].points) return 0;
    for (unsigned i=0;i<16;i++) ordem[n++]=ap[i].club;
  } else {
    uint32_t antes[20];
    int salvo=fl26_swiss_kept_table(UR1_FINAL,120,antes,20)==20;
    for (unsigned i=0;i<16;i++) {
      unsigned id=salvo?antes[4+i]:ur1_anual_2026[i];
      if (ano==2027 && !salvo && (id==73577 || id==73579 || id==73581)) continue;
      if (has_club(clubes,16,id<<14)) ordem[n++]=canon_club(id<<14);
    }
    if (ano==2027) {
      for (unsigned i=0;i<4;i++) if (has_club(clubes,16,ur1_promocao_2027[i]<<14) &&
        !has_club(ordem,n,ur1_promocao_2027[i]<<14)) ordem[n++]=canon_club(ur1_promocao_2027[i]<<14);
    }
    for (unsigned i=0;i<16;i++) if (!has_club(ordem,n,clubes[i])) ordem[n++]=clubes[i];
    if (n!=16) return 0;
  }
  for (unsigned i=0,a=0,b=8;i<16;i++)
    if (a<8 && ur1_serie_a[a]==i) out[a++]=ordem[i]; else out[b++]=ordem[i];
  return 1;
}

static int ur1_grade(const uint32_t* campo)
{
  uint32_t v[4+3*56]={UR1_GROUP,16,7,56};
  const uint32_t (*grade)[3]=orc_cal_year()==2027?ur1_inicial_grade:ur1_intermedio_grade;
  for (unsigned i=0;i<56;i++) {
    const uint32_t* j=grade[i];
    v[4+3*i]=j[0];
    v[5+3*i]=campo[j[1]]>>14;
    v[6+3*i]=campo[j[2]]>>14;
  }
  return fl26_swiss_brgrid(v,sizeof v/sizeof *v)==56;
}

static void ur1_listar(const uint32_t* clubes)
{
  uint16_t r=UR1_GROUP;
  ur1_registrando=r;orc_list(r,clubes,16);
  start_stage(0,r);
  struct {uint16_t *b,*e,*c;} args={&r,&r+1,&r+1};
  ((regall_fn)(uintptr_t)(g_base+REGALL_RVA))(0,&args);
  run_flush();ur1_registrando=0;
}

static int ur1_quedas(int ano,const co_row_t* anual,uint32_t* resultado)
{
  uint32_t guardado[32];
  if (ano==2027) {
    for (unsigned i=0;i<16;i++) {
      guardado[2*i]=ur1_anual_2026[i];guardado[2*i+1]=ur1_pontos_2026[i];
    }
  }
  if (ano>2026) {
    int n=fl26_swiss_kept_table(UR1_MEDIA+((ano-1)&1),430,guardado,32);
    if (n!=32 && ano>2027) return 0;
  }
  int pt[16],pj[16];unsigned pos[16];
  for (unsigned i=0;i<16;i++) {
    pos[i]=i;pt[i]=anual[i].points;pj[i]=37;
    for (unsigned j=0;j<16;j++) {
      unsigned id=ano==2026?ur1_anual_2026[j]:guardado[2*j];
      if (id!=anual[i].club>>14) continue;
      if (ano==2026 && !ur1_pontos_2025[j]) break;
      pt[i]+=ano==2026?ur1_pontos_2025[j]:guardado[2*j+1];
      pj[i]+=37;
      break;
    }
  }
  for (unsigned i=1;i<16;i++) {
    unsigned j=i,x=pos[i];
    for (;j && pt[x]*pj[pos[j-1]]<pt[pos[j-1]]*pj[x];j--) pos[j]=pos[j-1];
    pos[j]=x;
  }
  if (pt[pos[2]]*pj[pos[3]]==pt[pos[3]]*pj[pos[2]]) return 0;
  for (unsigned i=0;i<3;i++) resultado[i]=anual[pos[i]].club>>14;
  return 3;
}

static void ur1_tick(int ano,int dia)
{
  if (!ur1_ativa() || ano<2026 || dia<(ano==2026?125:20)) return;
  unsigned char* main=get_rec(UR1_MAIN);
  if (!main || rec_count(main)!=16) return;
  const uint32_t* elite=rec_clubs(main);
  uint32_t campos[16],ini[2],final[2],campeao,vice;
  int abre=ano==2026?134:28;
  if (!br_reg_matches(UR1_GROUP,ano,NULL) && dia<=abre+8 && ur1_campos(ano,elite,campos) && ur1_grade(campos))
    ur1_listar(campos);
  unsigned char* inter=get_rec(UR1_GROUP);
  if (!inter || rec_count(inter)!=16) return;
  const uint32_t* inscritos=rec_clubs(inter);
  co_row_t grupos[2][8];
  if (!ur1_placares(UR1_GROUP,ano,2,inscritos,8,grupos[0]) ||
      !ur1_placares(UR1_GROUP,ano,2,inscritos+8,8,grupos[1])) return;
  for (unsigned g=0;g<2;g++) {qsort(grupos[g],8,sizeof grupos[g][0],ur1_cmp);ini[g]=grupos[g][0].club;}
  int di=ano==2026?216:77;
  uint16_t d_ini[][2]={{di,0}};
  chcup_agendar(UR1_FINAL,50,ano,dia,ini,1,d_ini,di,di+14);
  uint32_t int_a,int_b;
  if (!chcup_edicao(UR1_FINAL,50,ano,1,0,&int_a,&int_b)) return;
  co_row_t ap[16],cl[16],an[16];
  if (!ur1_placares(UR1_MAIN,ano,0,elite,16,ap) || !ur1_placares(UR1_MAIN,ano,1,elite,16,cl)) return;
  for (unsigned i=0;i<16;i++) {
    const co_row_t* grupo=&grupos[0][0];
    unsigned j=0;
    while (j<16 && !same_club(grupos[j/8][j%8].club,elite[i])) j++;
    if (j==16) return;
    grupo=&grupos[j/8][j%8];
    an[i]=(co_row_t){.club=elite[i],.points=ap[i].points+cl[i].points+grupo->points,
          .gf=ap[i].gf+cl[i].gf+grupo->gf,.ga=ap[i].ga+cl[i].ga+grupo->ga};
  }
  qsort(ap,16,sizeof *ap,ur1_cmp);qsort(cl,16,sizeof *cl,ur1_cmp);qsort(an,16,sizeof *an,ur1_cmp);
  /* shortcut: the official extra first-place match needs its own knockout fixture on a points tie. */
  if (ap[0].points==ap[1].points || cl[0].points==cl[1].points || an[0].points==an[1].points) return;
  uint32_t primeiro=an[0].club;
  if (same_club(ap[0].club,cl[0].club)) campeao=ap[0].club;
  else {
    uint32_t semi[]={ap[0].club,cl[0].club};
    int ds=ano==2026?330:336;
    const uint16_t datas[][2]={{ds,0}};
    chcup_agendar(UR1_FINAL,51,ano,dia,semi,1,datas,ds,ds+10);
    if (!chcup_edicao(UR1_FINAL,51,ano,1,0,&campeao,NULL)) return;
  }
  vice=an[1].club;
  if (!same_club(campeao,primeiro)) {
    final[0]=campeao;final[1]=primeiro;
    int df=ano==2026?336:342;
    const uint16_t datas[][2]={{df,df+3}};
    chcup_agendar(UR1_FINAL,52,ano,dia,final,1,datas,df,354);
    if (!chcup_edicao(UR1_FINAL,52,ano,1,1,&campeao,&vice)) return;
  }
  uint32_t fecho[20]={campeao>>14,vice>>14,int_a>>14,int_b>>14};
  for (unsigned i=0;i<16;i++) fecho[4+i]=an[i].club>>14;
  chsc_reter(UR1_FINAL,fecho,20);
  uint32_t descem[3];
  if (ur1_quedas(ano,an,descem)==3) chsc_reter(UR1_GROUP,descem,3);
  uint32_t medias[32];
  for (unsigned i=0;i<16;i++) {
    medias[2*i]=an[i].club>>14;medias[2*i+1]=an[i].points;
  }
  chsc_reter(UR1_MEDIA+(ano&1),medias,32);
}

__declspec(dllexport) int fl26_swiss_ur1_descensos(int ano,uint32_t* out,int cap)
{
  if (!ur1_ativa() || !out || cap<3 || orc_cal_year()!=ano+1) return 0;
  return fl26_swiss_kept_table(UR1_GROUP,120,out,3);
}

__declspec(dllexport) int fl26_swiss_ur1_fechamento(int ano,uint32_t* out,int cap)
{
  if (!ur1_ativa() || !out || cap<20 || orc_cal_year()!=ano+1) return 0;
  return fl26_swiss_kept_table(UR1_FINAL,120,out,20);
}
