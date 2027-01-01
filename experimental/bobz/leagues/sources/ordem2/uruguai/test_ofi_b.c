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
static void grupos_test(uint16_t,const uint32_t*);
static int year_test,day_test;
static unsigned char* block_test;
static unsigned qtd,dates[181];
#include "fl26swiss.c"

typedef struct {unsigned r,d,ida,mandante,visitante,gf,ga,pm,pv;} fixture;
static fixture historico[26];
static unsigned char regs[3][0x314],rondas[6][0x210],m[181][MATCH_STRIDE];
static const uint8_t fases[]={48,49,50,51,52,54};
static unsigned fase_tamanho[]={13,4,8,4,2,1};
static unsigned alternativa,leitura_historica;

static unsigned num(void){unsigned v;assert(scanf("%u",&v)==1);return v;}
static unsigned char* reg_test(uint16_t r){
  return r==OFIB_PRE?regs[0]:r==OFIB_GR1?regs[1]:r==OFIB_GR2?regs[2]:NULL;
}
static unsigned char* round_test(uint16_t r,uint32_t k){
  if(r==OFIB_PRE)for(unsigned i=0;i<6;i++)if(fases[i]==k)return rondas[i];
  return NULL;
}
static unsigned char* matches_test(uint32_t* n){*n=qtd;return m[1];}
static unsigned char* match_test(uint16_t id){return id && id<=qtd?m[id]:NULL;}

static unsigned jogo(fixture j,uint8_t kind){
  assert(qtd<180 && j.d<365 && j.mandante!=j.visitante);
  unsigned id=++qtd;
  unsigned char* f=m[id];
  *(uint32_t*)f=id;*(uint16_t*)(f+4)=j.r;*(uint16_t*)(f+8)=year_test;
  f[6]=kind;f[0x1c]=j.gf;f[0x1f]=j.ga;f[0x1e]=j.pm;f[0x21]=j.pv;dates[id]=j.d;
  *(uint32_t*)(f+0x14)=j.mandante<<14;*(uint32_t*)(f+0x18)=j.visitante<<14;
  return id;
}

static void grupos_test(uint16_t r,const uint32_t* campo){
  unsigned char* reg=reg_test(r);assert(reg);
  *(uint32_t*)(reg+0x308)=20u<<16;
  memcpy(rec_clubs(reg),campo,20*sizeof *campo);
  const brgrid_t* grade=NULL;
  for(int i=0;i<brgrid_count;i++)if(brgrid[i].reg==r)grade=&brgrid[i];
  assert(grade && grade->rounds==6 && grade->count==60);
  unsigned slots[32];assert(brgrid_slots(grade,campo,slots));
  for(unsigned i=0;i<60;i++){
    const brgrid_pair_t* p=&grade->pairs[i];
    unsigned h=slots[p->home],v=slots[p->away];
    assert(h/4==v/4);
    jogo((fixture){r,121+7*p->md,0,campo[h]>>14,campo[v]>>14,4-h%4,4-v%4,0,0},0);
  }
}

static fixture real(unsigned dia,unsigned h,unsigned v,unsigned volta){
  for(unsigned i=0;i<26;i++)if(historico[i].mandante==h && historico[i].visitante==v && historico[i].ida==volta){
    fixture j=historico[i];j.d=dia;return j;
  }
  abort();
}

static int schedule_test(uint16_t r,uint8_t k,uint32_t* c,unsigned n,int a,int b){
  unsigned stage=0;while(stage<6 && fases[stage]!=k)stage++;
  assert(r==OFIB_PRE && stage<6 && n==fase_tamanho[stage] && (b!=0)==(k!=49));
  unsigned char* rd=round_test(r,k);assert(rd && !ko_slots(rd));
  *(uint16_t*)rd=r;rd[0x204]=n;
  for(unsigned i=0;i<n;i++){
    uint32_t h=c[2*i]>>14,v=c[2*i+1]>>14;
    assert(h && v && !has_club(c,2*i,c[2*i]) && !has_club(c,2*i+1,c[2*i+1]));
    uint32_t* s=ko_slot(rd,i);s[0]=c[2*i];s[1]=c[2*i+1];s[3]=i<<22;
    unsigned ida=leitura_historica?jogo(real(a,h,v,1),k):
      jogo((fixture){r,a,1,h,v,!alternativa?2:0,alternativa?2:0,0,0},k);
    unsigned volta=0xffff;
    if(b)volta=leitura_historica?jogo(real(b,v,h,2),k):
      jogo((fixture){r,b,2,v,h,alternativa?1:0,!alternativa?1:0,0,0},k);
    s[2]=ida | (volta<<16);
  }
  return 1;
}

static unsigned executar(int year,unsigned var){
  year_test=year;alternativa=var;qtd=0;brgrid_count=0;
  memset(rondas,0,sizeof rondas);memset(m,0,sizeof m);
  *(uint16_t*)(block_test+TODAY_OFF+8)=year;
  uint32_t subiram[4];
  for(day_test=103;day_test<=225;day_test++){
    for(unsigned i=1;i<=qtd;i++)if(dates[i]<=(unsigned)day_test)m[i][7]|=0x40;
    if(day_test==157)brgrid_count=0;
    ofib_tick(year,day_test);ofib_tick(year,day_test);
    if(day_test<191)assert(!fl26_swiss_ofi_b_ascensoes(year,subiram,4));
  }
  if(qtd!=180)fprintf(stderr,"%u jogos em %d, variante %u\n",qtd,year,var);
  assert(qtd==180 && br_reg_matches(OFIB_GR1,year,NULL)==60 && br_reg_matches(OFIB_GR2,year,NULL)==60);
  const brreg_t* menu=br_comp_groups(827);
  assert(menu && menu->ngroups==10 && br_make_group_view(menu));
  for(unsigned i=0;i<10;i++){
    assert((br_group_view[i][1]-br_group_view[i][0])==4*sizeof(br_screen_row));
    for(unsigned j=0;j<4;j++)assert(br_group_rows[i][j].played==6);
  }
  assert(fl26_swiss_ofi_b_ascensoes(year,subiram,4)==4);
  assert(!fl26_swiss_ofi_b_ascensoes(year+1,subiram,4));
  uint32_t campeao;
  assert(ofib_resultado(year,54,1,1,&campeao,NULL));
  int pertence=0;for(unsigned i=0;i<4;i++)pertence|=subiram[i]==campeao>>14;
  assert(pertence);
  printf("OFI B %d: 52 inscritos, 40 nos grupos, 180 jogos, 4 acessos, campeao %u.\n",year,campeao>>14);
  return campeao>>14;
}

int main(void){
  uint32_t base[52],campo[26],selecao[66];
  for(unsigned i=0;i<52;i++)base[i]=num();
  for(unsigned i=0;i<26;i++)historico[i]=(fixture){OFIB_PRE,0,num(),num(),num(),num(),num(),num(),num()};
  block_test=calloc((size_t)TODAY_OFF+32,1);assert(block_test);g_base=1;g_tramp_setcl=(unsigned char*)1;
  *(uint32_t*)(regs[2]+0x80)=827;
  year_test=2026;leitura_historica=1;
  *(uint16_t*)(block_test+TODAY_OFF+8)=year_test;
  for(unsigned i=0;i<26;i++)campo[i]=base[i]<<14;
  ofib_agendar(48,campo,13,2026,106,106,113,117);
  for(unsigned i=1;i<=qtd;i++)m[i][7]|=0x40;
  assert(qtd==26 && ofib_selecao(2026,base,selecao) && (selecao[65]>>14)==78841);
  leitura_historica=0;
  unsigned primeiro=executar(2027,0),segundo=executar(2028,1);
  assert(primeiro!=segundo);
  free(block_test);
}
