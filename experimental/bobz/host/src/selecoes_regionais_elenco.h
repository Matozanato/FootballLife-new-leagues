#include <stdlib.h>

#define SR_LISTA 18

typedef struct { uint64_t handle; uint16_t nivel; uint8_t goleiro,procedural; } sr_atleta;

static int sr_comparar(const void* a, const void* b)
{
  const sr_atleta* x=a; const sr_atleta* y=b;
  if (x->goleiro!=y->goleiro) return (int)y->goleiro-x->goleiro;
  if (x->procedural!=y->procedural) return (int)x->procedural-y->procedural;
  if (x->nivel!=y->nivel) return (int)y->nivel-x->nivel;
  uint32_t p=(uint32_t)(x->handle>>32),q=(uint32_t)(y->handle>>32);
  return (p>q)-(p<q);
}

static unsigned sr_escolher(sr_atleta* a,unsigned n,uint64_t out[SR_LISTA])
{
  qsort(a,n,sizeof *a,sr_comparar);
  unsigned escolhidos=0,goleiros=0;
  for (unsigned i=0;i<n && escolhidos<SR_LISTA;i++) {
    uint32_t pid=(uint32_t)(a[i].handle>>32);

    if (!pid || (a[i].goleiro && goleiros==2)) continue;
    unsigned j=0;
    while (j<escolhidos && (uint32_t)(out[j]>>32)!=pid) j++;
    if (j!=escolhidos) continue;
    out[escolhidos++]=a[i].handle;
    goleiros+=a[i].goleiro;
  }
  return escolhidos==SR_LISTA?escolhidos:0;
}

static unsigned sr_guardar(unsigned ano,const uint64_t elenco[SR_LISTA],uint32_t* dados)
{
  dados[0]=ano;
  for (unsigned i=0;i<SR_LISTA;i++) {
    dados[1+2*i]=(uint32_t)elenco[i];
    dados[2+2*i]=(uint32_t)(elenco[i]>>32);
  }
  return 1+2*SR_LISTA;
}

static unsigned sr_recuperar(unsigned ano,const uint32_t* dados,unsigned n,uint64_t elenco[SR_LISTA])
{
  if (n!=1+2*SR_LISTA || dados[0]!=ano) return 0;
  for (unsigned i=0;i<SR_LISTA;i++) {
    uint32_t pid=dados[2+2*i];
    if (!pid) return 0;
    for (unsigned j=0;j<i;j++) if (elenco[j]>>32==pid) return 0;
    elenco[i]=(uint64_t)pid<<32 | dados[1+2*i];
  }
  return SR_LISTA;
}

static void sr_copiar_lista(unsigned char* time,const uint64_t* elenco,unsigned n,int instancia)
{
  unsigned antigo=time[0x426]&0x7f;
  for (unsigned i=0;i<n;i++) {

    uint64_t h=instancia?(elenco[i]&0xffffffff00000000ull)|0xffffu:elenco[i];
    memcpy(time+0x14c+8*i,&h,8);
  }
  if (antigo>n) memset(time+0x14c+n*8,0,(antigo-n)*8);
  time[0x426]=(uint8_t)((time[0x426]&0x80)|n);
}

static unsigned sr_espelhar_instancias(const unsigned char* fonte)
{
  uint32_t n=0;
  unsigned char* a=team_array(&n);
  if (!a || !fonte || (fonte[0x426]&0x7f)==0 || (fonte[0x426]&0x7f)>91) return 0;
  uint32_t id=*(const uint32_t*)fonte>>14;
  unsigned k=fonte[0x426]&0x7f,escritas=0;
  uint64_t lista[91];
  memcpy(lista,fonte+0x14c,k*8);
  for (uint32_t r=0;r<n;r++) {
    unsigned char* t=a+(size_t)r*TEAM_STRIDE;
    if (t==fonte || team_at(a,r)>>14!=id || (team_at(a,r)&0x3fff)!=r || (t[0x426]&0x7f)!=0) continue;
    sr_copiar_lista(t,lista,k,1);
    escritas++;
  }
  return escritas;
}

#define HI_PERF_SR 1
static unsigned sr_indice_min=16;
static void sr_instancias_tick(int dia)
{
  static int feito=-1;
  if (dia<0 || dia==feito) return;
  uint32_t n=0;
  unsigned char* a=team_array(&n);
  if (!a) return;
  feito=dia;
  unsigned linhas=0,times=0;

  static uint32_t primeiro[1u<<18],meu[1u<<18];
  int indice=0,construido=0;
  unsigned vistas=0;
  for (uint32_t r=0;r<n;r++) {
    uint32_t h=team_at(a,r);
    if ((h&0x3fff)!=r || !(h>>14) || (h>>14)==0x3ffff || (a[(size_t)r*TEAM_STRIDE+0x426]&0x7f)!=0) continue;
    if (!construido && ++vistas>sr_indice_min) {
      for (uint32_t q=0;q<n;q++) {
        uint32_t v=team_at(a,q),qi=v>>14;
        if ((v&0x3fff)!=q) continue;
        if (!primeiro[qi]) primeiro[qi]=v;
        if (!meu[qi] && a[(size_t)q*TEAM_STRIDE+CTL_OFF]==0) meu[qi]=v;
      }
      indice=construido=1;
    }
    uint32_t id=h>>14,c;
    if (!indice) c=canon_club(id<<14);
    else if (team_at(a,0)==id<<14) c=id<<14;
    else c=meu[id]?meu[id]:primeiro[id]?primeiro[id]:id<<14;
    if ((c&0x3fff)>=n || c==h || team_at(a,c&0x3fff)!=c) continue;
    const unsigned char* fonte=a+(size_t)(c&0x3fff)*TEAM_STRIDE;
    unsigned w=sr_espelhar_instancias(fonte);
    if (w) {linhas+=w;times++;if ((fonte[0x426]&0x7f)>90) indice=0;}
  }
  if (construido) for (uint32_t r=0;r<n;r++) {uint32_t id=team_at(a,r)>>14;primeiro[id]=meu[id]=0;}
  if (linhas) logf("fl26swiss: HOM-01-31 -- day %d: %u empty instance row(s) of %u club(s) given their canonical squad",dia,linhas,times);
}

static int sr_gravar_elenco_variavel(unsigned char* time,const uint64_t* elenco,unsigned n)
{
  if (!time || n>91) return 0;
  unsigned antigo=time[0x426]&0x7f;
  if (antigo>91) return 0;
  sr_copiar_lista(time,elenco,n,0);
  sr_espelhar_instancias(time);
  return 1;
}

static int sr_gravar_elenco(unsigned char* time,const uint64_t* elenco,unsigned n)
{
  return n==SR_LISTA && sr_gravar_elenco_variavel(time,elenco,n);
}
