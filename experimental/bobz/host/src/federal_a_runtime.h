#ifndef BR_KIND_KO
#define BR_KIND_KO 46u
#endif
#include "federal_a_2026.h"

#define FA_CAM 64120u
#define FA_REV 64121u
static const uint16_t fa_primeira[]={25600,27648,29696,31744};
static const uint16_t fa_segunda[]={26624,28672,30720,32768};
static unsigned fa_registrando;

static int fa_ativa(void)
{
  const unsigned char* r=get_rec(FA_CAM);
  return r && *(const uint32_t*)(r+0x80)==821;
}

static int fa_propria(uint16_t r)
{
  if (!fa_ativa()) return 0;
  if (r==FA_CAM || r==FA_REV) return 1;
  for (unsigned i=0;i<4;i++) if (r==fa_segunda[i]) return 1;
  return 0;
}

typedef struct {co_row_t placar;int acumulados,jogos,sorteio;unsigned seed;} fa_row;

static int fa_cmp_pontos(const co_row_t* a,const co_row_t* b)
{
  if (a->points!=b->points) return b->points-a->points;
  if (a->gf-a->ga!=b->gf-b->ga) return (b->gf-b->ga)-(a->gf-a->ga);
  if (a->gf!=b->gf) return b->gf-a->gf;
  return b->away_gf-a->away_gf;
}

static int fa_ler(uint16_t r,int ano,unsigned n,unsigned pernas,fa_row* t,int16_t gols[10][10])
{
  unsigned char* rec=get_rec(r);
  if (!rec || rec_count(rec)!=n) return 0;
  const uint32_t* times=rec_clubs(rec);
  memset(gols,-1,100*sizeof **gols);
  for (unsigned i=0;i<n;i++) t[i]=(fa_row){.placar.club=times[i],.seed=i};
  uint32_t cap;unsigned count=0;
  const unsigned char* ms=br_matches(&cap);
  for (uint32_t i=0;ms && i<cap;i++) {
    const unsigned char* m=ms+(size_t)i*MATCH_STRIDE;
    if (*(const uint16_t*)m==0xffff || *(const uint16_t*)(m+4)!=r || *(const uint16_t*)(m+8)!=ano || m[6]>=BR_KIND_KO) continue;
    unsigned h=0,v=0;
    while (h<n && !same_club(times[h],*(const uint32_t*)(m+0x14))) h++;
    while (v<n && !same_club(times[v],*(const uint32_t*)(m+0x18))) v++;
    if (h==n || v==n || h==v || !(m[7]&0x40) || gols[h][v]>=0) return 0;
    int gf=m[0x1c],ga=m[0x1f];
    if (gf>127 || ga>127) return 0;
    gols[h][v]=(gf<<7)|ga;
    co_add(&t[h].placar,gf,ga,0);co_add(&t[v].placar,ga,gf,1);count++;
  }
  for (unsigned i=0;i<n;i++) {
    t[i].acumulados=t[i].placar.points;t[i].jogos=t[i].placar.games;
    unsigned seed=(unsigned)ano*6741u+(times[i]>>14);
    t[i].sorteio=br_verde_sorteio(&seed)&0x7fff;
    if (t[i].jogos!=(int)(pernas*(n-1))) return 0;
  }
  return count==pernas*n*(n-1)/2;
}

static int fa_geral(const void* a,const void* b)
{
  const fa_row *x=a,*y=b;
  int d=fa_cmp_pontos(&x->placar,&y->placar);
  return d?d:y->sorteio-x->sorteio;
}

static void fa_mini(fa_row* rows,unsigned n,const int16_t gols[10][10])
{
  if (n<2) return;
  co_row_t ranking[10]={0};
  for (unsigned i=0;i<n;i++) ranking[i].last=rows[i].seed;
  for (unsigned i=0;i<n;i++) for (unsigned j=0;j<n;j++) if (i!=j) {
    unsigned g=(uint16_t)gols[ranking[i].last][ranking[j].last];
    co_add(ranking+i,g>>7,g&127,0);co_add(ranking+j,g&127,g>>7,1);
  }
  for (unsigned i=1;i<n;i++) {
    co_row_t x=ranking[i];unsigned j=i;
    for (;j && fa_cmp_pontos(&ranking[j-1],&x)>0;j--) ranking[j]=ranking[j-1];
    ranking[j]=x;
  }
  if (fa_cmp_pontos(ranking,ranking+n-1)==0) return;
  fa_row ordenadas[10];
  for (unsigned i=0;i<n;i++) for (unsigned j=0;j<n;j++) if (rows[j].seed==ranking[i].last) ordenadas[i]=rows[j];
  memcpy(rows,ordenadas,n*sizeof *rows);
  for (unsigned i=0,j;i<n;i=j) {
    for (j=i+1;j<n && fa_cmp_pontos(ranking+i,ranking+j)==0;j++) {}
    fa_mini(rows+i,j-i,gols);
  }
}

static int fa_origens(int ano,fa_row t[4][10])
{
  for (unsigned g=0;g<4;g++) {
    unsigned n=g?9:10;
    int16_t gols[10][10];
    if (!fa_ler(fa_primeira[g],ano,n,2,t[g],gols)) return 0;
    qsort(t[g],n,sizeof t[g][0],fa_geral);
    for (unsigned i=0,j;i<n;i=j) {
      for (j=i+1;j<n && t[g][i].placar.points==t[g][j].placar.points;j++) {}
      fa_mini(t[g]+i,j-i,gols);
    }
  }
  return 1;
}

static unsigned fa_campos(fa_row orig[4][10],uint32_t campo[4][10],unsigned num[4])
{
  unsigned quinto=1;
  for (unsigned z=2;z<4;z++) if (fa_geral(&orig[z][4],&orig[quinto][4])<0) quinto=z;
  memset(num,0,4*sizeof *num);
  for (unsigned z=0;z<4;z++) {
    unsigned tam=z?9:10, limite=z?4:5;
    for (unsigned i=0;i<tam;i++) {
      unsigned g=i<limite?(z<2?0:1):i==4 && z==quinto?1:z<2?2:3;
      campo[g][num[g]++]=orig[z][i].placar.club;
    }
  }
  return quinto;
}

static int fa_grade(unsigned g,const uint32_t* clubes,unsigned n)
{
  uint32_t campo[10],v[4+3*45]={fa_segunda[g],n,9,0};
  unsigned antigos=fa_campo_n[g];
  unsigned h=0,novos[10];
  if (antigos==n) {
    for (unsigned i=0;i<n;i++) if (has_club(clubes,n,fa_campo_id[g][i]<<14)) campo[i]=fa_campo_id[g][i];
    else campo[i]=0;
    for (unsigned i=0;i<n;i++) {
      uint32_t id=clubes[i]>>14;
      unsigned k=0;while(k<n && campo[k]!=id) k++;
      if (k==n) novos[h++]=id;
    }
    for (unsigned i=0,k=0;i<n;i++) if (!campo[i]) campo[i]=novos[k++];
    for (unsigned i=0;i<n*(n-1)/2;i++) {
      const unsigned* f=fa_mandos[g][i];
      unsigned k=v[3]++;
      v[4+3*k]=f[0];v[5+3*k]=campo[f[1]];v[6+3*k]=campo[f[2]];
    }
  } else {
    for (unsigned i=0;i<10;i++) campo[i]=i<n?clubes[i]>>14:0;
    for (unsigned r=1;r<=9;r++) {
      for (unsigned c=0;c<5;c++) {
        unsigned a=campo[c],b=campo[9-c];
        if (!a || !b) continue;
        unsigned k=v[3]++;
        v[4+3*k]=r;v[5+3*k]=(r+c)&1?a:b;v[6+3*k]=(r+c)&1?b:a;
      }
      unsigned ultimo=campo[9];
      memmove(campo+2,campo+1,8*sizeof *campo);campo[1]=ultimo;
    }
  }
  return fl26_swiss_brgrid(v,4+3*v[3])==(int)v[3];
}

static void fa_listar(uint16_t reg,const uint32_t* clubes,unsigned n)
{
  unsigned char* r=get_rec(reg);
  if (!r) return;
  *(uint32_t*)(r+0x30c)=(*(uint32_t*)(r+0x30c)&~0x7fu)|n;
  *(uint32_t*)(r+0x308)=(*(uint32_t*)(r+0x308)&0x1fffffffu)|(1u<<29);
  br_rodadas_nova_edicao(reg,orc_cal_year(),"federal_a_runtime");
  fa_registrando=reg;orc_list(reg,clubes,n);start_stage(0,reg);
  struct {uint16_t *b,*e,*c;} args={&reg,&reg+1,&reg+1};
  ((regall_fn)(uintptr_t)(g_base+REGALL_RVA))(0,&args);
  run_flush();fa_registrando=0;
}

static int fa_acumulado(const fa_row* a,const fa_row* b)
{
  return b->acumulados*a->jogos-a->acumulados*b->jogos;
}

static int fa_seg_cmp(const void* v,const void* w)
{
  const fa_row *a=v,*b=w;
  int d=ur1_cmp(&a->placar,&b->placar);
  if (!d) d=fa_acumulado(a,b);
  return d?d:b->sorteio-a->sorteio;
}

static int fa_seg_tabelas(int ano,fa_row orig[4][10],const unsigned* n,fa_row t[4][10])
{
  for (unsigned g=0;g<4;g++) {
    int16_t gols[10][10];
    if (!fa_ler(fa_segunda[g],ano,n[g],1,t[g],gols)) return 0;
    for (unsigned i=0;i<n[g];i++) {
      fa_row* a=t[g]+i;
      int encontrou=0;
      for (unsigned z=0;z<4;z++) for (unsigned j=0;j<(z?9:10);j++)
        if (same_club(a->placar.club,orig[z][j].placar.club)) {
          a->acumulados+=orig[z][j].acumulados;a->jogos+=orig[z][j].jogos;encontrou=1;
        }
      if (!encontrou) return 0;
      if (g&1) a->jogos=1;
    }
    qsort(t[g],n[g],sizeof t[g][0],fa_seg_cmp);
  }
  return 1;
}

static int fa_agendar(uint16_t r,uint8_t k,int ano,int hoje,uint32_t* t,unsigned n,int d1,int d2,
                      int vantagem,uint32_t* ganha,uint32_t* perde)
{
  uint16_t datas[16][2];
  for (unsigned i=0;i<n;i++) {
    datas[i][0]=d1;datas[i][1]=d2;
    if (ano!=2026) continue;
    for (unsigned j=0;j<sizeof fa_ko_datas/sizeof fa_ko_datas[0];j++) {
      const uint32_t* f=fa_ko_datas[j];
      if (f[0]==r && f[1]==k && f[2]==t[2*i]>>14 && f[3]==t[2*i+1]>>14) {
        datas[i][0]=f[4];datas[i][1]=f[5];
      }
    }
  }
  chcup_agendar(r,k,ano,hoje,t,n,datas,d1,(d2?d2:d1)+8);
  brreg_t cfg={.cup=r,.year=ano};
  brreg_phase_t forma={.count=n,.second=d2,.flags=vantagem?(BRREG_POINTS|BRREG_AGGREGATE):0};
  return brreg_kind_results(&cfg,k,&forma,ganha,perde);
}

static int fa_descensos(int ano,int dia,fa_row grp[4][10],const unsigned* n,uint32_t* descem)
{
  for (unsigned g=2;g<4;g++) {
    fa_row* t=grp[g];unsigned p[10];
    for (unsigned i=0;i<n[g];i++) {
      unsigned j=i;
      for (;j && fa_acumulado(t+i,t+p[j-1])>0;j--) p[j]=p[j-1];
      p[j]=i;
    }
    uint32_t* queda=descem+(g-2)*2;
    queda[0]=t[p[0]].placar.club;
    queda[1]=t[p[1]].placar.club;
    if (!fa_acumulado(t+p[1],t+p[2])) {
      int varios=!fa_acumulado(t+p[0],t+p[1]) || !fa_acumulado(t+p[2],t+p[3]);
      if (!varios) {
        uint32_t duo[]={t[p[1]].placar.club,t[p[2]].placar.club};
        if (ano==2026 && duo[0]>>14==140751 && duo[1]>>14==140934) {uint32_t tmp=duo[0];duo[0]=duo[1];duo[1]=tmp;}
        if (fa_agendar(FA_REV,56+g-2,ano,dia,duo,1,269,0,0,NULL,queda+1)) continue;
        if (dia<=269+8) return 0;
      }

      unsigned lo=1,hi=2;
      while (lo && !fa_acumulado(t+p[lo-1],t+p[1])) lo--;
      while (hi+1<n[g] && !fa_acumulado(t+p[hi+1],t+p[1])) hi++;
      for (unsigned i=lo+1;i<=hi;i++)
        for (unsigned j=i;j>lo && pe2_sorteio(t[p[j]].placar.club,ano)>pe2_sorteio(t[p[j-1]].placar.club,ano);j--) {
          unsigned x=p[j];p[j]=p[j-1];p[j-1]=x;
        }
      queda[0]=t[p[0]].placar.club;queda[1]=t[p[1]].placar.club;
      static int dito=-1;
      if (dito!=ano*4+(int)g) {
        dito=ano*4+(int)g;
        logf("fl26swiss: Federal A %d, zona %u -- %u clubes empatados no acumulado na fronteira do descenso%s: sorteio, "
             "descem %u e %u (E3)",ano,g-1,hi-lo+1,varios?" (art. 111, turno nao modelado)":" (desempate sem resultado)",
             queda[0]>>14,queda[1]>>14);
      }
    }
  }
  return 1;
}

static int fa_camp_seed_cmp(const void* v,const void* w)
{
  const fa_row *a=v,*b=w;
  if (a->seed!=b->seed) return (int)a->seed-(int)b->seed;
  int d=fa_cmp_pontos(&a->placar,&b->placar);
  return d?d:b->sorteio-a->sorteio;
}

static unsigned fa_find(const fa_row* t,unsigned n,uint32_t clube)
{
  unsigned i=0;while (i<n && !same_club(t[i].placar.club,clube)) i++;
  return i;
}

static void fa_ordenar_ids(uint32_t* t,unsigned n,const fa_row* rank,unsigned nr)
{
  for (unsigned i=1;i<n;i++) {
    uint32_t x=t[i];unsigned j=i,k=fa_find(rank,nr,x);
    for (;j && k<fa_find(rank,nr,t[j-1]);j--) t[j]=t[j-1];
    t[j]=x;
  }
}

static int fa_chave(int ano,int dia,uint8_t fase,const uint32_t* sementes,unsigned n,int d1,int d2,uint32_t* out)
{
  uint32_t jogos[24],ganham[12];
  for (unsigned i=0;i<n/2;i++) {jogos[2*i]=sementes[n-1-i];jogos[2*i+1]=sementes[i];}
  if (!fa_agendar(FA_REV,fase,ano,dia,jogos,n/2,d1,d2,n>2,ganham,NULL)) return 0;
  for (unsigned i=0,k=0;i<n;i++) if (has_club(ganham,n/2,sementes[i])) out[k++]=sementes[i];
  return 1;
}

static void fa_tick(int ano,int dia)
{
  if (!fa_ativa() || ano<2026 || dia<205) return;
  fa_row orig[4][10],grupos[4][10],ordem[18];
  if (!fa_origens(ano,orig)) return;
  unsigned n[4];uint32_t campo[4][10],quedas[4];
  fa_campos(orig,campo,n);
  if (dia<225) for (unsigned g=0;g<4;g++)
    if (!br_reg_matches(fa_segunda[g],ano,NULL) && fa_grade(g,campo[g],n[g])) fa_listar(fa_segunda[g],campo[g],n[g]);
  if (dia<260 || !fa_seg_tabelas(ano,orig,n,grupos)) return;
  for (unsigned i=0;i<9;i++) {ordem[2*i]=grupos[0][i];ordem[2*i+1]=grupos[1][i];ordem[2*i].seed=ordem[2*i+1].seed=i;}
  qsort(ordem,18,sizeof ordem[0],fa_camp_seed_cmp);
  fa_row *a=grupos[0],*b=grupos[1];
  uint32_t copa[10];
  for (unsigned i=0;i<5;i++) {copa[i]=a[i].placar.club>>14;copa[i+5]=b[i].placar.club>>14;}
  chsc_reter(FA_REV,copa,10);
  uint32_t quartas[]={b[3].placar.club,a[0].placar.club,b[2].placar.club,a[1].placar.club,
                      a[3].placar.club,b[0].placar.club,a[2].placar.club,b[1].placar.club};
  uint32_t tops[4],r2[24],semi[4],r3[14],r4[8],r5[4],r6[2],campeao,vice,outro;
  int desc=fa_descensos(ano,dia,grupos,n,quedas);
  if (!fa_agendar(FA_CAM,50,ano,dia,quartas,4,269,276,1,tops,r2)) return;
  for (unsigned i=0;i<4;i+=2) {
    semi[i]=tops[i];semi[i+1]=tops[i+1];
    if (fa_find(ordem,18,semi[i])<fa_find(ordem,18,semi[i+1])) {
      uint32_t x=semi[i];semi[i]=semi[i+1];semi[i+1]=x;
    }
  }
  int semis_prontas=fa_agendar(FA_CAM,51,ano,dia,semi,2,283,290,1,tops,r3);
  if (semis_prontas) {

    if (ano==2026 && tops[0]>>14==140332 && tops[1]>>14==140027) {tops[0]=140027u<<14;tops[1]=140332u<<14;}
    if (fa_agendar(FA_CAM,52,ano,dia,tops,1,297,0,0,&campeao,&vice)) r4[0]=vice;
    else campeao=0;
  } else campeao=0;
  if (!desc) return;
  uint32_t cairam[4];for (unsigned i=0;i<4;i++) cairam[i]=quedas[i]>>14;
  chsc_reter(fa_segunda[2],cairam,4);
  fa_ordenar_ids(r2,4,ordem,18);
  for (unsigned i=4,k=4;i<9;i++) {
    fa_row *x=a+i,*y=b+i;
    if (fa_geral(x,y)>0) {fa_row* aux=x;x=y;y=aux;}
    r2[k++]=x->placar.club;r2[k++]=y->placar.club;
  }
  fa_row* ra[5],*rb[5];
  for (unsigned g=2;g<4;g++) for (unsigned i=0,k=0;i<n[g] && k<5;i++)
    if (!has_club(quedas,4,grupos[g][i].placar.club)) (g==2?ra:rb)[k++]=grupos[g]+i;
  for (unsigned i=0;i<5;i++) {
    fa_row *x=ra[i],*y=rb[i];
    int cmp=y->placar.points*x->placar.games-x->placar.points*y->placar.games;
    if (cmp>0 || (!cmp && fa_geral(x,y)>0)) {fa_row* aux=x;x=y;y=aux;}
    r2[14+2*i]=x->placar.club;r2[15+2*i]=y->placar.club;
  }
  uint32_t ganham[12];
  if (!fa_chave(ano,dia,50,r2,24,283,290,ganham) || !semis_prontas) return;
  fa_ordenar_ids(r3,2,ordem,18);memcpy(r3+2,ganham,12*sizeof *ganham);
  if (!fa_chave(ano,dia,51,r3,14,295,304,r4+1) || !campeao || !fa_chave(ano,dia,52,r4,8,310,318,r5) ||
      !fa_chave(ano,dia,53,r5,4,325,332,r6) || !fa_chave(ano,dia,54,r6,2,339,346,&outro)) return;
  uint32_t promovidos[]={campeao>>14,outro>>14};chsc_reter(FA_CAM,promovidos,2);
}

__declspec(dllexport) int fl26_swiss_federal_movimentos(int ano,uint32_t* out,int cap)
{
  if (!fa_ativa() || !out || cap<6 || orc_cal_year()!=ano+1) return 0;
  return fl26_swiss_kept_table(FA_CAM,120,out,2)==2 &&
         fl26_swiss_kept_table(fa_segunda[2],120,out+2,4)==4?6:0;
}
