#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define TEAMGET_RVA ((uintptr_t)time_nativo)
#define PLAYERGET_RVA ((uintptr_t)jogador_nativo)
#define CREATE_RVA ((uintptr_t)criar)
#define KC_SCHED_RVA ((uintptr_t)agendar)
#define SRO_RID 64093
#define SRO_CID 878
#define SRO_FASES 1
#define MATCH_STRIDE 0x34
#define logf(...) ((void)0)

enum { TIMES=32, ATLETAS=19, TID=80235, DOADOR=51000 };
typedef struct { uint8_t kind,n,final,so_pontos; } sro_fase;
typedef struct { uint32_t club; int pts,w,gd,gf,pos,played; } br_row_t;
typedef struct { unsigned n; uint32_t club[40]; } final_t;
typedef unsigned char* (*teamget_fn)(void*,uint64_t);
typedef unsigned char* (*playerget_fn)(void*,uint64_t);
typedef char (*kc_create_fn)(void*,void*,uint64_t,uint64_t,uint64_t,uint64_t);
typedef char (*kc_sched_fn)(void*,uint64_t,uint64_t);

static unsigned char times[2*TIMES][0x690],atletas[TIMES*ATLETAS][0x40],regs[2][0x84];
static unsigned char chaves[64][0x210],jogos[65][MATCH_STRIDE];
static unsigned contagem,dias[65];
static final_t memoria[69];
static uintptr_t g_base;
static int hoje_bancada,ano_bancada=2026;

static uint32_t canon_club(uint32_t h)
{
  unsigned id=h>>14;
  if (id>=TID && id<TID+TIMES) return h|(id-TID);
  if (id>=DOADOR && id<DOADOR+TIMES) return h|(TIMES+id-DOADOR);
  return h;
}
static unsigned char* time_nativo(void* b,uint64_t h) { assert(b==times); return times[h&0x3fff]; }
static unsigned char* jogador_nativo(void* b,uint64_t h) { assert(b==times); return atletas[(uint32_t)h]; }
static int player_value(const unsigned char* p,int* gk) { *gk=!(p[7]>>4); return p[5]; }
static int same_club(uint32_t a,uint32_t b) { return a>>14==b>>14; }
static int has_club(const uint32_t* t,unsigned n,uint32_t id)
{
  for (unsigned i=0;i<n;i++) if (same_club(t[i],id)) return 1;
  return 0;
}
static int orc_cal_year(void) { return ano_bancada; }
static int today(void) { return hoje_bancada; }
static void* orc_blk(void) { return times; }
static unsigned char* get_rec(uint16_t r) { return r==64091?regs[0]:r==64092?regs[1]:NULL; }
static final_t* final_of(uint16_t r) { assert(r>=65360 && r<=65428); return &memoria[r-65360]; }
static void chsc_reter(uint16_t r,const uint32_t* v,unsigned n)
{
  final_t* f=final_of(r); f->n=n; memcpy(f->club,v,n*sizeof *v);
}
static unsigned char* ko_round(uint16_t r,unsigned k)
{
  assert((r==64091 && k==50) || (r==64092 && ((k>=33 && k<=35) || k==51 || k==52 || k==54)));
  return chaves[k];
}
static int ko_slots(const unsigned char* p) { return p[0x204]; }
static uint32_t* ko_slot(unsigned char* p,int i) { return (uint32_t*)(p+4+32*i); }
static unsigned char* ko_match(uint16_t id) { return id && id<=contagem?jogos[id]:NULL; }
static unsigned char* br_matches(uint32_t* cap) { *cap=contagem+1; return jogos[0]; }
static int orc_fresh(uint16_t r,const unsigned char* rnd,int ano)
{
  const unsigned char* m=ko_match(*(const uint16_t*)(rnd+12));
  return m && *(const uint16_t*)(m+4)==r && *(const uint16_t*)(m+8)==ano;
}
static char criar(void* ctx,void* campo,uint64_t r,uint64_t k,uint64_t perna,uint64_t i)
{
  assert(!ctx && campo && perna<=2 && i<16 && contagem<64);
  unsigned char* rnd=ko_round((uint16_t)r,(unsigned)k);
  uint32_t* slot=ko_slot(rnd,(int)i);
  if (i>=rnd[0x204]) {
    assert(i==rnd[0x204]); rnd[0x204]++;
    slot[2]=0xffffffff; slot[3]=(uint32_t)i<<22;
  }
  unsigned id=++contagem;
  ((uint16_t*)(slot+2))[perna%2]=(uint16_t)id;
  *(uint16_t*)jogos[id]=(uint16_t)id;
  *(uint32_t*)(jogos[id]+4)=(uint32_t)(r|k<<16|perna<<28);
  *(uint16_t*)(jogos[id]+8)=(uint16_t)ano_bancada;
  return 1;
}
static char agendar(void* ctx,uint64_t dia,uint64_t id)
{
  assert(ctx && id && id<=contagem && !dias[id]);
  dias[id]=(unsigned)dia;
  return 1;
}
static void br_managed_field(uint16_t rid,uint32_t* t,unsigned n)
{
  (void)rid;
  for (unsigned i=0;i<n;i++) assert(times[t[i]&0x3fff][0x426]==18);
}
static void orc_list(uint16_t r,uint32_t* t,unsigned n) { br_managed_field(r,t,n); }

#include "ufi_agenda_prova.h"

static void brreg_schedule_dates(uint16_t r,uint8_t k,uint32_t* t,unsigned n,int ano,int hoje,
                                 unsigned d1,unsigned d2,int limite,const char* rotulo,const uint16_t d[][2])
{
  assert(ano==ano_bancada && hoje<=limite);
  assert(br_make_kind_dates(r,k,t,2*n,(uint16_t)d1,(uint16_t)d2,d,rotulo)==(d2?2:1)*(int)n);
}

#include "ufi_agendador_prova.h"
#define PE_LAMBAYEQUE_MOTOR
static int pe_lamb_motor_ativo=1;
#include "selecoes_regionais_runtime.h"
#include "ufi_resultado_prova.h"

/* O protótipo nativo é incluído pelo mesmo ponto usado na DLL. */
#include "selecoes_regionais_ufi.h"

static int sro_em_edicao(int ano) { (void)ano; return 0; }
static const sro_fase sro_fases[1]={{0}};
#include "ufi_motor_prova.h"

static unsigned ler(void)
{
  unsigned x; assert(scanf("%u",&x)==1); return x;
}

static void simular_jogos(unsigned a,unsigned b)
{
  for (unsigned i=a;i<=b;i++) {
    unsigned char* m=jogos[i];
    unsigned casa=ler(),fora=ler(),data=ler();
    assert(*(uint32_t*)(m+0x14)>>14==casa && *(uint32_t*)(m+0x18)>>14==fora && dias[i]==data);
    m[0x1c]=ler();m[0x1f]=ler();m[0x1e]=ler();m[0x21]=ler();
    m[7]|=0x40;
  }
}

static void recarregar(unsigned kind)
{
  FILE* arq=tmpfile();
  assert(arq && fwrite(memoria,sizeof memoria,1,arq)==1);
  memset(memoria,0,sizeof memoria);
  memset(chaves[kind],0,sizeof chaves[kind]);
  memset(times[0]+0x14c,0,18*sizeof(uint64_t));
  times[0][0x426]=0;
  rewind(arq);
  assert(fread(memoria,sizeof memoria,1,arq)==1 && fclose(arq)==0);
}

int main(int argc,char** argv)
{
  *(uint16_t*)jogos[0]=0xffff;
  for (unsigned i=0;i<TIMES;i++) {
    *(uint32_t*)times[i]=canon_club((TID+i)<<14);
    *(uint32_t*)times[TIMES+i]=canon_club((DOADOR+i)<<14);
    times[i][0x41c]=123;
    times[TIMES+i][0x426]=ATLETAS;
    for (unsigned j=0;j<ATLETAS;j++) {
      unsigned idx=i*ATLETAS+j,pid=224000+idx;
      *(uint32_t*)(atletas[idx]+0x30)=pid;
      atletas[idx][5]=(unsigned char)j;
      atletas[idx][7]=j<2?0:0x50;
      uint64_t h=(uint64_t)pid<<32 | idx;
      memcpy(times[TIMES+i]+0x14c+8*j,&h,8);
    }
    uint32_t v[]={TID+i,1,DOADOR+i};
    assert(fl26_swiss_sr_filiacao(v,3));
  }
  *(uint32_t*)(regs[0]+0x80)=*(uint32_t*)(regs[1]+0x80)=879;
  uint32_t fase[6+4*16]={879,64091,2026,50,0,16};
  for (unsigned i=6;i<6+4*16;i++) fase[i]=ler();
  assert(fl26_swiss_sr_fase(fase,6+4*16));
  assert(!sru_proprio(64091,2026));
  sru_tick(times,2026,322);
  assert(!contagem);
  int somente_abertura=argc>1 && !strcmp(argv[1],"referencia");
  if (argc>1) {
    fase[4]=1;
    assert(fl26_swiss_sr_fase(fase,6+4*16));
    assert(sru_proprio(64091,2026) && !sru_proprio(64092,2026) && !sru_proprio(64091,2027));
    hoje_bancada=322;
    pe_lamb_motor_ativo=0;
    sr_tick();
    assert(!contagem && !final_of(65395)->n);
    pe_lamb_motor_ativo=1;
    sr_tick();
  }
  uint32_t v[]={2026,1,ler(),ler()},campo[18],esperado[18];
  for (unsigned i=0;i<18;i++) esperado[i]=ler();
  if (!somente_abertura) {
    assert(fl26_swiss_sr_ufi(v,4)==4 && sru_proprio(64091,2026));
    sru_tick(times,2026,322);
  }
  assert(contagem==32 && memoria[35].n==37 && times[0][0x426]==18);
  for (unsigned i=0;i<16;i++) {
    unsigned primeiro=2*i+1,segundo=2*i+2;
    unsigned char *a=jogos[primeiro],*b=jogos[segundo];
    assert(*(uint32_t*)(a+0x14)>>14==fase[6+4*i] && *(uint32_t*)(b+0x18)>>14==fase[6+4*i]);
    assert(*(uint32_t*)(a+0x18)>>14==fase[7+4*i] && *(uint32_t*)(b+0x14)>>14==fase[7+4*i]);
    assert(dias[primeiro]==fase[8+4*i] && dias[segundo]==fase[9+4*i]);
    a[0x1c]=ler();a[0x1f]=ler();b[0x1c]=ler();b[0x1f]=ler();
    unsigned p=ler(),q=ler();
    a[7]|=0x40;
    assert(!sro_opcao((uint16_t)primeiro) && sro_opcao((uint16_t)segundo)==&sru_pontos_abertura);
    assert(sro_ia_resultado(b,2026)==!(p||q));
    assert(sro_ia_resultado(b,2027)==-1);
    b[7]|=0x40;
    if (i==2) {
      assert(p||q);
      assert((int)a[0x1c]+b[0x1f] != (int)a[0x1f]+b[0x1c]);
      assert(!sru_dezoito(campo));
    }
    b[0x1e]=p;b[0x21]=q;
  }
  if (somente_abertura) {
    uint32_t vencedores[16],derrotados[16];
    assert(sru_duelos(SRU_ABERTURA,&sru_pontos_abertura,2026,vencedores,derrotados));
    for (unsigned i=0;i<16;i++) assert(vencedores[i]>>14==esperado[i] && vencedores[i]>>14!=derrotados[i]>>14);
    assert(!sru_dezoito(campo));
    recarregar(33);
    hoje_bancada=332;
    sr_tick();
    assert(contagem==32 && times[0][0x426]==18 && sru_duelos(SRU_ABERTURA,&sru_pontos_abertura,2026,vencedores,derrotados));
    hoje_bancada=337;
    sr_tick();
    sru_tick(times,2026,337);
    sru_tick(times,2027,2);
    assert(contagem==32 && !final_of(SRU_ESTADO)->n && !final_of(SRU_SEMIS)->n && !sru_campea(2027));
    puts("UFI referência: 16 séries autônomas, pênaltis de pontos habilitados e fase seguinte sem campo simulado.");
    return 0;
  }
  uint32_t invalido[]={2026,1,esperado[0],esperado[17]};
  assert(fl26_swiss_sr_ufi(invalido,4)==4 && !sru_dezoito(campo) && !final_of(SRU_ESTADO)->n);
  assert(fl26_swiss_sr_ufi(v,4)==4);
  sru_tick(times,2026,336);
  assert(contagem==50 && sru_dezoito(campo));
  for (unsigned i=0;i<18;i++) assert(campo[i]>>14==esperado[i]);
  for (unsigned i=0;i<9;i++) {
    unsigned a=33+2*i,b=a+1;
    assert(dias[a]==339 && dias[b]==346);
    assert(*(uint32_t*)(jogos[a]+0x14)>>14==esperado[i]);
    assert(*(uint32_t*)(jogos[a]+0x18)>>14==esperado[17-i]);
  }
  recarregar(50);
  assert(sru_dezoito(campo));
  for (unsigned i=0;i<18;i++) assert(campo[i]>>14==esperado[i]);
  sru_tick(times,2026,340);
  assert(contagem==50 && times[0][0x426]==18);
  assert(fl26_swiss_sr_ufi(invalido,4)==4 && !sru_dezoito(campo));
  assert(fl26_swiss_sr_ufi(v,4)==4);
  assert(!sru_campea(2027));
  simular_jogos(33,50);
  for (unsigned i=0;i<3;i++) {
    const int d[]={353,356,360};
    sru_tick(times,2026,d[i]-3);
    assert(contagem==53+3*i);
    simular_jogos(51+3*i,53+3*i);
  }
  sru_tick(times,2026,360);
  assert(final_of(SRU_SEMIS)->n==7);
  recarregar(51);
  ano_bancada=2027;
  sru_tick(times,2027,2);
  assert(contagem==63 && times[0][0x426]==18 && !sru_campea(2027));
  simular_jogos(60,63);
  sru_tick(times,2027,16);
  assert(contagem==64 && sru_final_em_jogo(64) && !sru_campea(2027));
  simular_jogos(64,64);
  assert(!sru_final_em_jogo(64) && sru_campea(2027)>>14==ler());
  puts("UFI: 32 jogos da abertura, 18 jogos da fase seguinte, empate decidido por pênaltis e campo de 18 restaurado sem reabrir a primeira fase.");
  puts("UFI: 9 jogos dos triangulares, 4 jogos de semifinais e final única; janeiro de 2027 reaproveita a lista e o campo apurado em dezembro.");
}
