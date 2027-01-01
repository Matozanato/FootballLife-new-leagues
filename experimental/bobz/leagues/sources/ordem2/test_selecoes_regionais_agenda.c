#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define TEAMGET_RVA ((uintptr_t)time_nativo)
#define PLAYERGET_RVA ((uintptr_t)atleta_nativo)

enum { TIMES=67, ATLETAS=21, DONOR=51000, REGIONAL=80200 };
static unsigned char times[TIMES*2][0x690],jogadores[TIMES*ATLETAS][0x40],regs[2][0x84];
static unsigned partidas[2][32][3], chamadas[2];
static unsigned char chaves[2][0x210], jogos[65][0x24];
static unsigned contagem_jogos;
static uintptr_t g_base;
static int calendario, ano_bancada=2026;
typedef struct { unsigned n; uint32_t club[40]; } final_t;
static final_t memoria[TIMES];
typedef unsigned char* (*teamget_fn)(void*,uint64_t);
typedef unsigned char* (*playerget_fn)(void*,uint64_t);

static uint32_t canon_club(uint32_t h)
{
  unsigned id=h>>14;
  if (id>=REGIONAL && id<REGIONAL+TIMES) return h|(id-REGIONAL);
  if (id>=DONOR && id<DONOR+TIMES) return h|(TIMES+id-DONOR);
  return h;
}

static unsigned char* time_nativo(void* bloco,uint64_t h)
{
  assert(bloco==times);
  unsigned i=(unsigned)h&0x3fff;
  return i<TIMES*2?times[i]:NULL;
}

static unsigned char* atleta_nativo(void* bloco,uint64_t h)
{
  assert(bloco==times);
  unsigned i=(unsigned)h;
  return i<TIMES*ATLETAS?jogadores[i]:NULL;
}

static int player_value(const unsigned char* p,int* gk)
{
  *gk=!(p[7]>>4);
  return p[5];
}

static unsigned char* get_rec(uint16_t r)
{
  return r==64093?regs[0]:r==64091?regs[1]:NULL;
}

static final_t* final_of(uint16_t r)
{
  assert(r>=65360 && r<65360+TIMES);
  return &memoria[r-65360];
}

static void chsc_reter(uint16_t r,const uint32_t* dados,unsigned n)
{
  final_t* f=final_of(r);
  assert(n<=40);
  memcpy(f->club,dados,n*sizeof *dados);
  f->n=n;
}

static unsigned char* ko_round(uint16_t r,uint8_t k)
{
  assert((r==64093 && k==54) || (r==64091 && k==50));
  return chaves[r==64093?0:1];
}

static int ko_slots(const unsigned char* rnd) { return rnd[0x204]; }
static uint32_t* ko_slot(unsigned char* rnd,int s) { return (uint32_t*)(rnd+4+32*s); }
static unsigned char* ko_match(uint16_t id) { return id && id<=contagem_jogos?jogos[id]:NULL; }
static int orc_cal_year(void) { return ano_bancada; }

static char criar(void* ctx,void* campo,uint64_t r,uint64_t k,uint64_t leg,uint64_t i)
{
  (void)campo;
  assert(!ctx && leg<2 && i<16 && contagem_jogos<64);
  unsigned char* rnd=ko_round((uint16_t)r,(uint8_t)k);
  uint32_t* sl=ko_slot(rnd,(int)i);
  if (i>=rnd[0x204]) {
    assert(i==rnd[0x204]);
    rnd[0x204]++;
    sl[2]=0xffffffff;
    sl[3]=(unsigned)i<<22;
  }
  unsigned id=++contagem_jogos;
  ((uint16_t*)(sl+2))[leg]=(uint16_t)id;
  *(uint16_t*)(jogos[id]+4)=(uint16_t)r;
  *(uint16_t*)(jogos[id]+8)=2026;
  jogos[id][0]=(uint8_t)(2*i+leg);
  return 1;
}

static char agendar(void* ctx,uint64_t dia,uint64_t id)
{
  unsigned char* m=ko_match((uint16_t)id);
  assert(ctx && m);
  unsigned fase=*(uint16_t*)(m+4)==64093?0:1;
  unsigned* jogo=partidas[fase][m[0]];
  assert(!jogo[0]);
  jogo[0]=*(uint32_t*)(m+0x14); jogo[1]=*(uint32_t*)(m+0x18); jogo[2]=(unsigned)dia;
  return 1;
}
typedef char (*kc_create_fn)(void*,void*,uint64_t,uint64_t,uint64_t,uint64_t);
typedef char (*kc_sched_fn)(void*,uint64_t,uint64_t);
#define CREATE_RVA ((uintptr_t)criar)
#define KC_SCHED_RVA ((uintptr_t)agendar)
#define logf(...) ((void)0)

static void br_managed_field(uint16_t rid,uint32_t* t,unsigned n)
{
  (void)rid;
  for (unsigned i=0;i<n;i++) {
    assert(*(uint32_t*)times[t[i]&0x3fff]==t[i]);
    assert(times[t[i]&0x3fff][0x426]==18);
  }
}

#include "agenda_regional_prova.h"

static int has_club(const uint32_t* t,unsigned n,uint32_t id)
{
  for (unsigned i=0;i<n;i++) if (t[i]>>14==id>>14) return 1;
  return 0;
}

static void br_new_edition(uint16_t r,const uint8_t* tipo,unsigned n,int ano,const char* rotulo)
{
  (void)rotulo;
  assert(n==1 && ano==2026 && ko_round(r,*tipo));
}

static void orc_list(uint16_t r,uint32_t* t,unsigned n)
{
  chamadas[r==64093?0:1]++;
  br_managed_field(r,t,n);
}

static void brreg_schedule_dates(uint16_t r,uint8_t k,uint32_t* t,unsigned n,int ano,int hoje,
                                 unsigned d1,unsigned d2,int limite,const char* rotulo,const uint16_t d[][2])
{
  assert(ano==2026 && hoje<=limite);
  assert(br_make_kind_dates(r,k,t,2*n,(uint16_t)d1,(uint16_t)d2,d,rotulo)==2*(int)n);
}

#include "agendador_regional_prova.h"

static void* orc_blk(void) { return times; }
static int today(void) { return calendario; }

#include "selecoes_regionais_runtime.h"

static unsigned ler(void)
{
  unsigned x=0;
  assert(scanf("%u",&x)==1);
  return x;
}

int main(int argc,char** argv)
{
  assert(argc==2 || argc==3);
  *(uint32_t*)(regs[0]+0x80)=878;
  *(uint32_t*)(regs[1]+0x80)=879;
  for (unsigned i=0;i<TIMES;i++) {
    *(uint32_t*)times[i]=canon_club((REGIONAL+i)<<14);
    *(uint32_t*)times[TIMES+i]=canon_club((DONOR+i)<<14);
    times[i][0x41c]=123;
    times[TIMES+i][0x426]=ATLETAS;
    for (unsigned j=0;j<ATLETAS;j++) {
      unsigned idx=i*ATLETAS+j,pid=224000+idx;
      *(uint32_t*)(jogadores[idx]+0x30)=pid;
      jogadores[idx][5]=(unsigned char)j;
      jogadores[idx][7]=j<2?0:0x50;
      uint64_t h=(uint64_t)pid<<32 | idx;
      memcpy(times[TIMES+i]+0x14c+8*j,&h,8);
    }
    uint32_t v[]={REGIONAL+i,1,DONOR+i};
    assert(fl26_swiss_sr_filiacao(v,3));
  }
  uint32_t errado[]={80200,1,DONOR+1};
  assert(!fl26_swiss_sr_filiacao(errado,3));
  for (unsigned fase=0;fase<2;fase++) {
    uint32_t v[6+4*SR_SERIES]={0};
    unsigned n=ler();
    assert(n<=sizeof v / sizeof *v);
    for (unsigned i=0;i<n;i++) v[i]=ler();
    assert(fl26_swiss_sr_fase(v,n));
    unsigned id=v[6]-REGIONAL,slot=TIMES+id;
    uint64_t penultimo=0,ultimo=0;
    memcpy(&penultimo,times[slot]+0x14c+8*(ATLETAS-2),8);
    memcpy(&ultimo,times[slot]+0x14c+8*(ATLETAS-1),8);
    calendario=(int)v[8]-3;
    sr_tick();
    assert(!chamadas[fase]);
    v[4]=1;
    assert(fl26_swiss_sr_fase(v,n));
    times[id][0x41c]=70;
    sr_tick();
    assert(!chamadas[fase] && !memoria[id].n);
    times[id][0x41c]=123;
    times[slot][0x426]=ATLETAS-1;
    sr_tick();
    assert(chamadas[fase]==1 && times[id][0x426]==SR_LISTA);
    uint64_t escolhido;
    memcpy(&escolhido,times[id]+0x14c+16,8);
    assert(escolhido==penultimo && escolhido!=ultimo);
    for (unsigned i=0;i<v[5];i++) for (unsigned p=0;p<2;p++) {
      unsigned* jogo=partidas[fase][2*i+p];
      assert(jogo[0]>>14==v[6+4*i+p] && jogo[1]>>14==v[7+4*i-p] && jogo[2]==v[8+4*i+p]);
    }
    FILE* arquivo=fopen(argv[1],"wb");
    assert(arquivo && fwrite(memoria,sizeof memoria,1,arquivo)==1 && fclose(arquivo)==0);
    times[slot][0x426]=ATLETAS;
    memset(memoria,0,sizeof memoria);
    memset(times[id]+0x14c,0,8*SR_LISTA);
    times[id][0x426]=0;
    arquivo=fopen(argv[1],"rb");
    assert(arquivo && fread(memoria,sizeof memoria,1,arquivo)==1 && fclose(arquivo)==0);
    calendario=(int)v[8]+1;
    sr_tick();
    memcpy(&escolhido,times[id]+0x14c+16,8);
    assert(escolhido==penultimo && escolhido!=ultimo);
    assert(times[slot][0x426]==ATLETAS);
    assert(chamadas[fase]==1 && contagem_jogos==(fase?34:2));
  }
  puts("Agenda OFI/UFI: 34 mandos e datas conferidos; pool indevido recusado; recarga preserva a convocação e os clubes.");
  if (argc==3) {
    unsigned series=ler();
    assert(series==26);
    for (unsigned i=0;i<series;i++) {
      uint32_t v[]={878,64093,2026,54,1,1,0,0,0,0};
      for (unsigned j=6;j<10;j++) v[j]=ler();
      memset(chaves[0],0,sizeof chaves[0]);
      memset(jogos,0,sizeof jogos);
      memset(partidas[0],0,sizeof partidas[0]);
      contagem_jogos=0;
      assert(fl26_swiss_sr_fase(v,sizeof v/sizeof *v));
      sr_abrir(times,&sr_fases[0],2026,v[8]-3);
      assert(contagem_jogos==2);
      for (unsigned p=0;p<2;p++)
        assert(partidas[0][p][0]>>14==v[6+p] && partidas[0][p][1]>>14==v[7-p] &&
               partidas[0][p][2]==v[8+p]);
    }
    puts("Eliminatórias da OFI: 26 séries e 52 mandos entregues ao escritor nativo em bancada.");
  }
}
