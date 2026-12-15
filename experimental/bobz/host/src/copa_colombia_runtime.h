#ifndef BR_KIND_KO
#define BR_KIND_KO 46u
#endif
#include "copa_colombia_2026.h"

#define BETCUP 126u
#define BETCUP_CID 123u
#define BETCUP_G 1150u
#define BETCUP_PRE 2174u
#define BETCUP_O 3198u
#define BETCUP_OH 4222u
#define BETCUP_B 340u
static uint16_t betcup_registrando;

static int betcup_ativa(void)
{
  const unsigned char* r=get_rec(BETCUP_G);
  return r && *(const uint32_t*)(r+0x80)==BETCUP_CID;
}

static int betcup_proprio(uint16_t r)
{
  return (r==BETCUP || r==BETCUP_G || r==BETCUP_PRE || r==BETCUP_O || r==BETCUP_OH) && betcup_ativa();
}

static int cotorneo_regular(int ano,unsigned fase,co_row_t b[16])
{
  unsigned char* r=get_rec(BETCUP_B);
  if (!r || rec_count(r)!=16) return 0;
  uint32_t usados[16]={0};
  for (unsigned i=0;i<16;i++) b[i]=(co_row_t){.club=rec_clubs(r)[i]};
  uint32_t n;const unsigned char* ms=br_matches(&n);
  for (uint32_t i=0;ms && i<n;i++) {
    const unsigned char* m=ms+(size_t)i*MATCH_STRIDE;
    uint16_t id=*(const uint16_t*)m;
    if (id==0xffff || *(const uint16_t*)(m+4)!=BETCUP_B || *(const uint16_t*)(m+8)!=ano || m[6]>=BR_KIND_KO) continue;
    int d=row_day(m);
    if (d<0 || (d>=150)!=(fase!=0)) continue;
    unsigned h=0,v=0;
    while (h<16 && (b[h].club>>14)!=(*(const uint32_t*)(m+0x14)>>14)) h++;
    while (v<16 && (b[v].club>>14)!=(*(const uint32_t*)(m+0x18)>>14)) v++;
    if (h==16 || v==16 || h==v || !(m[7]&0x40) || (usados[h]&(1u<<v))) return 0;
    usados[h]|=1u<<v;usados[v]|=1u<<h;
    co_add(b+h,m[0x1c],m[0x1f],0);co_add(b+v,m[0x1f],m[0x1c],1);
  }
  for (unsigned i=0;i<16;i++) if (b[i].games!=15) return 0;
  qsort(b,16,sizeof *b,co_cmp);
  desempate_sorteio(b,16,sizeof *b,co_cmp,ano);
  for (unsigned i=0;i<16;i++) {
    unsigned seed=(b[i].club>>14)^(ano*65537u+BETCUP_B);
    b[i].last=br_verde_sorteio(&seed);
  }
  qsort(b,16,sizeof *b,co_cmp);
  return 1;
}

static int betcup_ligas(int ano,co_row_t a[20],co_row_t b[16])
{
  return co_regular(COL_I,ano,a) && cotorneo_regular(ano,0,b);
}

static void betcup_campo(const co_row_t* a,const co_row_t* b,uint32_t* grupos)
{
  for (unsigned g=0;g<4;g++) {
    grupos[5*g]=a[8+g].club;grupos[5*g+1]=a[12+g].club;grupos[5*g+2]=a[16+g].club;
    grupos[5*g+3]=b[11-g].club;grupos[5*g+4]=b[15-g].club;
  }
}

static int betcup_grade(const uint32_t* clubes)
{
  uint32_t v[4+120]={BETCUP_G,20,5,40};
  unsigned i=4;
  for (unsigned r=0;r<5;r++) for (unsigned g=0;g<4;g++) for (unsigned j=0;j<2;j++) {
    v[i++]=r+1;v[i++]=clubes[5*g+betcup_g[r][2*j]]>>14;v[i++]=clubes[5*g+betcup_g[r][2*j+1]]>>14;
  }
  return fl26_swiss_brgrid(v,i)==40;
}

static void betcup_lista(const uint32_t* t)
{
  betcup_registrando=BETCUP_G;
  orc_list(BETCUP_G,t,20);
  br_rodadas_nova_edicao(BETCUP_G,orc_cal_year(),"copa_colombia_runtime");
  start_stage(0,BETCUP_G);
  uint16_t rid=BETCUP_G;
  struct {uint16_t *b,*e,*c;} args={&rid,&rid+1,&rid+1};
  ((regall_fn)(uintptr_t)(g_base+REGALL_RVA))(0,&args);
  run_flush();
  betcup_registrando=0;
}

static int betcup_grupos(int ano,const uint32_t* c,co_row_t grupos[4][5],int requer_completo)
{
  for (unsigned g=0;g<4;g++) for (unsigned i=0;i<5;i++) grupos[g][i]=(co_row_t){.club=c[5*g+i]};
  uint32_t n;const unsigned char* ms=br_matches(&n);unsigned total=0;
  uint32_t vistos[20]={0};
  for (uint32_t i=0;ms && i<n;i++) {
    const unsigned char* m=ms+(size_t)i*MATCH_STRIDE;
    if (*(const uint16_t*)m==0xffff || *(const uint16_t*)(m+4)!=BETCUP_G || *(const uint16_t*)(m+8)!=ano) continue;
    unsigned h=0,v=0;
    while (h<20 && (c[h]>>14)!=(*(const uint32_t*)(m+0x14)>>14)) h++;
    while (v<20 && (c[v]>>14)!=(*(const uint32_t*)(m+0x18)>>14)) v++;
    if (h==20 || v==20 || h==v || h/5!=v/5 || (vistos[h]&(1u<<v))) return 0;
    vistos[h]|=1u<<v;vistos[v]|=1u<<h;
    if (!(m[7]&0x40)) continue;
    co_add(&grupos[h/5][h%5],m[0x1c],m[0x1f],0);co_add(&grupos[v/5][v%5],m[0x1f],m[0x1c],1);total++;
  }
  if (requer_completo && total!=40) return 0;
  for (unsigned g=0;g<4;g++) {
    co_row_t* t=grupos[g];qsort(t,5,sizeof *t,co_cmp);
    if (requer_completo) desempate_sorteio(t,5,sizeof *t,co_cmp,ano);
    for (unsigned i=0;i<5;i++) {
      unsigned seed=(t[i].club>>14)^(ano*65537u+BETCUP_G);
      t[i].last=br_verde_sorteio(&seed);
    }
    qsort(t,5,sizeof *t,co_cmp);
  }
  return 1;
}

static void betcup_mando(uint32_t t[2],const co_row_t* a,const co_row_t* b,int ano,int dois)
{

  if (ano==2026) for (unsigned i=0;i<sizeof betcup_mandos/sizeof *betcup_mandos;i++) {
    const uint32_t* ref=betcup_mandos[i];
    if (ref[2]!=(unsigned)dois) continue;
    if (t[0]>>14==ref[0] && t[1]>>14==ref[1]) return;
    if (t[0]>>14==ref[1] && t[1]>>14==ref[0]) {uint32_t tmp=t[0];t[0]=t[1];t[1]=tmp;return;}
  }
  unsigned pos[2];
  for (unsigned j=0;j<2;j++) {
    unsigned i=0;while (i<16 && (b[i].club>>14)!=(t[j]>>14)) i++;
    if (i<16) pos[j]=i;
    else {
      i=0;while (i<20 && (a[i].club>>14)!=(t[j]>>14)) i++;
      pos[j]=20+i;
    }
  }
  if ((pos[1]<pos[0])!=dois) {uint32_t tmp=t[0];t[0]=t[1];t[1]=tmp;}
}

static void betcup_acumulada(int ano,co_row_t a[20],co_row_t b[16])
{
  uint32_t n;const unsigned char* ms=br_matches(&n);
  for (uint32_t i=0;ms && i<n;i++) {
    const unsigned char* m=ms+(size_t)i*MATCH_STRIDE;
    if (*(const uint16_t*)m==0xffff || !(m[7]&0x40) || *(const uint16_t*)(m+8)!=ano) continue;
    uint16_t r=*(const uint16_t*)(m+4);
    if (r!=COL_QF && r!=1364 && !(r==3412 && m[6]==50)) continue;
    co_row_t* t=r==COL_QF?a:b;unsigned fim=r==COL_QF?20:16;
    unsigned h=*(const uint32_t*)(m+0x14)>>14,v=*(const uint32_t*)(m+0x18)>>14;
    for (unsigned z=0;z<fim;z++) {
      if (t[z].club>>14==h) co_add(t+z,m[0x1c],m[0x1f],0);
      if (t[z].club>>14==v) co_add(t+z,m[0x1f],m[0x1c],1);
    }
  }
  qsort(a,20,sizeof *a,co_cmp);qsort(b,16,sizeof *b,co_cmp);
}

static void betcup_tick(int ano,int hoje)
{
  if (ano<2026 || hoje<121 || !betcup_ativa()) return;
  co_row_t a[20],b[16];uint32_t campo[20],chave[16],pre[8],o[8],q[4],s[2],premios[2];
  if (!betcup_ligas(ano,a,b)) return;
  betcup_campo(a,b,campo);
  if (hoje<170 && !br_reg_matches(BETCUP_G,ano,NULL) && betcup_grade(campo)) betcup_lista(campo);
  for (unsigned i=0;i<8;i++) {
    chave[2*i]=a[betcup_p[i][0]].club;chave[2*i+1]=b[betcup_p[i][1]].club;
  }
  chcup_agendar(BETCUP_PRE,50,ano,hoje,chave,7,betcup_d_pre,201,281);
  chcup_agendar(BETCUP_PRE,51,ano,hoje,chave+14,1,betcup_d_pre+7,216,285);
  co_row_t g[4][5];
  if (!betcup_grupos(ano,campo,g,1)) return;
  betcup_acumulada(ano,a,b);
  for (unsigned wave=0;wave<2;wave++) {
    unsigned inicio=wave?7:0,n=wave?1:7;
    if (!chcup_edicao(BETCUP_PRE,50+wave,ano,n,1,pre+inicio,NULL)) continue;
    for (unsigned i=inicio;i<inicio+n;i++) {
      unsigned p=betcup_v[i];
      chave[2*i]=pre[i];chave[2*i+1]=g[p/2][p%2].club;
      betcup_mando(chave+2*i,a,b,ano,0);
    }
    chcup_agendar(wave?BETCUP_OH:BETCUP_O,50,ano,hoje,chave+2*inicio,n,betcup_d_o+inicio,
                  wave?283:244,wave?292:283);
  }
  if (!chcup_edicao(BETCUP_O,50,ano,7,0,o,NULL) || !chcup_edicao(BETCUP_OH,50,ano,1,0,o+7,NULL)) return;
  for (unsigned i=0;i<4;i++) betcup_mando(o+2*i,a,b,ano,0);
  chcup_agendar(BETCUP,51,ano,hoje,o,4,betcup_d_q,286,315);
  if (!chcup_edicao(BETCUP,51,ano,4,0,q,NULL)) return;
  for (unsigned i=0;i<2;i++) betcup_mando(q+2*i,a,b,ano,1);
  chcup_agendar(BETCUP,52,ano,hoje,q,2,betcup_d_s,313,334);
  if (!chcup_edicao(BETCUP,52,ano,2,1,s,NULL)) return;
  betcup_mando(s,a,b,ano,1);
  chcup_agendar(BETCUP,54,ano,hoje,s,1,betcup_d_f,349,363);
  uint32_t vencedor,vice;
  if (chcup_edicao(BETCUP,54,ano,1,1,&vencedor,&vice)) {
    premios[0]=vencedor>>14;premios[1]=vice>>14;chsc_reter(BETCUP,premios,2);
  }
}

static uint32_t betcup_campeao(int ano)
{
  uint32_t c;
  return chcup_edicao(BETCUP,54,ano,1,1,&c,NULL)?c:0;
}

__declspec(dllexport) int fl26_swiss_betcup_fechamento(int ano,uint32_t* out,int cap)
{
  if (!out || cap<2 || !betcup_ativa() || orc_cal_year()!=ano+1) return 0;
  return fl26_swiss_kept_table(BETCUP,100,out,2);
}
