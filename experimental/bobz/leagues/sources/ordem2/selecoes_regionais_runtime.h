#include "selecoes_regionais_elenco.h"

#define SR_TIMES 67
#define SR_CLUBES 16
#define SR_SERIES 16
#define SR_ESTADO 65360

typedef struct {
  uint32_t id,clubes[SR_CLUBES];
  uint8_t n;
} sr_time;
typedef struct {
  uint32_t mandos[2*SR_SERIES];
  uint16_t datas[SR_SERIES][2],cid,rid,ano;
  uint8_t tipo,n,ativo;
} sr_fase;
static sr_time sr_times[SR_TIMES];
static sr_fase sr_fases[2];
static uint8_t sr_procedurais[262144/8];

static int sr_estado(uint16_t r) { return r>=SR_ESTADO && r<SR_ESTADO+SR_TIMES; }
static int sr_regional(uint32_t id) { return id>=80200 && id<80200+SR_TIMES; }
static int sr_mesma_federacao(uint32_t id,unsigned cid)
{
  return sr_regional(id) && (id<80235?cid==878:cid==879);
}

__declspec(dllexport) int fl26_swiss_sr_procedurais(const uint32_t* v,int n)
{
  if (!v || n<1 || n>512) return 0;
  for (int i=0;i<n;i++) if (!v[i] || v[i]>=262144 || (i && v[i]<=v[i-1])) return 0;
  for (int i=0;i<n;i++) sr_procedurais[v[i]/8]|=(uint8_t)(1u<<(v[i]%8));
  return n;
}

__declspec(dllexport) int fl26_swiss_sr_filiacao(const uint32_t* v,int n)
{
  if (!v || n<2 || !sr_regional(v[0]) || v[1]>SR_CLUBES || n!=2+(int)v[1]) return 0;
  sr_time novo={.id=v[0],.n=(uint8_t)v[1]};
  for (unsigned i=0;i<novo.n;i++) {
    if (!v[i+2] || v[i+2]>=0x3ffff || sr_regional(v[i+2])) return 0;
    for (unsigned j=0;j<i;j++) if (novo.clubes[j]==v[i+2]) return 0;
    for (unsigned t=0;t<SR_TIMES;t++) if (sr_times[t].id!=novo.id)
      for (unsigned j=0;j<sr_times[t].n;j++) if (sr_times[t].clubes[j]==v[i+2]) return 0;
    novo.clubes[i]=v[i+2];
  }
  sr_times[novo.id-80200]=novo;
  return 1;
}

__declspec(dllexport) int fl26_swiss_sr_fase(const uint32_t* v,int n)
{
  if (!v || n<6 || v[2]!=2026 || v[4]>1 || !v[5] || v[5]>SR_SERIES || n!=6+4*(int)v[5]) return 0;
  if (!((v[0]==878 && v[1]==64093 && v[3]==54 && v[5]==1) ||
        (v[0]==879 && v[1]==64091 && v[3]==50 && v[5]==16))) return 0;
  sr_fase f={.cid=(uint16_t)v[0],.rid=(uint16_t)v[1],.ano=(uint16_t)v[2],.tipo=(uint8_t)v[3],
             .ativo=(uint8_t)v[4],.n=(uint8_t)v[5]};
  for (unsigned i=0;i<f.n;i++) {
    unsigned pos=6+4*i;
    if (!sr_mesma_federacao(v[pos],f.cid) || !sr_mesma_federacao(v[pos+1],f.cid) ||
        !v[pos+2] || v[pos+2]>=v[pos+3] || v[pos+3]>=365) return 0;
    for (unsigned m=0;m<2;m++) {
      for (unsigned j=0;j<2*i+m;j++) if (f.mandos[j]==v[pos+m]) return 0;
      f.mandos[2*i+m]=v[pos+m];
      f.datas[i][m]=(uint16_t)v[pos+2+m];
    }
  }
  sr_fases[f.cid-878]=f;
  return 1;
}

static unsigned char* sr_ler_time(void* bloco,uint32_t id,uint32_t* handle)
{
  *handle=canon_club(id<<14);
  unsigned char* t=((teamget_fn)(uintptr_t)(g_base+TEAMGET_RVA))(bloco,*handle);
  return t && *(const uint32_t*)t==*handle && *handle>>14==id?t:NULL;
}

static unsigned char* sr_ler_atleta(void* bloco,uint64_t h)
{
  unsigned char* p=((playerget_fn)(uintptr_t)(g_base+PLAYERGET_RVA))(bloco,h);
  return p && (uint32_t)(h>>32) && *(const uint32_t*)(p+0x30)==(uint32_t)(h>>32)?p:NULL;
}

static int sr_convocar(void* bloco,const sr_time* time,uint64_t* out)
{
  sr_atleta aptos[SR_CLUBES*45];
  unsigned total=0;
  for (unsigned i=0;i<time->n;i++) {
    uint32_t h;
    const unsigned char* c=sr_ler_time(bloco,time->clubes[i],&h);
    if (!c || (c[0x426]&0x7f)>45) return 0;
    for (unsigned k=0;k<(c[0x426]&0x7f);k++) {
      uint64_t jogador;
      memcpy(&jogador,c+0x14c+8*k,sizeof jogador);
      const unsigned char* p=sr_ler_atleta(bloco,jogador);
      if (!p || p[7]>>4>=13) continue;
      int gk,nivel=player_value(p,&gk);
      uint32_t pid=(uint32_t)(jogador>>32);
      if (pid>=262144) continue;
      uint8_t procedural=(sr_procedurais[pid/8]>>(pid%8))&1;
      aptos[total++]=(sr_atleta){jogador,(uint16_t)nivel,(uint8_t)gk,procedural};
    }
  }
  return sr_escolher(aptos,total,out)!=0;
}

static int sr_convocacoes(void* bloco,const uint32_t* ids,unsigned n,int ano,int pode_convocar,uint32_t* times)
{
  uint32_t dados[1+2*SR_LISTA];
  uint64_t atletas[SR_TIMES][SR_LISTA];
  unsigned char* registros[SR_TIMES];
  uint8_t restaurado[SR_TIMES];
  uint8_t vistos[262144/8]={0};
  if (!n || n>SR_TIMES) return 0;
  for (unsigned i=0;i<n;i++) {
    uint32_t id=ids[i];
    if (!sr_regional(id)) return 0;
    unsigned pos=id-80200;
    registros[i]=sr_ler_time(bloco,id,&times[i]);
    if (!registros[i] || (registros[i][0x41c]&0x7f)!=123 || (registros[i][0x426]&0x7f)>91) return 0;
    final_t* salvo=final_of((uint16_t)(SR_ESTADO+pos));
    restaurado[i]=salvo && sr_recuperar(ano,salvo->club,salvo->n,atletas[i]);
    if (!restaurado[i] && (!pode_convocar || !sr_convocar(bloco,&sr_times[pos],atletas[i]))) return 0;
    for (unsigned j=0;j<SR_LISTA;j++) {
      unsigned pid=(unsigned)(atletas[i][j]>>32);
      if (pid>=262144 || !sr_ler_atleta(bloco,atletas[i][j]) || (vistos[pid/8]&(1u<<(pid%8)))) return 0;
      vistos[pid/8]|=(uint8_t)(1u<<(pid%8));
    }
  }
  for (unsigned i=0;i<n;i++) {
    sr_gravar_elenco(registros[i],atletas[i],SR_LISTA);
    if (!restaurado[i]) {
      unsigned tamanho=sr_guardar(ano,atletas[i],dados);
      chsc_reter((uint16_t)(SR_ESTADO+ids[i]-80200),dados,tamanho);
    }
  }
  return 1;
}

static void sr_abrir(void* bloco,const sr_fase* f,int ano,int hoje)
{
  if (!f->ativo || f->ano!=ano) return;
  unsigned primeiro=365,ultimo=0;
  for (unsigned i=0;i<f->n;i++) {
    if (f->datas[i][0]<primeiro) primeiro=f->datas[i][0];
    if (f->datas[i][1]>ultimo) ultimo=f->datas[i][1];
  }
  if (hoje+3<(int)primeiro || hoje>(int)ultimo) return;
  unsigned char* reg=get_rec(f->rid);
  uint32_t times[2*SR_SERIES];
  if (!reg || *(const uint32_t*)(reg+0x80)!=f->cid ||
      !sr_convocacoes(bloco,f->mandos,2*f->n,ano,hoje<=(int)primeiro,times)) return;
  chcup_agendar(f->rid,f->tipo,ano,hoje,times,f->n,f->datas,(int)primeiro,(int)ultimo);
}

static void sr_tick(void)
{
  if (!sr_fases[0].ativo && !sr_fases[1].ativo) return;
  void* bloco=orc_blk();
  if (!bloco) return;
  int ano=orc_cal_year(),hoje=today();
  if (hoje<0) return;
  for (unsigned i=0;i<2;i++) sr_abrir(bloco,&sr_fases[i],ano,hoje);
}
