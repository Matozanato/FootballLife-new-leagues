#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

static unsigned char* reg_test(uint16_t);
static unsigned char* round_test(uint16_t,uint32_t);
static unsigned char* match_test(uint16_t);
static unsigned char* matches_test(uint32_t*);
static int schedule_test(uint16_t,uint8_t,uint32_t*,unsigned,int,int);
static void listar(uint16_t,const uint32_t*,unsigned);
static int year_test=2026,day_test=219;
static unsigned char* block_test;
static unsigned qtd,datas[301];
#include "fl26swiss.c"

static unsigned char regs[6][0x314],pool[301][MATCH_STRIDE];
typedef struct {unsigned f,r,a,b,d,x,y;int usado;} partida_t;
static partida_t fonte[300];
static uint32_t esperados[2][16];

static unsigned ler(void){unsigned v;assert(scanf("%u",&v)==1);return v;}
static unsigned char* reg_test(uint16_t r){
  if (r==224) return regs[4];
  if (r==341) return regs[5];
  return r>=ASC_EC_A && r<=ASC_EC_FINAL?regs[r-ASC_EC_A]:NULL;
}
static unsigned char* round_test(uint16_t r,uint32_t k){(void)r;(void)k;return NULL;}
static unsigned char* match_test(uint16_t id){return id && id<=qtd?pool[id]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=qtd;return pool[1];}
static int schedule_test(uint16_t r,uint8_t k,uint32_t* t,unsigned n,int a,int b){
  (void)r;(void)k;(void)t;(void)n;(void)a;(void)b;abort();
}

static void listar(uint16_t rid,const uint32_t* t,unsigned n)
{
  unsigned f=rid-ASC_EC_A;
  assert(n==asc_ec_larguras[f]);
  if (f>=2) for (unsigned i=0;i<n;i++) assert(t[i]>>14==esperados[f-2][i]);
  unsigned char* reg=reg_test(rid);
  *(uint16_t*)reg=rid;*(uint16_t*)(reg+0x2fc)=year_test;*(uint32_t*)(reg+0x308)=n<<16;
  for (unsigned i=0;i<n;i++) rec_clubs(reg)[n-1-i]=t[i];
  const brgrid_t* grade=brreg_grid(rid,n);assert(grade && grade->count==asc_ec_jogos[f]);
  for (unsigned i=0;i<grade->count;i++) {
    const brgrid_pair_t* p=grade->pairs+i;
    unsigned a=grade->ids[p->home],b=grade->ids[p->away],j=0;
    while (j<300 && (fonte[j].f!=f || fonte[j].a!=a || fonte[j].b!=b)) j++;
    assert(j<300 && !fonte[j].usado && fonte[j].r==p->md+1u);
    partida_t* jogo=fonte+j;jogo->usado=1;
    unsigned id=++qtd;assert(id<=300);
    unsigned char* m=pool[id];*(uint32_t*)m=id;*(uint16_t*)(m+4)=rid;*(uint16_t*)(m+8)=year_test;
    unsigned mes=11;while(jogo->d<MONTH0[mes])--mes;
    m[10]=mes+1;m[11]=jogo->d-MONTH0[mes]+1;datas[id]=jogo->d;
    *(uint32_t*)(m+0x14)=a<<14;*(uint32_t*)(m+0x18)=b<<14;
    m[0x1c]=jogo->x;m[0x1f]=jogo->y;
  }
}

int main(void)
{
  for (unsigned i=0;i<16;i++) esperados[0][i]=ler();
  for (unsigned i=0;i<4;i++) esperados[1][i]=ler();
  for (unsigned i=0;i<300;i++) {
    partida_t* p=fonte+i;p->f=ler();p->r=ler();p->a=ler();p->b=ler();p->d=ler();p->x=ler();p->y=ler();
  }
  unsigned c=ler(),v=ler();
  block_test=calloc(1,0x02000000);assert(block_test);*(uint16_t*)(block_test+TODAY_OFF+8)=year_test;g_base=1;
  for (unsigned i=0;i<4;i++) *(uint32_t*)(regs[i]+0x80)=ASC_EC_CID;
  assert(asc_ec_ativo());
  for (day_test=215;day_test<=352;day_test++) {
    for (unsigned i=1;i<=qtd;i++) if (datas[i]<=(unsigned)day_test)pool[i][7]|=0x40;
    asc_ec_tick(year_test,day_test);asc_ec_tick(year_test,day_test);
    if (qtd) {
      const brreg_t* menu=br_comp_groups(ASC_EC_CID);
      assert(menu==&asc_ec_menu && menu->ngroups==(qtd==300?13:qtd==288?12:8) && br_make_group_view(menu));
    }
  }
  if(qtd!=300)fprintf(stderr,"No fechamento: %u jogos, %d grades\n",qtd,brgrid_count);
  assert(qtd==300);
  for (unsigned i=0;i<300;i++) assert(fonte[i].usado);
  year_test=2027; day_test=1;*(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  uint32_t sobem[4];int n=fl26_swiss_ascenso_ec_fechamento(2026,sobem,4);
  if(n!=4)fprintf(stderr,"Virada em %d/%d, g_base %llu, mantidos %u, retorno %d\n",
                  orc_cal_year(),today(),(unsigned long long)g_base,g_nfinal,n);
  assert(n==4 && sobem[0]==c && sobem[1]==v && sobem[2]==73495 && sobem[3]==73490);
  *(uint32_t*)(regs[4]+0x308)=16u<<16;*(uint32_t*)(regs[5]+0x308)=12u<<16;
  for (unsigned i=0;i<16;i++) rec_clubs(regs[4])[i]=(4000u+i)<<14;
  for (unsigned i=0;i<12;i++) rec_clubs(regs[5])[i]=(5000u+i)<<14;
  rec_clubs(regs[5])[0]=c<<14;rec_clubs(regs[5])[1]=v<<14;
  unsigned alteradas=0;
  for (unsigned f=0;f<2;f++) {
    uint32_t t[24];assert(asc_ec_campo(f,2027,t));
    for (unsigned i=0;i<24;i++) alteradas+=t[i]>>14!=asc_ec_inscritos[f][i];
  }
  assert(alteradas==2);
  free(block_test);
  printf("Ascenso Nacional: 300 partidas, 13 paginas, com %u e %u classificados a Serie B.\n",c,v);
}
