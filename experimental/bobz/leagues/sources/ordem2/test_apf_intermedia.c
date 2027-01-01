#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

static unsigned char* reg_test(uint16_t);
static unsigned char* round_test(uint16_t,uint32_t);
static unsigned char* match_test(uint16_t);
static unsigned char* matches_test(uint32_t*);
static int schedule_test(uint16_t,uint8_t,uint32_t*,unsigned,int,int);
static int year_test=2026,day_test=315;
static unsigned char* block_test;
#include "fl26swiss.c"
#define APF_INT_JOIN_TEST
static int club_find(const uint32_t* l,int n,uint32_t h){for(int i=0;i<n;i++)if(l[i]>>14==h>>14)return i;return -1;}
#include "apf_intermedia_join.h"

static unsigned char regs[3][0x314],pool[421][MATCH_STRIDE];
static unsigned qtd;
static unsigned ler(void){unsigned v;assert(scanf("%u",&v)==1);return v;}
static unsigned char* reg_test(uint16_t r){return r==343?regs[0]:r==542?regs[1]:r==64019?regs[2]:NULL;}
static unsigned char* round_test(uint16_t r,uint32_t k){(void)r;(void)k;return NULL;}
static unsigned char* match_test(uint16_t i){return i && i<=qtd?pool[i]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=qtd;return pool[1];}
static int schedule_test(uint16_t r,uint8_t k,uint32_t* t,unsigned n,int a,int b){
  (void)r;(void)k;(void)t;(void)n;(void)a;(void)b;abort();
}

int main(void)
{
  unsigned ng=ler();assert(ng==796);uint32_t g[796];for (unsigned i=0;i<ng;i++)g[i]=ler();
  assert(fl26_swiss_brgrid(g,ng)==264);
  block_test=calloc(1,0x02000000);assert(block_test);g_base=1;
  *(uint16_t*)(block_test+TODAY_OFF+8)=2026;
  *(uint32_t*)(regs[0]+0x308)=17u<<16;
  *(uint32_t*)(regs[1]+0x80)=440;
  *(uint32_t*)(regs[2]+0x80)=841;
  uint32_t b[19],inter[16],orig_inter[16],ufi[14],orig_ufi[14],feito[6],mov[7];
  for(unsigned i=0;i<17;i++)b[i]=rec_clubs(regs[0])[i]=ler()<<14;
  for(unsigned i=0;i<16;i++)inter[i]=orig_inter[i]=ler()<<14;
  for(unsigned i=0;i<14;i++)ufi[i]=orig_ufi[i]=ler()<<14;
  for(unsigned i=1;i<=272;i++) {
    unsigned a=ler(),v=ler(),x=ler(),y=ler();unsigned char* p=pool[i];
    *(uint32_t*)p=i;*(uint16_t*)(p+4)=343;*(uint16_t*)(p+8)=2026;p[7]=0x40;
    *(uint32_t*)(p+0x14)=a<<14;*(uint32_t*)(p+0x18)=v<<14;p[0x1c]=x;p[0x1f]=y;
  }
  qtd=271;apf_intermedia_tick(2026,315);assert(!final_of(APF_METRO_FECHO));
  qtd=272;apf_intermedia_tick(2026,315);
  const uint32_t prof[]={73516,73518,73509,73505,73512,73517,73526},nacional[]={77724,79610};
  day_test=340;chsc_reter(APF_HI_RET,prof,7);chsc_reter(APF_NB_CHAVE,nacional,2);
  year_test=2027;day_test=1;*(uint16_t*)(block_test+TODAY_OFF+8)=2027;
  assert(fl26_swiss_apf_intermedia_fechamento(2026,feito,6)==6);
  assert(fl26_swiss_apf_intermedia_fechamento(2027,feito,6)==0);
  const uint32_t esperado[]={73527,73531,73512,73517,73526,77724};
  assert(!memcmp(esperado,feito,sizeof esperado));
  int n=17;assert(apf_int_trocar(inter,b,&n,ufi,feito,0,78745u<<14,mov) && n==18);
  for (unsigned i=0;i<6;i++) assert(mov[i]>>14==feito[i]);
  assert(club_find(inter,16,77724u<<14)>=0 && club_find(b,n,73526u<<14)>=0);
  assert(!apf_int_trocar(inter,b,&n,ufi,feito,0,78745u<<14,mov));
  uint32_t novos[14];for(unsigned i=0;i<14;i++)novos[i]=ufi[i]>>14;
  assert(fl26_swiss_apf_ufi_inscrever(2027,novos,14)==14);
  day_test=160;
  for (unsigned z=0,p=0;z<4;z++) {
    uint32_t l[4];assert(apf_nb_campo(z,2027,l));
    for(unsigned i=0;i<apf_nb_larguras[z];i++)assert(l[i]>>14==novos[p++]);
  }
  /* O mesmo campo fecha sem aumentar a B quando um dos três retorna à UFI. */
  for(unsigned i=0;i<17;i++) b[i]=rec_clubs(regs[0])[i];
  b[17]=77725u<<14;n=18;memcpy(ufi,orig_ufi,sizeof ufi);
  memcpy(inter,orig_inter,sizeof inter);feito[4]=73524;
  assert(!apf_int_trocar(inter,b,&n,ufi,feito,3,0,mov));
  assert(apf_int_trocar(inter,b,&n,ufi,feito,4,0,mov) && n==18 && club_find(ufi,14,73524u<<14)>=0);
#ifdef APF_IMPAR_QA
  day_test=340;g_nfinal=0;
  const uint32_t metro[]={2027,73527,73531},rep[]={73531,77724};
  chsc_reter(APF_METRO_FECHO,metro,3);chsc_reter(APF_HI_RET,prof,7);chsc_reter(APF_NB_CHAVE,nacional,2);
  const uint32_t extras[]={73512,73517,73526,73505};
  for(unsigned i=0;i<4;i++) rec_clubs(regs[0])[17+i]=extras[i]<<14;
  *(uint32_t*)(regs[0]+0x308)=21u<<16;qtd=0;
  for(unsigned a=0;a<21;a++) for(unsigned v=0;v<21;v++) if(a!=v) {
    unsigned char* jogo=pool[++qtd];*(uint16_t*)jogo=qtd;*(uint16_t*)(jogo+4)=343;
    jogo[6]=0;jogo[7]=0x40;*(uint16_t*)(jogo+8)=2027;
    *(uint32_t*)(jogo+0x14)=rec_clubs(regs[0])[a];*(uint32_t*)(jogo+0x18)=rec_clubs(regs[0])[v];
    jogo[0x1c]=a<v?2:0;jogo[0x1f]=a<v?0:2;
  }
  uint32_t quedas[2];assert(qtd==420 && apf_b_descensos(2027,quedas)==2);
  unsigned pt=0,j=0;apf_b_anterior(2027,73526,&pt,&j);assert(pt==6 && j==40);
  apf_b_anterior(2027,73505,&pt,&j);assert(pt==0 && j==40);
  year_test=2028;day_test=1;*(uint16_t*)(block_test+TODAY_OFF+8)=2028;
  uint32_t impar[7];assert(!fl26_swiss_apf_intermedia_impar(2027,impar,7));
  year_test=2027;day_test=341;*(uint16_t*)(block_test+TODAY_OFF+8)=2027;
  chsc_reter(APF_NB_PROMO,rep,2);
  year_test=2028;day_test=1;*(uint16_t*)(block_test+TODAY_OFF+8)=2028;
  assert(fl26_swiss_apf_intermedia_impar(2027,impar,7)==7 && impar[0]==73527 && impar[3]==73531);
  assert(impar[4]==prof[4] && impar[6]==prof[6]);
  puts("Intermedia ímpar: sete direitos lidos em janeiro e campanha de 21 clubes retida.");
#endif
  free(block_test);
  puts("Intermedia: 272 jogos na B, três acessos de 2026, campos 16/18/14, inscrições UFI em junho e retorno alternativo ao interior.");
}
