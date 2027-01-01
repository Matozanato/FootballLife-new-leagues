#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

static int year_test=2026,day_test;
static unsigned dates[110],total,inscricoes;
static unsigned char* block_test;
static unsigned char *reg_test(uint16_t),*round_test(uint16_t,uint32_t),*match_test(uint16_t),*matches_test(uint32_t*);
static void lista(uint16_t,const uint32_t*,unsigned);
static int schedule_test(uint16_t,uint8_t,uint32_t*,unsigned,int,int);
static char criar_areq(void*,void*,uint64_t,uint64_t,uint64_t,uint64_t);
static char agendar_areq(void*,uint64_t,uint64_t);
#include "fl26swiss.c"

static unsigned char regs[5][0x314],rodadas[2][0x210],jogos[110][MATCH_STRIDE];
static unsigned agendados;

static unsigned char* reg_test(uint16_t r)
{
  if (r==63029) return regs[4];
  if (r==PE_AREQ_CHAVE) return regs[3];
  return r>=PE_AREQ_A && r<=PE_AREQ_HEX?regs[r-PE_AREQ_A]:NULL;
}

static unsigned char* round_test(uint16_t r,uint32_t kind)
{
  if (r!=PE_AREQ_CHAVE || (kind!=PE_AREQ_IDA && kind!=PE_AREQ_UNICO)) return NULL;
  return rodadas[kind==PE_AREQ_UNICO];
}

static unsigned char* match_test(uint16_t id) {return id && id<=total?jogos[id]:NULL;}
static unsigned char* matches_test(uint32_t* n) {*n=total;return jogos[1];}
static int schedule_test(uint16_t r,uint8_t k,uint32_t* t,unsigned n,int a,int b)
{
  (void)r;(void)k;(void)t;(void)n;(void)a;(void)b;assert(0);return 0;
}

static void lista(uint16_t r,const uint32_t* t,unsigned n)
{
  unsigned char* reg=reg_test(r);
  uint32_t campo[40];memcpy(campo,t,n*sizeof *t);
  memcpy(rec_clubs(reg),campo,n*sizeof *campo);
  *(uint32_t*)(reg+0x308)=n<<16;
  inscricoes++;
}

static unsigned partida(uint16_t r,uint8_t kind,uint32_t a,uint32_t b,int jogado,int x,int y)
{
  unsigned id=++total;
  assert(id<sizeof jogos/sizeof jogos[0]);
  unsigned char* m=jogos[id];
  *(uint32_t*)m=id;*(uint16_t*)(m+4)=r;m[6]=kind;m[7]=jogado?0x40:0;
  *(uint16_t*)(m+8)=year_test;*(uint32_t*)(m+0x14)=a;*(uint32_t*)(m+0x18)=b;
  m[0x1c]=x;m[0x1f]=y;
  return id;
}

static char criar_areq(void* ctx,void* vet,uint64_t r,uint64_t kind,uint64_t perna,uint64_t serie)
{
  assert(!ctx && r==PE_AREQ_CHAVE && perna<=2 && serie<10);
  unsigned leg=perna==1;
  uint32_t* campo=*(uint32_t**)vet;
  unsigned char* round=round_test((uint16_t)r,(uint8_t)kind);
  *(uint16_t*)round=(uint16_t)r;
  uint32_t* slot=ko_slot(round,(int)serie);
  if (round[0x204]<=serie) {
    assert(round[0x204]++==serie);
    slot[2]=UINT32_MAX;slot[3]=(unsigned)serie<<22;
  }
  slot[0]=campo[2*serie];slot[1]=campo[2*serie+1];
  ((uint16_t*)(slot+2))[leg]=partida((uint16_t)r,(uint8_t)kind,slot[leg],slot[1-leg],0,0,0);
  jogos[total][7]|=(uint8_t)(perna<<4);
  return 1;
}

static char agendar_areq(void* ctx,uint64_t dia,uint64_t id)
{
  assert(ctx && id<=total && dia>=135 && dia<=151);
  dates[id]=(unsigned)dia;
  agendados++;
  return 1;
}

static unsigned ler(void) { unsigned n;assert(scanf("%u",&n)==1);return n; }

static void sorteios_alternativos(void)
{
  for (unsigned variante=0;variante<1024;variante++) {
    uint32_t campo[20],reverso[20],pares[20],outro[20];
    for (unsigned g=0;g<10;g++) {
      campo[2*g]=pe_areq_inscritos[4*g];
      campo[2*g+1]=pe_areq_inscritos[4*g+1+((variante>>g)&1)];
    }
    for (unsigned i=0;i<20;i++) reverso[i]=campo[19-i];
    assert(pe_sortear_pares(campo,20,pe_areq_inscritos,pe_areq_distritos,40,4,2026,pares));
    assert(pe_sortear_pares(reverso,20,pe_areq_inscritos,pe_areq_distritos,40,4,2026,outro));
    assert(!memcmp(pares,outro,sizeof pares) && pe_areq_mesmo_campo(campo,pares,20));
    for (unsigned i=0;i<20;i+=2) {
      unsigned a=0,b=0;
      while (a<40 && pe_areq_inscritos[a]!=pares[i]) a++;
      while (b<40 && pe_areq_inscritos[b]!=pares[i+1]) b++;
      assert(a<40 && b<40 && a/4!=b/4 && pe_areq_distritos[a]!=pe_areq_distritos[b]);
    }
  }
}

static void placares(uint16_t rid,unsigned n,int criados)
{
  for (unsigned i=0;i<n;i++) {
    unsigned a=ler(),b=ler(),x=ler(),y=ler();
    if (!criados) {partida(rid,0,a<<14,b<<14,1,(int)x,(int)y);continue;}
    unsigned id=0;
    for (unsigned j=1;j<=total;j++) {
      const unsigned char* m=jogos[j];
      if (*(const uint16_t*)(m+4)==rid && *(const uint32_t*)(m+0x14)>>14==a &&
          *(const uint32_t*)(m+0x18)>>14==b && !(m[7]&0x40)) {id=j;break;}
    }
    assert(id);
    jogos[id][7]=0x40;jogos[id][0x1c]=(uint8_t)x;jogos[id][0x1f]=(uint8_t)y;
  }
}

int main(int argc,char** argv)
{
  if (argc==2 && !strcmp(argv[1],"2027")) year_test=2027;
  sorteios_alternativos();
  const unsigned cal[]={PE_AREQ_A,3,121,125,128,PE_AREQ_B,3,121,125,128,
    PE_AREQ_HEX,5,154,161,164,168,171};
  const uint32_t rota[]={year_test,2,1,PE_AREQ_HEX,PE_AREQ_HEX,15,6,63029,3,0,154,12};
  assert(fl26_swiss_br_dates(cal,sizeof cal/sizeof *cal)>0);
  assert(fl26_swiss_peru_etapa(rota,sizeof rota/sizeof *rota)==12);
  *(uint32_t*)(reg_test(PE_AREQ_CHAVE)+0x80)=PE_AREQ_CID;
  for (unsigned b=0;b<3;b++) {
    uint32_t v[94];
    unsigned n=ler();
    assert(n<=94);
    for (unsigned i=0;i<n;i++) v[i]=ler();
    assert(fl26_swiss_brgrid(v,n)==(int)v[3]);
    unsigned k=v[1]&255;
    const uint32_t* base=b==2?pe_areq_hex:pe_areq_inscritos+20*b;
    uint32_t campo[20];
    for (unsigned i=0;i<k;i++) campo[i]=b==2?base[i]<<14:base[i];
    lista((uint16_t)v[0],campo,k);
    if (b==2) continue;
    n=ler();assert(n<=94);
    for (unsigned i=0;i<n;i++) v[i]=ler();
    v[2]=year_test;
    assert(fl26_swiss_brregional(v,n)>0);
  }
  uint32_t departamental[14];
  for (unsigned i=0;i<14;i++) departamental[i]=ler();
  day_test=118;pe_local_tick(year_test,day_test);
  assert(inscricoes==3);
  pe_lamb_motor_ativo=1;
  pe_local_tick(year_test,day_test);
  assert(inscricoes==5);
  placares(PE_AREQ_A,30,0);
  day_test=132;pe_local_tick(year_test,day_test);
  assert(total==30 && !agendados);
  placares(PE_AREQ_B,30,0);
  pe_local_tick(year_test,day_test);
  assert(total==80 && agendados==20);
  assert(dates[68]==142 && dates[76]==142 && dates[62]==143);
  assert(pe_areq_penaltis_diretos(62) && !pe_areq_penaltis_diretos(61));
  pe_local_tick(year_test,day_test);
  assert(total==80 && agendados==20);
  day_test=146;pe_local_tick(year_test,day_test);
  assert(total==80);
  placares(PE_AREQ_CHAVE,20,1);
  pe_local_tick(year_test,day_test);
  assert(total==85 && agendados==25);
  assert(pe_areq_penaltis_diretos(81) && pe_lamb_penaltis(81)==1 && pe_lamb_prorrogacao(81)==0);
  assert(!pe_areq_penaltis_diretos(61));
  placares(PE_AREQ_CHAVE,5,1);
  day_test=151;pe_local_tick(year_test,day_test);
  unsigned char* hex=reg_test(PE_AREQ_HEX);
  assert(inscricoes==8 && rec_count(hex)==6);
  for (unsigned i=0;i<6;i++) assert(rec_clubs(hex)[i]>>14==pe_areq_hex[i]);
  day_test=172;
  assert(pe_local_compor(year_test,63029,departamental,14)<0);
  placares(PE_AREQ_HEX,15,0);
  assert(pe_local_compor(year_test,63029,departamental,14)==1);
  assert(departamental[3]==pe_areq_hex[0] && departamental[12]==pe_areq_hex[1]);
  day_test=172;pe_local_tick(year_test,day_test);
  assert(total==100 && agendados==25 && inscricoes==8);
  for (unsigned i=86;i<=100;i++) {
    const unsigned a=*(const uint32_t*)(jogos[i]+0x14)>>14,b=*(const uint32_t*)(jogos[i]+0x18)>>14;
    if (a==pe_areq_hex[1] || b==pe_areq_hex[1]) {jogos[i][0x1c]=a==pe_areq_hex[1]?5:0;jogos[i][0x1f]=b==pe_areq_hex[1]?5:0;}
  }
  assert(pe_local_compor(year_test,63029,departamental,14)==1);
  assert(departamental[3]==pe_areq_hex[1] && departamental[12]==pe_areq_hex[0]);
  printf("Arequipa %d: 100 jogos, 1.024 variantes de sorteio, pênaltis diretos, fase bloqueada quando incompleta e duas vagas invertidas na releitura.\n",year_test);
}
