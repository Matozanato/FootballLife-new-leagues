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
static void listar(uint16_t,const uint32_t*,unsigned);
static int year_test=2026,day_test=162;
static unsigned char* block_test;
static unsigned qtd,datas[105];
#include "fl26swiss.c"

static unsigned char regs[7][0x314],rounds[3][0x210],pool[105][MATCH_STRIDE];
typedef struct {unsigned rid,k,r,a,b,d,x,y,p,q;int usado;} jogo_t;
static jogo_t fonte[98];
static unsigned alternativa;

static unsigned ler(void){unsigned v;assert(scanf("%u",&v)==1);return v;}
static unsigned char* reg_test(uint16_t r){
  if(r>=APF_NB_BASE && r<=APF_NB_OITO)return regs[r-APF_NB_BASE];
  if(r==APF_NB_CHAVE || r==APF_NB_PROMO)return regs[5+r-APF_NB_CHAVE];
  return NULL;
}
static unsigned char* round_test(uint16_t r,uint32_t k){return r==APF_NB_CHAVE && k>=53 && k<=54?rounds[k-53]:r==APF_NB_PROMO && k==54?rounds[2]:NULL;}
static unsigned char* match_test(uint16_t id){return id && id<=qtd?pool[id]:NULL;}
static unsigned char* matches_test(uint32_t* n){*n=qtd;return pool[1];}
static int schedule_test(uint16_t r,uint8_t k,uint32_t* t,unsigned n,int a,int b){
  (void)r;(void)k;(void)t;(void)n;(void)a;(void)b;abort();
}

static unsigned partida(jogo_t j)
{
  unsigned id=++qtd;assert(id<105);
  unsigned char* m=pool[id];*(uint32_t*)m=id;*(uint16_t*)(m+4)=j.rid;m[6]=j.k;
  *(uint16_t*)(m+8)=year_test;datas[id]=j.d;
  unsigned mes=11;while(j.d<MONTH0[mes])--mes;
  m[10]=mes+1;m[11]=j.d-MONTH0[mes]+1;
  *(uint32_t*)(m+0x14)=j.a<<14;*(uint32_t*)(m+0x18)=j.b<<14;
  m[0x1c]=j.x;m[0x1f]=j.y;m[0x1e]=j.p;m[0x21]=j.q;
  return id;
}

static unsigned registrar(uint16_t rid,uint8_t k,unsigned r,unsigned a,unsigned b,unsigned d)
{
  unsigned i=0;
  while(i<98 && (fonte[i].rid!=rid || fonte[i].k!=k || fonte[i].a!=a || fonte[i].b!=b))i++;
  if(i==98 || fonte[i].usado)fprintf(stderr,"Nacional B: RID %u, fase %u, %u x %u, dia %u\n",rid,k,a,b,d);
  assert(i<98 && !fonte[i].usado && fonte[i].r==r && (!d || fonte[i].d==d));
  fonte[i].usado=1;return partida(fonte[i]);
}

static void listar(uint16_t rid,const uint32_t* t,unsigned n)
{
  uint8_t f=rid-APF_NB_BASE;assert(n==apf_nb_larguras[f]);
  unsigned char* r=reg_test(rid);*(uint32_t*)(r+0x308)=n<<16;
  for(unsigned i=0;i<n;i++)rec_clubs(r)[n-1-i]=t[i];
  const brgrid_t* grade=brreg_grid(rid,n);assert(grade && grade->count==n*(n-1));
  for(unsigned i=0;i<grade->count;i++) {
    const brgrid_pair_t* p=grade->pairs+i;
    registrar(rid,0,p->md+1,grade->ids[p->home],grade->ids[p->away],0);
  }
}

static int cadastrar(uint16_t r,uint8_t k,uint32_t* t,unsigned n,const uint16_t d[][2])
{
  unsigned char* rnd=round_test(r,k);assert(rnd && !ko_slots(rnd) && d);
  *(uint16_t*)rnd=r;rnd[0x204]=n/2;
  for(unsigned i=0;i<n/2;i++){
    uint32_t* s=ko_slot(rnd,i);s[0]=t[2*i];s[1]=t[2*i+1];s[3]=i<<22;
    unsigned a=s[0]>>14,b=s[1]>>14,id1,id2;
    if(r==APF_NB_PROMO) {
      assert(a==77724 && b==73531 && n==2);
      id1=partida((jogo_t){.rid=r,.k=k,.a=a,.b=b,.d=d[i][0]});
      id2=partida((jogo_t){.rid=r,.k=k,.a=b,.b=a,.d=d[i][1],.x=alternativa==2,.y=alternativa==1});
    } else {
      id1=registrar(r,k,0,a,b,d[i][0]);id2=registrar(r,k,0,b,a,d[i][1]);
    }
    s[2]=id1|(id2<<16);
  }
  return 1;
}

int main(void)
{
  alternativa=ler();year_test+=alternativa>0;
  for(unsigned i=0;i<98;i++){
    jogo_t* j=fonte+i;j->rid=ler();j->k=ler();j->r=ler();j->a=ler();j->b=ler();j->d=ler();
    j->x=ler();j->y=ler();j->p=ler();j->q=ler();
  }
  block_test=calloc(1,0x02000000);assert(block_test);g_base=1;
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  *(uint32_t*)(regs[5]+0x80)=APF_NB_CID;
  for(day_test=159;day_test<=338;day_test++){
    for(unsigned i=1;i<=qtd;i++)if(datas[i]<=(unsigned)day_test)pool[i][7]|=0x40;
    apf_nb_tick(year_test,day_test);apf_nb_tick(year_test,day_test);
    if(qtd){const brreg_t* m=br_comp_groups(APF_NB_CID);assert(m==&apf_nb_menu && br_make_group_view(m));}
  }
  assert(qtd==98+2*(alternativa>0) && apf_nb_menu.ngroups==5);
  for(unsigned i=0;i<98;i++)assert(fonte[i].usado);
  assert(apf_nb_vencedor(APF_NB_CHAVE,year_test)>>14==77724);
  int ano=year_test++;day_test=1;*(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  uint32_t t;assert(fl26_swiss_apf_nacional_b_acesso(ano,&t,1)==1 && t==(alternativa==2?73531:77724));
  free(block_test);
  printf("Nacional B: %u jogos, cinco tabelas e duas paginas de chave; acesso %u (%s).\n",qtd,t,alternativa?"promocion":"direto");
}
