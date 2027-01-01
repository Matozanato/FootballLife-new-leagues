#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

static unsigned char* reg_test(uint16_t);
static unsigned char* round_test(uint16_t,uint32_t);
static unsigned char* match_test(uint16_t);
static unsigned char* matches_test(uint32_t*);
static int schedule_test(uint16_t,uint8_t,uint32_t*,unsigned,int,int);
static void replay_agendar(uint16_t,uint8_t,int,uint32_t*,unsigned,const uint16_t[][2],int,int);
static int year_test=2026,day_test;
static unsigned char* block_test;
#include "fl26swiss.c"

static unsigned char regs[3][0x314],rd[6][0x210],pool[146][MATCH_STRIDE];
typedef struct {unsigned k,h,v,d,x,y,p,q;} jogo_t;
static jogo_t jogos[17];
static unsigned qtd,inseridos,cenario;
static unsigned ler(void){unsigned v;assert(scanf("%u",&v)==1);return v;}
static unsigned char* reg_test(uint16_t k){return k==PA_A?regs[0]:k==PA_B?regs[1]:k==PA_KO?regs[2]:NULL;}
static unsigned char* round_test(uint16_t r,uint32_t k){return r==PA_KO && k>=50 && k<=55?rd[k-50]:NULL;}
static unsigned char* match_test(uint16_t id){return id && id<=qtd?pool[id]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=qtd;return pool[1];}
static int schedule_test(uint16_t r,uint8_t k,uint32_t* t,unsigned n,int a,int b){
  (void)r;(void)k;(void)t;(void)n;(void)a;(void)b;abort();
}

static unsigned gravar(uint16_t r,jogo_t p)
{
  unsigned i=++qtd;assert(i<146);
  unsigned char* m=pool[i];*(uint32_t*)m=i;*(uint16_t*)(m+4)=r;m[6]=p.k;m[7]=0x40;
  *(uint16_t*)(m+8)=2026;
  *(uint32_t*)(m+0x14)=p.h<<14;*(uint32_t*)(m+0x18)=p.v<<14;
  m[0x1c]=p.x;m[0x1f]=p.y;m[0x1e]=p.p;m[0x21]=p.q;
  return i;
}

static unsigned placar(uint8_t f,uint32_t h,uint32_t v,unsigned dia)
{
  for (unsigned i=0;i<17;i++) if (jogos[i].k==f && jogos[i].h==h>>14 && jogos[i].v==v>>14) {
    jogo_t j=jogos[i];assert(j.d==dia);inseridos++;
    if (f==54 && h>>14==78302 && cenario) {j.x=0;j.y=cenario==1?0:1;}
    return gravar(PA_KO,j);
  }
  abort();
}

static void replay_agendar(uint16_t r,uint8_t k,int hoje,uint32_t* t,unsigned n,const uint16_t d[][2],int abre,int limite)
{
  if (hoje<abre || hoje>limite || ko_slots(round_test(r,k))) return;
  unsigned ultima=0;
  for (unsigned i=0;i<n;i++) if((d[i][1]?d[i][1]:d[i][0])>ultima) ultima=d[i][1]?d[i][1]:d[i][0];
  if (hoje<(int)ultima) return;
  unsigned char* rodada=round_test(r,k);assert(rodada);
  *(uint16_t*)rodada=r;rodada[0x204]=n;
  for (unsigned i=0;i<n;i++) {
    uint32_t* slot=ko_slot(rodada,i);uint32_t h=t[2*i],v=t[2*i+1];
    slot[0]=h;slot[1]=v;slot[2]=UINT32_MAX;slot[3]=i<<22;
    uint16_t* pernas=(uint16_t*)(slot+2);
    pernas[0]=placar(k,h,v,d[i][0]);
    if(d[i][1]) pernas[1]=placar(k,v,h,d[i][1]);
  }
}

int main(int argc,char** argv)
{
  assert(argc==2);cenario=atoi(argv[1]);
  block_test=calloc(1,0x02000000);assert(block_test);g_base=1;
  *(uint16_t*)(block_test+TODAY_OFF+8)=2026;
  *(uint32_t*)(regs[2]+0x80)=PA_CID;
  for (unsigned z=0;z<2;z++) {
    unsigned n=8+z;*(uint32_t*)(regs[z]+0x308)=n<<16;
    for (unsigned i=0;i<n;i++) rec_clubs(regs[z])[i]=ler()<<14;
  }
  assert(br_comp_groups(PA_CID)==&pa_menu && br_make_group_view(&pa_menu));
  assert(br_group_rows[0][0].played==0 && br_group_rows[1][0].played==0);
  for (unsigned i=0;i<128;i++) {unsigned a=ler(),b=ler(),x=ler(),y=ler();gravar(i<56?PA_A:PA_B,(jogo_t){0,a,b,0,x,y,0,0});}
  for(unsigned i=0;i<17;i++) {jogo_t j={ler(),ler(),ler(),ler(),ler(),ler(),ler(),ler()};jogos[i]=j;}
  uint32_t esperado[5]={ler(),ler(),ler(),ler(),0};esperado[4]=esperado[cenario==2?3:2];
  for (unsigned z=0;z<2;z++) {
    fa_row t[10];unsigned n=pa_tabela(z?PA_B:PA_A,2026,t);
    assert(n==8+z);
    for (unsigned i=0;i<n;i++) assert(t[i].placar.club==rec_clubs(regs[z])[i]);
  }
  assert(br_make_group_view(&pa_menu));
  assert(br_group_rows[0][0].pts==33 && br_group_rows[1][0].pts==31);
  for(day_test=253;day_test<315;day_test++) pa_tick(2026,day_test);
  assert(inseridos==17 && qtd==145);
  year_test=2027;day_test=1;*(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  uint32_t v[5];assert(fl26_swiss_promocional_fechamento(2026,v,5)==5);
  assert(!memcmp(v,esperado,sizeof esperado));
  assert(!fl26_swiss_promocional_fechamento(2025,v,5));
  free(block_test);
  printf("Promocional: 128 jogos, 16 decisivos mais a desfiliação da C, promoção simulada %u.\n",cenario);
}
