#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

static unsigned char* reg_test(uint16_t);
static unsigned char* round_test(uint16_t,uint32_t);
static unsigned char* match_test(uint16_t);
static unsigned char* matches_test(uint32_t*);
static int schedule_test(uint16_t,uint8_t,uint32_t*,unsigned,int,int);
static void inscrever_a(const uint32_t*);
static int year_test=2026,day_test,dates[76];
static unsigned char* block_test;
#include "fl26swiss.c"

static unsigned char regs[3][0x314],rd[3][0x210],pool[32][MATCH_STRIDE];
static uint32_t aberta[32],preliminar[26];
static unsigned qtd,etapas_a,etapas_b;
static unsigned ler(void){unsigned v;assert(scanf("%u",&v)==1);return v;}
static unsigned char* reg_test(uint16_t r)
{
  return r==OFI_A?regs[0]:r==OFIB_GR2?regs[1]:r==OFIB_PRE?regs[2]:NULL;
}
static unsigned char* round_test(uint16_t r,uint32_t k)
{
  if(r==OFI_A_CUP && k==50)return rd[0];
  if(r==OFI_A_CUP && k==49)return rd[1];
  if(r==OFIB_PRE && k==51)return rd[2];
  return NULL;
}
static unsigned char* match_test(uint16_t id){return id && id<=qtd?pool[id]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=qtd;return pool[1];}

static unsigned jogo(uint16_t r,uint8_t k,uint32_t h,uint32_t v,unsigned x,unsigned y)
{
  unsigned id=++qtd;assert(id<32);
  unsigned char* m=pool[id];
  *(uint32_t*)m=id;*(uint16_t*)(m+4)=r;m[6]=k;m[7]=0x40;
  *(uint16_t*)(m+8)=year_test;
  *(uint32_t*)(m+0x14)=h;*(uint32_t*)(m+0x18)=v;
  m[0x1c]=x;m[0x1f]=y;
  return id;
}

static void chave(uint16_t r,uint8_t k,unsigned n,const uint32_t* a,const uint32_t* b)
{
  unsigned char* rodada=round_test(r,k);assert(rodada);
  *(uint16_t*)rodada=r;rodada[0x204]=n;
  for(unsigned i=0;i<n;i++){
    uint32_t h=a[i]<<14,v=b[i]<<14,*s=ko_slot(rodada,i);
    s[0]=h;s[1]=v;s[3]=i<<22;
    unsigned ida=jogo(r,k,h,v,i+1,0),volta=jogo(r,k,v,h,0,1);
    s[2]=ida|(volta<<16);
  }
}

static int schedule_test(uint16_t r,uint8_t k,uint32_t* t,unsigned n,int a,int b)
{
  assert(r==OFIB_PRE && k==48 && n==13 && a==106 && b==113);
  for(unsigned i=0;i<26;i++) preliminar[i]=t[i]>>14;
  etapas_b++;
  return 1;
}

static void inscrever_a(const uint32_t* campo)
{
  uint32_t* reg=rec_clubs(regs[0]);
  for(unsigned i=0;i<32;i++){aberta[i]=campo[i]>>14;reg[31-i]=campo[i];}
  *(uint32_t*)(regs[0]+0x308)=32u<<16;
  jogo(OFI_A,0,campo[0],campo[1],0,0);
  etapas_a++;
}

static void conferir_campos(const uint32_t* a,const uint32_t* b,const uint32_t* direitos)
{
  for(unsigned i=0;i<14;i++) assert(ofi_tem(a,32,direitos[i]));
  for(unsigned i=0;i<32;i++) assert(ofi_depto(a[i]) && !ofi_tem(a,i,a[i]) && !ofi_tem(b,52,a[i]));
  for(unsigned i=0;i<52;i++) assert(ofi_depto(b[i]) && !ofi_tem(b,i,b[i]));
}

int main(void)
{
  uint32_t config[400];unsigned n=ler();assert(n<400);
  for(unsigned i=0;i<n;i++) config[i]=ler();
  assert(fl26_swiss_brgrid(config,n)==96);
  n=ler();assert(n<400);for(unsigned i=0;i<n;i++) config[i]=ler();
  assert(fl26_swiss_brregional(config,n)==4);
  const unsigned abertura_dia=brreg[0].first;
  uint32_t vida[19]={2026};for(unsigned i=1;i<19;i++)vida[i]=ler();
  uint32_t a[32],b[52],c[19];
  assert(ofi_preencher(vida,a,b) && !memcmp(a,ofia_abertura,sizeof a) && !memcmp(b,ofib_abertura,sizeof b));
  conferir_campos(a,b,vida+1);
  uint32_t trocado=vida[1],segundo=vida[2];
  vida[1]=78806; /* Único cadastrado de Cerro Largo; usa a primeira reserva esportiva da B. */
  assert(ofi_preencher(vida,a,b) && ofi_tem(b,52,trocado));
  conferir_campos(a,b,vida+1);
  vida[2]=vida[1];assert(!ofi_preencher(vida,a,b));
  vida[2]=segundo;

  block_test=calloc((size_t)TODAY_OFF+32,1);assert(block_test);g_base=1;
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  *(uint32_t*)(regs[0]+0x80)=826;*(uint32_t*)(regs[1]+0x80)=827;
  uint32_t perdedores[]={78880,78801,78835,78858,78855,78862,78846,78866,78837,78819};
  chave(OFI_A_CUP,50,8,vida+1,perdedores);
  chave(OFI_A_CUP,49,2,vida+9,perdedores+8);
  day_test=199;ofi_virada_tick(2026,day_test);assert(!ofi_arquivo_ler(2026,c));
  chave(OFIB_PRE,51,4,vida+11,vida+15);
  ofi_virada_tick(2026,day_test);assert(ofi_arquivo_ler(2026,c));
  assert(!memcmp(vida,c,15*sizeof *c) && c[15]==vida[15]);
  memset(rd,0,sizeof rd);qtd=0;
  year_test=2027;*(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  day_test=1;assert(ofi_abertura_ano(2027,a,b)==1);conferir_campos(a,b,vida+1);
  assert(ofi_a_geracao_propria(2027));
  day_test=103;ofib_tick(2027,day_test);
  assert(etapas_b==1 && !memcmp(preliminar,b,sizeof preliminar));
  day_test=abertura_dia-4;ofi_virada_tick(2027,day_test);assert(!etapas_a);
  day_test++;ofi_virada_tick(2027,day_test);ofi_virada_tick(2027,day_test);
  assert(etapas_a==1 && !memcmp(aberta,a,sizeof aberta) && !ofi_a_geracao_propria(2027));
  const brgrid_t* g=brreg_grid(OFI_A,32);unsigned slots[32];
  assert(g && g->count==96 && brgrid_slots(g,rec_clubs(regs[0]),slots));
  for(unsigned i=0;i<g->count;i++){
    const brgrid_pair_t* p=&g->pairs[i];
    assert(slots[p->home]/4==slots[p->away]/4);
  }
  vida[0]=2027;day_test=220;chsc_reter(ofi_arquivo(2027),vida,19);
  assert(ofi_arquivo_ler(2026,c) && c[0]==2026 && ofi_arquivo_ler(2027,c) && c[0]==2027);
  free(block_test);
  puts("OFI: permanências, acessos e reservas permanecem legíveis. Campos físicos 32/52, 96 mandos da A e 13 duelos da B.");
}
