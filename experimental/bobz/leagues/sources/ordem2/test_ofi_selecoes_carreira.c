#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define TEAMGET_RVA ((uintptr_t)time_nativo)
#define PLAYERGET_RVA ((uintptr_t)atleta_nativo)
#define CREATE_RVA ((uintptr_t)criar)
#define KC_SCHED_RVA ((uintptr_t)agendar)
#define REGALL_RVA ((uintptr_t)registrar)
#define MATCH_STRIDE 0x254
#define logf(...) ((void)0)

enum { TIMES=35, ATLETAS=21, DOADOR=51000, REGIONAL=80200, JOGOS=146 };
typedef struct { unsigned n; uint32_t club[40]; } final_t;
typedef struct { uint32_t club; int pts,w,gd,gf,pos,played; } br_row_t;
typedef unsigned char* (*teamget_fn)(void*,uint64_t);
typedef unsigned char* (*playerget_fn)(void*,uint64_t);
typedef char (*kc_create_fn)(void*,void*,uint64_t,uint64_t,uint64_t,uint64_t);
typedef char (*kc_sched_fn)(void*,uint64_t,uint64_t);
typedef void (*regall_fn)(void*,void*);
typedef struct { unsigned rid,dia,casa,fora,gc,gf,ec,ef,pc,pf,rodada,base; int visto; } placar;

static unsigned char times[TIMES*2][0x690],jogadores[TIMES*ATLETAS][0x40],registro[0x84];
static unsigned char chaves[64][0x210],jogos[2*JOGOS+1][MATCH_STRIDE];
static final_t memoria[TIMES];
static placar esperados[JOGOS];
static unsigned contagem,jogados;
static int calendario,ano_atual=2026;
static uintptr_t g_base;

static uint32_t canon_club(uint32_t h)
{
  unsigned id=h>>14;
  if (id>=REGIONAL && id<REGIONAL+TIMES) return h|(id-REGIONAL);
  if (id>=DOADOR && id<DOADOR+TIMES) return h|(TIMES+id-DOADOR);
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

static unsigned char* get_rec(uint16_t r) { return r==64093?registro:NULL; }
static void* orc_blk(void) { return times; }
static int orc_cal_year(void) { return ano_atual; }
static int today(void) { return calendario; }
static int same_club(uint32_t a,uint32_t b) { return a>>14==b>>14; }
static final_t* final_of(uint16_t r) { assert(r>=65360 && r<65360+TIMES); return &memoria[r-65360]; }

static void chsc_reter(uint16_t r,const uint32_t* dados,unsigned n)
{
  final_t* f=final_of(r);
  assert((!f->n || dados[0]!=f->club[0]) && n<=40);
  memcpy(f->club,dados,n*sizeof *dados);
  f->n=n;
}

static unsigned char* ko_round(uint16_t r,uint8_t k) { assert(r==64093 && k<64); return chaves[k]; }
static int ko_slots(const unsigned char* rnd) { return rnd[0x204]; }
static uint32_t* ko_slot(unsigned char* rnd,int s) { return (uint32_t*)(rnd+4+32*s); }
static unsigned char* ko_match(uint16_t id) { return id && id<=contagem?jogos[id]:NULL; }

static int orc_fresh(uint16_t r,const unsigned char* rnd,int ano)
{
  const unsigned char* m=ko_match(*(const uint16_t*)(rnd+12));
  return m && *(const uint16_t*)(m+4)==r && *(const uint16_t*)(m+8)==ano;
}

static unsigned nova_partida(unsigned rid)
{
  assert(contagem<2*JOGOS);
  unsigned id=++contagem;
  *(uint16_t*)jogos[id]=(uint16_t)id;
  *(uint16_t*)(jogos[id]+4)=(uint16_t)rid;
  *(uint16_t*)(jogos[id]+8)=(uint16_t)ano_atual;
  return id;
}

static char criar(void* ctx,void* campo,uint64_t r,uint64_t k,uint64_t perna,uint64_t i)
{
  assert(!ctx && campo && perna<2 && i<4);
  unsigned char* rnd=ko_round((uint16_t)r,(uint8_t)k);
  uint32_t* sl=ko_slot(rnd,(int)i);
  if (i>=rnd[0x204]) {
    assert(i==rnd[0x204]);
    rnd[0x204]++;
    sl[2]=0xffffffff;
    sl[3]=(unsigned)i<<22;
  }
  unsigned id=nova_partida((unsigned)r);
  ((uint16_t*)(sl+2))[perna]=(uint16_t)id;
  *(uint32_t*)(jogos[id]+4)=(uint32_t)(r|k<<16|perna<<28);
  return 1;
}

static char agendar(void* ctx,uint64_t dia,uint64_t id)
{
  (void)ctx;
  unsigned char* m=ko_match((uint16_t)id);
  assert(m);
  unsigned rid=*(uint16_t*)(m+4),casa=*(uint32_t*)(m+0x14)>>14,fora=*(uint32_t*)(m+0x18)>>14;
  for (unsigned i=0;i<JOGOS;i++) if (!esperados[i].visto && esperados[i].rid==rid &&
      esperados[i].dia==dia && esperados[i].casa==casa && esperados[i].fora==fora) {
    esperados[i].visto=1;
    *(uint16_t*)(m+10)=(uint16_t)dia;
    *(uint16_t*)(m+12)=(uint16_t)i;
    return 1;
  }
  fprintf(stderr,"Partida fora da grade OFI: %u %u %u %llu\n",rid,casa,fora,(unsigned long long)dia);
  assert(0);
  return 0;
}

static unsigned char* br_matches(uint32_t* cap) { *cap=contagem+1; return jogos[0]; }
static void br_managed_field(uint16_t rid,uint32_t* t,unsigned n) {
  (void)rid;
  for (unsigned i=0;i<n;i++) assert(times[t[i]&0x3fff][0x426]==18);
}

static int has_club(const uint32_t* campo,unsigned n,uint32_t clube)
{
  for (unsigned i=0;i<n;i++) if (same_club(campo[i],clube)) return 1;
  return 0;
}

static uint16_t inscricao;
static unsigned inscritos;
static uint32_t lista[8];
static void orc_list(uint16_t r,const uint32_t* t,unsigned n) {
  assert(n<=8);
  br_managed_field(r,(uint32_t*)t,n);
  inscricao=r;
  inscritos=n;
  memcpy(lista,t,n*sizeof *t);
}
static void start_stage(void* ctx,uint16_t r) { assert(!ctx && r==inscricao); }
static void run_flush(void) {}
static unsigned sro_dia_rodada(uint16_t,int,unsigned,unsigned);
static unsigned sro_dia_partida(uint16_t,int,uint32_t,uint32_t,unsigned);
static void registrar(void* ctx,void* args)
{
  assert(!ctx && **(uint16_t**)args==inscricao && inscritos>=3 && inscritos<=5);
  unsigned n=0;
  for (unsigned i=0;i<94;i++) if (esperados[i].rid==inscricao) {
    const placar* p=esperados+i;
    uint32_t casa=canon_club(p->casa<<14),fora=canon_club(p->fora<<14);
    assert(has_club(lista,inscritos,casa) && has_club(lista,inscritos,fora));
    unsigned id=nova_partida(inscricao);
    *(uint32_t*)(jogos[id]+0x14)=casa;
    *(uint32_t*)(jogos[id]+0x18)=fora;
    unsigned data=p->dia;
    if (ano_atual==2027) {
      unsigned base=sro_dia_rodada(inscricao,ano_atual,p->rodada,p->base);
      data=sro_dia_partida(inscricao,ano_atual,p->casa,p->fora,base);
    }
    assert(agendar(NULL,data,id));
    n++;
  }
  assert(n);
}

static int br_reg_matches(uint16_t r,int ano,int* played)
{
  int total=0,jogados=0;
  for (unsigned i=1;i<=contagem;i++) if (*(uint16_t*)(jogos[i]+4)==r && *(uint16_t*)(jogos[i]+8)==ano) {
    total++;
    jogados+=(jogos[i][7]&0x40)!=0;
  }
  if (played) *played=jogados;
  return total;
}

static void chcup_agendar(uint16_t r,uint8_t k,int ano,int hoje,uint32_t* t,unsigned n,
                          const uint16_t d[][2],int abre,int limite) { assert(0); }

#include "oficina_agenda.h"
#include "oficina_ranking.h"
#include "selecoes_regionais_runtime.h"
#include "selecoes_regionais_ofi.h"

static int pe_lamb_motor_ativo=1;
static unsigned char dono[0x60],menu[0x36960],jogo[0x300],regras[0x70],processo[0x18000],partida[0xe8];
static unsigned char placar_vivo[0x59660];
static void* inst=partida;
static const unsigned char* jogo_atual=jogo;
static int iniciado;
static const unsigned char* dono_nativo(void) { return dono; }
static void* leitor_placar(const void* p) { assert(p==placar_vivo); return placar_vivo; }
static uint8_t ler_gols(const void* p,int fase) { return ((const unsigned char*)p)[fase]; }
static void prolongar(void* p,unsigned periodo) { assert(p==processo && periodo==1); iniciado++; }
typedef const unsigned char* (*owner_fn)(void);
#define OWNER_RVA ((uintptr_t)dono_nativo)
#define PE_LAMB_ESTADO_PARTIDA_RVA ((uintptr_t)&jogo_atual)
#include "oficina_motor.h"

static void testar_motor_sur(void)
{
  const sro_fase* sur=sro_fases+6;
  assert(sur->so_pontos && sur->final);
  unsigned char* rodada=ko_round(SRO_RID,sur->kind);
  const uint16_t* ids=(const uint16_t*)(ko_slot(rodada,0)+2);
  unsigned char* a=ko_match(ids[0]);
  unsigned char* b=ko_match(ids[1]);
  assert(a && b && (a[7]&0x40) && (b[7]&0x40));
  b[7]&=(uint8_t)~0x40;
  a[0x1c]=5; a[0x1f]=0; b[0x1c]=1; b[0x1f]=0;
  assert(sro_opcao(ids[1])==sur && !sro_opcao(ids[0]) && sro_ia_resultado(b,ano_atual)==0);
  assert(sro_ia_resultado(b,2028)==-1);
  *(unsigned char**)(dono+0x50)=menu;
  *(unsigned char**)(jogo+0x2c0)=regras;
  *(void**)(processo+0x17860)=&inst;
  *(unsigned char**)(partida+0xe0)=placar_vivo;
  *(uint16_t*)(menu+0x35968)=ids[1];
  menu[0x3596c]=1;
  *(uint32_t*)(menu+0x35960+0x138)=*(uint32_t*)(b+0x14);
  *(uint32_t*)(menu+0x35960+0x7c8)=*(uint32_t*)(b+0x18);
  regras[0x65]=1; regras[0x66]=1; regras[0x67]=1; regras[0x6a]=5;
  placar_vivo[5]=1;
  assert(sro_fim_humano(processo,0)==4 && iniciado==1);
  assert(sro_fim_humano(processo,1)==8);
  placar_vivo[2]=1;
  assert(sro_fim_humano(processo,1)==10);
  b[0x1c]=0; placar_vivo[5]=0;
  assert(sro_ia_resultado(b,ano_atual)==1 && sro_fim_humano(processo,0)==10 && iniciado==1);
  menu[0x3596c]=0;
  assert(sro_fim_humano(processo,0)==-1);
  pe_lamb_motor_ativo=0;
  assert(!sro_opcao(ids[1]));
}

static unsigned ler(void)
{
  unsigned x;
  assert(scanf("%u",&x)==1);
  return x;
}

static void ler_referencia(void)
{
  for (unsigned i=0;i<94;i++) esperados[i]=(placar){ler(),ler(),ler(),ler(),ler(),ler(),0,0,0,0,ler(),ler(),0};
  for (unsigned i=94;i<JOGOS;i+=2) {
    unsigned casa=ler(),fora=ler(),ida=ler(),volta=ler();
    esperados[i]=(placar){SRO_RID,ida,casa,fora,ler(),ler(),0,0,0,0,0,0,0};
    esperados[i+1]=(placar){SRO_RID,volta,fora,casa,ler(),ler(),ler(),ler(),ler(),ler(),0,0,0};
  }
}

static void resultados_do_dia(void)
{
  for (unsigned id=1;id<=contagem;id++) {
    unsigned char* m=jogos[id];
    if (m[7]&0x40 || *(uint16_t*)(m+10)!=calendario || *(uint16_t*)(m+8)!=ano_atual) continue;
    const placar* p=esperados+*(uint16_t*)(m+12);
    assert(p->visto && p->dia==calendario);
    m[7]|=0x40;
    m[0x1c]=p->gc; m[0x1d]=p->ec; m[0x1e]=p->pc;
    m[0x1f]=p->gf; m[0x20]=p->ef; m[0x21]=p->pf;
    jogados++;
  }
}

static void recarregar(void)
{
  FILE* arq=tmpfile();
  assert(arq && fwrite(memoria,sizeof memoria,1,arq)==1 && fwrite(jogos,sizeof jogos,1,arq)==1 &&
         fwrite(chaves,sizeof chaves,1,arq)==1);
  memset(memoria,0,sizeof memoria);
  memset(jogos,0,sizeof jogos);
  memset(chaves,0,sizeof chaves);
  for (unsigned i=0;i<TIMES;i++) {
    times[i][0x426]=0;
    memset(times[i]+0x14c,0,18*sizeof(uint64_t));
  }
  rewind(arq);
  assert(fread(memoria,sizeof memoria,1,arq)==1 && fread(jogos,sizeof jogos,1,arq)==1 &&
         fread(chaves,sizeof chaves,1,arq)==1 && fclose(arq)==0);
}

static unsigned rodar_edicao(void)
{
  ler_referencia();
  unsigned campeao=ler(),vice=ler();
  unsigned base=contagem;
  int abertura=ano_atual==2027;
  calendario=abertura?SRO_CORTE_2027:SRO_INICIO-3;
  unsigned escolhido=224000+ATLETAS-(abertura?1:2);
  if (abertura) {
    sro_tick(times,2027,calendario-1);
    assert(contagem==base && memoria[0].club[0]==2026);
  }
  times[TIMES][0x426]=abertura?ATLETAS:ATLETAS-1;
  sro_tick(times,ano_atual,calendario);
  assert(contagem==base+94 && memoria[0].n==37 && memoria[0].club[0]==ano_atual && memoria[0].club[6]==escolhido);
  for (;calendario<=110;calendario++) {
    sro_tick(times,ano_atual,calendario);
    resultados_do_dia();
    if (calendario==50) {
      times[TIMES][0x426]=abertura?ATLETAS-1:ATLETAS;
      recarregar();
      unsigned antes=contagem;
      sro_tick(times,ano_atual,calendario);
      assert(contagem==antes && times[0][0x426]==18 && memoria[0].club[6]==escolhido);
    }
  }
  uint32_t resultado[2];
  assert(sro_nacional(ano_atual,calendario,resultado) && resultado[0]>>14==campeao && resultado[1]>>14==vice);
  uint16_t r[SRO_FASES];
  uint8_t tipos[SRO_FASES],paginas[SRO_FASES];
  assert(sro_paginas(r,tipos,paginas,SRO_FASES)==SRO_FASES && r[12]==64093 && tipos[12]==54);
  for (unsigned i=0;i<SRO_FASES;i++) assert(paginas[i]==i);
  assert(contagem==base+JOGOS && jogados==contagem && times[TIMES][0x426]==(abertura?ATLETAS-1:ATLETAS));
  if (abertura) {
    int inicio=365,nacional=365;
    for (unsigned i=0;i<JOGOS;i++) {
      assert(esperados[i].visto);
      if (i<94 && esperados[i].dia<(unsigned)inicio) inicio=esperados[i].dia;
      if (i>=132 && esperados[i].dia<(unsigned)nacional) nacional=esperados[i].dia;
    }
    assert(inicio==15 && nacional==64);
  }
  return campeao;
}

int main(void)
{
  *(uint16_t*)jogos[0]=0xffff;
  for (unsigned i=0;i<TIMES;i++) {
    *(uint32_t*)times[i]=canon_club((REGIONAL+i)<<14);
    *(uint32_t*)times[TIMES+i]=canon_club((DOADOR+i)<<14);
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
    uint32_t v[]={REGIONAL+i,1,DOADOR+i};
    assert(fl26_swiss_sr_filiacao(v,3));
  }
  calendario=SRO_INICIO-3;
  sro_tick(times,2026,calendario);
  assert(!contagem && !memoria[0].n);
  uint32_t anos[]={2026,2027};
  assert(fl26_swiss_sr_ofi(anos,2)==2 && !sro_em_edicao(2028));
  unsigned campeao_2026=rodar_edicao();
  ano_atual=2027;
  assert(rodar_edicao()!=campeao_2026);
  const sro_fase* sur=sro_fases+6;
  assert(sur->so_pontos && sur->final);
  assert(sro_equilibrio(sur,5,0,1,0));
  assert(!sro_equilibrio(sro_fases,5,0,1,0));
  assert(!sro_equilibrio(sur,5,0,0,0));
  testar_motor_sur();
  puts("OFI 2026: 35 convocacoes, 94 jogos de serie, 52 jogos eliminatorios, campeao e vice; recarga sem repeticao.");
  puts("OFI 2027 projetada: corte no dia 12/01, abertura em 16/01, fase nacional em 06/03, 146 novos jogos, outra campea e listas renovadas.");
  puts("Final Sur: empate em pontos com agregado desigual abre prorrogacao; pênaltis somente se o tempo extra empatar.");
}
