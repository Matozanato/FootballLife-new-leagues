#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

static unsigned char* reg_test(uint16_t);
static unsigned char* round_test(uint16_t,uint32_t);
static unsigned char* match_test(uint16_t);
static unsigned char* matches_test(uint32_t*);
static int schedule_test(uint16_t,uint8_t,uint32_t*,unsigned,int,int);
static int pe_test_read(unsigned,int,uint32_t*,int);
static void pe_test_store(uint16_t,const uint32_t*,unsigned);
static uint32_t pe_test_handle(uint32_t);
static int year_test=2026,day_test=360,dates[76];
static unsigned char* block_test;
#include "fl26swiss.c"
#ifndef PE_INF_ARQUIVO
#include <peru_inferiores_runtime.h>
#endif

static unsigned char regs[9][0x314];
static unsigned char marcado[MATCH_STRIDE];
static unsigned tem_marcado;
static uint32_t direitos[13];
static unsigned concluiu,gravacoes,falha;
static unsigned ler(void){unsigned v;assert(scanf("%u",&v)==1);return v;}
static unsigned char* reg_test(uint16_t r)
{
  if (r>=LIGA3_BASE && r<LIGA3_BASE+4) return regs[r-LIGA3_BASE];
  if (r==344 || r==226) return regs[r==344?7:8];
  return r==LIGA3_BASE+7?regs[4]:r==CPERU_REG+5?regs[5]:r==TC_CHAVE?regs[6]:NULL;
}
static unsigned char* round_test(uint16_t r,uint32_t k){(void)r;(void)k;return NULL;}
static unsigned char* match_test(uint16_t id){(void)id;return NULL;}
static unsigned char* matches_test(uint32_t* n){*n=tem_marcado;return marcado;}
static int schedule_test(uint16_t r,uint8_t k,uint32_t* t,unsigned n,int a,int b)
{
  (void)r;(void)k;(void)t;(void)n;(void)a;(void)b;abort();
}

static void pe_test_store(uint16_t rid,const uint32_t* campo,unsigned n)
{
  unsigned char* r=reg_test(rid);assert(r);
  if (++gravacoes==falha) return;
  *(uint32_t*)(r+0x308)=n<<16;
  memcpy(rec_clubs(r),campo,n*sizeof *campo);
}

static uint32_t pe_test_handle(uint32_t id){return id<<14;}

static int pe_test_read(unsigned origem,int ano,uint32_t* ids,int cap)
{
  if (ano!=2026 || origem>=concluiu) return 0;
  if (origem==0) {
    assert(cap>=4);ids[0]=73561;ids[1]=73571;
    memcpy(ids+2,direitos,2*sizeof *ids);
    return 4;
  }
  if (origem==1) {
    assert(cap>=9);memcpy(ids,direitos+2,9*sizeof *ids);
    return 9;
  }
  assert(cap>=2);memcpy(ids,direitos+11,2*sizeof *ids);
  return 2;
}

int main(void)
{
  uint32_t l2[18],l3[37],t[4],s2[18],s3[32],v[13],f[4][8],edicao[74],elite[18];
  for(unsigned i=0;i<18;i++)l2[i]=ler();
  for(unsigned i=0;i<37;i++)l3[i]=ler();
  for(unsigned i=0;i<13;i++)direitos[i]=ler();
  for(unsigned i=0;i<4;i++)t[i]=ler();
  for(unsigned i=0;i<18;i++)s2[i]=ler();
  for(unsigned i=0;i<32;i++)s3[i]=ler();
  for(unsigned i=0;i<74;i++)edicao[i]=ler();
  for(unsigned i=0;i<18;i++)elite[i]=ler();
  *(uint32_t*)(regs[4]+0x80)=832;*(uint32_t*)(regs[5]+0x80)=833;
  g_base=1;assert(fl26_swiss_peru_inferiores(2026,v,13)==-1);
  *(uint32_t*)(regs[6]+0x80)=TC_CID;
  for(unsigned g=0,i=0;g<4;g++) {
    unsigned n=liga3_larguras[g];*(uint32_t*)(regs[g]+0x308)=n<<16;
    for(unsigned j=0;j<n;j++)rec_clubs(regs[g])[n-j-1]=l3[i++]<<14;
  }
  state_sync();
  concluiu=2;pe_inf_tick(2026,360);assert(!fl26_swiss_peru_inferiores(2026,v,13));
  concluiu=3;pe_inf_tick(2026,360);assert(fl26_swiss_peru_inferiores(2026,v,13)==13);
  assert(g_nfinal==2);g_nfinal=0;year_test=2027;day_test=5;
  memset(regs,0,4*sizeof regs[0]);
  g_st_off=-0x7fffffff;state_sync();
  uint32_t antigo[37];assert(pe_inf_campo(2026,antigo) && !memcmp(antigo,l3,sizeof antigo));
  assert(fl26_swiss_peru_inferiores(2026,v,13)==13 && !memcmp(v,direitos,sizeof v));
  assert(!fl26_swiss_peru_inferiores(2027,v,13));
  assert(pe_inf_liga2(l2,v) && !memcmp(l2,s2,sizeof l2) && !pe_inf_liga2(l2,v));
  const uint8_t prefs[][4]={{0,1,2,3},{3,2,1,0},{2,1,3,0},{1,0,2,3}};
  assert(pe_inf_liga3(antigo,v,t,prefs,f));
  for(unsigned i=0;i<32;i++)assert(pe_inf_pos(&f[0][0],32,s3[i])>=0);
  uint32_t campeao=t[0];t[0]=v[12];assert(!pe_inf_liga3(antigo,v,t,prefs,f));t[0]=campeao;
  day_test=63;
  uint32_t prem[]={2026,t[0],t[1],t[2],t[3]};chsc_reter(TC_PREMIOS,prem,5);
  *(uint32_t*)(regs[7]+0x308)=18u<<16;*(uint32_t*)(regs[8]+0x308)=18u<<16;
  for(unsigned i=0,k=0;i<18;i++) {
    rec_clubs(regs[7])[i]=s2[i]==v[2]?v[0]<<14:s2[i]==v[11]?v[1]<<14:s2[i]<<14;
    rec_clubs(regs[8])[i]=elite[i]<<14;
    if(i<4){*(uint32_t*)(regs[i]+0x308)=liga3_larguras[i]<<16;
      for(unsigned p=0;p<liga3_larguras[i];p++) rec_clubs(regs[i])[p]=antigo[k++]<<14;}
  }
  assert(!pe_inf_aplicar(2027,63) && !gravacoes);
  uint32_t primeiro=edicao[1];edicao[1]=v[11];
  assert(fl26_swiss_peru_inscritos(edicao,74)==73 && !pe_inf_aplicar(2027,63) && !gravacoes);
  edicao[1]=primeiro;assert(fl26_swiss_peru_inscritos(edicao,74)==73);
  *(uint16_t*)(marcado+4)=344;*(uint16_t*)(marcado+8)=2027;tem_marcado=1;
  assert(!pe_inf_aplicar(2027,63) && !gravacoes);tem_marcado=0;
  unsigned char antes[9][0x314];memcpy(antes,regs,sizeof antes);
  falha=3;assert(!pe_inf_aplicar(2027,63));falha=0;
  for (unsigned i=0;i<9;i++) {
    assert(rec_count(regs[i])==rec_count(antes[i]));
    assert(*(uint32_t*)(regs[i]+0x30c)==*(uint32_t*)(antes[i]+0x30c));
    assert(!memcmp(rec_clubs(regs[i]),rec_clubs(antes[i]),rec_count(regs[i])*sizeof(uint32_t)));
  }
  unsigned n=gravacoes;assert(pe_inf_aplicar(2027,63) && gravacoes==n+5);
  for(unsigned i=0;i<18;i++)assert(rec_clubs(regs[7])[i]>>14==s2[i]);
  for(unsigned g=0;g<4;g++) {
    assert(rec_count(regs[g])==8);
    for(unsigned i=0;i<8;i++)assert(rec_clubs(regs[g])[i]>>14==f[g][i]);
  }
  n=gravacoes;assert(pe_inf_aplicar(2027,63) && gravacoes==n);
  g_nfinal=0;g_st_off=-0x7fffffff;state_sync();
  assert(pe_inf_copa_time(2027,0)==edicao[1] && pe_inf_tradicion_time(2027,0,0)==edicao[51]);
  assert(pe_inf_aplicar(2027,63) && gravacoes==n);
#ifdef PE_LIGA3_ABERTURA
  block_test=calloc(TODAY_OFF+16,1);assert(block_test);
  *(uint16_t*)(block_test+TODAY_OFF+8)=2027;
  for(unsigned g=0;g<4;g++) {
    uint32_t* campo=rec_clubs(regs[g]);
    for(unsigned i=0;i<4;i++){uint32_t h=campo[i];campo[i]=campo[7-i];campo[7-i]=h;}
    uint32_t times[10];assert(liga3_largura(g,2027)==8 && liga3_campo(g,times));
    for(unsigned i=0;i<8;i++)assert(times[i]>>14==f[g][i]);
    assert(liga3_grade(g,times) && brgrid[g].count==56 && brgrid[g].rounds==14);
  }
  for(unsigned g=0;g<6;g++) assert(cperu_montar(g,2027,0));
  for(unsigned g=0;g<4;g++) assert(tc_grade(g,0,2027,0) && tc_grade(g,1,2028,0));
  assert(pe_inf_tradicion_time(2026,0,0)==tc_clubes[0][0]);
  free(block_test);
#endif
  puts("Peru: direitos e 37 inscrições recarregados em janeiro, trocas sem duplicatas e grupos com 8/8/8/8.");
  puts("Abertura peruana: 5 campos gravados, reversão após falha, Copa e Tradición mantidas após recarga.");
}
