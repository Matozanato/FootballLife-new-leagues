#include <assert.h>
#include <stdint.h>
#include <stdio.h>
static unsigned char* reg(uint16_t);
static unsigned char* partidas(uint32_t*);
static unsigned char* rodada(uint16_t,uint32_t);
static unsigned char* jogo(uint16_t);
static int gravar(uint16_t,uint8_t,uint32_t*,unsigned,int,int);
static void campo(uint16_t,const uint32_t*,unsigned);
static void registrar(uint16_t);
static int ano=2027,dia,alternativa;
#include "fl26swiss.c"

static unsigned char registros[8][0x314],copas[8][0x314],rodadas[8][2][0x210],pool[500][MATCH_STRIDE];
static unsigned n_partidas,forca[245];

static unsigned char* reg(uint16_t r)
{
  for (unsigned i=0;i<8;i++) {
    if (trfa_regs[i]==r) return registros[i];
    if (trfa_regs[i]+1024==r) return copas[i];
  }
  return NULL;
}

static unsigned char* partidas(uint32_t* n)
{
  *n=n_partidas+1;
  return pool[0];
}

static unsigned char* rodada(uint16_t rid,uint32_t kind)
{
  for (unsigned i=0;i<8;i++)
    if (trfa_regs[i]+1024==rid && kind>=50 && kind<=51) return rodadas[i][kind-50];
  return NULL;
}

static unsigned char* jogo(uint16_t id) {return id && id<=n_partidas?pool[id]:NULL;}

static unsigned ler(void)
{
  unsigned v;
  assert(scanf("%u",&v)==1);
  return v;
}

static unsigned criar(uint16_t rid,uint8_t kind,uint32_t a,uint32_t b,unsigned x,unsigned y)
{
  assert(n_partidas+1<500);
  unsigned id=++n_partidas;
  unsigned char* m=pool[id];
  *(uint16_t*)m=id;*(uint16_t*)(m+4)=rid;*(uint16_t*)(m+8)=ano;m[6]=kind;
  *(uint32_t*)(m+0x14)=a;*(uint32_t*)(m+0x18)=b;
  m[0x1c]=x;m[0x1f]=y;
  return id;
}

static void campo(uint16_t rid,const uint32_t* entrada,unsigned n)
{
  unsigned char* r=reg(rid);
  assert(r && n>=2 && n<=32);
  *(uint32_t*)(r+0x308)=n<<16;
  memcpy(rec_clubs(r),entrada,n*sizeof *entrada);
}

static void registrar(uint16_t rid)
{
  for (unsigned k=0;k<8;k++) {
    if (trfa_regs[k]!=rid) continue;
    const uint32_t* v=trfa27_grade[k];
    for (unsigned i=0;i<v[3];i++) {
      unsigned a=v[5+i*3],b=v[6+i*3];
      unsigned ganhador=alternativa?(a>b?a:b):(a<b?a:b);
      unsigned gols=forca[ganhador-78000];assert(gols);
      criar(rid,0,a<<14,b<<14,ganhador==a?gols:0,ganhador==b?gols:0);
    }
    return;
  }
  assert(!"RID da abertura desconhecido");
}

static int gravar(uint16_t r,uint8_t kind,uint32_t* t,unsigned duelos,int ida,int volta)
{
  unsigned char* rd=rodada(r,kind);
  assert(rd && !ko_slots(rd) && volta==ida+7 && ida==(kind==50?283:297));
  rd[0x204]=(uint8_t)duelos;
  for (unsigned i=0;i<duelos;i++) {
    uint32_t* slot=ko_slot(rd,i);
    slot[0]=t[2*i];slot[1]=t[2*i+1];slot[3]=i<<22;
    unsigned a=slot[0],b=slot[1],ganhador=alternativa?(a>b?a:b):(a<b?a:b);
    unsigned ida_id=criar(r,kind,a,b,a==ganhador?2:0,b==ganhador?2:0);
    unsigned volta_id=criar(r,kind,b,a,b==ganhador?2:0,a==ganhador?2:0);
    slot[2]=ida_id|(volta_id<<16);
  }
  return 1;
}

static void encerrar(void)
{
  for (unsigned i=1;i<=n_partidas;i++) pool[i][7]|=0x40;
}

int main(void)
{
  alternativa=ler();assert(alternativa<=1);g_base=1;
  for (unsigned i=1;i<=181;i++)forca[ler()-78000]=i;
  memset(pool[0],255,MATCH_STRIDE);
  for (unsigned k=0;k<8;k++) {
    *(uint32_t*)(registros[k]+0x80)=TRFA_CID;
    *(uint32_t*)(copas[k]+0x80)=TRFA_CID;
    *(uint32_t*)(registros[k]+0x308)=trfa_sizes[k]<<16;
  }
  trfa_tick(2027,238);assert(!n_partidas);
  for (unsigned i=0;i<2;i++) {
    uint32_t v[33]={2027|TI_PROJETADO};
    memcpy(v+1,trfa27_interior+i*32,32*sizeof *v);
    chsc_reter(TI_ABERTURA+i,v,33);
  }
  trfa_tick(2027,237);assert(!n_partidas);
  trfa_tick(2027,238);assert(n_partidas==340 && trfa27_campos());
  trfa_tick(2027,239);assert(n_partidas==340);
  brgrid_count=0;
  trfa_tick(2027,283);assert(n_partidas==340);
  encerrar();trfa_tick(2027,283);assert(n_partidas==404);
  trfa_tick(2027,283);assert(n_partidas==404);
  trfa_tick(2027,297);assert(n_partidas==404);
  encerrar();trfa_tick(2027,297);assert(n_partidas==436);
  trfa_tick(2027,305);assert(n_partidas==436);
  encerrar();dia=305;trfa_tick(2027,dia);assert(n_partidas==436);
  uint32_t v[16],r[16],federal[4],interior[12];
  assert(fl26_swiss_trfa_acessos_interior(2027,v,16)==16);
  for (unsigned i=0;i<16;i++)assert(v[i]==ler());
  assert(!fl26_swiss_trfa_access(2027,federal,interior));
  g_nfinal=0;g_st_off=-0x7fffffff;
  ano=2028;dia=90;state_sync();trfa_tick(2028,dia);
  assert(n_partidas==436 && fl26_swiss_trfa_acessos_interior(2027,r,16)==16 && !memcmp(r,v,sizeof v));
  puts("Regional 2027: abertura protegida, 340 jogos, 96 eliminatorias, 16 vagas ao Interior e fecho legivel na virada.");
}
