#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

static unsigned char* reg_test(uint16_t);
static unsigned char* round_test(uint16_t,uint32_t);
static unsigned char* match_test(uint16_t);
static unsigned char* matches_test(uint32_t*);
static int schedule_test(uint16_t,uint8_t,uint32_t*,unsigned,int,int);
static int cadastrar(uint16_t,uint8_t,uint32_t*,unsigned,const uint16_t[][2]);
static int year_test=2026,day_test;
static unsigned char* block_test;
static unsigned qtd,dates[580];
#include "fl26swiss.c"

static const uint16_t rids[]={325,427,1349,1451,2475,3499,4523,5547};
static unsigned char regs[8][0x314],rounds[8][5][0x210],pool[580][MATCH_STRIDE];
typedef struct {unsigned r,k,d,a,b,x,y,p,q,usado;} jogo_t;
static jogo_t finais[16];

static unsigned ler(void){unsigned v;assert(scanf("%u",&v)==1);return v;}
static unsigned arq(uint16_t r)
{
  for (unsigned i=0;i<8;i++) if (rids[i]==r) return i;
  return 8;
}
static unsigned char* reg_test(uint16_t r){unsigned i=arq(r);return i<8?regs[i]:NULL;}
static unsigned char* round_test(uint16_t r,uint32_t k)
{
  unsigned i=arq(r);return i<8 && k>=50 && k<=54?rounds[i][k-50]:NULL;
}
static unsigned char* match_test(uint16_t id){return id && id<=qtd?pool[id]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=qtd;return pool[1];}
static int schedule_test(uint16_t r,uint8_t k,uint32_t* f,unsigned n,int a,int b)
{
  (void)r;(void)k;(void)f;(void)n;(void)a;(void)b;abort();
}
static unsigned partida(jogo_t j)
{
  unsigned id=++qtd;assert(id<580 && j.a!=j.b && j.a && j.b);
  unsigned char* m=pool[id];
  *(uint16_t*)m=id;*(uint16_t*)(m+4)=j.r;m[6]=j.k;*(uint16_t*)(m+8)=year_test;
  unsigned mes=11;while(j.d<MONTH0[mes])--mes;
  m[10]=mes+1;m[11]=j.d-MONTH0[mes]+1;dates[id]=j.d;
  *(uint32_t*)(m+0x14)=j.a<<14;*(uint32_t*)(m+0x18)=j.b<<14;
  m[0x1c]=j.x;m[0x1f]=j.y;m[0x1e]=j.p;m[0x21]=j.q;
  return id;
}
static jogo_t ler_jogo(void)
{
  jogo_t j={0};
  j.r=ler();j.k=ler();j.d=ler();j.a=ler();j.b=ler();j.x=ler();j.y=ler();j.p=ler();j.q=ler();
  return j;
}
static int cadastrar(uint16_t r,uint8_t k,uint32_t* times,unsigned n,const uint16_t d[][2])
{
  unsigned char* rnd=round_test(r,k);
  assert(rnd && d && (n==2 || n==4) && !ko_slots(rnd));
  *(uint16_t*)rnd=r;rnd[0x204]=n/2;
  for (unsigned i=0;i<n/2;i++) {
    uint32_t* s=ko_slot(rnd,i);s[0]=times[2*i];s[1]=times[2*i+1];s[3]=i<<22;
    uint16_t* ids=(uint16_t*)(s+2);ids[0]=ids[1]=0xffff;
    for (unsigned v=0;v<2 && d[i][v];v++) {
      unsigned a=times[2*i+v]>>14,b=times[2*i+(v^1)]>>14,z=0;
      while (z<16 && (finais[z].r!=r || finais[z].k!=k || finais[z].a!=a || finais[z].b!=b)) z++;
      if (z==16 || finais[z].d!=d[i][v])
        fprintf(stderr,"ANFA %u:%u %u x %u data %u (esperada %u)\n",r,k,a,b,d[i][v],z<16?finais[z].d:999);
      assert(z<16 && finais[z].d==d[i][v] && !finais[z].usado);
      finais[z].usado=1;ids[v]=partida(finais[z]);
    }
  }
  return 1;
}
int main(void)
{
  for (unsigned g=0;g<2;g++) {
    unsigned n=g?28:14;
    *(uint32_t*)(regs[g]+0x308)=n<<16;
    for (unsigned i=0;i<n;i++)rec_clubs(regs[g])[i]=ler()<<14;
  }
  *(uint32_t*)(regs[2]+0x80)=205;*(uint32_t*)(regs[7]+0x80)=542;
  unsigned n=ler();uint32_t grade[1096];assert(n==1096);
  for(unsigned i=0;i<n;i++)grade[i]=ler();
  assert(fl26_swiss_brgrid(grade,n)==364);
  for (unsigned i=0;i<546;i++) partida(ler_jogo());
  for (unsigned i=0;i<16;i++) finais[i]=ler_jogo();
  block_test=calloc((size_t)TODAY_OFF+32,1);assert(block_test);g_base=1;g_tramp_setcl=(unsigned char*)1;
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  for (day_test=283;day_test<365;day_test++) {
    for(unsigned i=1;i<=qtd;i++)if(dates[i]<=(unsigned)day_test)pool[i][7]|=0x40;
    anfa_tick(year_test,day_test);n=qtd;
    anfa_tick(year_test,day_test);assert(n==qtd);
    if (day_test==297) {
      uint32_t up;
      assert(chcup_edicao(2475,51,2026,1,1,&up,NULL) && up>>14==71743);
      assert(!chcup_edicao(3499,51,2026,1,1,&up,NULL));
    }
  }
  assert(qtd==562 && anfa_b_campos((uint32_t[2][14]){{0}}));
  uint16_t rr[5];uint8_t kk[5],rod[5];
  assert(br_cp_entries(br_cp_of(1349),rr,kk,rod,5)==3);
  assert(br_cp_entries(br_cp_of(1451),rr,kk,rod,5)==4);
  qtd=0;year_test=2027;day_test=2;
  *(uint16_t*)(block_test+TODAY_OFF+8)=2027;
  uint32_t mov[17];
  const uint32_t esperado[]={75046,75051,75050,75049,75044,75053,71739,71751,
                              71757,71736,71743,75056,71759,71746,71750,71741,71757};
  assert(fl26_swiss_anfa_movimentos(2026,mov,17)==17 && !memcmp(mov,esperado,sizeof mov));
  assert(!fl26_swiss_anfa_movimentos(2027,mov,17));
#ifdef ANFA_INSCR_RID
  uint32_t nova[28],campos[2][14];
  for (unsigned i=0;i<28;i++) nova[i]=anfa_b_2026[i/14][i%14];
  nova[12]=79801;nova[24]=79802;
  assert(fl26_swiss_anfa_inscritos(2026,nova,28)==0);
  assert(fl26_swiss_anfa_inscritos(2027,nova,28)==28);
  assert(!anfa_b_campos(campos));
  for (unsigned i=0;i<28;i++) rec_clubs(regs[1])[27-i]=nova[i]<<14;
  assert(anfa_b_campos(campos) && !memcmp(nova,campos,sizeof nova));
  brgrid_t grade_antes=brgrid[0];
  assert(anfa_b_grade_atual(2027) && brgrid[0].count==364);
  for (unsigned i=0;i<364;i++) {
    const brgrid_pair_t* j=brgrid[0].pairs+i;
    unsigned a=0,b=0;
    while(a<28 && brgrid[0].ids[j->home]!=nova[a])a++;
    while(b<28 && brgrid[0].ids[j->away]!=nova[b])b++;
    assert(a<28 && b<28 && a/14==b/14);
  }
  assert(anfa_b_grade_atual(2026) && !memcmp(&grade_antes,brgrid,sizeof grade_antes));
  puts("ANFA: campo homologado da B manteve as regiões, 26 datas e 364 jogos; grade antiga restaurada.");
#endif
  free(block_test);
  puts("ANFA: 546 jogos de liga, 16 eliminatorios, dois grupos, acessos e descensos retidos em janeiro");
  return 0;
}
