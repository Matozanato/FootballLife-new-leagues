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
static void montar_grupos(const uint32_t*);
static int year_test=2026,day_test;
static unsigned char* block_test;
static unsigned qtd,dates[250];
#include "fl26swiss.c"
#include "primera_bc_join.h"

static unsigned char regs[3][0x314],rounds[3][0x210],pool[250][MATCH_STRIDE];
typedef struct {unsigned r,d,a,b,x,y,usado;} jogo_t;
static jogo_t grupos[42],finais[7];

static unsigned ler(void){unsigned v;assert(scanf("%u",&v)==1);return v;}
static unsigned char* reg_test(uint16_t r){return r==UR2_MAIN?regs[0]:r==UR2_GROUP?regs[1]:r==UR2_PLAY?regs[2]:NULL;}
static unsigned char* round_test(uint16_t r,uint32_t k){return r==UR2_PLAY && k>=50 && k<=52?rounds[k-50]:NULL;}
static unsigned char* match_test(uint16_t id){return id && id<=qtd?pool[id]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=qtd;return pool[1];}
static int schedule_test(uint16_t r,uint8_t k,uint32_t* f,unsigned n,int a,int b)
{
  (void)r;(void)k;(void)f;(void)n;(void)a;(void)b;abort();
}
static jogo_t jogo(void)
{
  jogo_t j;j.r=ler();j.d=ler();j.a=ler();j.b=ler();j.x=ler();j.y=ler();j.usado=0;return j;
}
static uint16_t partida(uint16_t r,uint8_t k,jogo_t j)
{
  unsigned id=++qtd;assert(id<250 && j.a!=j.b && j.a && j.b);
  unsigned char* m=pool[id];
  *(uint16_t*)m=id;*(uint16_t*)(m+4)=r;m[6]=k;*(uint16_t*)(m+8)=year_test;
  unsigned mes=11;while(j.d<MONTH0[mes])--mes;
  m[10]=mes+1;m[11]=j.d-MONTH0[mes]+1;dates[id]=j.d;
  *(uint32_t*)(m+0x14)=j.a<<14;*(uint32_t*)(m+0x18)=j.b<<14;m[0x1c]=j.x;m[0x1f]=j.y;
  return id;
}
static void montar_grupos(const uint32_t* t)
{
  assert(brgrid_count==1 && brgrid[0].reg==UR2_GROUP && brgrid[0].count==42);
  const brgrid_t* g=brgrid;unsigned pos[32];assert(brgrid_slots(g,t,pos));
  *(uint32_t*)(regs[1]+0x308)=14<<16;
  memcpy(rec_clubs(regs[1]),t,14*sizeof *t);
  for(unsigned i=0;i<g->count;i++) {
    const brgrid_pair_t* p=g->pairs+i;unsigned a=t[pos[p->home]]>>14,b=t[pos[p->away]]>>14,z=0;
    while(z<42 && (grupos[z].a!=a || grupos[z].b!=b))z++;
    assert(z<42 && grupos[z].r==p->md+1u && !grupos[z].usado);
    grupos[z].usado=1;partida(UR2_GROUP,0,grupos[z]);
  }
}
static unsigned eliminar(uint8_t k,unsigned a,unsigned b,unsigned d)
{
  for(unsigned i=0;i<7;i++) if(finais[i].r==k && finais[i].a==a && finais[i].b==b) {
    assert(!finais[i].usado && d==finais[i].d);finais[i].usado=1;
    return partida(UR2_PLAY,k,finais[i]);
  }
  assert(0);return 0;
}
static int cadastrar(uint16_t r,uint8_t k,uint32_t* t,unsigned n,const uint16_t d[][2])
{
  unsigned char* rnd=round_test(r,k);assert(rnd && d && (n==2 || n==4) && !ko_slots(rnd));
  *(uint16_t*)rnd=r;rnd[0x204]=n/2;
  for (unsigned i=0;i<n/2;i++) {
    unsigned a=t[2*i]>>14,b=t[2*i+1]>>14;
    uint32_t* s=ko_slot(rnd,i);s[0]=t[2*i];s[1]=t[2*i+1];s[3]=i<<22;
    unsigned p=eliminar(k,a,b,d[i][0]),q=d[i][1]?eliminar(k,b,a,d[i][1]):0xffff;
    s[2]=p|(q<<16);
  }
  return 1;
}
int main(void)
{
  unsigned variante=ler(),ordem[14],pt[14];
  for (unsigned i=0;i<14;i++) {ordem[i]=ler();pt[i]=ler();}
  for (unsigned i=0;i<182;i++) partida(UR2_MAIN,0,jogo());
  for (unsigned i=0;i<42;i++) grupos[i]=jogo();
  for (unsigned i=0;i<7;i++) finais[i]=jogo();
  *(uint32_t*)(regs[0]+0x308)=14<<16;
  for (unsigned i=0;i<14;i++) rec_clubs(regs[0])[i]=ordem[13-i]<<14;
  *(uint32_t*)(regs[2]+0x80)=235;
  block_test=calloc((size_t)TODAY_OFF+32,1);assert(block_test);g_base=1;g_tramp_setcl=(unsigned char*)1;
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  for (day_test=56;day_test<365;day_test++) {
    for(unsigned i=1;i<=qtd;i++) if(dates[i]<=(unsigned)day_test) pool[i][7]|=0x40;
    ur2_tick(year_test,day_test);unsigned n=qtd;ur2_tick(year_test,day_test);assert(n==qtd);
  }
  assert(qtd==231);
  co_row_t linhas[14];assert(ur2_tabela(2026,linhas));qsort(linhas,14,sizeof *linhas,ur1_cmp);
  for (unsigned i=0;i<14;i++) assert(linhas[i].club>>14==ordem[i] && linhas[i].points==(int)pt[i] && linhas[i].games==32);
  uint16_t regs[3];uint8_t k[3],r[3];assert(br_cp_entries(br_cp_of(UR2_PLAY),regs,k,r,3)==3);
  uint32_t ranking[14];uint8_t jogos[14];
  assert(auf_b_rank(2026,ranking,jogos)==14 && ranking[12]>>14==73592 && ranking[13]>>14==73601);
  year_test=2027;day_test=2;*(uint16_t*)(block_test+TODAY_OFF+8)=2027;
  uint32_t sobem[3];assert(fl26_swiss_ur2_acessos(2026,sobem,3)==3);
  assert(sobem[0]==73591 && sobem[1]==73590 && sobem[2]==(variante?73589u:73593u));
  uint32_t a[16],b[14],desc[]={73579,73581,73577},down[3],up[3];
  for (unsigned i=0;i<16;i++) a[i]=(ur1_anual_2026[i]<<14)|77u;
  for (unsigned i=0;i<14;i++) b[i]=(ur2_clubes[i]<<14)|29u;
  assert(cal_swap_selected(a,16,b,14,desc,sobem,down,up,3)==3);
  for (unsigned i=0;i<3;i++) {
    assert(down[i]>>14==desc[i] && up[i]>>14==sobem[i]);
    assert(has_club(a,16,up[i]) && !has_club(b,14,up[i]) && has_club(b,14,down[i]) && !has_club(a,16,down[i]));
  }
  uint32_t a2[16],b2[14];memcpy(a2,a,sizeof a);memcpy(b2,b,sizeof b);
  assert(!cal_swap_selected(a,16,b,14,desc,sobem,down,up,3));
  assert(!memcmp(a,a2,sizeof a) && !memcmp(b,b2,sizeof b));
  printf("Segunda AUF %u: 230 placares publicados, 231 jogos, 2 descensos e troca de 3 clubes com a elite\n",variante);
  free(block_test);return 0;
}
