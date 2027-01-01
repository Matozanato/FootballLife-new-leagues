#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static unsigned char* reg_test(uint16_t);
static unsigned char* round_test(uint16_t,uint32_t);
static unsigned char* match_test(uint16_t);
static unsigned char* matches_test(uint32_t*);
static int schedule_test(uint16_t,uint8_t,uint32_t*,unsigned,int,int);
static void lista(uint16_t,const uint32_t*,unsigned);
static void grupos_test(uint16_t,const uint32_t*);
static int year_test,day_test;
static unsigned char* block_test;
static unsigned qtd,dates[300];
#include "fl26swiss.c"

typedef struct {unsigned r,d,h,a,gf,ga;} fixture;
static fixture origem[230];
static unsigned char reg[6][0x314],rondas[3][3][0x210],m[300][MATCH_STRIDE];
static unsigned modalidade;
static uint32_t ids[14];

static unsigned num(void){unsigned v;assert(scanf("%u",&v)==1);return v;}
static unsigned char* reg_test(uint16_t r){
  if(r==VEN_TOP)return reg[0];
  for(unsigned i=0;i<5;i++)if(r==ven_elite_rids[i])return reg[i+1];
  return NULL;
}
static unsigned char* round_test(uint16_t r,uint32_t k){
  if(k<50 || k>54 || k%2)return NULL;
  for(unsigned i=2;i<5;i++)if(r==ven_elite_rids[i])return rondas[i-2][(k-50)/2];
  return NULL;
}
static unsigned char* matches_test(uint32_t* n){*n=qtd;return m[1];}
static unsigned char* match_test(uint16_t id){return id && id<=qtd?m[id]:NULL;}

static void lista(uint16_t rid,const uint32_t* c,unsigned n){
  unsigned char* rr=reg_test(rid);assert(rr && n<=14);
  *(uint32_t*)(rr+0x308)=n<<16;
  memcpy(rec_clubs(rr),c,n*sizeof *c);
}

static unsigned adicionar(fixture j,uint8_t kind){
  assert(qtd<299 && j.d<365 && j.h!=j.a);
  unsigned id=++qtd;
  unsigned char* f=m[id];
  *(uint32_t*)f=id;*(uint16_t*)(f+4)=j.r;*(uint16_t*)(f+8)=year_test;
  f[6]=kind;f[0x1c]=j.gf;f[0x1f]=j.ga;dates[id]=j.d;
  *(uint32_t*)(f+0x14)=j.h<<14;*(uint32_t*)(f+0x18)=j.a<<14;
  return id;
}

static void grupos_test(uint16_t r,const uint32_t* c){
  lista(r,c,8);
  unsigned n=0;
  for(unsigned i=182;i<230;i++)if(origem[i].r==r){adicionar(origem[i],0);n++;}
  assert(n==24);
}

static int schedule_test(uint16_t r,uint8_t k,uint32_t* c,unsigned n,int a,int b){
  unsigned char* rd=round_test(r,k);assert(rd && !ko_slots(rd) && n>0);
  *(uint16_t*)rd=r;rd[0x204]=n;
  unsigned first_home=c[0]>>14,first_away=c[1]>>14;
  if(year_test==2026){
    if(r==3300)assert(first_home==73604 && first_away==73602 && k==54 && n==1 && !b);
    if(r==4324)assert(first_home==71675 && first_away==73604 && k==54 && n==1 && !b);
    if(r==5348)assert(first_home==71675 && first_away==73604 && k==54 && n==1 && b>a);
  } else {
    assert(b>a);
    if(r==3300)assert(k!=50 || (c[1]>>14)==73606);
    if(r==4324)assert(k!=50 || (c[1]>>14)==73609);
    if(r==5348)assert(first_home==73606 && first_away==73609);
  }
  for(unsigned i=0;i<n;i++){
    uint32_t h=c[2*i]>>14,v=c[2*i+1]>>14;
    uint32_t* s=ko_slot(rd,i);s[0]=c[2*i];s[1]=c[2*i+1];s[3]=i<<22;
    unsigned gf=0,ga=0;
    if(!b){gf=(r==3300 || !modalidade)?2:0;ga=1;}
    unsigned j=adicionar((fixture){r,a,h,v,gf,ga},k);
    unsigned l=b?adicionar((fixture){r,b,v,h,2,0},k):0xffff;
    s[2]=j|(l<<16);
  }
  return 1;
}

static void executar(int year,unsigned var){
  year_test=year;modalidade=var;qtd=0;
  memset(rondas,0,sizeof rondas);memset(m,0,sizeof m);
  *(uint16_t*)(block_test+TODAY_OFF+8)=year;
  for(unsigned i=0;i<182;i++)adicionar(origem[i],0);
  uint32_t resultado[6];
  for(day_test=115;day_test<355;day_test++){
    for(unsigned i=1;i<=qtd;i++)if(dates[i]<=(unsigned)day_test)m[i][7]|=0x40;
    if(year==2026 && day_test==151)brgrid_count=1; /* reinício após os grupos */
    ven_elite_tick(year,day_test);
    ven_elite_tick(year,day_test);
    if(day_test<332)assert(!fl26_swiss_ven_elite(year,resultado,6));
  }
  assert(fl26_swiss_ven_elite(year,resultado,6)==6);
  if(year==2026 && var==0){
    assert(qtd==234 && resultado[0]==73604 && resultado[1]==71675 && resultado[2]==73604 && resultado[4]==71675);
  } else if(year==2026){
    assert(qtd==232 && resultado[0]==73604 && !resultado[1] && resultado[2]==73604 && resultado[4]==73604);
  } else {
    assert(qtd==212 && resultado[0]==73609 && resultado[1]==73606 && resultado[2]==73606 && resultado[4]==73609);
  }
  assert(!fl26_swiss_ven_elite(year+1,resultado,6));
  printf("Liga FUTVE %d: %u jogos, campeão %u.\n",year,qtd,resultado[0]);
}

int main(void){
  unsigned n=num();uint32_t grade[4+3*182];assert(n==sizeof grade/sizeof *grade);
  for(unsigned i=0;i<n;i++)grade[i]=num();
  assert(fl26_swiss_brgrid(grade,n)==182);
  for(unsigned i=0;i<14;i++)ids[13-i]=num()<<14;
  lista(VEN_TOP,ids,14);
  for(unsigned i=0;i<230;i++)origem[i]=(fixture){num(),num(),num(),num(),num(),num()};
  block_test=calloc((size_t)TODAY_OFF+32,1);assert(block_test);g_base=1;g_tramp_setcl=(unsigned char*)1;
  *(uint32_t*)(reg[5]+0x80)=236;
  executar(2026,0);executar(2026,1);executar(2027,0);
  free(block_test);
}
