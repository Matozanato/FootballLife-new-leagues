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
static unsigned qtd,dates[320],variante;
#include "fl26swiss.c"

static unsigned char regs[3][0x314],rounds[3][0x210],pool[320][MATCH_STRIDE];
typedef struct {unsigned r,d,a,b,x,y,usado;} jogo_t;
static jogo_t grupos[56];

static unsigned ler(void){unsigned v;assert(scanf("%u",&v)==1);return v;}
static unsigned char* reg_test(uint16_t r)
{
  return r==UR1_MAIN?regs[0]:r==UR1_GROUP?regs[1]:r==UR1_FINAL?regs[2]:NULL;
}
static unsigned char* round_test(uint16_t r,uint32_t k)
{
  return r==UR1_FINAL && k>=50 && k<=52?rounds[k-50]:NULL;
}
static unsigned char* match_test(uint16_t id){return id && id<=qtd?pool[id]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=qtd;return pool[1];}
static int schedule_test(uint16_t r,uint8_t k,uint32_t* f,unsigned n,int a,int b)
{
  (void)r;(void)k;(void)f;(void)n;(void)a;(void)b;abort();
}
static uint16_t partida(uint16_t r,uint8_t k,unsigned d,unsigned a,unsigned b,unsigned x,unsigned y)
{
  unsigned id=++qtd;assert(id<320 && a!=b && a && b);
  unsigned char* m=pool[id];
  *(uint16_t*)m=id;*(uint16_t*)(m+4)=r;m[6]=k;*(uint16_t*)(m+8)=year_test;
  unsigned mes=11;while(d<MONTH0[mes])--mes;
  m[10]=mes+1;m[11]=d-MONTH0[mes]+1;dates[id]=d;
  *(uint32_t*)(m+0x14)=a<<14;*(uint32_t*)(m+0x18)=b<<14;m[0x1c]=x;m[0x1f]=y;
  return id;
}
static void montar_grupos(const uint32_t* t)
{
  assert(brgrid_count==1 && brgrid[0].reg==UR1_GROUP && brgrid[0].count==56);
  const brgrid_t* g=brgrid;unsigned pos[32];assert(brgrid_slots(g,t,pos));
  *(uint32_t*)(regs[1]+0x308)=16<<16;
  memcpy(rec_clubs(regs[1]),t,16*sizeof *t);
  for(unsigned i=0;i<g->count;i++) {
    const brgrid_pair_t* p=g->pairs+i;unsigned a=t[pos[p->home]]>>14,b=t[pos[p->away]]>>14,z=0;
    while(z<56 && (grupos[z].a!=a || grupos[z].b!=b))z++;
    assert(z<56 && grupos[z].r==p->md+1u && !grupos[z].usado);
    grupos[z].usado=1;partida(UR1_GROUP,0,grupos[z].d,a,b,grupos[z].x,grupos[z].y);
  }
}
static int cadastrar(uint16_t r,uint8_t k,uint32_t* times,unsigned n,const uint16_t d[][2])
{
  unsigned char* rnd=round_test(r,k);assert(rnd && n==2 && d && !ko_slots(rnd));
  *(uint16_t*)rnd=r;rnd[0x204]=1;
  uint32_t* s=ko_slot(rnd,0);s[0]=times[0];s[1]=times[1];s[3]=0;
  unsigned a=times[0]>>14,b=times[1]>>14;
  uint16_t ida,volta=0xffff;
  if (k==50) {
    assert(a==1263 && b==73587 && d[0][0]==216 && !d[0][1]);ida=partida(r,k,216,a,b,5,1);
  } else if (k==51) {
    assert(a==73586 && b==73584 && d[0][0]==330 && !d[0][1]);ida=partida(r,k,330,a,b,!variante,variante);
  } else {
    assert(a==(variante?73584u:73586u) && b==1263 && d[0][0]==336 && d[0][1]==339);
    ida=partida(r,k,336,a,b,2,0);volta=partida(r,k,339,b,a,variante?3:1,0);
  }
  s[2]=ida|((uint32_t)volta<<16);return 1;
}

int main(void)
{
  variante=ler();
  for (unsigned i=0;i<296;i++) {
    unsigned r=ler(),d=ler(),a=ler(),b=ler(),x=ler(),y=ler();
    if (i<240) partida(UR1_MAIN,0,d,a,b,x,y); else grupos[i-240]=(jogo_t){r,d,a,b,x,y,0};
  }
  *(uint32_t*)(regs[0]+0x308)=16<<16;
  for (unsigned i=0;i<16;i++) rec_clubs(regs[0])[i]=ur1_anual_2026[i]<<14;
  *(uint32_t*)(regs[2]+0x80)=234;
  block_test=calloc((size_t)TODAY_OFF+32,1);assert(block_test);g_base=1;
  g_tramp_setcl=(unsigned char*)1;
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  for (day_test=120;day_test<365;day_test++) {
    for(unsigned i=1;i<=qtd;i++) if(dates[i]<=(unsigned)day_test) pool[i][7]|=0x40;
    ur1_tick(year_test,day_test);unsigned n=qtd;
    ur1_tick(year_test,day_test);assert(n==qtd);
  }
  assert(qtd==300);
  assert(ur1_menu_tabelas());
  assert(br_group_rows[0][0].club>>14==1263 && br_group_rows[1][0].club>>14==73587);
  uint16_t rr[3];uint8_t kk[3],rd[3];
  assert(br_cp_entries(br_cp_of(UR1_FINAL),rr,kk,rd,3)==3 && kk[0]==50 && kk[2]==52);
  uint32_t fech[20],desc[3];
  year_test=2027;day_test=2;*(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  assert(fl26_swiss_ur1_fechamento(2026,fech,20)==20 && fech[2]==1263 && fech[3]==73587);
  assert(fech[0]==(variante?1263u:73586u) && fech[1]==(variante?73584u:1263u));
  assert(!memcmp(fech+4,ur1_anual_2026,sizeof ur1_anual_2026));
  assert(fl26_swiss_ur1_descensos(2026,desc,3)==3 && desc[0]==73579 && desc[1]==73581 && desc[2]==73577);
  uint32_t campo[16],substitutos[]={73591,73590,variante?73593:73589};
  uint32_t* elite=rec_clubs(regs[0]);
  for (unsigned i=0;i<16;i++) for (unsigned j=0;j<3;j++) if (elite[i]>>14==desc[j]) elite[i]=substitutos[j]<<14;
  assert(ur1_campos(2027,elite,campo) && ur1_grade(campo));
  assert(campo[7]>>14==substitutos[2] && campo[14]>>14==73591 && campo[15]>>14==73590);
#ifdef UR1_GRADE_INICIAL_2027
  const unsigned publicado[7][4]={{5,14,23,67},{72,31,40,56},{57,64,3,12},
    {71,20,36,45},{47,53,62,1},{70,16,25,34},{37,24,15,6}};
  unsigned pos[32];assert(brgrid_slots(brgrid,campo,pos));
  for (unsigned i=0;i<56;i++) {
    const brgrid_pair_t* p=brgrid[0].pairs+i;
    unsigned grupo=(i/4)%2*8,r=i/8,j=i%4;
    assert(p->md==r && pos[p->home]==grupo+publicado[r][j]/10 &&
           pos[p->away]==grupo+publicado[r][j]%10);
  }
  year_test=2028;
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  assert(ur1_grade(campo));
  for (unsigned i=0;i<56;i++) {
    const brgrid_pair_t* p=brgrid[0].pairs+i;
    assert(p->md+1==ur1_intermedio_grade[i][0] &&
           brgrid[0].ids[p->home]==campo[ur1_intermedio_grade[i][1]]>>14 &&
           brgrid[0].ids[p->away]==campo[ur1_intermedio_grade[i][2]]>>14);
  }
  printf("Inicial 2027: 56 mandos conferidos com o terceiro acesso %u.\n",substitutos[2]);
#endif
  assert(ur1_dia(UR1_GROUP,2026,0,134)==134 && ur1_dia(UR1_GROUP,2027,0,134)==28);
  assert(ur1_dia(UR1_MAIN,2026,0,36)==36 && ur1_dia(UR1_MAIN,2027,0,36)==84);
  printf("Primera AUF %u: 296 jogos reais, 4 eliminatorios, 3 descensos e Inicial em janeiro\n",variante);
  free(block_test);return 0;
}
