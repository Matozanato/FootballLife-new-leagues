#ifndef BR_KIND_KO
#define BR_KIND_KO 46u
#endif
#include "primera_nacional_2026.h"

#define NA_A 333u
#define NA_B 334u
#define NA_IA 1357u
#define NA_IB 2381u
#define NA_KO 3405u
static unsigned na_registrando;

static int na_ativa(void)
{
  const unsigned char* r=get_rec(NA_KO);
  return r && *(const uint32_t*)(r+0x80)==218;
}

static uint32_t na_vaga(uint16_t reg,uint32_t original)
{
  unsigned char* r=get_rec(reg);
  if (!r || rec_count(r)!=18) return 0;
  const uint32_t* t=rec_clubs(r);
  for (int i=0;i<brgrid_count;i++) {
    const brgrid_t* g=brgrid+i;
    if (g->reg!=reg || g->clubs!=18) continue;
    unsigned slots[32];
    if (!brgrid_slots(g,t,slots)) return 0;
    for (unsigned j=0;j<18;j++) if (g->ids[j]==original) return t[slots[j]];
  }
  return 0;
}

static int na_interzonais(unsigned g,uint32_t* clubes)
{
  uint16_t rid=g?NA_IB:NA_IA;
  uint32_t grade[4+3*18]={rid,18|BRGRID_RETURN,2,18};
  for (unsigned i=0;i<9;i++) {
    const unsigned* j=na_inter_2026[g*9+i];
    uint32_t h=na_vaga(j[0],j[1]),a=na_vaga(j[2],j[3]);
    if (!h || !a || same_club(h,a) || has_club(clubes,2*i,h) || has_club(clubes,2*i,a)) return 0;
    clubes[2*i]=h;clubes[2*i+1]=a;
    grade[4+3*i]=1;grade[5+3*i]=h>>14;grade[6+3*i]=a>>14;
    grade[31+3*i]=2;grade[32+3*i]=a>>14;grade[33+3*i]=h>>14;
  }
  return fl26_swiss_brgrid(grade,sizeof grade/sizeof *grade)==18;
}

static void na_listar(uint16_t reg,const uint32_t* clubes)
{
  br_rodadas_nova_edicao(reg,orc_cal_year(),"primera_nacional_runtime");
  na_registrando=reg;orc_list(reg,clubes,18);start_stage(0,reg);
  struct {uint16_t *b,*e,*c;} args={&reg,&reg+1,&reg+1};
  ((regall_fn)(uintptr_t)(g_base+REGALL_RVA))(0,&args);
  run_flush();na_registrando=0;
}

typedef struct {co_row_t linha;unsigned pos;} na_row;

static int na_cmp(const void* p,const void* q)
{
  const na_row *a=p,*b=q;
  if (a->pos!=b->pos) return (int)a->pos-(int)b->pos;
  int d=ur1_cmp(&a->linha,&b->linha);
  return d?d:(int)b->linha.last-(int)a->linha.last;
}

static int na_tabela(int ano,na_row tab[2][18],int completa)
{
  unsigned char* r[]={get_rec(NA_A),get_rec(NA_B)};
  if (!r[0] || !r[1] || rec_count(r[0])!=18 || rec_count(r[1])!=18) return 0;
  for (unsigned g=0;g<2;g++) for (unsigned i=0;i<18;i++) {
    uint32_t id=rec_clubs(r[g])[i];
    unsigned seed=(id>>14)+(unsigned)ano*3821u;
    tab[g][i]=(na_row){.linha={.club=id,.last=br_verde_sorteio(&seed)&0xffffu}};
  }
  uint32_t cap;unsigned total=0;
  const unsigned char* ms=br_matches(&cap);
  uint64_t vistos[36]={0};
  for (uint32_t i=0;ms && i<cap;i++) {
    const unsigned char* m=ms+(size_t)i*MATCH_STRIDE;
    unsigned reg=*(const uint16_t*)(m+4);
    if (*(const uint16_t*)m==0xffff || *(const uint16_t*)(m+8)!=ano || m[6]>=BR_KIND_KO ||
        (reg!=NA_A && reg!=NA_B && reg!=NA_IA && reg!=NA_IB)) continue;
    if (!(m[7]&0x40)) {if (completa) return 0;continue;}
    unsigned h=0,a=0;
    while (h<36 && !same_club(tab[h/18][h%18].linha.club,*(const uint32_t*)(m+0x14))) h++;
    while (a<36 && !same_club(tab[a/18][a%18].linha.club,*(const uint32_t*)(m+0x18))) a++;
    if (h==36 || a==36 || h==a || (vistos[h]&(UINT64_C(1)<<a))) return 0;
    vistos[h]|=UINT64_C(1)<<a;
    co_add(&tab[h/18][h%18].linha,m[0x1c],m[0x1f],0);
    co_add(&tab[a/18][a%18].linha,m[0x1f],m[0x1c],1);total++;
  }
  for (unsigned g=0;g<2;g++) {
    qsort(tab[g],18,sizeof tab[g][0],na_cmp);
    for (unsigned i=0;i<18;i++) {
      if (completa && tab[g][i].linha.games!=36) return 0;
      tab[g][i].pos=i;
    }
  }
  return !completa || total==648;
}

static int na_agendar(unsigned fase,int ano,int hoje,uint32_t* times,unsigned n,int ida,int volta,
                      uint32_t* classificados,uint32_t* fora)
{
  unsigned kind=50+fase;
  uint16_t dias[16][2];
  for (unsigned i=0;i<n;i++) {
    dias[i][0]=ida;dias[i][1]=volta;
    if (ano!=2026) continue;
    for (unsigned j=0;j<sizeof na_ko_2026/sizeof na_ko_2026[0];j++) {
      const unsigned* k=na_ko_2026[j];
      if (k[0]==fase && times[2*i]>>14==k[1] && times[2*i+1]>>14==k[2]) {
        dias[i][0]=k[3];dias[i][1]=k[4];
      }
    }
  }
  chcup_agendar(NA_KO,kind,ano,hoje,times,n,dias,ida,(volta?volta:ida)+7);
  brreg_t cfg={.cup=NA_KO,.year=ano};
  brreg_phase_t etapa={.count=n,.second=volta,.flags=fase>0 && fase<4?(BRREG_POINTS|BRREG_AGGREGATE):0};
  return brreg_kind_results(&cfg,kind,&etapa,classificados,fora);
}

static int na_ordenar(uint32_t* out,const uint32_t* clubs,unsigned n,na_row base[2][18])
{
  na_row t[8];
  if (n>8) return 0;
  for (unsigned i=0;i<n;i++) {
    unsigned j=0;
    while (j<36 && !same_club(clubs[i],base[j/18][j%18].linha.club)) j++;
    if (j==36) return 0;
    t[i]=base[j/18][j%18];
  }
  qsort(t,n,sizeof t[0],na_cmp);
  for (unsigned i=0;i<n;i++) out[i]=t[i].linha.club;
  return 1;
}

#define NA_DESEMPATE 310u
static int na_pontos_q(const void* p,const void* q)
{
  return ((const na_row*)q)->linha.points-((const na_row*)p)->linha.points;
}
static int na_queda(unsigned g,int ano,int dia,const na_row* t,uint32_t* queda)
{
  static int dito[2]={-1,-1};
  queda[0]=t[16].linha.club;queda[1]=t[17].linha.club;
  if (t[15].linha.points!=t[16].linha.points) return 1;
  int varios=t[14].linha.points==t[15].linha.points || t[16].linha.points==t[17].linha.points;
  if (!varios) {
    uint32_t duo[]={t[15].linha.club,t[16].linha.club},fica;
    if (na_agendar(5+g,ano,dia,duo,1,NA_DESEMPATE,0,&fica,queda)) return 1;
    if (dia<=(int)NA_DESEMPATE+7) return 0;
  }

  na_row r[18];
  unsigned lo=15;
  while (lo && t[lo-1].linha.points==t[15].linha.points) lo--;
  memcpy(r,t+lo,(18-lo)*sizeof *r);
  desempate_sorteio(r,18-lo,sizeof *r,na_pontos_q,ano);
  queda[0]=r[16-lo].linha.club;queda[1]=r[17-lo].linha.club;
  if (dito[g]!=ano) {
    dito[g]=ano;
    if (varios) logf("fl26swiss: Primera Nacional %d, zona %c -- %u clubes empatados em pontos na fronteira do descenso "
                     "(art. 111, turno nao modelado): sorteio, descem %u e %u (E3)",ano,'A'+g,18-lo-(t[17].linha.points!=
                     t[15].linha.points),queda[0]>>14,queda[1]>>14);
    else logf("fl26swiss: Primera Nacional %d, zona %c -- desempate do descenso (kind %u, dia %u) sem resultado ate o "
              "dia %d: sorteio, desce %u (E3)",ano,'A'+g,55+g,NA_DESEMPATE,dia,queda[0]>>14);
  }
  return 1;
}

static void na_tick(int ano,int dia)
{
  if (!na_ativa() || ano<2026 || dia<25) return;
  if (dia<90) for (unsigned g=0;g<2;g++) {
    uint16_t rid=g?NA_IB:NA_IA;
    uint32_t times[18];
    if (!br_reg_matches(rid,ano,NULL) && na_interzonais(g,times)) na_listar(rid,times);
  }
  na_row t[2][18];
  if (dia<295 || !na_tabela(ano,t,1)) return;
  na_row *a=t[0],*b=t[1];
  uint32_t quedas[2][2];
  int fronteira=na_queda(0,ano,dia,a,quedas[0]) & na_queda(1,ano,dia,b,quedas[1]);
  uint32_t final[]={a[0].linha.club,b[0].linha.club},campeao,vice;
  int primeiro=na_agendar(0,ano,dia,final,1,318,0,&campeao,&vice);
  uint32_t duplas[14],ganhos[8];
  for (unsigned i=1,k=0;i<=3;i++) {
    duplas[k++]=a[i].linha.club;duplas[k++]=b[8-i].linha.club;
    duplas[k++]=b[i].linha.club;duplas[k++]=a[8-i].linha.club;
  }
  uint32_t quintos[]={a[4].linha.club,b[4].linha.club};
  if (!na_ordenar(duplas+12,quintos,2,t)) return;
  if (!na_agendar(1,ano,dia,duplas,7,317,0,ganhos,NULL) || !primeiro) return;
  uint32_t ordem[8],rank[8];
  if (!na_ordenar(rank+1,ganhos,7,t)) return;
  rank[0]=vice;memcpy(ordem,rank,sizeof ordem);
  for (unsigned etapa=2,n=8;etapa<=4;etapa++,n/=2) {
    for (unsigned i=0;i<n/2;i++) {duplas[2*i]=ordem[n-1-i];duplas[2*i+1]=ordem[i];}
    static const unsigned datas[][2]={{324,330},{338,345},{352,359}};
    if (!na_agendar(etapa,ano,dia,duplas,n/2,datas[etapa-2][0],datas[etapa-2][1],ganhos,NULL)) return;
    for (unsigned i=0,k=0;i<8;i++) if (has_club(ganhos,n/2,rank[i])) ordem[k++]=rank[i];
  }
  if (!fronteira) return;
  uint32_t fecho[21]={campeao>>14,ganhos[0]>>14};
  for (unsigned g=0;g<2;g++) {
    for (unsigned i=0;i<2;i++) fecho[2+2*g+i]=quedas[g][i]>>14;
    for (unsigned i=0;i<7;i++) fecho[6+7*g+i]=t[g][i].linha.club>>14;
  }
  fecho[20]=(na_cmp(&a[7],&b[7])<=0?a[7].linha.club:b[7].linha.club)>>14;
  chsc_reter(NA_KO,fecho,21);
}

__declspec(dllexport) int fl26_swiss_nacional_fechamento(int ano,uint32_t* out,int cap)
{
  if (!na_ativa() || !out || cap<21 || orc_cal_year()!=ano+1) return 0;

  const final_t* f=final_of(NA_KO);
  int agora=abs_day();
  if (!f || agora<0 || f->day>=agora-today()) return 0;
  return fl26_swiss_kept_table(NA_KO,120,out,21);
}
